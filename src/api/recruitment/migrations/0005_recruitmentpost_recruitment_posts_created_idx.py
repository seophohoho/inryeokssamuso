from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("contests", "0002_contest_detail_fields"),
        ("recruitment", "0004_recruitmentpost_external_url"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddIndex(
            model_name="recruitmentpost",
            index=models.Index(fields=["created_at"], name="recruitment_posts_created_idx"),
        ),
    ]
