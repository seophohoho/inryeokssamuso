import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('collection', '0001_initial'),
        ('technologies', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ContestRawItem',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(max_length=30)),
                ('external_key', models.TextField()),
                ('payload', models.JSONField()),
                ('collected_at', models.DateTimeField()),
                ('collection_run', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='contest_raw_items', to='collection.collectionrun')),
            ],
            options={
                'db_table': 'contest_raw_items',
            },
        ),
        migrations.CreateModel(
            name='Contest',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True, db_default=django.db.models.functions.datetime.Now())),
                ('deleted_at', models.DateTimeField(blank=True, null=True)),
                ('source_title', models.TextField()),
                ('source_url', models.TextField()),
                ('source_category', models.CharField(blank=True, max_length=100, null=True)),
                ('source_description', models.TextField(blank=True, null=True)),
                ('source_published_at', models.DateTimeField(blank=True, null=True)),
                ('kind', models.CharField(blank=True, choices=[('CONTEST', 'Contest'), ('HACKATHON', 'Hackathon'), ('EVENT', 'Event'), ('OTHER', 'Other')], max_length=20, null=True)),
                ('is_dev_related', models.BooleanField(blank=True, null=True)),
                ('summary', models.TextField(blank=True, null=True)),
                ('organizer', models.TextField(blank=True, null=True)),
                ('apply_starts_on', models.DateField(blank=True, null=True)),
                ('apply_ends_on', models.DateField(blank=True, null=True)),
                ('eligibility', models.TextField(blank=True, null=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                ('raw_item', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='contest', to='contests.contestrawitem')),
            ],
            options={
                'db_table': 'contests',
            },
        ),
        migrations.CreateModel(
            name='ContestTechnology',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('contest', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='contest_technologies', to='contests.contest')),
                ('technology', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='contest_technologies', to='technologies.technology')),
            ],
            options={
                'verbose_name_plural': 'contest technologies',
                'db_table': 'contest_technologies',
            },
        ),
        migrations.AddConstraint(
            model_name='contestrawitem',
            constraint=models.UniqueConstraint(fields=('provider', 'external_key'), name='contest_raw_items_uniq'),
        ),
        migrations.AddConstraint(
            model_name='contesttechnology',
            constraint=models.UniqueConstraint(fields=('contest', 'technology'), name='contest_technologies_uniq'),
        ),
    ]
