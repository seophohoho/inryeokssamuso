from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0005_realtime'),
    ]

    operations = [
        migrations.AlterField(
            model_name='pointtransaction',
            name='kind',
            field=models.CharField(choices=[('STUDY', 'Study'), ('PURCHASE', 'Purchase'), ('ORDER', 'Order'), ('GRANT', 'Grant')], max_length=20),
        ),
    ]
