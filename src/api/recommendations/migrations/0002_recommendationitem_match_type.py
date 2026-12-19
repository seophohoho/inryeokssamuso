from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('recommendations', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='recommendationitem',
            name='match_type',
            field=models.CharField(blank=True, max_length=10, null=True),
        ),
    ]
