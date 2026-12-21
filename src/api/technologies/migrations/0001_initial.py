import django.contrib.postgres.functions
import django.db.models.deletion
import django.db.models.functions.datetime
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Technology',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(db_default=django.db.models.functions.datetime.Now(), editable=False)),
                ('name', models.CharField(max_length=50, unique=True)),
            ],
            options={
                'verbose_name_plural': 'technologies',
                'db_table': 'technologies',
            },
        ),
        migrations.CreateModel(
            name='TechnologyAlias',
            fields=[
                ('id', models.UUIDField(db_default=django.contrib.postgres.functions.RandomUUID(), editable=False, primary_key=True, serialize=False)),
                ('alias', models.CharField(max_length=50, unique=True)),
                ('technology', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='aliases', to='technologies.technology')),
            ],
            options={
                'verbose_name_plural': 'technology aliases',
                'db_table': 'technology_aliases',
            },
        ),
    ]
