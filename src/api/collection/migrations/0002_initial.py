import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('collection', '0001_initial'),
        ('github_data', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='collectionrun',
            name='github_account',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='collection_runs', to='github_data.githubaccount'),
        ),
    ]
