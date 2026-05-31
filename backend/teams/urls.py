"""
Team URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

Endpoints:
    POST   /api/v1/ideas/{id}/teams              → TeamCreateView
    GET    /api/v1/teams/{id}                     → TeamDetailView
    POST   /api/v1/teams/{id}/join-requests       → JoinRequestCreateView
    PATCH  /api/v1/join-requests/{id}             → JoinRequestActionView
    DELETE /api/v1/teams/{id}/members/{user_id}   → MemberRemoveView
    GET    /api/v1/teams/{id}/skill-gap           → SkillGapView
"""

from django.urls import path

from . import views

app_name = 'teams'

urlpatterns = [
    # Create team for an idea
    path(
        'ideas/<uuid:idea_id>/teams',
        views.TeamCreateView.as_view(),
        name='team-create',
    ),

    # Get team detail
    path(
        'teams/<uuid:team_id>',
        views.TeamDetailView.as_view(),
        name='team-detail',
    ),

    # Request to join a team
    path(
        'teams/<uuid:team_id>/join-requests',
        views.JoinRequestCreateView.as_view(),
        name='join-request-create',
    ),

    # Approve or reject a join request
    path(
        'join-requests/<uuid:request_id>',
        views.JoinRequestActionView.as_view(),
        name='join-request-action',
    ),

    # Remove a member from a team
    path(
        'teams/<uuid:team_id>/members/<uuid:user_id>',
        views.MemberRemoveView.as_view(),
        name='member-remove',
    ),

    # Skill-gap report
    path(
        'teams/<uuid:team_id>/skill-gap',
        views.SkillGapView.as_view(),
        name='skill-gap',
    ),

    # User's teams
    path(
        'users/teams',
        views.UserTeamsView.as_view(),
        name='user-teams',
    ),
]
