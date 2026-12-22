from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('notifications', '0003_remove_join_links'),
    ]

    operations = [
        migrations.AddField(
            model_name='notificationlog',
            name='receipt_error_message',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='notificationlog',
            name='receipt_status',
            field=models.CharField(blank=True, choices=[('PENDING', 'Pending'), ('SENT', 'Sent'), ('FAILED', 'Failed')], max_length=20, null=True),
        ),
    ]
