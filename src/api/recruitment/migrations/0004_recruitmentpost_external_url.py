from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("recruitment", "0003_recruitmentpost_kind"),
    ]

    operations = [
        migrations.AddField(
            model_name="recruitmentpost",
            name="external_url",
            field=models.TextField(blank=True, null=True),
        ),
    ]
