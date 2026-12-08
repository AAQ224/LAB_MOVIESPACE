from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Avg, Q
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST

from .models import Movie, MovieImage
from .forms import MovieForm, ReviewForm, MovieImageForm


def movie_list(request):

    movies = Movie.objects.annotate(
        review_average=Avg("reviews__score")
    ).order_by("-release_year", "-pk")

    search = request.GET.get("search", "").strip()

    selected_categories = request.GET.getlist("category")

    selected_categories = [
        c for c in selected_categories
        if c in Movie.Category.values
    ]

    age_rating = request.GET.get("age_rating", "")

    # Search
    if search:
        movies = movies.filter(title__icontains=search)

    # Multiple Category Filtering
    if selected_categories:

        category_filter = Q()

        for category in selected_categories:
            category_filter |= Q(category=category)

        movies = movies.filter(category_filter)

    # Age Rating Filter
    if age_rating:
        movies = movies.filter(age_rating=age_rating)

    # Pagination
    paginator = Paginator(movies, 6)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)

    context = {
        "movies": page_obj,
        "page_obj": page_obj,
        "search": search,
        "selected_categories": selected_categories,
        "selected_age_rating": age_rating,
        "categories": Movie.Category.choices,
        "age_ratings": Movie.AgeRating.choices,
    }

    return render(request, "movies/all.html", context)


def movie_detail(request, pk):

    movie = get_object_or_404(
        Movie.objects.prefetch_related(
            "cast",
            "gallery",
            "reviews"
        ),
        pk=pk
    )

    if request.method == "POST":

        form = ReviewForm(request.POST)

        if form.is_valid():

            review = form.save(commit=False)
            review.movie = movie
            review.save()

            messages.success(
                request,
                "Review submitted successfully."
            )

            return redirect("movie_detail", pk=movie.pk)

        messages.error(
            request,
            "Please correct your review."
        )

    else:

        form = ReviewForm()

    # Aggregate
    movie.review_average = movie.reviews.aggregate(
        average=Avg("score")
    )["average"]

    context = {
        "movie": movie,
        "cast": movie.cast.all(),
        "gallery": movie.gallery.all(),
        "reviews": movie.reviews.all(),
        "review_form": form,
    }

    return render(request, "movies/detail.html", context)


def movie_create(request):

    if request.method == "POST":

        form = MovieForm(request.POST, request.FILES)

        if form.is_valid():

            movie = form.save()

            messages.success(
                request,
                "Movie added successfully."
            )

            return redirect("movie_detail", pk=movie.pk)

        messages.error(
            request,
            "Please correct the movie form."
        )

    else:

        form = MovieForm()

    context = {
        "form": form,
        "page_title": "Add Movie",
        "submit_label": "Add Movie",
    }

    return render(request, "movies/form.html", context)


def movie_update(request, pk):

    movie = get_object_or_404(Movie, pk=pk)

    gallery_form = MovieImageForm()

    if request.method == "POST":

        form = MovieForm(
            request.POST,
            request.FILES,
            instance=movie
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Movie updated successfully."
            )

            return redirect("movie_detail", pk=movie.pk)

        messages.error(
            request,
            "Please correct the movie form."
        )

    else:

        form = MovieForm(instance=movie)

    context = {
        "movie": movie,
        "form": form,
        "gallery_form": gallery_form,
        "gallery": movie.gallery.all(),
        "page_title": "Edit Movie",
        "submit_label": "Save Changes",
    }

    return render(request, "movies/form.html", context)


def movie_delete(request, pk):

    movie = get_object_or_404(Movie, pk=pk)

    if request.method == "POST":

        movie.delete()

        messages.success(
            request,
            "Movie deleted successfully."
        )

        return redirect("movie_list")

    context = {
        "movie": movie,
    }

    return render(request, "movies/delete.html", context)


@require_POST
def gallery_add(request, pk):

    movie = get_object_or_404(Movie, pk=pk)

    form = MovieImageForm(
        request.POST,
        request.FILES
    )

    if form.is_valid():

        image = form.save(commit=False)
        image.movie = movie
        image.save()

        messages.success(
            request,
            "Gallery image added successfully."
        )

        return redirect("movie_update", pk=movie.pk)

    messages.error(
        request,
        "Please select a valid gallery image."
    )

    context = {
        "movie": movie,
        "form": MovieForm(instance=movie),
        "gallery_form": form,
        "gallery": movie.gallery.all(),
        "page_title": "Edit Movie",
        "submit_label": "Save Changes",
    }

    return render(request, "movies/form.html", context)


@require_POST
def gallery_delete(request, pk, image_pk):

    movie = get_object_or_404(Movie, pk=pk)

    image = get_object_or_404(
        MovieImage,
        pk=image_pk,
        movie=movie
    )

    image.delete()

    messages.success(
        request,
        "Gallery image removed successfully."
    )

    return redirect("movie_update", pk=movie.pk)