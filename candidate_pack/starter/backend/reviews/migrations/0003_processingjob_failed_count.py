from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reviews", "0002_add_review_updated_at_and_theme_name_unique"),
    ]

    operations = [
        migrations.AddField(
            model_name="processingjob",
            name="failed_count",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
