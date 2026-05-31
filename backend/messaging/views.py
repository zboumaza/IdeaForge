"""
Messaging Views — HTTP Layer for Direct & Team Messages.

ARCHITECTURE RULE: Views are THIN.

ENDPOINTS:
    POST /api/v1/messages/direct           → Send 1:1 message
    GET  /api/v1/messages/direct/{userId}   → Get conversation with user
    POST /api/v1/messages/team/{teamId}     → Send to team
    GET  /api/v1/messages/team/{teamId}     → Get team messages
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    DirectMessageCreateSerializer,
    MessageSerializer,
    TeamMessageCreateSerializer,
)
from .services import MessageService


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """Spec envelope format."""
    return Response(
        {
            'status': 'success' if errors is None else 'error',
            'data': data,
            'errors': errors,
            'meta': meta,
        },
        status=http_status,
    )


def format_serializer_errors(serializer_errors):
    """Convert DRF errors to spec format."""
    errors = []
    for field, messages in serializer_errors.items():
        for message in messages:
            errors.append({'field': field, 'message': str(message)})
    return errors


class DirectMessageView(APIView):
    """
    POST /api/v1/messages/direct — Send a 1:1 direct message.

    Request body:
    {
        "recipient_id": "uuid-of-recipient",
        "content": "Hello!"
    }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Send a direct message to another user."""
        serializer = DirectMessageCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        message = MessageService.sendDirect(
            senderId=request.user.id,
            recipientId=serializer.validated_data['recipient_id'],
            content=serializer.validated_data['content'],
        )

        return envelope(
            data=MessageSerializer(message).data,
            http_status=status.HTTP_201_CREATED,
        )


class DirectConversationView(APIView):
    """
    GET /api/v1/messages/direct/{userId} — Get conversation with a user.

    Returns all messages between the authenticated user and the
    specified user, ordered oldest-first (chat order).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        """Get 1:1 conversation history."""
        messages = MessageService.getConversation(
            userId=request.user.id,
            recipientId=user_id,
        )

        return envelope(
            data=MessageSerializer(messages, many=True).data,
        )


class TeamMessageView(APIView):
    """
    POST /api/v1/messages/team/{teamId} — Send a team group message.
    GET  /api/v1/messages/team/{teamId} — Get team chat history.

    Only active team members can send/read team messages.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, team_id):
        """
        Send a message to the team chat.

        Request body:
        {
            "content": "Hey team!"
        }
        """
        serializer = TeamMessageCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        message = MessageService.sendToTeam(
            senderId=request.user.id,
            teamId=team_id,
            content=serializer.validated_data['content'],
        )

        return envelope(
            data=MessageSerializer(message).data,
            http_status=status.HTTP_201_CREATED,
        )

    def get(self, request, team_id):
        """Get team chat history."""
        messages = MessageService.getTeamMessages(
            teamId=team_id,
            actor=request.user,
        )

        return envelope(
            data=MessageSerializer(messages, many=True).data,
        )
