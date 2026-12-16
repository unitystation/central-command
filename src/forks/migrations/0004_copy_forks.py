from django.db import migrations, models


def copy_forks(apps, schema_editor):
    alias = schema_editor.connection.alias
    forks = apps.get_model("forks", "Fork").objects.using(alias)
    registered = apps.get_model("forks", "RegisteredFork").objects.using(alias)
    requests = apps.get_model("forks", "ForkRequest").objects.using(alias)
    builds = apps.get_model("forks", "Build").objects.using(alias)
    characters = apps.get_model("persistence", "Character").objects.using(alias)

    for fork in forks.exclude(status="pending"):
        registered.create(name=fork.name, owner_id=fork.owner_id, status=fork.status, requested_at=fork.requested_at)
        builds.filter(fork_id=fork.pk).update(registered_fork_id=fork.name)
        characters.filter(fork_compatibility_id=fork.pk).update(registered_fork_id=fork.name)

    pending = forks.filter(status="pending")
    if characters.filter(fork_compatibility__in=pending, fork_compatibility__name__iexact="Unitystation").exists():
        if not registered.filter(name__iexact="Unitystation").exists():
            accounts = apps.get_model("accounts", "Account").objects.using(alias)
            owner = (
                accounts.filter(models.Q(is_staff=True) | models.Q(is_superuser=True))
                .order_by("date_joined", "pk")
                .first()
            )
            if owner is None:
                raise RuntimeError("Create an admin or superuser to own Unitystation before migrating.")
            registered.create(name="Unitystation", owner=owner)

    for fork in pending:
        sheets = characters.filter(fork_compatibility_id=fork.pk)
        if builds.filter(fork_id=fork.pk).exists() or (sheets.exists() and fork.name.lower() != "unitystation"):
            raise RuntimeError(f"Resolve builds or characters attached to pending fork {fork.pk} before migrating.")
        existing = registered.filter(name__iexact=fork.name).first()
        # The old character migration could select a pending Unitystation request.
        if sheets.exists():
            sheets.update(registered_fork_id=existing.name)
        requests.create(
            name=fork.name,
            owner_id=fork.owner_id,
            requested_at=fork.requested_at,
            status="rejected" if existing else "pending",
        )


class Migration(migrations.Migration):
    dependencies = [
        ("forks", "0003_fork_requests"),
        ("persistence", "0005_registered_fork_name"),
    ]

    operations = [migrations.RunPython(copy_forks)]
