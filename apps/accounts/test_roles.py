from io import BytesIO, StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from apps.actors.models import Actor
from apps.movies.models import Movie, Review

from .roles import LAB_ROLES, group_permission_keys


class RoleSetupTests(TestCase):
    def test_exact_permissions_and_repeatable_setup_preserve_memberships(self):
        user = get_user_model().objects.create_user("member")
        unrelated = Group.objects.create(name="Unrelated")
        user.groups.add(unrelated)
        call_command("setup_roles", stdout=StringIO())
        self.assertEqual(list(user.groups.all()), [unrelated])
        editors = Group.objects.get(name="Editors")
        user.groups.add(editors)
        call_command("setup_roles", stdout=StringIO())
        self.assertEqual(Group.objects.count(), 3)
        self.assertTrue(user.groups.filter(pk=editors.pk).exists())
        for group in Group.objects.filter(name__in=LAB_ROLES):
            self.assertEqual(group_permission_keys(group), LAB_ROLES[group.name])
        self.assertEqual(editors.permissions.count(), 8)
        self.assertEqual(Group.objects.get(name="Moderators").permissions.count(), 1)
        self.assertTrue(Permission.objects.filter(
            content_type__app_label="movies", codename="change_review"
        ).exists())

    def test_conflicting_group_aborts_setup_without_partial_writes(self):
        editors = Group.objects.create(name="Editors")
        permission = Permission.objects.get(content_type__app_label="movies", codename="change_review")
        editors.permissions.add(permission)
        with self.assertRaisesMessage(CommandError, "Editors conflicts"):
            call_command("setup_roles", stdout=StringIO())
        self.assertEqual(list(editors.permissions.all()), [permission])
        self.assertFalse(Group.objects.filter(name="Moderators").exists())

    def test_incomplete_group_with_members_requires_review(self):
        moderators = Group.objects.create(name="Moderators")
        get_user_model().objects.create_user("legacy-member").groups.add(moderators)
        with self.assertRaisesMessage(CommandError, "Existing members: 1"):
            call_command("setup_roles", stdout=StringIO())
        self.assertFalse(Group.objects.filter(name="Editors").exists())


class LabAuthorizationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles", stdout=StringIO())
        users = get_user_model().objects
        cls.member = users.create_user("regular")
        cls.staff = users.create_user("staff", is_staff=True)
        cls.editor = users.create_user("editor")
        cls.moderator = users.create_user("moderator")
        cls.admin = users.create_superuser("admin")
        cls.editors = Group.objects.get(name="Editors")
        cls.moderators = Group.objects.get(name="Moderators")
        cls.editor.groups.add(cls.editors)
        cls.moderator.groups.add(cls.moderators)
        cls.direct_permission = Permission.objects.get(content_type__app_label="movies", codename="change_review")
        cls.member.user_permissions.add(cls.direct_permission)
        cls.movie = Movie.objects.create(
            title="Original film", description="Plot", release_year=2024,
            category=Movie.Category.DRAMA, age_rating=Movie.AgeRating.PG,
            featured_image="movies/posters/test.png",
        )
        cls.actor = Actor.objects.create(name="Original actor", bio="Biography", avatar="actors/avatars/test.png")
        cls.review = Review.objects.create(user=cls.editor, movie=cls.movie, text="Review text", score=4)

    @staticmethod
    def image():
        content = BytesIO()
        with Image.new("RGB", (2, 2)) as image:
            image.save(content, "PNG")
        return SimpleUploadedFile("test.png", content.getvalue(), content_type="image/png")

    def assignment(self, target=None):
        return reverse("manage_user_groups", args=[(target or self.member).pk])

    def test_editor_can_use_movie_and_actor_crud_and_sees_controls(self):
        self.client.force_login(self.editor)
        movie_data = {
            "title": "Editor movie", "description": "Plot", "release_year": 2024,
            "category": Movie.Category.DRAMA, "age_rating": Movie.AgeRating.PG,
        }
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            created = self.client.post(reverse("movie_create"), {**movie_data, "featured_image": self.image()})
            movie = Movie.objects.get(title="Editor movie")
            self.assertRedirects(created, reverse("movie_detail", args=[movie.pk]))
            created = self.client.post(reverse("actor_create"), {
                "name": "Editor actor", "bio": "Bio", "avatar": self.image(),
            })
            actor = Actor.objects.get(name="Editor actor")
            self.assertRedirects(created, reverse("actor_detail", args=[actor.pk]))
            for name, target, payload in (
                ("movie", movie, {**movie_data, "title": "Revised film"}),
                ("actor", actor, {"name": "Revised actor", "bio": "Bio"}),
            ):
                detail = reverse(f"{name}_detail", args=[target.pk])
                response = self.client.get(detail)
                update = reverse(f"{name}_update", args=[target.pk])
                delete = reverse(f"{name}_delete", args=[target.pk])
                self.assertContains(response, update)
                self.assertContains(response, delete)
                self.assertContains(response, reverse(f"{name}_create"))
                self.assertRedirects(self.client.post(update, payload), detail)
                self.assertEqual(self.client.get(delete).status_code, 200)
                self.assertTrue(type(target).objects.filter(pk=target.pk).exists())
                self.assertRedirects(self.client.post(delete), reverse(f"{name}_list"))
                self.assertFalse(type(target).objects.filter(pk=target.pk).exists())
        edit = self.client.get(reverse("movie_update", args=[self.movie.pk]))
        self.assertNotContains(edit, reverse("gallery_add", args=[self.movie.pk]))
        self.assertEqual(self.client.post(reverse("gallery_add", args=[self.movie.pk])).status_code, 403)
        other_review = Review.objects.create(user=self.member, movie=self.movie, text="Other", score=4)
        self.assertEqual(self.client.post(reverse("review_delete", args=[other_review.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("review_update", args=[other_review.pk])).status_code, 403)

    def test_moderator_can_delete_others_and_edit_own_review(self):
        self.client.force_login(self.moderator)
        own = Review.objects.create(user=self.moderator, movie=self.movie, text="Mine", score=3)
        edit = reverse("review_update", args=[self.review.pk])
        delete = reverse("review_delete", args=[self.review.pk])
        page = self.client.get(reverse("movie_detail", args=[self.movie.pk]))
        self.assertContains(page, delete)
        self.assertNotContains(page, edit)
        self.assertNotContains(page, reverse("movie_update", args=[self.movie.pk]))
        self.assertEqual(self.client.get(edit).status_code, 403)
        self.assertEqual(self.client.post(edit, {"text": "Denied", "score": 5}).status_code, 403)
        self.assertEqual(self.client.get(delete).status_code, 405)
        self.assertEqual(self.client.post(delete).status_code, 200)
        self.assertEqual(self.client.post(reverse("review_update", args=[own.pk]), {
            "text": "Edited my review", "score": 2,
        }).status_code, 200)
        self.assertEqual(self.client.post(reverse("review_delete", args=[own.pk])).status_code, 200)

    def test_guests_member_staff_editor_and_moderator_management_boundaries(self):
        dashboard = reverse("user_management")
        self.assertRedirects(self.client.get(dashboard), f"{reverse('login')}?next={dashboard}")
        self.assertEqual(self.client.post(self.assignment(), {"groups": ["Editors"]}).status_code, 302)
        create_routes = [reverse("movie_create"), reverse("actor_create")]
        for route in create_routes:
            self.assertRedirects(self.client.get(route), f"{reverse('login')}?next={route}")
        for user in (self.member, self.staff, self.editor, self.moderator):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(dashboard).status_code, 403)
                self.assertEqual(self.client.post(self.assignment(user), {"groups": ["Moderators"]}).status_code, 403)
                if user != self.editor:
                    for model, target in (("movie", self.movie), ("actor", self.actor)):
                        self.assertEqual(self.client.post(reverse(f"{model}_create")).status_code, 403)
                        self.assertEqual(self.client.post(reverse(f"{model}_update", args=[target.pk])).status_code, 403)
                        self.assertEqual(self.client.post(reverse(f"{model}_delete", args=[target.pk])).status_code, 403)
        self.assertEqual(self.member.groups.count(), 0)
        self.assertEqual(self.staff.groups.count(), 0)

    def test_dashboard_assigns_and_revokes_combined_permissions_and_preserves_other_grants(self):
        unrelated = Group.objects.create(name="Unrelated")
        self.member.groups.add(unrelated)
        self.client.force_login(self.admin)
        dashboard = self.client.get(reverse("user_management"), {"search": self.member.username})
        self.assertContains(dashboard, self.assignment())
        response = self.client.get(self.assignment()).json()
        self.assertEqual(response["groups"], ["Unrelated"])
        response = self.client.post(self.assignment(), {"groups": ["Editors", "Moderators"]}).json()
        self.assertEqual(response["lab_groups"], ["Editors", "Moderators"])
        self.assertEqual(response["groups"], ["Editors", "Moderators", "Unrelated"])
        self.assertIn("movies.add_movie", response["effective_permissions"])
        self.assertIn("movies.change_review", response["effective_permissions"])
        self.assertIn("movies.delete_review", response["effective_permissions"])
        member = Client()
        member.force_login(self.member)
        self.assertEqual(member.get(reverse("movie_create")).status_code, 200)
        self.assertEqual(member.get(reverse("actor_create")).status_code, 200)
        self.assertEqual(member.get(reverse("review_update", args=[self.review.pk])).status_code, 403)
        self.assertEqual(member.post(reverse("review_delete", args=[self.review.pk])).status_code, 200)

        preserved = Review.objects.create(movie=self.movie, text="Legacy", score=2)
        response = self.client.post(self.assignment()).json()
        self.assertEqual(response["groups"], ["Unrelated"])
        self.assertEqual(response["effective_permissions"], ["movies.change_review"])
        self.assertEqual(member.get(reverse("movie_create")).status_code, 403)
        self.assertEqual(member.post(reverse("review_delete", args=[preserved.pk])).status_code, 403)
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_superuser)
        self.assertFalse(self.member.is_staff)

    def test_group_assignment_rejects_invalid_targets_values_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(self.assignment(), {"groups": ["Editors"]}).status_code, 403)
        client.get(reverse("user_management"))
        csrf = {"X-CSRFToken": client.cookies["csrftoken"].value}
        for url, groups, expected in (
            (self.assignment(), ["Editors", "Unknown"], 400),
            (self.assignment(self.admin), ["Editors"], 403),
            (reverse("manage_user_groups", args=[999999]), ["Editors"], 404),
        ):
            with self.subTest(url=url, groups=groups):
                self.assertEqual(client.post(url, {"groups": groups}, headers=csrf).status_code, expected)
        self.assertEqual(client.get(self.assignment(), {"groups": ["Editors"]}).json()["groups"], [])
        self.assertFalse(self.member.groups.exists())
        self.editors.permissions.add(self.direct_permission)
        self.assertEqual(client.post(self.assignment(), {"groups": ["Editors"]}, headers=csrf).status_code, 409)
        self.assertFalse(self.member.groups.exists())

    def test_registration_does_not_grant_lab_roles(self):
        response = self.client.post(reverse("register"), {
            "username": "new-member", "email": "new@example.com",
            "first_name": "New", "last_name": "Member",
            "password1": "nontrivial-test-password-2", "password2": "nontrivial-test-password-2",
        })
        self.assertRedirects(response, reverse("home"))
        member = get_user_model().objects.get(username="new-member")
        self.assertFalse(member.groups.exists())
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertEqual(self.client.get(reverse("watchlist")).status_code, 200)

    def test_direct_content_permission_only_exposes_matching_action(self):
        add_actor = Permission.objects.get(content_type__app_label="actors", codename="add_actor")
        self.member.user_permissions.add(add_actor)
        self.client.force_login(self.member)
        page = self.client.get(reverse("actor_list"))
        self.assertContains(page, reverse("actor_create"))
        self.assertNotContains(page, reverse("movie_create"))
        self.assertEqual(self.client.get(reverse("actor_create")).status_code, 200)
        self.assertEqual(self.client.get(reverse("actor_update", args=[self.actor.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("user_management")).status_code, 403)
