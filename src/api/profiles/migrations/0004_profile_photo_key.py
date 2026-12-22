from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('profiles', '0003_profile_onboarded_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='photo_key',
            field=models.UUIDField(blank=True, null=True, unique=True),
        ),
    ]
