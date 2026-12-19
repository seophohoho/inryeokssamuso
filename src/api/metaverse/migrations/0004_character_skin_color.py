from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0003_drink_orders'),
    ]

    operations = [
        migrations.AddField(
            model_name='character',
            name='skin_color',
            field=models.CharField(default='#dea57c', max_length=7),
            preserve_default=False,
        ),
    ]
