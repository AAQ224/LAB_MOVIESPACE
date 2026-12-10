from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import IntegrityError, connection, transaction
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.actors.models import Actor

from .models import Bookmark, Movie, Review


class BookmarkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user("watchlist-owner")
        cls.other = users.create_user("watchlist-other")
        cls.admin = users.create_user("watchlist-admin", is_staff=True, is_superuser=True)
        cls.movies = [
            Movie.objects.create(
                title=title, description="Plot", release_year=2024,
                category=Movie.Category.DRAMA, age_rating=Movie.AgeRating.PG,
            )
            for title in ["Film Zelda", "Film Alpha", "Film Gamma", "Film Delta",
                          "Film Echo", "Film Foxtrot", "Film Hotel", "Private Pick"]
        ]
        cls.movie = cls.movies[0]

    def endpoint(self, action, movie=None):
        return reverse("bookmark_" + action, args=[(movie or self.movie).pk])

    def save_movies(self):
        base_time = timezone.now()
        for index, movie in enumerate(self.movies[:-1]):
            bookmark = Bookmark.objects.create(user=self.owner, movie=movie)
            Bookmark.objects.filter(pk=bookmark.pk).update(
                created_at=base_time + timedelta(seconds=index)
            )
        Bookmark.objects.create(user=self.other, movie=self.movies[-1])

    def test_model_constraints_and_delete_cascades(self):
        bookmark = Bookmark.objects.create(user=self.owner, movie=self.movie)
        first = Bookmark.objects.create(user=self.other, movie=self.movie)
        second = Bookmark.objects.create(user=self.owner, movie=self.movies[1])
        self.assertIsNotNone(bookmark.created_at)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Bookmark.objects.create(user=self.owner, movie=self.movie)
        bookmark.delete()
        self.assertTrue(Movie.objects.filter(pk=self.movie.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.owner.pk).exists())
        self.movie.delete()
        self.assertFalse(Bookmark.objects.filter(pk=first.pk).exists())
        self.owner.delete()
        self.assertFalse(Bookmark.objects.filter(pk=second.pk).exists())

    def test_guest_and_expired_session(self):
        existing = Bookmark.objects.create(user=self.owner, movie=self.movie)
        watchlist = reverse("watchlist")
        self.assertRedirects(self.client.get(watchlist), f"{reverse('login')}?next={watchlist}")
        for action in ("add", "remove"):
            self.assertEqual(self.client.post(self.endpoint(action)).status_code, 401)
        self.client.force_login(self.owner)
        Session.objects.filter(session_key=self.client.session.session_key).delete()
        for action in ("add", "remove"):
            self.assertEqual(self.client.post(self.endpoint(action)).status_code, 401)
        self.assertEqual(list(Bookmark.objects.all()), [existing])

    def test_idempotent_scoped_writes_and_counts(self):
        other_bookmark = Bookmark.objects.create(user=self.other, movie=self.movie)
        Bookmark.objects.create(user=self.owner, movie=self.movies[1])
        self.client.force_login(self.owner)
        forged = {"user": self.other.pk, "user_id": self.other.pk, "id": other_bookmark.pk}
        first = self.client.post(self.endpoint("add"), forged).json()
        bookmark = Bookmark.objects.get(user=self.owner, movie=self.movie)
        second = self.client.post(self.endpoint("add"), forged).json()
        self.assertEqual(first, second)
        self.assertEqual(first, {
            "success": True, "bookmarked": True, "movie_id": self.movie.pk, "bookmark_count": 2,
            "message": "Movie added to your watchlist.",
        })
        self.assertEqual(Bookmark.objects.get(user=self.owner, movie=self.movie).created_at, bookmark.created_at)
        for _ in range(2):
            response = self.client.post(self.endpoint("remove"), forged)
            self.assertEqual(response.json(), {
                "success": True, "bookmarked": False, "movie_id": self.movie.pk, "bookmark_count": 1,
                "message": "Movie removed from your watchlist.",
            })
        self.assertTrue(Bookmark.objects.filter(pk=other_bookmark.pk).exists())
        self.assertFalse(Bookmark.objects.filter(pk=bookmark.pk).exists())

    def test_superuser_has_only_own_watchlist_on_public_routes(self):
        existing = Bookmark.objects.create(user=self.owner, movie=self.movie)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("watchlist"), {"user": self.owner.pk})
        self.assertContains(response, "Your watchlist is empty.")
        self.assertEqual(self.client.post(self.endpoint("remove")).json()["bookmark_count"], 0)
        self.assertTrue(Bookmark.objects.filter(pk=existing.pk).exists())
        self.assertEqual(self.client.post(self.endpoint("add")).json()["bookmark_count"], 1)
        self.assertEqual(list(self.client.get(reverse("watchlist")).context["page_obj"]), [self.movie])

    def test_csrf_methods_and_nonexistent_movies(self):
        existing = Bookmark.objects.create(user=self.owner, movie=self.movie)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for action in ("add", "remove"):
            with self.subTest(action=action):
                url = self.endpoint(action)
                self.assertEqual(client.get(url).status_code, 405)
                self.assertEqual(client.post(url).status_code, 403)
                page = client.get(reverse("movie_list"))
                self.assertContains(page, 'name="csrfmiddlewaretoken"')
                token = client.cookies["csrftoken"].value
                self.assertEqual(client.put(url, headers={"X-CSRFToken": token}).status_code, 405)
                missing = reverse("bookmark_" + action, args=[999999])
                self.assertEqual(client.post(missing, headers={"X-CSRFToken": token}).status_code, 404)
        self.assertEqual(list(Bookmark.objects.all()), [existing])
        self.assertEqual(client.post(self.endpoint("remove"), headers={"X-CSRFToken": token}).status_code, 200)

    def test_watchlist_sort_search_pagination_and_empty_states(self):
        self.client.force_login(self.owner)
        url = reverse("watchlist")
        self.assertContains(self.client.get(url), "Your watchlist is empty.")
        self.save_movies()
        Review.objects.create(movie=self.movies[1], text="Good", score=3)
        Review.objects.create(movie=self.movies[0], text="Great", score=5)
        first = self.client.get(url)
        self.assertEqual(list(first.context["page_obj"]), self.movies[1:7][::-1])
        self.assertEqual(first.context["bookmark_count"], 7)
        self.assertIn("no-store", first["Cache-Control"])
        expected = {"oldest": self.movies[0], "title": self.movies[1], "rating": self.movies[0]}
        for sort, movie in expected.items():
            with self.subTest(sort=sort):
                self.assertEqual(self.client.get(url, {"sort": sort}).context["page_obj"][0], movie)
        filtered = self.client.get(url, {"search": "Film", "sort": "title"})
        self.assertContains(filtered, "search=Film&amp;sort=title&amp;page=2")
        self.assertEqual(list(self.client.get(url, {"search": "Zelda"}).context["page_obj"]), [self.movie])
        response = self.client.get(url, {"search": "Private Pick"})
        self.assertContains(response, "No matching movies.")
        self.assertNotContains(response, "Your watchlist is empty.")
        self.assertEqual(list(response.context["page_obj"]), [])
        self.assertEqual(self.client.get(url, {"page": "bad"}).context["page_obj"].number, 1)
        self.assertEqual(self.client.get(url, {"page": 999}).context["page_obj"].number, 2)
        self.client.post(self.endpoint("remove"))
        self.assertEqual(self.client.get(url, {"page": 2}).context["page_obj"].number, 1)

    def test_public_profile_does_not_expose_target_watchlist(self):
        self.save_movies()
        url = reverse("user_profile", args=[self.owner.username])
        guest = self.client.get(url)
        self.assertNotContains(guest, reverse("watchlist"))
        self.client.force_login(self.other)
        other = self.client.get(url)
        self.assertNotContains(other, "data-profile-watchlist")
        self.assertNotContains(other, self.movie.title)
        self.assertEqual(other.context["bookmark_count"], 1)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), "data-profile-watchlist")

    def test_initial_state_across_movie_surfaces_and_review_refresh(self):
        Bookmark.objects.create(user=self.owner, movie=self.movie)
        actor = Actor.objects.create(name="Watchlist Actor")
        self.movie.cast.add(actor)
        review = Review.objects.create(user=self.owner, movie=self.movie, text="Review", score=4)
        self.client.force_login(self.owner)
        pages = [reverse("home"), reverse("movie_list") + "?search=Zelda",
                 reverse("movie_detail", args=[self.movie.pk]), reverse("actor_detail", args=[actor.pk])]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'aria-pressed="true"')
                self.assertIn("private", response["Cache-Control"])
        self.assertContains(self.client.get(reverse("movie_list")), 'aria-pressed="false"')
        self.assertEqual(self.client.post(reverse("review_update", args=[review.pk]), {
            "text": "Edited review", "score": 5,
        }).status_code, 200)
        self.assertContains(self.client.get(pages[2]), 'aria-pressed="true"')
        self.assertEqual(self.client.post(reverse("review_delete", args=[review.pk])).status_code, 200)
        self.assertContains(self.client.get(pages[0]), 'aria-pressed="true"')

    def test_bookmark_query_count_is_bounded_and_guests_skip_bookmark_queries(self):
        self.save_movies()
        url = reverse("movie_list")
        with CaptureQueriesContext(connection) as guest:
            response = self.client.get(url, {"search": "Film"})
        self.assertContains(response, "Sign in to add to watchlist")
        self.assertFalse(any("movies_bookmark" in q["sql"] for q in guest))
        self.client.force_login(self.owner)
        totals = []
        for search in ("Film", "Zelda"):
            with CaptureQueriesContext(connection) as queries:
                self.client.get(url, {"search": search})
            totals.append(sum("movies_bookmark" in q["sql"] for q in queries))
        self.assertEqual(totals[0], totals[1])
        self.assertLessEqual(totals[0], 3)
