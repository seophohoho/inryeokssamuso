from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("recruitment", "0001_initial"),
    ]

    operations = [
        migrations.RemoveField(model_name="recruitmentpost", name="headcount"),
    ]
