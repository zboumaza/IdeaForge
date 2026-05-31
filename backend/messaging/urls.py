"""
Messaging URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

ENDPOINTS:
    POST /api/v1/messages/direct             → DirectMessageView.post
    GET  /api/v1/messages/direct/{userId}    → DirectConversationView.get
    POST /api/v1/messages/team/{teamId}      → TeamMessageView.post
    GET  /api/v1/messages/team/{teamId}      → TeamMessageView.get
"""

from django.urls import path

from . import views

app_name = 'messaging'

urlpatterns = [
    # Send a direct (1:1) message
    path(
        'messages/direct',
        views.DirectMessageView.as_view(),
        name='direct-message-send',
    ),

    # Get conversation with a specific user
    path(
        'messages/direct/<uuid:user_id>',
        views.DirectConversationView.as_view(),
        name='direct-conversation',
    ),

    # Send to team / Get team messages
    path(
        'messages/team/<uuid:team_id>',
        views.TeamMessageView.as_view(),
        name='team-messages',
    ),
]
