"""
Messaging Serializers — Convert between Python objects and JSON.

THREE SERIALIZERS:

1. MessageSerializer — Read-only serializer for message responses
2. DirectMessageCreateSerializer — Validates input for 1:1 messages
3. TeamMessageCreateSerializer — Validates input for team messages
"""

from rest_framework import serializers

from .models import Message


class MessageSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for message responses.

    Includes sender/recipient usernames so the frontend
    can display "From: alice" without extra API calls.
    """
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    recipient_username = serializers.SerializerMethodField()
    team_name = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'sender', 'sender_username',
            'recipient', 'recipient_username',
            'team', 'team_name',
            'content', 'sent_at', 'is_read',
        ]
        read_only_fields = [
            'id', 'sender', 'sender_username',
            'recipient', 'recipient_username',
            'team', 'team_name',
            'sent_at', 'is_read',
        ]

    def get_recipient_username(self, obj):
        """Return recipient username, or null for team messages."""
        return obj.recipient.username if obj.recipient else None

    def get_team_name(self, obj):
        """Return team name, or null for direct messages."""
        return obj.team.name if obj.team else None


class DirectMessageCreateSerializer(serializers.Serializer):
    """
    Validates input for sending a 1:1 direct message.

    Required fields:
    - recipient_id: UUID of the user to send to
    - content: the message text
    """
    recipient_id = serializers.UUIDField()
    content = serializers.CharField()


class TeamMessageCreateSerializer(serializers.Serializer):
    """
    Validates input for sending a team group message.

    Required fields:
    - content: the message text

    The team_id comes from the URL, not the request body.
    """
    content = serializers.CharField()
