from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("baby_serverlist", "0001_initial"),
        ("forks", "0003_fork_requests"),
    ]

    operations = [
        migrations.AddField(
            model_name="babyserver",
            name="fork",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="baby_servers",
                to="forks.fork",
            ),
        ),
    ]
