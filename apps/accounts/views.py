from django.contrib import messages
from django.contrib.auth import (authenticate, login, logout)
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Count, F, Value
from django.shortcuts import (render, redirect, get_object_or_404)
from django.utils.http import (url_has_allowed_host_and_scheme)
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_POST, require_safe

from apps.movies.models import Movie
from .forms import (RegisterForm, LoginForm, UserUpdateForm, ProfileUpdateForm)
from .models import Profile
from django.core.paginator import Paginator


# =====================================
# Safe Redirect
# =====================================

def get_next_url(request):

    next_url = (
        request.POST.get("next")
        or request.GET.get("next")
        or ""
    ).strip()

    if not next_url.startswith("/"):

        return None

    if url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):

        return next_url

    return None


# =====================================
# Authentication
# =====================================

def register_view(request):

    if request.user.is_authenticated:
        return redirect("home")

    next_url = get_next_url(request)

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()

            authenticated_user = authenticate(
                request,
                username=user.username,
                password=form.cleaned_data["password1"],
            )

            if authenticated_user is not None:

                login(request, authenticated_user)

                messages.success(
                    request,
                    "Your account has been created successfully!"
                )

                return redirect(next_url or "home")

            return redirect("login")

    else:

        form = RegisterForm()

    return render(
        request,
        "accounts/register.html",
        {
            "form": form,
            "next": next_url,
        }
    )


def login_view(request):

    if request.user.is_authenticated:
        return redirect("home")

    next_url = get_next_url(request)

    if request.method == "POST":

        form = LoginForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            messages.success(
                request,
                f"Welcome back, {user.username}!"
            )

            return redirect(next_url or "home")

    else:

        form = LoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "next": next_url,
        }
    )


@login_required
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        "You have been signed out."
    )

    return redirect("home")


# =====================================
# My Profile
# =====================================

@login_required
def my_profile(request):

    return redirect(
        "user_profile",
        username=request.user.username
    )


# =====================================
# Public Profile
# =====================================

@cache_control(private=True)
def user_profile(request, username):

    profile_user = get_object_or_404(
        User,
        username=username,
        is_active=True
    )

    profile, created = Profile.objects.get_or_create(
        user=profile_user
    )

    # All User Reviews

    reviews = profile_user.reviews.select_related(
        "movie",
        "user",
        "user__profile",
    ).order_by("-created_at", "-id")

    # Statistics — All Reviews

    stats = reviews.aggregate(
        average_rating=Avg("score"),
        total_reviews=Count("id"),
        movies_rated=Count("movie", distinct=True),
    )

    # Reviews Pagination

    paginator = Paginator(reviews, 6)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)

    # Profile Ownership

    is_owner = (
        request.user.is_authenticated
        and request.user.pk == profile_user.pk
    )

    context = {
        "profile_user": profile_user,
        "profile": profile,
        "reviews": page_obj,
        "page_obj": page_obj,
        "stats": stats,
        "is_owner": is_owner,
    }

    return render(
        request,
        "accounts/profile.html",
        context
    )

# =====================================
# Edit Profile
# =====================================

@login_required
def edit_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        user_form = UserUpdateForm(
            request.POST,
            instance=request.user
        )

        profile_form = ProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        user_valid = user_form.is_valid()
        profile_valid = profile_form.is_valid()

        if user_valid and profile_valid:

            with transaction.atomic():

                user_form.save()

                profile_form.save()

            messages.success(
                request,
                "Your profile has been updated successfully!"
            )

            return redirect("my_profile")

    else:

        user_form = UserUpdateForm(
            instance=request.user
        )

        profile_form = ProfileUpdateForm(
            instance=profile
        )

    context = {

        "user_form": user_form,

        "profile_form": profile_form,

        "profile": profile,

    }

    return render(
        request,
        "accounts/edit_profile.html",
        context
    )

WATCHLIST_SORTS = {
    "recent": ("Recently Added", ("-bookmarks__created_at", "-bookmarks__pk")),
    "oldest": ("Oldest Added", ("bookmarks__created_at", "bookmarks__pk")),
    "title": ("Title A–Z", ("title", "pk")),
    "rating": ("Highest Rated", (F("review_average").desc(nulls_last=True), "title", "pk")),
}


@never_cache
@login_required
@require_safe
def watchlist(request):
    search = request.GET.get("search", "").strip()
    sort = request.GET.get("sort", "recent")
    if sort not in WATCHLIST_SORTS:
        sort = "recent"

    movies = Movie.objects.filter(bookmarks__user=request.user).with_review_average()
    if search:
        movies = movies.filter(title__icontains=search)

    _, ordering = WATCHLIST_SORTS[sort]
    movies = movies.annotate(is_bookmarked=Value(True)).order_by(*ordering)
    page = Paginator(movies, 6).get_page(request.GET.get("page"))
    return render(request, "accounts/watchlist.html", {
        "page_obj": page,
        "search": search,
        "sort": sort,
        "sort_options": WATCHLIST_SORTS.items(),
    })
