from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_auth_username_identification"),
    ]

    operations = [
        migrations.AlterField(
            model_name="mattermostverification",
            name="mattermost_username",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AlterField(
            model_name="mattermostverification",
            name="code_hash",
            field=models.CharField(db_index=True, max_length=128),
        ),
        migrations.AddField(
            model_name="mattermostverification",
            name="session_token_hash",
            field=models.CharField(blank=True, max_length=128, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="mattermostverification",
            name="verified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
