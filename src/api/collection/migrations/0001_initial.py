import django.contrib.postgres.functions
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='CollectionRun',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('source', models.CharField(choices=[('CONTEST_RSS', 'Contest Rss'), ('GITHUB', 'Github')], max_length=20)),
                ('status', models.CharField(choices=[('RUNNING', 'Running'), ('SUCCEEDED', 'Succeeded'), ('FAILED', 'Failed')], max_length=20)),
                ('started_at', models.DateTimeField()),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('fetched_count', models.IntegerField()),
                ('saved_count', models.IntegerField()),
                ('failed_count', models.IntegerField()),
                ('error_message', models.TextField(blank=True, null=True)),
            ],
            options={
                'db_table': 'collection_runs',
            },
        ),
    ]
