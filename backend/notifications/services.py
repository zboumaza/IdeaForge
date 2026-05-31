"""
Notification Service Layer.

Handles the creation and updating of notifications.
Now integrated with NotificationPreference to respect user choices.

EVENT TYPE → CATEGORY MAPPING:
    'idea_*'      → idea_updates
    'team_*'      → team_updates
    'join_*'      → team_updates
    'task_*'      → task_updates
    'problem_*'   → problem_updates
    'proposal_*'  → problem_updates
    'feedback_*'  → feedback_updates
    'message_*'   → message_updates

EXCEPTION: Critical problem notifications (BR-7) ALWAYS go through
regardless of user preferences. These are identified by
event_type='problem_critical'.
"""

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied

from .models import Notification, NotificationPreference


# Maps event_type prefixes to preference field names
EVENT_CATEGORY_MAP = {
    'idea_': 'idea_updates',
    'endorsement_': 'idea_updates',
    'team_': 'team_updates',
    'join_': 'team_updates',
    'membership_': 'team_updates',
    'task_': 'task_updates',
    'problem_': 'problem_updates',
    'proposal_': 'problem_updates',
    'solution_': 'problem_updates',
    'feedback_': 'feedback_updates',
    'message_': 'message_updates',
}


def _get_category_for_event(event_type):
    """
    Determine which preference category an event belongs to.

    Matches the event_type against known prefixes.
    Returns None if no category matches (notification always sent).
    """
    for prefix, category in EVENT_CATEGORY_MAP.items():
        if event_type.startswith(prefix):
            return category
    return None


class NotificationService:
    """Service layer for notifications."""

    @staticmethod
    def create_notification(user, event_type, message):
        """
        Create a new notification for a user, respecting their preferences.

        PREFERENCE CHECK:
        1. Look up the user's NotificationPreference
        2. Determine which category this event_type belongs to
        3. If the user has disabled that category, skip (return None)
        4. EXCEPTION: 'problem_critical' events ALWAYS go through (BR-7)

        Args:
            user: The user to notify
            event_type: String identifier for the event
            message: The notification text

        Returns:
            Notification instance, or None if the user opted out
        """
        # BR-7: Critical problem alerts ALWAYS go through
        is_critical = (event_type == 'problem_critical')

        if not is_critical:
            # Check user preferences
            category = _get_category_for_event(event_type)
            if category:
                # Get or create preferences (auto-create with defaults=all True)
                prefs, _ = NotificationPreference.objects.get_or_create(user=user)
                if not getattr(prefs, category, True):
                    # User has opted out of this category
                    return None

        return Notification.objects.create(
            user=user,
            type=event_type,
            message=message
        )

    @staticmethod
    def mark_read(notif_id, actor):
        """
        Mark a notification as read.

        Only the recipient can mark their own notification as read.
        """
        notification = get_object_or_404(Notification, id=notif_id)

        if notification.user != actor:
            raise PermissionDenied('You can only mark your own notifications as read.')

        notification.is_read = True
        notification.save()
        return notification

    @staticmethod
    def get_user_notifications(user):
        """
        Get all notifications for a given user.
        """
        return Notification.objects.filter(user=user)

    @staticmethod
    def get_preferences(user):
        """
        Get notification preferences for a user.

        Auto-creates defaults if none exist (all True).

        Returns:
            NotificationPreference instance
        """
        prefs, _ = NotificationPreference.objects.get_or_create(user=user)
        return prefs

    @staticmethod
    def update_preferences(user, updates):
        """
        Update notification preferences for a user.

        Args:
            user: The authenticated user
            updates: Dict of field_name → boolean value

        Returns:
            Updated NotificationPreference instance
        """
        prefs, _ = NotificationPreference.objects.get_or_create(user=user)

        valid_fields = [
            'idea_updates', 'team_updates', 'task_updates',
            'problem_updates', 'feedback_updates', 'message_updates',
        ]

        update_fields = []
        for field in valid_fields:
            if field in updates:
                setattr(prefs, field, updates[field])
                update_fields.append(field)

        if update_fields:
            prefs.save(update_fields=update_fields)

        return prefs
