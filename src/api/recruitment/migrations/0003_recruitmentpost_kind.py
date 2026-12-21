from django.db import migrations, models
from django.utils import timezone


def fill_kind(apps, schema_editor):
    posts = apps.get_model("recruitment", "RecruitmentPost").objects
    posts.update(updated_at=timezone.now())
    posts.filter(contest__isnull=False).update(kind="CONTEST")


class Migration(migrations.Migration):

    dependencies = [
        ("recruitment", "0002_remove_recruitmentpost_headcount"),
    ]

    operations = [
        migrations.AddField(
            model_name="recruitmentpost",
            name="kind",
            field=models.CharField(
                choices=[
                    ("CONTEST", "Contest"),
                    ("HACKATHON", "Hackathon"),
                    ("PROJECT", "Project"),
                    ("OTHER", "Other"),
                ],
                default="OTHER",
                max_length=20,
            ),
            preserve_default=False,
        ),
        migrations.RunPython(fill_kind, migrations.RunPython.noop),
    ]
