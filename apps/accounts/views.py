from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import RegisterForm, LoginForm


def get_next_url(request):

    next_url = (
        request.POST.get("next")
        or request.GET.get("next", "")
    )

    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return next_url

    return ""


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
                password=form.cleaned_data["password1"]
            )

            if authenticated_user is not None:

                login(request, authenticated_user)

                messages.success(
                    request,
                    f"Welcome to MovieSpace, {user.first_name}!"
                )

                return redirect(next_url or "home")

            messages.success(
                request,
                "Account created. Please sign in."
            )

            return redirect("login")

        messages.error(
            request,
            "Please correct the registration form."
        )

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
            request=request,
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

        messages.error(
            request,
            "Invalid username or password."
        )

    else:

        form = LoginForm(request=request)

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
        "You have been logged out successfully."
    )

    return redirect("home")