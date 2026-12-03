from django.shortcuts import render
from django.db.models import Count
from apps.movies.models import Movie, Review
from apps.actors.models import Actor

# Create your views here.

def home(request):

    recent_movies = Movie.objects.order_by(
        "-release_year",
        "-id"
    )[:12]

    top_actors = Actor.objects.annotate(
        movie_count=Count("movies")
    ).filter(
        movie_count__gt=0
    ).order_by(
        "-movie_count",
        "name"
    )[:6]

    latest_reviews = Review.objects.select_related(
        "movie"
    ).order_by(
        "-created_at",
        "-id"
    )[:6]

    context = {
        "recent_movies": recent_movies,
        "top_actors": top_actors,
        "latest_reviews": latest_reviews,
    }

    return render(request, "core/home.html", context)