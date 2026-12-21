import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('github_data', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='githubaccount',
            name='access_token_encrypted',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name='GithubAuthorization',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('github_user_id', models.BigIntegerField()),
                ('login', models.CharField(max_length=39)),
                ('access_token_encrypted', models.TextField()),
                ('expires_at', models.DateTimeField()),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='github_authorization', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'github_authorizations',
            },
        ),
    ]
