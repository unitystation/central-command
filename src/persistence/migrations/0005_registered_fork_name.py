from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0004_alter_character_public"),
        ("forks", "0003_fork_requests"),
    ]

    operations = [
        migrations.AddField(
            model_name="character",
            name="registered_fork",
            field=models.ForeignKey(null=True, on_delete=models.PROTECT, to="forks.registeredfork"),
        ),
    ]
