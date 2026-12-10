def can_manage_review(user, review, action):
    if not user.is_authenticated or not user.is_active:
        return False
    if review.user_id == user.pk:
        return True
    if action == "change":
        return user.is_superuser
    if action == "delete":
        return user.has_perm("movies.delete_review")
    return False
