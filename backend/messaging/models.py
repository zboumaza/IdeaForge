"""
IdeaForge Direct Messaging Model.

ONE MODEL IN THIS FILE:

1. Message — A chat message for 1:1 or team group conversations (FR-NT-03)
   - sender: who sent the message
   - recipient: who receives it (null for group messages)
   - team: which team chat (null for 1:1 messages)
   - Exactly ONE of recipient or team must be set

HOW IT WORKS:
   - 1:1 message: sender + recipient are set, team is null
   - Team message: sender + team are set, recipient is null
   - A message is always one or the other, never both
"""

import uuid

from django.conf import settings
from django.db import models


class Message(models.Model):
    """
    A chat message — either 1:1 (direct) or group (team).

    1:1 MESSAGES:
        sender=UserA, recipient=UserB, team=null
        To get the conversation between A and B, query:
        WHERE (sender=A AND recipient=B) OR (sender=B AND recipient=A)

    TEAM MESSAGES:
        sender=UserA, recipient=null, team=TeamX
        To get team chat, query: WHERE team=TeamX

    VALIDATION:
        Exactly one of (recipient, team) must be set.
        This is enforced in the serializer and service layer.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        help_text='The user who sent this message',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='received_messages',
        help_text='The recipient (null for team messages)',
    )
    team = models.ForeignKey(
        'teams.Team',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='messages',
        help_text='The team this message was sent to (null for 1:1)',
    )
    content = models.TextField(
        help_text='The message content',
    )
    sent_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When the message was sent',
    )
    is_read = models.BooleanField(
        default=False,
        help_text='Whether the recipient has read this message',
    )

    class Meta:
        db_table = 'messages'
        ordering = ['sent_at']

    def __str__(self):
        if self.recipient:
            return f'{self.sender.username} → {self.recipient.username}: {self.content[:50]}'
        return f'{self.sender.username} → [{self.team.name}]: {self.content[:50]}'
