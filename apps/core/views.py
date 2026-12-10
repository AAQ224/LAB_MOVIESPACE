import json
from pathlib import Path

from django.shortcuts import render
from django.db.models import Count, Exists, OuterRef
from django.views.decorators.cache import cache_control
from apps.movies.models import Movie, MovieImage, Review
from apps.actors.models import Actor


@cache_control(private=True)
def home(request):

    movies = Movie.objects.with_review_average().with_bookmark_state(request.user)

    recent_movies = movies.order_by(
        "-release_year",
        "-pk"
    )

    featured_movies = list(
        movies.filter(
            Exists(
                MovieImage.objects.filter(
                    movie_id=OuterRef("pk")
                )
            )
        ).order_by(
            "-review_average",
            "-release_year",
            "-pk"
        ).prefetch_related("gallery")[:5]
    )

    if not featured_movies:

        featured_movies = recent_movies.prefetch_related(
            "gallery"
        )[:5]

    top_actors = Actor.objects.annotate(
        movie_count=Count("movies")
    ).filter(
        movie_count__gt=0
    ).order_by(
        "-movie_count",
        "name"
    )[:12]

    latest_reviews = Review.objects.select_related(
        "movie",
        "user",
        "user__profile",
    ).order_by("-created_at", "-id")[:6]

    top_rated_movies = list(
        movies.filter(
            review_average__isnull=False
        ).order_by(
            "-review_average",
            "-release_year",
            "-pk"
        )[:12]
    )

    context = {
        "featured_movies": featured_movies,
        "recent_movies": recent_movies[:12],
        "top_rated_movies": top_rated_movies,
        "top_actors": top_actors,
        "latest_reviews": latest_reviews,
    }

    return render(request, "core/home.html", context)


def credits(request):

    manifest = Path(__file__).with_name(
        "portrait_credits.json"
    )

    portraits = json.loads(
        manifest.read_text(encoding="utf-8")
    )

    return render(
        request,
        "core/credits.html",
        {"portraits": portraits}
    )