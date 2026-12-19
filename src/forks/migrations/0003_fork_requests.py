import django.core.validators
import django.db.models.deletion
import django.db.models.functions.text
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

import forks.validators


def reject_existing_forks(apps, schema_editor):
    alias = schema_editor.connection.alias
    Fork = apps.get_model("forks", "Fork")
    Build = apps.get_model("forks", "Build")
    if Fork.objects.using(alias).exists() or Build.objects.using(alias).exists():
        raise RuntimeError("The fork tables are rebuilt by this migration. Delete existing forks and builds first.")


class Migration(migrations.Migration):
    dependencies = [
        ("forks", "0002_builds"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(reject_existing_forks, migrations.RunPython.noop),
        migrations.DeleteModel(name="Build"),
        migrations.DeleteModel(name="Fork"),
        migrations.CreateModel(
            name="Fork",
            fields=[
                (
                    "name",
                    models.CharField(
                        max_length=25,
                        primary_key=True,
                        serialize=False,
                        validators=[forks.validators.ForkNameValidator()],
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("approved", "Approved"), ("blacklisted", "Blacklisted")],
                        default="approved",
                        max_length=16,
                    ),
                ),
                ("requested_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="forks",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(django.db.models.functions.text.Lower("name"), name="forks_unique_name"),
                ],
            },
        ),
        migrations.CreateModel(
            name="ForkRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=25, validators=[forks.validators.ForkNameValidator()])),
                (
                    "status",
                    models.CharField(
                        choices=[("pending", "Pending"), ("rejected", "Rejected")],
                        default="pending",
                        max_length=16,
                    ),
                ),
                ("requested_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fork_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="Build",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("version", models.CharField(max_length=128)),
                (
                    "windows_url",
                    models.URLField(
                        max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])]
                    ),
                ),
                (
                    "linux_url",
                    models.URLField(
                        max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])]
                    ),
                ),
                (
                    "macos_url",
                    models.URLField(
                        max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])]
                    ),
                ),
                (
                    "fork",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="builds",
                        to="forks.fork",
                    ),
                ),
            ],
            options={
                "ordering": ["id"],
                "constraints": [
                    models.UniqueConstraint(fields=("fork", "version"), name="forks_unique_build_version"),
                ],
            },
        ),
    ]
