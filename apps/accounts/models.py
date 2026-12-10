from django.db import models
from django.conf import settings


class Profile(models.Model):

    class Genre(models.TextChoices):
        ACTION = "action", "Action"
        ADVENTURE = "adventure", "Adventure"
        ANIMATION = "animation", "Animation"
        COMEDY = "comedy", "Comedy"
        CRIME = "crime", "Crime"
        DOCUMENTARY = "documentary", "Documentary"
        DRAMA = "drama", "Drama"
        FANTASY = "fantasy", "Fantasy"
        HORROR = "horror", "Horror"
        MYSTERY = "mystery", "Mystery"
        ROMANCE = "romance", "Romance"
        SCI_FI = "sci_fi", "Science Fiction"
        THRILLER = "thriller", "Thriller"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    avatar = models.ImageField(
        upload_to="profiles/avatars/",
        blank=True
    )

    bio = models.TextField(
        max_length=500,
        blank=True
    )

    location = models.CharField(
        max_length=100,
        blank=True
    )

    favorite_genre = models.CharField(
        max_length=20,
        choices=Genre.choices,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    @property
    def completion_percentage(self):

        fields = [
            self.user.first_name,
            self.user.last_name,
            self.user.email,
            self.avatar,
            self.bio,
            self.location,
            self.favorite_genre,
        ]

        completed = sum(
            bool(field) for field in fields
        )

        return int(
            completed / len(fields) * 100
        )

    @property
    def is_complete(self):

        return self.completion_percentage == 100

    def __str__(self):

        return f"{self.user.username}'s Profile"