import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('profiles', '0005_profile_study_minutes'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PopularityVote',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('value', models.SmallIntegerField()),
                ('target', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='received_popularity_votes', to=settings.AUTH_USER_MODEL)),
                ('voter', models.ForeignKey(db_index=False, on_delete=django.db.models.deletion.PROTECT, related_name='given_popularity_votes', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'popularity_votes',
                'indexes': [models.Index(fields=['voter', '-created_at'], name='popularity_votes_voter_idx')],
                'constraints': [models.CheckConstraint(condition=models.Q(('value__in', [1, -1])), name='popularity_votes_value_check'), models.CheckConstraint(condition=models.Q(('voter', models.F('target')), _negated=True), name='popularity_votes_self_check')],
            },
        ),
    ]
