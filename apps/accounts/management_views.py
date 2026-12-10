from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .decorators import admin_required
from .roles import LAB_ROLES, group_permission_keys


@never_cache
@admin_required
@require_safe
def user_management(request):
    if not request.user.is_active:
        raise PermissionDenied

    search = request.GET.get("search", "").strip()
    users = get_user_model().objects.select_related("profile").prefetch_related("groups").order_by("username", "pk")
    if search:
        users = users.filter(username__icontains=search)

    return render(request, "accounts/user_management.html", {
        "page_obj": Paginator(users, 15).get_page(request.GET.get("page")),
        "search": search,
    })


def group_snapshot(user):
    groups = list(user.groups.order_by("name").values_list("name", flat=True))
    return {
        "groups": groups,
        "is_active": user.is_active,
        "lab_groups": [name for name in LAB_ROLES if name in groups],
        "effective_permissions": sorted(user.get_all_permissions()),
    }


@never_cache
@admin_required
@require_http_methods(["GET", "POST"])
def manage_user_groups(request, pk):
    if not request.user.is_active:
        raise PermissionDenied

    users = get_user_model().objects
    if request.method == "GET":
        target = get_object_or_404(users, pk=pk)
        if target.is_superuser:
            return JsonResponse({"message": "Superuser accounts are protected."}, status=403)
        return JsonResponse(group_snapshot(target))

    selected = set(request.POST.getlist("groups"))
    if not selected <= LAB_ROLES.keys():
        return JsonResponse({"message": "Choose only Editors or Moderators."}, status=400)

    with transaction.atomic():
        target = get_object_or_404(users.select_for_update(), pk=pk)
        if target.is_superuser:
            return JsonResponse({"message": "Superuser accounts are protected."}, status=403)

        roles = {
            group.name: group
            for group in Group.objects.select_for_update().filter(name__in=LAB_ROLES)
        }
        if any(name not in roles or group_permission_keys(roles[name]) != keys
               for name, keys in LAB_ROLES.items()):
            return JsonResponse({
                "message": "The lab groups are missing or misconfigured. Check the setup_roles command before assigning groups.",
            }, status=409)

        target.groups.remove(*(group for name, group in roles.items() if name not in selected))
        target.groups.add(*(roles[name] for name in selected))
        result = group_snapshot(target)

    return JsonResponse({**result, "message": "Groups updated successfully."})
