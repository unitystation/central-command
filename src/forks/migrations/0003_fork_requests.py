from django.conf import settings
from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [
        ("forks", "0002_builds"),
        ("persistence", "0004_alter_character_public"),
    ]

    operations = [
        migrations.CreateModel(
            name="ForkRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=25)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=models.CASCADE, related_name="fork_requests", to=settings.AUTH_USER_MODEL
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("pending", "Pending"), ("rejected", "Rejected")], default="pending", max_length=16
                    ),
                ),
                ("requested_at", models.DateTimeField(default=timezone.now, editable=False)),
            ],
        ),
        migrations.CreateModel(
            name="RegisteredFork",
            fields=[
                ("name", models.CharField(max_length=25, primary_key=True, serialize=False)),
                ("owner", models.ForeignKey(on_delete=models.PROTECT, related_name="+", to=settings.AUTH_USER_MODEL)),
                (
                    "status",
                    models.CharField(
                        choices=[("approved", "Approved"), ("blacklisted", "Blacklisted")],
                        default="approved",
                        max_length=16,
                    ),
                ),
                ("requested_at", models.DateTimeField(default=timezone.now, editable=False)),
            ],
        ),
        migrations.AddField(
            model_name="build",
            name="registered_fork",
            field=models.ForeignKey(null=True, on_delete=models.CASCADE, to="forks.registeredfork"),
        ),
    ]
