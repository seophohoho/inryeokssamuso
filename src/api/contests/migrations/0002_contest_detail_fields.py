import django.contrib.postgres.fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('contests', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(
            sql="UPDATE contests SET summary = NULL WHERE summary IS NOT NULL AND is_dev_related",
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.RunSQL(
            sql="ALTER TABLE contests ALTER COLUMN eligibility DROP DEFAULT, ALTER COLUMN eligibility TYPE text[] USING '{}'::text[], ALTER COLUMN eligibility SET DEFAULT '{}', ALTER COLUMN eligibility SET NOT NULL",
            reverse_sql="ALTER TABLE contests ALTER COLUMN eligibility DROP NOT NULL, ALTER COLUMN eligibility DROP DEFAULT, ALTER COLUMN eligibility TYPE text USING NULL",
            state_operations=[
                migrations.AlterField(
                    model_name='contest',
                    name='eligibility',
                    field=django.contrib.postgres.fields.ArrayField(base_field=models.TextField(), blank=True, default=list, size=None),
                ),
            ],
        ),
        migrations.AddField(
            model_name='contest',
            name='field_raw',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='contest',
            name='field',
            field=django.contrib.postgres.fields.ArrayField(base_field=models.TextField(), blank=True, default=list, size=None),
        ),
        migrations.AddField(
            model_name='contest',
            name='region_raw',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='contest',
            name='region',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='contest',
            name='activity_period',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='contest',
            name='prize',
            field=models.TextField(blank=True, null=True),
        ),
    ]
