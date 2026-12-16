from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("forks", "0004_copy_forks"),
        ("persistence", "0005_registered_fork_name"),
    ]

    operations = [
        migrations.RemoveField(model_name="character", name="fork_compatibility"),
        migrations.RenameField(model_name="character", old_name="registered_fork", new_name="fork_compatibility"),
        migrations.AlterField(
            model_name="character",
            name="fork_compatibility",
            field=models.ForeignKey(
                help_text="What registered fork is this character compatible with?",
                on_delete=models.PROTECT,
                to="forks.registeredfork",
            ),
        ),
    ]
