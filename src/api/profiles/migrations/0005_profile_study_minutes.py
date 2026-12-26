from collections import Counter

from django.db import migrations, models


def fill(apps, schema_editor):
    profile = apps.get_model("profiles", "Profile")
    session = apps.get_model("metaverse", "StudySession")
    totals = Counter()
    ended = session.objects.filter(ended_at__isnull=False).values_list("user_id", "started_at", "ended_at")
    for user_id, started_at, ended_at in ended.iterator():
        totals[user_id] += int((ended_at - started_at).total_seconds() // 60)
    for user_id, minutes in totals.items():
        if minutes > 0:
            profile.objects.filter(user_id=user_id).update(study_minutes=minutes)


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0009_drink_effects'),
        ('profiles', '0004_profile_photo_key'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='study_minutes',
            field=models.PositiveIntegerField(db_default=0),
        ),
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
