"""
Notification URL Configuration.

ENDPOINTS:
    GET   /api/v1/users/me/notifications       → NotificationListView
    PATCH /api/v1/notifications/{id}/read       → NotificationReadView
    GET   /api/v1/notifications/preferences     → NotificationPreferenceView.get
    PATCH /api/v1/notifications/preferences     → NotificationPreferenceView.patch
"""

from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    # Get all notifications for the current user
    path(
        'users/me/notifications',
        views.NotificationListView.as_view(),
        name='notification-list'
    ),
    
    # Mark notification as read
    path(
        'notifications/<uuid:notif_id>/read',
        views.NotificationReadView.as_view(),
        name='notification-read'
    ),

    # Get / Update notification preferences
    path(
        'notifications/preferences',
        views.NotificationPreferenceView.as_view(),
        name='notification-preferences'
    ),
]
