"""
IdeaForge Root URL Configuration.

All API endpoints live under /api/v1/ as specified.
Each app provides its own urls.py which is included here.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth endpoints: /api/v1/auth/register, /api/v1/auth/login, etc.
    path('api/v1/auth/', include('accounts.urls')),

    # Idea endpoints: /api/v1/ideas, /api/v1/tags, etc.
    path('api/v1/', include('ideas.urls')),

    # Team endpoints: /api/v1/teams, /api/v1/join-requests, etc.
    path('api/v1/', include('teams.urls')),

    # Notification endpoints: /api/v1/users/me/notifications, /api/v1/notifications/...
    path('api/v1/', include('notifications.urls')),

    # Plan & Phase endpoints: /api/v1/plans, /api/v1/phases, /api/v1/ideas/{id}/plans
    path('api/v1/', include('plans.urls')),

    # Task endpoints: /api/v1/tasks, /api/v1/phases/{id}/tasks, etc.
    path('api/v1/', include('tasks.urls')),

    # Problem & Solution endpoints: /api/v1/problems, /api/v1/proposals
    path('api/v1/', include('problems.urls')),

    # Analytics endpoints: /api/v1/analytics/..., /api/v1/admin/analytics/...
    path('api/v1/', include('analytics.urls')),

    # Messaging endpoints: /api/v1/messages/...
    path('api/v1/', include('messaging.urls')),

    # Admin console endpoints: /api/v1/admin/users/...
    path('api/v1/', include('admin_console.urls')),
]

