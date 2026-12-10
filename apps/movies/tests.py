from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import reverse

from apps.actors.models import Actor

from .models import Bookmark, Movie, Review


class ReviewManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user("review-owner")
        cls.other = users.create_user("other-member")
        cls.staff = users.create_user("staff-member", is_staff=True)
        cls.superuser = users.create_user("review-moderator", is_staff=True, is_superuser=True)
        cls.editor = users.create_user("review-editor")
        cls.deleter = users.create_user("review-deleter")
        cls.group_member = users.create_user("review-group-member")
        review_permissions = Permission.objects.filter(
            content_type__app_label="movies", content_type__model="review",
        )
        cls.change_permission = review_permissions.get(codename="change_review")
        cls.delete_permission = review_permissions.get(codename="delete_review")
        cls.editor.user_permissions.add(cls.change_permission)
        cls.deleter.user_permissions.add(cls.delete_permission)
        cls.group = Group.objects.create(name="Community review team")
        cls.group.permissions.set(review_permissions.filter(
            codename__in=["view_review", "change_review", "delete_review"],
        ))
        cls.group_member.groups.add(cls.group)
        cls.movie = cls.make_movie("Reviewed movie")
        cls.other_movie = cls.make_movie("Other movie")
        cls.review = Review.objects.create(
            movie=cls.movie, user=cls.owner, text="Original review", score=3
        )
        cls.legacy = Review.objects.create(movie=cls.movie, text="[Demo review 2] A demo", score=1)
        cls.admin_review = Review.objects.create(
            movie=cls.other_movie, user=cls.superuser, text="Admin review", score=4
        )

    @staticmethod
    def make_movie(title):
        return Movie.objects.create(
            title=title, description="Plot", release_year=2024,
            category=Movie.Category.DRAMA, age_rating=Movie.AgeRating.PG,
            featured_image="movies/posters/test.jpg",
        )

    def url(self, action, review=None):
        return reverse(action, args=[(review or self.review).pk])

    def submit(self, score=5, text="Updated review", **data):
        return self.client.post(self.url("review_update"), {"text": text, "score": score, **data})

    def test_guest_and_expired_session_cannot_modify_reviews(self):
        self.assertEqual(self.client.get(self.url("review_update")).status_code, 401)
        for action in ("review_update", "review_delete"):
            with self.subTest(action=action):
                self.assertEqual(self.client.post(self.url(action)).status_code, 401)
        self.client.force_login(self.owner)
        Session.objects.filter(session_key=self.client.session.session_key).delete()
        for action in ("review_update", "review_delete"):
            with self.subTest(expired=action):
                response = self.client.post(self.url(action))
                self.assertEqual(response.status_code, 401)
                self.assertFalse(response.json()["success"])
        self.review.refresh_from_db()
        self.assertEqual(self.review.text, "Original review")

    def test_owner_can_load_editable_data(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url("review_update"))
        self.assertEqual(response.json(), {"success": True, "text": "Original review", "score": 3})

    def test_members_without_change_permission_cannot_edit_others(self):
        for user in (self.other, self.staff, self.deleter):
            with self.subTest(user=user):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.url("review_update")).status_code, 403)
                self.assertEqual(self.submit().status_code, 403)
        self.review.refresh_from_db()
        self.assertEqual(self.review.score, 3)

    def test_owner_edit_changes_only_text_and_score(self):
        self.client.force_login(self.owner)
        count = Review.objects.count()
        created_at = self.review.created_at
        response = self.submit(
            user=self.other.pk, user_id=self.other.pk, movie=self.other_movie.pk,
            movie_id=self.other_movie.pk, id=self.legacy.pk, created_at="2026-01-02",
        )
        self.assertEqual(response.json(), {"success": True, "message": "Review updated successfully."})
        self.review.refresh_from_db()
        self.assertEqual((self.review.text, self.review.score), ("Updated review", 5))
        self.assertEqual(self.review.user_id, self.owner.pk)
        self.assertEqual(self.review.movie_id, self.movie.pk)
        self.assertEqual(self.review.created_at, created_at)
        self.assertEqual(Review.objects.count(), count)
        self.assertEqual(self.movie.average_rating, 3.0)

    def test_superuser_can_edit_and_delete_any_review(self):
        self.client.force_login(self.superuser)
        for review in (self.review, self.legacy, self.admin_review):
            with self.subTest(review=review.pk):
                self.assertEqual(self.client.get(self.url("review_update", review)).status_code, 200)
                self.assertEqual(self.client.post(self.url("review_update", review), {
                    "text": "Moderated", "score": 2,
                }).status_code, 200)
                review.refresh_from_db()
                self.assertEqual(review.score, 2)
                self.assertEqual(self.client.post(self.url("review_delete", review)).status_code, 200)
                self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_editing_demo_preserves_marker(self):
        Review.objects.filter(pk=self.review.pk).update(text="[Demo review 14] Sample")
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url("review_update")).json()["text"], "Sample")
        self.assertEqual(self.submit().status_code, 200)
        self.review.refresh_from_db()
        self.assertEqual(self.review.text, "[Demo review 14] Updated review")

    def test_invalid_edit_does_not_write(self):
        self.client.force_login(self.owner)
        for score, text, field in ((0, "Text", "score"), (6, "Text", "score"), (3, "  ", "text")):
            with self.subTest(score=score, field=field):
                response = self.submit(score, text)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["errors"])
        self.review.refresh_from_db()
        self.assertEqual((self.review.text, self.review.score), ("Original review", 3))

    def test_no_such_review(self):
        self.client.force_login(self.owner)
        for action in ("review_update", "review_delete"):
            response = self.client.post(reverse(action, args=[99999]))
            self.assertEqual(response.status_code, 404)
            self.assertFalse(response.json()["success"])

    def test_owner_deletes_only_the_selected_review(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url("review_delete")).status_code, 405)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())
        response = self.client.post(self.url("review_delete"))
        self.assertEqual(response.json(), {"success": True, "message": "Review deleted successfully."})
        self.assertFalse(Review.objects.filter(pk=self.review.pk).exists())
        self.assertTrue(Review.objects.filter(pk=self.legacy.pk).exists())
        self.assertTrue(Movie.objects.filter(pk=self.movie.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.owner.pk).exists())
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.movie.average_rating, 1.0)

    def test_members_without_delete_permission_cannot_delete_others(self):
        for user in (self.owner, self.staff, self.other, self.editor):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 403)
            if user != self.owner:
                self.assertEqual(self.client.post(self.url("review_delete")).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())
        self.assertTrue(Review.objects.filter(pk=self.legacy.pk).exists())

    def test_csrf_is_required_for_both_actions(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for action in ("review_update", "review_delete"):
            self.assertEqual(client.post(self.url(action), {"text": "Changed", "score": 5}).status_code, 403)
        client.get(reverse("movie_detail", args=[self.movie.pk]))
        cookie = client.cookies["csrftoken"].value
        self.assertEqual(
            client.post(self.url("review_update"), {"text": "Changed", "score": 5},
                        HTTP_X_CSRFTOKEN=cookie).status_code, 200
        )

    def test_action_buttons_across_all_review_card_contexts(self):
        pages = [reverse("home"), reverse("movie_detail", args=[self.movie.pk]),
                 reverse("user_profile", args=[self.owner.username])]
        edit = self.url("review_update")
        delete = self.url("review_delete")
        for viewer, can_edit, can_delete in (
            (None, False, False), (self.owner, True, True), (self.other, False, False),
            (self.staff, False, False), (self.superuser, True, True),
            (self.editor, False, False), (self.deleter, False, True),
            (self.group_member, False, True),
        ):
            client = Client()
            if viewer:
                client.force_login(viewer)
            for page in pages:
                with self.subTest(viewer=viewer, page=page):
                    response = client.get(page)
                    self.assertContains(response, "Original review")
                    edit_check = self.assertContains if can_edit else self.assertNotContains
                    delete_check = self.assertContains if can_delete else self.assertNotContains
                    edit_check(response, edit)
                    delete_check(response, delete)
                    menu_check = self.assertContains if can_edit or can_delete else self.assertNotContains
                    menu_check(response, f'popovertarget="review-menu-{self.review.pk}"')
                    if viewer:
                        self.assertContains(response, 'id="review-dialog"', count=1)
                    else:
                        self.assertNotContains(response, 'id="review-dialog"')

    def test_profile_stats_and_pagination_after_review_changes(self):
        for number in range(6):
            Review.objects.create(
                movie=self.other_movie, user=self.owner, text=f"Extra review {number}", score=1
            )

        self.client.force_login(self.owner)
        url = reverse("user_profile", args=[self.owner.username])
        first_page = self.client.get(url)
        self.assertEqual(len(first_page.context["reviews"]), 6)
        self.assertEqual(first_page.context["stats"]["movies_rated"], 2)
        second_page = self.client.get(url, {"page": 2})
        self.assertEqual(list(second_page.context["reviews"]), [self.review])
        self.assertContains(second_page, 'data-profile-review-page="2"')

        self.assertEqual(self.submit().status_code, 200)
        updated_stats = self.client.get(url, {"page": 2}).context["stats"]
        self.assertAlmostEqual(updated_stats["average_rating"], 11 / 7)
        self.assertEqual(updated_stats["total_reviews"], 7)

        self.assertEqual(self.client.post(self.url("review_delete")).status_code, 200)
        valid = self.client.get(url, {"page": 2})
        self.assertContains(valid, 'data-profile-review-page="1"')
        self.assertEqual(len(valid.context["reviews"]), 6)
        self.assertEqual(valid.context["stats"], {
            "average_rating": 1.0, "total_reviews": 6, "movies_rated": 1,
        })

    def test_deleting_final_authored_review_keeps_profile_refresh_targets(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.url("review_delete")).status_code, 200)
        response = self.client.get(reverse("user_profile", args=[self.owner.username]), {"page": 2})
        self.assertContains(response, 'data-profile-review-page="1"')
        self.assertContains(response, "No reviews yet")
        self.assertEqual(response.context["stats"]["total_reviews"], 0)


    def test_direct_change_permission_cannot_edit_others_including_legacy(self):
        self.client.force_login(self.editor)
        for review in (self.review, self.legacy):
            with self.subTest(review=review.pk):
                url = self.url("review_update", review)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {"text": "Rejected edit", "score": 5}).status_code, 403)
        self.review.refresh_from_db()
        self.legacy.refresh_from_db()
        self.assertEqual(self.review.text, "Original review")
        self.assertEqual(self.legacy.text, "[Demo review 2] A demo")

    def test_direct_delete_permission_includes_ownerless_reviews(self):
        self.client.force_login(self.deleter)
        self.assertEqual(self.client.get(self.url("review_update", self.legacy)).status_code, 403)
        for review in (self.review, self.legacy):
            self.assertEqual(self.client.post(self.url("review_delete", review)).status_code, 200)
            self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_group_delete_permission_and_membership_revocation(self):
        self.client.force_login(self.group_member)
        self.assertEqual(self.submit().status_code, 403)
        self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 200)
        self.group_member.groups.remove(self.group)
        self.assertEqual(self.client.post(self.url("review_delete")).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_direct_delete_permission_revocation_respects_inherited_grant(self):
        self.client.force_login(self.deleter)
        self.deleter.user_permissions.remove(self.delete_permission)
        self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 403)
        self.deleter.groups.add(self.group)
        self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 200)

    def test_review_permissions_do_not_grant_site_administration(self):
        actor = Actor.objects.create(name="Test actor")
        Bookmark.objects.create(user=self.owner, movie=self.movie)
        self.client.force_login(self.group_member)
        for route, args in (
            ("movie_create", []), ("movie_update", [self.movie.pk]),
            ("movie_delete", [self.movie.pk]), ("gallery_add", [self.movie.pk]),
            ("actor_create", []), ("actor_update", [actor.pk]), ("actor_delete", [actor.pk]),
        ):
            with self.subTest(route=route):
                self.assertEqual(self.client.post(reverse(route, args=args)).status_code, 403)
        self.assertRedirects(self.client.get(reverse("admin:index")),
                             "/admin/login/?next=/admin/", fetch_redirect_response=False)
        watchlist = self.client.get(reverse("watchlist"), {"user_id": self.owner.pk})
        self.assertContains(watchlist, "Your watchlist is empty.")
        self.assertNotContains(watchlist, self.movie.title)
        detail = self.client.get(reverse("movie_detail", args=[self.movie.pk]))
        self.assertNotContains(detail, reverse("movie_update", args=[self.movie.pk]))

    def test_review_creation_requires_sign_in_and_uses_authenticated_author(self):
        url = reverse("movie_detail", args=[self.movie.pk])
        payload = {"text": "New member review", "score": 4, "user": self.owner.pk}
        self.assertRedirects(self.client.post(url, payload), f"{reverse('login')}?next={url}")
        self.assertFalse(Review.objects.filter(text=payload["text"]).exists())
        self.client.force_login(self.other)
        self.assertRedirects(self.client.post(url, payload), url)
        self.assertEqual(Review.objects.get(text=payload["text"]).user_id, self.other.pk)
