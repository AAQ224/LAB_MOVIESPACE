from django.db import models

# Create your models here.

class Actor(models.Model):
    name = models.CharField(max_length=200)

    bio = models.TextField()

    avatar = models.ImageField(
        upload_to="actors/avatars/"
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name