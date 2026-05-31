"""
Team Views — HTTP Layer for Team & Membership Operations.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request
- Call the service layer
- Format the response using the spec's envelope format

ENDPOINTS:
    POST /api/v1/ideas/{id}/teams       → Create team for idea
    GET  /api/v1/teams/{id}             → Get team detail
    POST /api/v1/teams/{id}/join-requests → Request to join team
    PATCH /api/v1/join-requests/{id}    → Approve/reject join request
    DELETE /api/v1/teams/{id}/members/{user_id} → Remove member
    GET  /api/v1/teams/{id}/skill-gap   → Get skill-gap report
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    JoinRequestActionSerializer,
    JoinRequestCreateSerializer,
    JoinRequestSerializer,
    SkillGapSerializer,
    TeamCreateSerializer,
    TeamDetailSerializer,
)
from .services import TeamService
from .models import Team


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


def format_serializer_errors(serializer_errors):
    """Convert DRF errors to spec format."""
    errors = []
    for field, messages in serializer_errors.items():
        for message in messages:
            errors.append({'field': field, 'message': str(message)})
    return errors


class TeamCreateView(APIView):
    """
    POST /api/v1/ideas/{id}/teams — Create a team for an idea.
    GET  /api/v1/ideas/{id}/teams — List all teams for an idea.

    Only the idea author can create teams (FR-TM-01).
    The author is automatically added as Team Leader.

    Request body (POST):
    {
        "name": "Backend Team",
        "description": "Handles the Django backend",
        "is_open": true,
        "required_skill_ids": ["uuid1", "uuid2"]
    }
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, idea_id):
        """List all teams for an idea."""
        from ideas.models import Idea
        from django.shortcuts import get_object_or_404
        get_object_or_404(Idea, id=idea_id)
        teams = Team.objects.filter(idea_id=idea_id).select_related(
            'idea', 'idea__author'
        ).prefetch_related(
            'memberships__user',
            'required_skills',
            'join_requests__user',
        )
        return envelope(
            data=TeamDetailSerializer(teams, many=True).data,
        )

    def post(self, request, idea_id):
        serializer = TeamCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        team = TeamService.create_team(
            idea_id=idea_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        # Re-fetch with all related data for the response
        team = TeamService.get_team(team.id)
        return envelope(
            data=TeamDetailSerializer(team).data,
            http_status=status.HTTP_201_CREATED,
        )


class TeamDetailView(APIView):
    """
    GET /api/v1/teams/{id} — Get full team details.
    PATCH /api/v1/teams/{id} — Update team status.

    Includes: members, pending join requests, required skills.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, team_id):
        team = TeamService.get_team(team_id)
        return envelope(data=TeamDetailSerializer(team).data)

    def patch(self, request, team_id):
        team = TeamService.get_team(team_id)
        
        # Simple RBAC: only leaders can update team status
        is_leader = any(
            m.user.id == request.user.id and m.role == 'Leader' 
            for m in team.memberships.all()
        )
        if not is_leader:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only team leaders can update the team.")

        if 'is_open' in request.data:
            team.is_open = request.data['is_open']
            team.save()

        return envelope(data=TeamDetailSerializer(team).data)


class JoinRequestCreateView(APIView):
    """
    POST /api/v1/teams/{id}/join-requests — Request to join a team.

    Enforces BR-3 (max 3 active teams) and checks team is open.

    Request body:
    {
        "message": "I'd love to join — I have Python experience!"
    }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, team_id):
        serializer = JoinRequestCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        join_request = TeamService.request_join(
            team_id=team_id,
            actor=request.user,
            message=serializer.validated_data.get('message', ''),
        )

        return envelope(
            data=JoinRequestSerializer(join_request).data,
            http_status=status.HTTP_201_CREATED,
        )


class JoinRequestActionView(APIView):
    """
    PATCH /api/v1/join-requests/{id} — Approve or reject a join request.

    Only the Team Leader can do this.

    Request body:
    {"action": "approve"}   or   {"action": "reject"}
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, request_id):
        serializer = JoinRequestActionSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        action = serializer.validated_data['action']

        if action == 'approve':
            join_request = TeamService.approve_join(request_id, request.user)
        else:
            join_request = TeamService.reject_join(request_id, request.user)

        return envelope(data=JoinRequestSerializer(join_request).data)


class MemberRemoveView(APIView):
    """
    DELETE /api/v1/teams/{id}/members/{user_id} — Remove a member.

    - If you remove yourself → "left voluntarily"
    - If leader removes someone else → "removed by leader"
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, team_id, user_id):
        membership = TeamService.remove_member(
            team_id=team_id,
            user_id=user_id,
            actor=request.user,
        )

        return envelope(data={
            'message': f'Member status changed to {membership.status}.',
            'membership_status': membership.status,
        })


class SkillGapView(APIView):
    """
    GET /api/v1/teams/{id}/skill-gap — Get the skill-gap report.

    Returns:
    - required: skills the team needs
    - present: skills active members have
    - missing: skills still needed (the gap)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, team_id):
        skill_gap = TeamService.get_skill_gap(team_id)
        return envelope(data=SkillGapSerializer(skill_gap).data)

class UserTeamsView(APIView):
    """
    GET /api/v1/users/teams — List all teams the current user is a member of.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        teams = Team.objects.filter(
            memberships__user=request.user,
            memberships__status='Active'
        ).distinct()
        
        return envelope(data=TeamDetailSerializer(teams, many=True).data)
