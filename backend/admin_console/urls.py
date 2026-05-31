"""
Admin Console URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

ENDPOINTS:
    GET   /api/v1/admin/users                  → AdminUserListView
    PATCH /api/v1/admin/users/{id}/activate     → AdminUserActivateView
    PATCH /api/v1/admin/users/{id}/deactivate   → AdminUserDeactivateView
    PATCH /api/v1/admin/users/{id}/role         → AdminUserRoleView
"""

from django.urls import path

from . import views

app_name = 'admin_console'

urlpatterns = [
    # List all users (admin only)
    path(
        'admin/users',
        views.AdminUserListView.as_view(),
        name='admin-user-list',
    ),

    # Activate a user
    path(
        'admin/users/<uuid:user_id>/activate',
        views.AdminUserActivateView.as_view(),
        name='admin-user-activate',
    ),

    # Deactivate a user
    path(
        'admin/users/<uuid:user_id>/deactivate',
        views.AdminUserDeactivateView.as_view(),
        name='admin-user-deactivate',
    ),

    # Change user role
    path(
        'admin/users/<uuid:user_id>/role',
        views.AdminUserRoleView.as_view(),
        name='admin-user-role',
    ),
]
