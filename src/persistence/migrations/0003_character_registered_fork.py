import django.db.models.deletion
from django.db import migrations, models
from django.db.models import Q


def register_legacy_characters(apps, schema_editor):
    alias = schema_editor.connection.alias
    Character = apps.get_model("persistence", "Character")
    characters = Character.objects.using(alias)
    if not characters.exists():
        return

    Fork = apps.get_model("forks", "Fork")
    forks = Fork.objects.using(alias).filter(name__iexact="Unitystation")
    fork = forks.exclude(status="pending").order_by("pk").first() or forks.order_by("pk").first()
    if fork is None:
        Account = apps.get_model("accounts", "Account")
        owner = Account.objects.using(alias).filter(Q(is_staff=True) | Q(is_superuser=True)).order_by("date_joined", "pk").first()
        if owner is None:
            raise RuntimeError("Create an admin or superuser before migrating existing character sheets to Unitystation.")
        fork = Fork.objects.using(alias).create(name="Unitystation", owner=owner, status="approved")

    characters.update(fork_compatibility_id=fork.pk)


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0002_character_last_updated"),
        ("forks", "0002_builds"),
    ]

    operations = [
        migrations.RenameField(
            model_name="character",
            old_name="fork_compatibility",
            new_name="legacy_fork_compatibility",
        ),
        migrations.AddField(
            model_name="character",
            name="fork_compatibility",
            field=models.ForeignKey(
                help_text="What registered fork is this character compatible with?",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                to="forks.fork",
            ),
        ),
        migrations.AddField(
            model_name="character",
            name="public",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(register_legacy_characters, migrations.RunPython.noop),
        migrations.RemoveField(model_name="character", name="legacy_fork_compatibility"),
        migrations.AlterField(
            model_name="character",
            name="fork_compatibility",
            field=models.ForeignKey(
                help_text="What registered fork is this character compatible with?",
                on_delete=django.db.models.deletion.PROTECT,
                to="forks.fork",
            ),
        ),
    ]
