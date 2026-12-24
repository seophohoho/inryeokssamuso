from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0008_gacha'),
    ]

    operations = [
        migrations.AddField(
            model_name='drinkorder',
            name='effect',
            field=models.CharField(blank=True, choices=[('SPEED', 'Speed'), ('STUDY', 'Study')], max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='drinkorder',
            name='effect_ends_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='drinkorder',
            name='effect_starts_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
