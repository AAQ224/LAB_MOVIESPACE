from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class ProfileTransactionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.user = users.create_user("profile-owner", first_name="Original", email="original@example.com")
        cls.other = users.create_user("profile-other")
        cls.profile = cls.user.profile
        cls.profile.location = "Original city"
        cls.profile.save()

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse("edit_profile")
        self.data = {
            "first_name": "Updated", "email": "updated@example.com",
            "location": "Updated city", "bio": "Profile bio", "favorite_genre": "drama",
        }

    def assert_original_values(self):
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "Original")
        self.assertEqual(self.user.email, "original@example.com")
        self.assertEqual(self.profile.location, "Original city")

    def test_valid_update_saves_both_models_for_signed_in_user_only(self):
        response = self.client.post(self.url, {**self.data, "user_id": self.other.pk}, follow=True)
        self.assertRedirects(response, reverse("user_profile", args=[self.user.username]),
                             fetch_redirect_response=False)
        self.assertContains(response, "Your profile has been updated successfully!")
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.profile.location, "Updated city")
        self.other.refresh_from_db()
        self.assertEqual(self.other.first_name, "")
        self.assertEqual(self.other.profile.location, "")

    def test_each_invalid_form_prevents_both_saves(self):
        for invalid in ({"location": "x" * 101}, {"email": "invalid"}):
            with self.subTest(invalid=invalid):
                response = self.client.post(self.url, {**self.data, **invalid})
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Your profile has been updated successfully!")
                self.assert_original_values()

    def test_profile_database_failure_rolls_back_user_save(self):
        def fail_profile_save(profile):
            saved_name = get_user_model().objects.get(pk=profile.user_id).first_name
            self.assertEqual(saved_name, "Updated")
            raise IntegrityError("Simulated profile write failure")

        with patch.object(Profile, "save", autospec=True, side_effect=fail_profile_save):
            with patch("apps.accounts.views.messages.success") as success:
                with self.assertRaisesMessage(IntegrityError, "Simulated profile write failure"):
                    self.client.post(self.url, self.data)
                success.assert_not_called()
        self.assert_original_values()

    def test_guest_must_login_and_can_return_to_edit_page(self):
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f"{reverse('login')}?next={self.url}")
