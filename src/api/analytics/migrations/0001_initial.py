import django.contrib.postgres.functions
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('technologies', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='DailyMatchingStat',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('stat_date', models.DateField(unique=True)),
                ('request_count', models.IntegerField()),
                ('accepted_request_count', models.IntegerField()),
                ('proposal_count', models.IntegerField()),
                ('accepted_proposal_count', models.IntegerField()),
                ('aggregated_at', models.DateTimeField()),
            ],
            options={
                'db_table': 'daily_matching_stats',
            },
        ),
        migrations.CreateModel(
            name='DailyRecruitmentStat',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('stat_date', models.DateField(unique=True)),
                ('open_post_count', models.IntegerField()),
                ('created_post_count', models.IntegerField()),
                ('closed_post_count', models.IntegerField()),
                ('seeking_user_count', models.IntegerField()),
                ('aggregated_at', models.DateTimeField()),
            ],
            options={
                'db_table': 'daily_recruitment_stats',
            },
        ),
        migrations.CreateModel(
            name='DailyTechnologyStat',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('stat_date', models.DateField()),
                ('demand_post_count', models.IntegerField()),
                ('supply_user_count', models.IntegerField()),
                ('aggregated_at', models.DateTimeField()),
                ('technology', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='daily_stats', to='technologies.technology')),
            ],
            options={
                'db_table': 'daily_technology_stats',
                'constraints': [models.UniqueConstraint(fields=('stat_date', 'technology'), name='daily_technology_stats_uniq')],
            },
        ),
    ]
