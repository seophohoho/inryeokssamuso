from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0008_gacha'),
    ]

    operations = [
        migrations.AddField(
            model_name='drinkorder',
            name='speed_ends_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='drinkorder',
            name='speed_starts_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='drinkorder',
            name='study_ends_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='drinkorder',
            name='study_starts_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
