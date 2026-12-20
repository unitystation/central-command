import uuid

import django.core.validators
import django.db.models.deletion

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("forks", "0003_fork_requests"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Server",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=64)),
                ("description", models.TextField(blank=True, max_length=2000)),
                (
                    "discord_invite",
                    models.CharField(
                        blank=True,
                        max_length=32,
                        validators=[
                            django.core.validators.RegexValidator(
                                "^[a-zA-Z0-9-]+$", "Enter only the invite code, the part after discord.gg/."
                            )
                        ],
                    ),
                ),
                ("passworded", models.BooleanField(default=False)),
                ("whitelisted", models.BooleanField(default=False)),
                ("token_digest", models.CharField(editable=False, max_length=64, unique=True)),
                (
                    "fork",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="servers", to="forks.fork"
                    ),
                ),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, related_name="servers", to=settings.AUTH_USER_MODEL
                    ),
                ),
            ],
        ),
    ]
