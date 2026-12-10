from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):

    list_display = ("user", "location", "favorite_genre", "completion_percentage", "created_at")
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name")
    list_filter = ("favorite_genre", "created_at")
    readonly_fields = ("created_at", "updated_at")
    list_select_related = ("user",)