import django.contrib.postgres.fields
import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('collection', '0001_initial'),
        ('technologies', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='GithubAccount',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True, db_default=django.db.models.functions.datetime.Now())),
                ('deleted_at', models.DateTimeField(blank=True, null=True)),
                ('login', models.CharField(max_length=39)),
                ('github_user_id', models.BigIntegerField(blank=True, null=True, unique=True)),
                ('consented_at', models.DateTimeField()),
                ('last_synced_at', models.DateTimeField(blank=True, null=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='github_account', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'github_accounts',
            },
        ),
        migrations.CreateModel(
            name='GithubRepository',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True, db_default=django.db.models.functions.datetime.Now())),
                ('deleted_at', models.DateTimeField(blank=True, null=True)),
                ('github_repo_id', models.BigIntegerField()),
                ('name', models.CharField(max_length=100)),
                ('description', models.TextField(blank=True, null=True)),
                ('primary_language', models.CharField(blank=True, max_length=50, null=True)),
                ('topics', django.contrib.postgres.fields.ArrayField(base_field=models.TextField(), blank=True, default=list, size=None)),
                ('html_url', models.TextField()),
                ('pushed_at', models.DateTimeField(blank=True, null=True)),
                ('is_fork', models.BooleanField()),
                ('is_archived', models.BooleanField()),
                ('github_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='repositories', to='github_data.githubaccount')),
            ],
            options={
                'verbose_name_plural': 'github repositories',
                'db_table': 'github_repositories',
            },
        ),
        migrations.CreateModel(
            name='GithubRepositoryTechnology',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('repository', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='repository_technologies', to='github_data.githubrepository')),
                ('technology', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='repository_technologies', to='technologies.technology')),
            ],
            options={
                'db_table': 'github_repository_technologies',
            },
        ),
        migrations.CreateModel(
            name='GithubDailyContribution',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('contributed_on', models.DateField()),
                ('contribution_count', models.IntegerField()),
                ('collected_at', models.DateTimeField()),
                ('github_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='daily_contributions', to='github_data.githubaccount')),
            ],
            options={
                'db_table': 'github_daily_contributions',
                'constraints': [models.UniqueConstraint(fields=('github_account', 'contributed_on'), name='github_daily_contributions_uniq')],
            },
        ),
        migrations.CreateModel(
            name='GithubRawItem',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('resource', models.CharField(choices=[('USER', 'User'), ('REPOSITORY', 'Repository'), ('CONTRIBUTION_CALENDAR', 'Contribution Calendar')], max_length=30)),
                ('external_key', models.TextField()),
                ('payload', models.JSONField()),
                ('collected_at', models.DateTimeField()),
                ('collection_run', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='github_raw_items', to='collection.collectionrun')),
                ('github_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='raw_items', to='github_data.githubaccount')),
            ],
            options={
                'db_table': 'github_raw_items',
                'constraints': [models.UniqueConstraint(fields=('github_account', 'resource', 'external_key'), name='github_raw_items_uniq')],
            },
        ),
        migrations.AddConstraint(
            model_name='githubrepository',
            constraint=models.UniqueConstraint(fields=('github_account', 'github_repo_id'), name='github_repositories_uniq'),
        ),
        migrations.AddConstraint(
            model_name='githubrepositorytechnology',
            constraint=models.UniqueConstraint(fields=('repository', 'technology'), name='github_repository_technologies_uniq'),
        ),
    ]
