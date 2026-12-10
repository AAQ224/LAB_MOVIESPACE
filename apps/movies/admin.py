from django.contrib import admin
from .models import Bookmark, Movie, Review, MovieImage

# Register your models here.

class MovieImageInline(admin.TabularInline):
    model = MovieImage
    extra = 1


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "release_year",
        "category",
        "age_rating",
        "average_rating",
    )

    list_filter = (
        "category",
        "age_rating",
        "release_year",
    )

    search_fields = (
        "title",
        "description",
    )

    filter_horizontal = ("cast",)

    inlines = [MovieImageInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):

    list_display = (
        "movie",
        "score",
        "created_at",
    )

    list_filter = (
        "score",
        "created_at",
    )

    search_fields = (
        "movie__title",
        "text",
    )


@admin.register(MovieImage)
class MovieImageAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "movie",
        "image",
    )

@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("user", "movie", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "movie__title")
    ordering = ("-created_at", "-pk")
    readonly_fields = ("created_at",)
    list_select_related = ("user", "movie")
