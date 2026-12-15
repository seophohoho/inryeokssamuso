import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='privacy_consented_at',
            field=models.DateTimeField(default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='user',
            name='mattermost_user_id',
            field=models.CharField(blank=True, max_length=26, null=True, unique=True),
        ),
        migrations.AlterField(
            model_name='user',
            name='mattermost_username',
            field=models.CharField(max_length=64, unique=True),
        ),
        migrations.AlterField(
            model_name='mattermostverification',
            name='mattermost_user_id',
            field=models.CharField(blank=True, max_length=26, null=True),
        ),
        migrations.AlterField(
            model_name='mattermostverification',
            name='attempt_count',
            field=models.SmallIntegerField(db_default=0),
        ),
    ]
