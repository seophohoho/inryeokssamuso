from django.conf import settings
from django.db import models

from common.models import CreatedModel, SoftDeleteModel, UpdatedModel, UUIDModel


class AgentConversation(UUIDModel, CreatedModel, UpdatedModel, SoftDeleteModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="agent_conversations")
    title = models.CharField(max_length=100)

    class Meta:
        db_table = "agent_conversations"


class AgentMessage(UUIDModel, CreatedModel):
    class Role(models.TextChoices):
        USER = "USER"
        ASSISTANT = "ASSISTANT"
        TOOL = "TOOL"

    conversation = models.ForeignKey(AgentConversation, models.PROTECT, related_name="messages")
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField()
    tool_name = models.CharField(max_length=50, null=True, blank=True)
    tool_payload = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "agent_messages"
