"""
Notification Views.

ENDPOINTS:
    GET    /api/v1/users/me/notifications          → List notifications
    PATCH  /api/v1/notifications/{id}/read          → Mark as read
    GET    /api/v1/notifications/preferences        → Get preferences
    PATCH  /api/v1/notifications/preferences        → Update preferences
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import NotificationPreferenceSerializer, NotificationSerializer
from .services import NotificationService


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """Format response in the spec's envelope format."""
    return Response(
        {
            'status': 'success' if errors is None else 'error',
            'data': data,
            'errors': errors,
            'meta': meta,
        },
        status=http_status,
    )


class NotificationListView(APIView):
    """
    GET /api/v1/users/me/notifications
    List all notifications for the current authenticated user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = NotificationService.get_user_notifications(request.user)
        
        # Simple pagination (similar to ideas)
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        total = notifications.count()
        start = (page - 1) * page_size
        end = start + page_size
        paginated = notifications[start:end]

        return envelope(
            data=NotificationSerializer(paginated, many=True).data,
            meta={
                'page': page,
                'page_size': page_size,
                'total': total,
            }
        )


class NotificationReadView(APIView):
    """
    PATCH /api/v1/notifications/{id}/read
    Mark a notification as read.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, notif_id):
        notification = NotificationService.mark_read(
            notif_id=notif_id,
            actor=request.user
        )
        return envelope(data=NotificationSerializer(notification).data)


class NotificationPreferenceView(APIView):
    """
    GET  /api/v1/notifications/preferences — Get current user's preferences
    PATCH /api/v1/notifications/preferences — Update preferences

    Any authenticated user can manage their own preferences.
    Preferences are auto-created with all True defaults on first access.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get notification preferences for the current user."""
        prefs = NotificationService.get_preferences(user=request.user)
        return envelope(
            data=NotificationPreferenceSerializer(prefs).data,
        )

    def patch(self, request):
        """
        Update notification preferences.

        Request body (all fields optional):
        {
            "idea_updates": false,
            "message_updates": true
        }
        """
        prefs = NotificationService.update_preferences(
            user=request.user,
            updates=request.data,
        )
        return envelope(
            data=NotificationPreferenceSerializer(prefs).data,
        )
