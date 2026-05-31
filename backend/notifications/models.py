"""
IdeaForge Notification Models.

Contains the Notification model to alert users of significant events.
"""

import uuid

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """
    In-app notification for a user.

    Tracks whether a notification has been read.
    `type` is an event string (e.g., 'idea_submitted', 'join_request_created').
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        help_text='The user who receives this notification',
    )
    type = models.CharField(
        max_length=100,
        help_text='Event type (e.g., idea_submitted, join_request_approved)',
    )
    message = models.TextField(
        help_text='The content of the notification',
    )
    is_read = models.BooleanField(
        default=False,
        help_text='Whether the user has read this notification',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']

    def __str__(self):
        status = "Read" if self.is_read else "Unread"
        return f'[{status}] {self.user.username} - {self.type}'


class NotificationPreference(models.Model):
    """
    Per-user notification preferences.

    Controls WHICH notification types a user wants to receive.
    Each boolean field corresponds to a category of events.
    All default to True (opt-out model: everything on by default).

    HOW IT WORKS:
    - When NotificationService.create_notification is called, it first
      checks these preferences before creating the Notification record.
    - If the relevant preference is False, the notification is silently
      skipped (except Critical problem alerts — those ALWAYS go through
      per BR-7).

    CATEGORIES:
    - idea_updates: endorsements, status changes on your ideas
    - team_updates: join requests, member changes
    - task_updates: task assignments, status changes
    - problem_updates: new problems reported, proposals, resolutions
    - feedback_updates: new mentor feedback on your ideas
    - message_updates: new direct and team messages
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        help_text='The user these preferences belong to',
    )

    # --- Category toggles (all default to True) ---
    idea_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about idea endorsements and status changes',
    )
    team_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about team join requests and member changes',
    )
    task_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about task assignments and status changes',
    )
    problem_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about problems and solution proposals',
    )
    feedback_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about mentor feedback on your ideas',
    )
    message_updates = models.BooleanField(
        default=True,
        help_text='Receive notifications about new messages',
    )

    class Meta:
        db_table = 'notification_preferences'

    def __str__(self):
        return f'NotificationPrefs for {self.user.username}'
