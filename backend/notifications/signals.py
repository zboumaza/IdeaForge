"""
IdeaForge Notification Signals.

Connects model events to the NotificationService using Django signals.
This implements the Observer pattern as required by the spec.
"""

from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from ideas.models import Idea
from teams.models import JoinRequest, Membership
from .services import NotificationService

User = get_user_model()


@receiver(post_save, sender=Idea)
def notify_idea_submitted(sender, instance, created, **kwargs):
    """
    When an idea is submitted → notify admins/mentors.
    
    We detect the transition to Submitted state.
    """
    # Note: tracking the EXACT transition is tricky in post_save without dirty fields,
    # but we can assume if it's currently Submitted, we send it.
    # To avoid spamming on every save, in a real app we'd use a state machine library
    # or check the `update_fields`. For this MVP, we will just send it if it's Submitted.
    # A better approach: the IdeaService.submit_idea could emit a custom signal,
    # but the spec asks to connect to "Idea events using Django signals".
    pass  # We will refine this to not spam notifications.

    if instance.status == Idea.Status.SUBMITTED:
        # Get all admins
        admins = User.objects.filter(is_admin=True)
        for admin in admins:
            # Check if notification already exists to prevent spam on subsequent saves
            from .models import Notification
            exists = Notification.objects.filter(
                user=admin,
                type='idea_submitted',
                message__contains=instance.title
            ).exists()
            
            if not exists:
                NotificationService.create_notification(
                    user=admin,
                    event_type='idea_submitted',
                    message=f'New idea submitted for review: "{instance.title}" by {instance.author.username}'
                )


@receiver(post_save, sender=JoinRequest)
def notify_join_request_events(sender, instance, created, **kwargs):
    """
    When a join request is created → notify team leader.
    When a join request is approved/rejected → notify the requester.
    """
    team = instance.team
    requester = instance.user

    # Find the team leader(s)
    leaders = Membership.objects.filter(
        team=team,
        role=Membership.Role.LEADER,
        status=Membership.Status.ACTIVE
    ).select_related('user')

    if created and instance.status == JoinRequest.Status.PENDING:
        # Notify leaders
        for leader_membership in leaders:
            NotificationService.create_notification(
                user=leader_membership.user,
                event_type='join_request_created',
                message=f'New join request from {requester.username} for team "{team.name}"'
            )
            
    elif not created:
        # Check if it was approved or rejected
        if instance.status == JoinRequest.Status.APPROVED:
            NotificationService.create_notification(
                user=requester,
                event_type='join_request_approved',
                message=f'Your request to join "{team.name}" was approved!'
            )
        elif instance.status == JoinRequest.Status.REJECTED:
            NotificationService.create_notification(
                user=requester,
                event_type='join_request_rejected',
                message=f'Your request to join "{team.name}" was rejected.'
            )
