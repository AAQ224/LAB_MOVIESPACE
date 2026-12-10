from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Count
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator

from .models import Actor
from .forms import ActorForm


@cache_control(private=True)
def actor_list(request):

    actors = Actor.objects.annotate(
        movie_count=Count("movies")
    ).order_by("name", "pk")

    search = request.GET.get("search", "").strip()

    if search:
        actors = actors.filter(name__icontains=search)

    paginator = Paginator(actors, 12)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)

    context = {
        "actors": page_obj,
        "page_obj": page_obj,
        "search": search,
    }

    return render(request, "actors/all.html", context)


@cache_control(private=True)
def actor_detail(request, pk):

    actor = get_object_or_404(Actor, pk=pk)

    movies = actor.movies.with_review_average().with_bookmark_state(
        request.user
    ).order_by("-release_year", "-pk")

    context = {
        "actor": actor,
        "movies": movies,
    }

    return render(request, "actors/detail.html", context)


@login_required
@permission_required("actors.add_actor", raise_exception=True)
def actor_create(request):

    if request.method == "POST":

        form = ActorForm(request.POST, request.FILES)

        if form.is_valid():

            actor = form.save()

            messages.success(
                request,
                "Actor added successfully."
            )

            return redirect("actor_detail", pk=actor.pk)

        messages.error(
            request,
            "Please correct the actor form."
        )

    else:

        form = ActorForm()

    context = {
        "form": form,
        "page_title": "Add Actor",
        "submit_label": "Add Actor",
    }

    return render(request, "actors/form.html", context)


@login_required
@permission_required("actors.change_actor", raise_exception=True)
def actor_update(request, pk):

    actor = get_object_or_404(Actor, pk=pk)

    if request.method == "POST":

        form = ActorForm(
            request.POST,
            request.FILES,
            instance=actor
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Actor updated successfully."
            )

            return redirect("actor_detail", pk=actor.pk)

        messages.error(
            request,
            "Please correct the actor form."
        )

    else:

        form = ActorForm(instance=actor)

    context = {
        "actor": actor,
        "form": form,
        "page_title": "Edit Actor",
        "submit_label": "Save Changes",
    }

    return render(request, "actors/form.html", context)


@login_required
@permission_required("actors.delete_actor", raise_exception=True)
@require_http_methods(["GET", "POST"])
def actor_delete(request, pk):

    actor = get_object_or_404(Actor, pk=pk)

    if request.method == "POST":

        actor.delete()

        messages.success(
            request,
            "Actor deleted successfully."
        )

        return redirect("actor_list")

    context = {
        "actor": actor,
    }

    return render(request, "actors/delete.html", context)