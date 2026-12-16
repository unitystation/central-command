from django.conf import settings
from django.db import migrations, models
from django.db.models.functions import Lower


class Migration(migrations.Migration):
    dependencies = [
        ("forks", "0004_copy_forks"),
        ("persistence", "0006_use_fork_name"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="build", name="forks_unique_build_version"),
        migrations.RemoveField(model_name="build", name="fork"),
        migrations.DeleteModel(name="Fork"),
        migrations.RenameModel(old_name="RegisteredFork", new_name="Fork"),
        migrations.AlterField(
            model_name="fork",
            name="owner",
            field=models.ForeignKey(on_delete=models.PROTECT, related_name="forks", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name="fork",
            constraint=models.UniqueConstraint(Lower("name"), name="forks_unique_name"),
        ),
        migrations.RenameField(model_name="build", old_name="registered_fork", new_name="fork"),
        migrations.AlterField(
            model_name="build",
            name="fork",
            field=models.ForeignKey(on_delete=models.CASCADE, related_name="builds", to="forks.fork"),
        ),
        migrations.AddConstraint(
            model_name="build",
            constraint=models.UniqueConstraint(fields=["fork", "version"], name="forks_unique_build_version"),
        ),
    ]
