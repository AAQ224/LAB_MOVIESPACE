from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.roles import LAB_ROLES, group_permission_keys, permission_key


class Command(BaseCommand):
    help = "Create the Editors and Moderators lab groups and configure their permissions."

    def handle(self, *args, **options):
        required = set().union(*LAB_ROLES.values())
        permissions = {
            permission_key(permission): permission
            for permission in Permission.objects.filter(
                codename__in={codename for _, _, codename in required}
            ).select_related("content_type")
        }
        if missing := required - permissions.keys():
            raise CommandError(f"Missing required permissions: {sorted(missing)}")

        with transaction.atomic():
            existing = {
                group.name: group
                for group in Group.objects.select_for_update().filter(name__in=LAB_ROLES)
            }
            for name, group in existing.items():
                actual = group_permission_keys(group)
                extra = actual - LAB_ROLES[name]
                if extra or (actual != LAB_ROLES[name] and group.user_set.exists()):
                    raise CommandError(
                        f"{name} conflicts with the lab configuration. "
                        f"Existing permissions: {sorted(actual)}. "
                        f"Existing members: {group.user_set.count()}."
                    )

            membership_counts = {}
            for name, keys in LAB_ROLES.items():
                group = existing.get(name) or Group.objects.create(name=name)
                group.permissions.set(permissions[key] for key in keys)
                membership_counts[name] = group.user_set.count()

        for name, keys in LAB_ROLES.items():
            labels = ", ".join(f"{app}.{codename}" for app, _, codename in sorted(keys))
            self.stdout.write(f"{name} ({membership_counts[name]} members): {labels}")
