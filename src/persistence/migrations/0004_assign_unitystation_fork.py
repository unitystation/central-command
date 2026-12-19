from django.db import migrations
from django.db.models import Q


def assign_unitystation_fork(apps, schema_editor):
    alias = schema_editor.connection.alias
    Character = apps.get_model("persistence", "Character")
    Fork = apps.get_model("forks", "Fork")
    Account = apps.get_model("accounts", "Account")

    unassigned = Character.objects.using(alias).filter(fork_compatibility__isnull=True)
    if not unassigned.exists():
        return

    fork = Fork.objects.using(alias).filter(name__iexact="Unitystation").first()
    if fork is None:
        admins = Account.objects.using(alias).filter(Q(is_staff=True) | Q(is_superuser=True))
        owner = admins.order_by("-is_superuser", "date_joined", "pk").first()
        if owner is None:
            raise RuntimeError("Create an admin account to own the Unitystation fork before migrating characters.")
        fork = Fork.objects.using(alias).create(name="Unitystation", owner=owner)
    if fork.status != "approved":
        raise RuntimeError(f"The {fork.name} fork is {fork.status}. Approve it before migrating characters.")

    unassigned.update(fork_compatibility=fork)


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0003_character_registered_fork"),
        ("accounts", "0004_alter_account_username"),
    ]

    operations = [
        migrations.RunPython(assign_unitystation_fork, migrations.RunPython.noop),
    ]
