from django.conf import settings
from django.db import models
from django.db.models import Avg, Exists, OuterRef
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator
)
from .trailers import validate_youtube_url, youtube_video_id


class MovieQuerySet(models.QuerySet):
    def with_bookmark_state(self, user):
        if not user.is_authenticated:
            return self
        return self.annotate(is_bookmarked=Exists(
            Bookmark.objects.filter(user=user, movie_id=OuterRef("pk"))
        ))

    def with_review_average(self):
        return self.annotate(review_average=Avg("reviews__score"))


class Movie(models.Model):
    objects = MovieQuerySet.as_manager()


    class Category(models.TextChoices):
        ACTION = "ACTION", "Action"
        COMEDY = "COMEDY", "Comedy"
        DRAMA = "DRAMA", "Drama"
        HORROR = "HORROR", "Horror"
        SCIFI = "SCIFI", "Sci-Fi"
        ADVENTURE = "ADVENTURE", "Adventure"
        ROMANCE = "ROMANCE", "Romance"
        THRILLER = "THRILLER", "Thriller"
        ANIMATION = "ANIMATION", "Animation"
        DOCUMENTARY = "DOCUMENTARY", "Documentary"
        FANTASY = "FANTASY", "Fantasy"
        CRIME = "CRIME", "Crime"
        MYSTERY = "MYSTERY", "Mystery"

    class AgeRating(models.TextChoices):
        G = "G", "G"
        PG = "PG", "PG"
        PG13 = "PG-13", "PG-13"
        AGE16 = "16+", "16+"
        AGE18 = "18+", "18+"

    title = models.CharField(max_length=255)

    description = models.TextField()

    trailer_url = models.URLField(
        blank=True,
        validators=[validate_youtube_url]
    )

    release_year = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1888)]
    )

    category = models.CharField(
        max_length=20,
        choices=Category.choices
    )

    age_rating = models.CharField(
        max_length=10,
        choices=AgeRating.choices
    )

    cast = models.ManyToManyField(
        "actors.Actor",
        related_name="movies",
        blank=True
    )

    featured_image = models.ImageField(
        upload_to="movies/posters/"
    )

    class Meta:
        ordering = ["-release_year", "-id"]

    def __str__(self):
        return self.title

    @property
    def trailer_video_id(self):
        return youtube_video_id(self.trailer_url)

    @property
    def average_rating(self):

        if hasattr(self, "review_average"):
            return round(self.review_average or 0, 1)

        average = self.reviews.aggregate(
            average=Avg("score")
        )["average"]

        return round(average or 0, 1)


class Review(models.Model):

    class Score(models.IntegerChoices):
        ONE = 1, "1 Star"
        TWO = 2, "2 Stars"
        THREE = 3, "3 Stars"
        FOUR = 4, "4 Stars"
        FIVE = 5, "5 Stars"

    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviews",
        null=True,
        blank=True
    )

    text = models.TextField()

    score = models.PositiveSmallIntegerField(
        choices=Score.choices,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.movie.title} - {self.score}/5"


class MovieImage(models.Model):

    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name="gallery"
    )

    image = models.ImageField(
        upload_to="movies/gallery/"
    )

    def __str__(self):
        return f"{self.movie.title} - Image {self.pk}"

class Bookmark(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookmarks",
    )
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "movie"],
                name="unique_user_movie_bookmark",
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.movie}"
