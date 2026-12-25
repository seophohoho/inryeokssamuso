from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_reverse_mattermost_verification"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="nickname_change_count",
            field=models.SmallIntegerField(db_default=0),
        ),
        migrations.AlterField(
            model_name="user",
            name="nickname",
            field=models.CharField(blank=True, max_length=30, null=True, unique=True),
        ),
    ]
