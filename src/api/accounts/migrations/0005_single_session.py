from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_nickname_change"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="session_id",
            field=models.UUIDField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="refreshtoken",
            name="session_id",
            field=models.UUIDField(blank=True, null=True),
        ),
    ]
