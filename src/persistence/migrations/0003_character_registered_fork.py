import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0002_character_last_updated"),
        ("forks", "0003_fork_requests"),
    ]

    operations = [
        migrations.RemoveField(model_name="character", name="fork_compatibility"),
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
            field=models.BooleanField(
                default=False,
                help_text="Can other forks pull this character sheet? If not, only the associated fork can see it.",
            ),
        ),
    ]
