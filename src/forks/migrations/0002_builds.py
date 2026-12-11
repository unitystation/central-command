import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("forks", "0001_initial")]

    operations = [
        migrations.RemoveConstraint(model_name="fork", name="forks_unique_domain"),
        migrations.RemoveField(model_name="fork", name="domain"),
        migrations.CreateModel(
            name="Build",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("version", models.CharField(max_length=128)),
                ("windows_url", models.URLField(max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])])),
                ("linux_url", models.URLField(max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])])),
                ("macos_url", models.URLField(max_length=2048, validators=[django.core.validators.URLValidator(schemes=["https"])])),
                ("fork", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="builds", to="forks.fork")),
            ],
            options={
                "ordering": ["id"],
                "constraints": [models.UniqueConstraint(fields=("fork", "version"), name="forks_unique_build_version")],
            },
        ),
    ]
