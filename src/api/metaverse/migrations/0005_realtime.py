from django.conf import settings
from django.db import migrations, models


EIGHT_WAY = {"UP": "N", "DOWN": "S", "LEFT": "W", "RIGHT": "E"}
FOUR_WAY = {"N": "UP", "NE": "UP", "NW": "UP", "S": "DOWN", "SE": "DOWN", "SW": "DOWN", "W": "LEFT", "E": "RIGHT"}


def convert(mapping):
    def run(apps, schema_editor):
        positions = apps.get_model("metaverse", "CharacterPosition").objects.using(schema_editor.connection.alias)
        for old, new in mapping.items():
            positions.filter(direction=old).update(direction=new)

    return run


class Migration(migrations.Migration):

    dependencies = [
        ('metaverse', '0004_character_skin_color'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(convert(EIGHT_WAY), convert(FOUR_WAY)),
        migrations.RemoveField(
            model_name='chatmessage',
            name='map_key',
        ),
        migrations.AlterField(
            model_name='characterposition',
            name='direction',
            field=models.CharField(choices=[('N', 'N'), ('NE', 'Ne'), ('E', 'E'), ('SE', 'Se'), ('S', 'S'), ('SW', 'Sw'), ('W', 'W'), ('NW', 'Nw')], max_length=10),
        ),
        migrations.AddIndex(
            model_name='chatmessage',
            index=models.Index(fields=['channel_no', 'sent_at'], name='chat_messages_channel_sent_idx'),
        ),
    ]
