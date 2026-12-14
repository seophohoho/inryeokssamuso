import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('agent', '0001_initial'),
        ('contests', '0001_initial'),
        ('recruitment', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='RecommendationRequest',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('kind', models.CharField(choices=[('TEAMMATE', 'Teammate'), ('TEAM', 'Team'), ('CONTEST', 'Contest')], max_length=20)),
                ('conditions', models.JSONField()),
                ('model_name', models.CharField(max_length=100)),
                ('status', models.CharField(choices=[('SUCCEEDED', 'Succeeded'), ('FAILED', 'Failed')], max_length=20)),
                ('agent_message', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='recommendation_requests', to='agent.agentmessage')),
                ('post', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='recommendation_requests', to='recruitment.recruitmentpost')),
                ('requester', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='recommendation_requests', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'recommendation_requests',
            },
        ),
        migrations.CreateModel(
            name='RecommendationItem',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('rank', models.SmallIntegerField()),
                ('score', models.FloatField()),
                ('reason', models.TextField()),
                ('evidence', models.JSONField()),
                ('target_contest', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='recommended_in', to='contests.contest')),
                ('target_post', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='recommended_in', to='recruitment.recruitmentpost')),
                ('target_user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='recommended_in', to=settings.AUTH_USER_MODEL)),
                ('request', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='items', to='recommendations.recommendationrequest')),
            ],
            options={
                'db_table': 'recommendation_items',
                'constraints': [models.UniqueConstraint(fields=('request', 'rank'), name='recommendation_items_rank_uniq')],
            },
        ),
    ]
