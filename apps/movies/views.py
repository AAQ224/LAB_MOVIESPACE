from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.views import redirect_to_login
from django.db.models import Avg, Q, Prefetch
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.decorators import admin_required

from .models import Bookmark, Movie, MovieImage, Review
from .forms import MovieForm, ReviewForm, MovieImageForm
from .permissions import can_manage_review
from .review_text import DEMO_PREFIX


@cache_control(private=True)
def movie_list(request):

    movies = Movie.objects.with_review_average().with_bookmark_state(
        request.user
    ).order_by("-release_year", "-pk")

    search = request.GET.get("search", "").strip()

    selected_categories = request.GET.getlist("category")

    selected_categories = [
        category for category in selected_categories
        if category in Movie.Category.values
    ]

    age_rating = request.GET.get("age_rating", "")

    # Search
    if search:
        movies = movies.filter(title__icontains=search)

    # Multiple Categories
    if selected_categories:

        category_filter = Q()

        for category in selected_categories:
            category_filter |= Q(category=category)

        movies = movies.filter(category_filter)

    # Age Rating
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


@cache_control(private=True)
def movie_detail(request, pk):

    movie = get_object_or_404(
        Movie.objects.with_bookmark_state(request.user).prefetch_related(
            "cast",
            "gallery",
            Prefetch(
                "reviews",
                queryset=Review.objects.select_related("user", "user__profile")
            )
        ),
        pk=pk
    )

    if request.method == "POST":

        # Only authenticated users can submit reviews
        if not request.user.is_authenticated:

            messages.warning(
                request,
                "Please sign in to submit a review."
            )

            return redirect_to_login(
                request.get_full_path()
            )

        form = ReviewForm(request.POST)

        if form.is_valid():

            review = form.save(commit=False)

            review.movie = movie

            review.user = request.user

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


def _update_bookmark(request, pk, *, saved):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please sign in to manage your watchlist.",
        }, status=401)

    movie = get_object_or_404(Movie, pk=pk)
    bookmarks = Bookmark.objects.filter(user=request.user)
    if saved:
        bookmarks.get_or_create(movie=movie, user=request.user)
        message = "Movie added to your watchlist."
    else:
        bookmarks.filter(movie=movie).delete()
        message = "Movie removed from your watchlist."

    return JsonResponse({
        "success": True,
        "bookmarked": saved,
        "movie_id": movie.pk,
        "bookmark_count": bookmarks.count(),
        "message": message,
    })


@never_cache
@require_POST
def bookmark_add(request, pk):
    return _update_bookmark(request, pk, saved=True)


@never_cache
@require_POST
def bookmark_remove(request, pk):
    return _update_bookmark(request, pk, saved=False)


@never_cache
@require_http_methods(["GET", "POST"])
def review_update(request, pk):
    if not request.user.is_authenticated:
        return review_error("Please sign in again to manage reviews.", 401)

    try:
        review = get_object_or_404(Review, pk=pk)
    except Http404:
        return review_error("This review no longer exists.", 404)

    if not can_manage_review(request.user, review, "change"):
        return review_error("You do not have permission to edit this review.", 403)

    marker = DEMO_PREFIX.match(review.text)
    if request.method == "GET":
        return JsonResponse({
            "success": True,
            "text": DEMO_PREFIX.sub("", review.text, count=1),
            "score": review.score,
        })

    form = ReviewForm(request.POST, instance=review)
    if not form.is_valid():
        return JsonResponse({
            "success": False,
            "errors": {
                field: [error["message"] for error in errors]
                for field, errors in form.errors.get_json_data().items()
            },
        }, status=400)

    # Match the authorized row and avoid recreating a concurrently deleted review.
    updated = Review.objects.filter(pk=review.pk, user_id=review.user_id).update(
        text=(marker.group() if marker else "") + form.cleaned_data["text"],
        score=form.cleaned_data["score"],
    )
    if not updated:
        return review_error("This review is no longer available to edit.", 404)

    return JsonResponse({"success": True, "message": "Review updated successfully."})


@require_POST
def review_delete(request, pk):
    if not request.user.is_authenticated:
        return review_error("Please sign in again to manage reviews.", 401)

    try:
        review = get_object_or_404(Review, pk=pk)
    except Http404:
        return review_error("This review no longer exists.", 404)

    if not can_manage_review(request.user, review, "delete"):
        return review_error("You do not have permission to delete this review.", 403)

    deleted, _ = Review.objects.filter(pk=review.pk, user_id=review.user_id).delete()
    if not deleted:
        return review_error("This review is no longer available to delete.", 404)

    return JsonResponse({"success": True, "message": "Review deleted successfully."})


def review_error(message, status):
    return JsonResponse({"success": False, "message": message}, status=status)


@login_required
@permission_required("movies.add_movie", raise_exception=True)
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


@login_required
@permission_required("movies.change_movie", raise_exception=True)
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


@login_required
@permission_required("movies.delete_movie", raise_exception=True)
@require_http_methods(["GET", "POST"])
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


@admin_required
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


@admin_required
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
