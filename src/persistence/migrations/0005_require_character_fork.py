import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("persistence", "0004_assign_unitystation_fork"),
    ]

    operations = [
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
