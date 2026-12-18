from django.db import migrations, models

OLD_KINDS = ["JOIN_REQUEST", "JOIN_PROPOSAL", "REQUEST_RESPONSE", "PROPOSAL_RESPONSE"]


def delete_old_logs(apps, schema_editor):
    apps.get_model("notifications", "NotificationLog").objects.filter(kind__in=OLD_KINDS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("notifications", "0002_contact_log"),
    ]

    operations = [
        migrations.RunPython(delete_old_logs, migrations.RunPython.noop),
        migrations.RemoveField(model_name="notificationlog", name="join_proposal"),
        migrations.RemoveField(model_name="notificationlog", name="join_request"),
        migrations.AlterField(
            model_name="notificationlog",
            name="kind",
            field=models.CharField(choices=[("CONTACT", "Contact")], max_length=30),
        ),
    ]
