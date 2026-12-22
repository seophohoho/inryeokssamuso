import django.contrib.postgres.functions
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('activity', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveField(
            model_name='facilityinteractionevent',
            name='user',
        ),
        migrations.RemoveField(
            model_name='modeswitchevent',
            name='user',
        ),
        migrations.RemoveField(
            model_name='postviewevent',
            name='post',
        ),
        migrations.RemoveField(
            model_name='postviewevent',
            name='user',
        ),
        migrations.RemoveField(
            model_name='profileviewevent',
            name='target_user',
        ),
        migrations.RemoveField(
            model_name='profileviewevent',
            name='user',
        ),
        migrations.RemoveField(
            model_name='searchevent',
            name='user',
        ),
        migrations.CreateModel(
            name='ActivityEvent',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('kind', models.CharField(choices=[('LOGIN', 'Login'), ('CONTEST_VIEW', 'Contest View'), ('POST_VIEW', 'Post View'), ('STUDENT_VIEW', 'Student View'), ('CONTEST_SEARCH', 'Contest Search'), ('POST_SEARCH', 'Post Search'), ('STUDENT_SEARCH', 'Student Search')], max_length=20)),
                ('mode', models.CharField(choices=[('WEB', 'Web'), ('METAVERSE', 'Metaverse')], max_length=20)),
                ('occurred_at', models.DateTimeField()),
                ('target_id', models.UUIDField(blank=True, null=True)),
                ('keyword', models.CharField(blank=True, max_length=100, null=True)),
                ('result_count', models.IntegerField(blank=True, null=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='activity_events', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'activity_events',
            },
        ),
        migrations.DeleteModel(
            name='ContestViewEvent',
        ),
        migrations.DeleteModel(
            name='FacilityInteractionEvent',
        ),
        migrations.DeleteModel(
            name='ModeSwitchEvent',
        ),
        migrations.DeleteModel(
            name='PostViewEvent',
        ),
        migrations.DeleteModel(
            name='ProfileViewEvent',
        ),
        migrations.DeleteModel(
            name='SearchEvent',
        ),
        migrations.AddIndex(
            model_name='activityevent',
            index=models.Index(fields=['kind', 'occurred_at'], name='activity_events_kind_time_idx'),
        ),
    ]
