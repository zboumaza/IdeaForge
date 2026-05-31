"""
Messaging Service Layer — Business Logic for Direct & Team Messages.

FOUR METHODS:

1. sendDirect(senderId, recipientId, content) — 1:1 message
2. sendToTeam(senderId, teamId, content) — group message to a team
3. getConversation(userId, recipientId) — get 1:1 chat history
4. getTeamMessages(teamId, actor) — get team chat history

RULES:
- Any authenticated user can send a 1:1 message to any other user
- Only active team members can send/read team messages
- Messages are ordered by sent_at (oldest first = chat order)
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import User
from teams.models import Membership, Team

from .models import Message


class MessageService:
    """Handles all business logic related to messaging."""

    @staticmethod
    def sendDirect(senderId, recipientId, content):
        """
        Send a 1:1 direct message.

        WHO CAN DO THIS: Any authenticated user.

        RULES:
        - Cannot send a message to yourself
        - Recipient must exist

        Args:
            senderId: UUID of the sender (from request.user)
            recipientId: UUID of the recipient
            content: The message text

        Returns:
            The created Message instance
        """
        if str(senderId) == str(recipientId):
            raise ValidationError('You cannot send a message to yourself.')

        sender = get_object_or_404(User, id=senderId)
        recipient = get_object_or_404(User, id=recipientId)

        message = Message.objects.create(
            sender=sender,
            recipient=recipient,
            team=None,
            content=content,
        )
        return message

    @staticmethod
    def sendToTeam(senderId, teamId, content):
        """
        Send a group message to a team.

        WHO CAN DO THIS: Active team members only.

        RULES:
        - Sender must be an active member of the team
        - Message goes to the entire team (recipient is null)

        Args:
            senderId: UUID of the sender
            teamId: UUID of the team
            content: The message text

        Returns:
            The created Message instance

        Raises:
            PermissionDenied: If sender is not an active team member
        """
        sender = get_object_or_404(User, id=senderId)
        team = get_object_or_404(Team, id=teamId)

        # Check sender is an active member of this team
        is_member = Membership.objects.filter(
            team=team,
            user=sender,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_member:
            raise PermissionDenied(
                'You must be an active member of this team to send messages.'
            )

        message = Message.objects.create(
            sender=sender,
            recipient=None,
            team=team,
            content=content,
        )
        return message

    @staticmethod
    def getConversation(userId, recipientId):
        """
        Get 1:1 conversation history between two users.

        Returns all messages where:
        - (sender=userId AND recipient=recipientId)
        - OR (sender=recipientId AND recipient=userId)

        Ordered by sent_at ascending (oldest first = chat order).

        Args:
            userId: UUID of the current user
            recipientId: UUID of the other user

        Returns:
            QuerySet of Message instances
        """
        # Verify both users exist
        get_object_or_404(User, id=userId)
        get_object_or_404(User, id=recipientId)

        return Message.objects.filter(
            Q(sender_id=userId, recipient_id=recipientId)
            | Q(sender_id=recipientId, recipient_id=userId)
        ).select_related('sender', 'recipient').order_by('sent_at')

    @staticmethod
    def getTeamMessages(teamId, actor):
        """
        Get group chat history for a team.

        WHO CAN DO THIS: Active team members only.

        Args:
            teamId: UUID of the team
            actor: The authenticated User

        Returns:
            QuerySet of Message instances

        Raises:
            PermissionDenied: If actor is not an active team member
        """
        team = get_object_or_404(Team, id=teamId)

        # Check actor is an active member of this team
        is_member = Membership.objects.filter(
            team=team,
            user=actor,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_member:
            raise PermissionDenied(
                'You must be an active member of this team to view messages.'
            )

        return Message.objects.filter(
            team=team,
        ).select_related('sender').order_by('sent_at')
