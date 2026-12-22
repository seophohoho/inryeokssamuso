import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0007_character_pending_guides'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='pointtransaction',
            name='kind',
            field=models.CharField(choices=[('STUDY', 'Study'), ('PURCHASE', 'Purchase'), ('ORDER', 'Order'), ('GRANT', 'Grant'), ('GACHA', 'Gacha'), ('PRIZE', 'Prize')], max_length=20),
        ),
        migrations.CreateModel(
            name='GachaPull',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('draw_count', models.SmallIntegerField()),
                ('paid_with', models.CharField(choices=[('POINT', 'Point'), ('TICKET', 'Ticket')], max_length=20)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='gacha_pulls', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'gacha_pulls',
            },
        ),
        migrations.AddField(
            model_name='pointtransaction',
            name='gacha_pull',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='point_transaction', to='metaverse.gachapull'),
        ),
        migrations.CreateModel(
            name='GachaDraw',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('position', models.SmallIntegerField()),
                ('grade', models.CharField(choices=[('COMMON', 'Common'), ('RARE', 'Rare'), ('EPIC', 'Epic'), ('LEGENDARY', 'Legendary')], max_length=20)),
                ('item_key', models.CharField(max_length=80)),
                ('is_duplicate', models.BooleanField()),
                ('pull', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='draws', to='metaverse.gachapull')),
            ],
            options={
                'db_table': 'gacha_draws',
                'constraints': [models.UniqueConstraint(fields=('pull', 'position'), name='gacha_draws_position_uniq')],
            },
        ),
        migrations.CreateModel(
            name='GachaTicketGrant',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('kind', models.CharField(choices=[('DAILY', 'Daily'), ('EVENT', 'Event')], max_length=20)),
                ('grant_key', models.CharField(max_length=50)),
                ('ticket_count', models.SmallIntegerField()),
                ('remaining', models.SmallIntegerField()),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='gacha_ticket_grants', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'gacha_ticket_grants',
                'constraints': [models.UniqueConstraint(fields=('user', 'kind', 'grant_key'), name='gacha_ticket_grants_key_uniq'), models.CheckConstraint(condition=models.Q(('remaining__gte', 0), ('remaining__lte', models.F('ticket_count'))), name='gacha_ticket_grants_remaining_check')],
            },
        ),
    ]
