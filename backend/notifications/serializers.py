"""
Notification Serializers.
"""

from rest_framework import serializers
from .models import Notification, NotificationPreference

class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for reading notifications."""
    
    class Meta:
        model = Notification
        fields = ['id', 'type', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'type', 'message', 'created_at']


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """
    Serializer for notification preferences (GET and PATCH).

    All fields are optional on PATCH — the user can update
    just the ones they want to change.
    """

    class Meta:
        model = NotificationPreference
        fields = [
            'idea_updates', 'team_updates', 'task_updates',
            'problem_updates', 'feedback_updates', 'message_updates',
        ]
