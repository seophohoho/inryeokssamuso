from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0006_starter_grant'),
    ]

    operations = [
        migrations.AddField(
            model_name='character',
            name='pending_guides',
            field=models.JSONField(db_default=[]),
        ),
    ]
