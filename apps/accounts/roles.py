LAB_ROLES = {
    "Editors": frozenset(
        (app, model, f"{action}_{model}")
        for app, model in (("movies", "movie"), ("actors", "actor"))
        for action in ("view", "add", "change", "delete")
    ),
    "Moderators": frozenset({("movies", "review", "delete_review")}),
}


def permission_key(permission):
    return permission.content_type.app_label, permission.content_type.model, permission.codename


def group_permission_keys(group):
    return set(group.permissions.values_list("content_type__app_label", "content_type__model", "codename"))
