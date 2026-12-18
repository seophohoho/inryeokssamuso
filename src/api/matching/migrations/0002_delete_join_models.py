from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("matching", "0001_initial"),
        ("notifications", "0003_remove_join_links"),
    ]

    operations = [
        migrations.DeleteModel(name="JoinProposal"),
        migrations.DeleteModel(name="JoinRequest"),
    ]
