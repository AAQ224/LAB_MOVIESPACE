from .models import Profile


def profile_context(request):

    if not request.user.is_authenticated:

        return {
            "current_profile": None,
            "profile_completion": 0,
            "show_profile_reminder": False,
        }

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    return {

        "current_profile": profile,

        "bookmark_count": request.user.bookmarks.count(),

        "profile_completion": profile.completion_percentage,

        "show_profile_reminder": not profile.is_complete,

    }