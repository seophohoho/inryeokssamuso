import django.contrib.postgres.functions
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ContestViewEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
            ],
            options={
                'db_table': 'contest_view_events',
            },
        ),
        migrations.CreateModel(
            name='FacilityInteractionEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('facility_key', models.CharField(max_length=50)),
            ],
            options={
                'db_table': 'facility_interaction_events',
            },
        ),
        migrations.CreateModel(
            name='ModeSwitchEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('from_mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
                ('to_mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
            ],
            options={
                'db_table': 'mode_switch_events',
            },
        ),
        migrations.CreateModel(
            name='PostViewEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
            ],
            options={
                'db_table': 'post_view_events',
            },
        ),
        migrations.CreateModel(
            name='ProfileViewEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
            ],
            options={
                'db_table': 'profile_view_events',
            },
        ),
        migrations.CreateModel(
            name='SearchEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('occurred_at', models.DateTimeField()),
                ('mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
                ('target_kind', models.CharField(choices=[('STUDENT', 'Student'), ('POST', 'Post'), ('CONTEST', 'Contest')], max_length=20)),
                ('keyword', models.TextField(blank=True, null=True)),
                ('filters', models.JSONField()),
                ('result_count', models.IntegerField()),
            ],
            options={
                'db_table': 'search_events',
            },
        ),
    ]
