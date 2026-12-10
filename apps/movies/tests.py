from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import reverse

from .models import Movie, Review


class ReviewManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user("review-owner")
        cls.other = users.create_user("other-member")
        cls.staff = users.create_user("staff-member", is_staff=True)
        cls.superuser = users.create_user("review-moderator", is_staff=True, is_superuser=True)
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

    def test_only_owners_can_edit(self):
        for user in (self.other, self.staff, self.superuser):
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

    def test_superuser_can_edit_own_review(self):
        self.client.force_login(self.superuser)
        response = self.client.post(self.url("review_update", self.admin_review), {"text": "Mine", "score": 2})
        self.assertEqual(response.status_code, 200)
        self.admin_review.refresh_from_db()
        self.assertEqual(self.admin_review.score, 2)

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

    def test_only_owner_or_superuser_can_delete(self):
        for user in (self.owner, self.staff, self.other):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 403)
            if user != self.owner:
                self.assertEqual(self.client.post(self.url("review_delete")).status_code, 403)
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.post(self.url("review_delete")).status_code, 200)
        self.assertEqual(self.client.post(self.url("review_delete", self.legacy)).status_code, 200)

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
            (self.staff, False, False), (self.superuser, False, True),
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
