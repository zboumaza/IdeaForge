"""
Team Serializers — Convert between Python objects and JSON.

SERIALIZERS IN THIS FILE:

1. MembershipSerializer — Shows user info + role within a team
2. JoinRequestSerializer — Shows join request details
3. TeamDetailSerializer — Full team view with members, skill gap
4. TeamCreateSerializer — Validates input for creating a team
5. JoinRequestCreateSerializer — Validates input for requesting to join
6. JoinRequestActionSerializer — Validates approve/reject action
7. SkillGapSerializer — Formats skill-gap report
"""

from rest_framework import serializers

from accounts.serializers import SkillSerializer, UserSerializer
from .models import JoinRequest, Membership, Team


class MembershipSerializer(serializers.ModelSerializer):
    """
    Shows a user's membership in a team.
    Includes the user's profile and their role.
    """
    user = UserSerializer(read_only=True)

    class Meta:
        model = Membership
        fields = ['id', 'user', 'role', 'status', 'joined_at']
        read_only_fields = ['id', 'user', 'role', 'status', 'joined_at']


class JoinRequestSerializer(serializers.ModelSerializer):
    """
    Shows a join request with the requester's profile.
    Used in team detail and in the approve/reject workflow.
    """
    user = UserSerializer(read_only=True)
    team_name = serializers.CharField(source='team.name', read_only=True)

    class Meta:
        model = JoinRequest
        fields = ['id', 'team', 'team_name', 'user', 'message', 'status', 'requested_at']
        read_only_fields = ['id', 'team', 'team_name', 'user', 'status', 'requested_at']


class TeamDetailSerializer(serializers.ModelSerializer):
    """
    Full team detail serializer.
    Includes members, pending join requests (for leader), and required skills.
    """
    idea_title = serializers.CharField(source='idea.title', read_only=True)
    idea_id = serializers.UUIDField(source='idea.id', read_only=True)
    members = serializers.SerializerMethodField()
    pending_requests = serializers.SerializerMethodField()
    required_skills = SkillSerializer(many=True, read_only=True)
    active_member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            'id', 'name', 'description', 'is_open',
            'idea_id', 'idea_title',
            'required_skills', 'active_member_count',
            'members', 'pending_requests',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_members(self, obj):
        """Return only active members."""
        active = obj.memberships.filter(status=Membership.Status.ACTIVE)
        return MembershipSerializer(active, many=True).data

    def get_pending_requests(self, obj):
        """Return pending join requests (visible to leader)."""
        pending = obj.join_requests.filter(status=JoinRequest.Status.PENDING)
        return JoinRequestSerializer(pending, many=True).data

    def get_active_member_count(self, obj):
        return obj.memberships.filter(status=Membership.Status.ACTIVE).count()


class TeamCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a new team.

    Required: name
    Optional: description, is_open, required_skill_ids
    """
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, default='')
    is_open = serializers.BooleanField(required=False, default=True)
    required_skill_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        default=[],
        help_text='List of skill UUIDs the team needs',
    )


class JoinRequestCreateSerializer(serializers.Serializer):
    """Validates input for creating a join request."""
    message = serializers.CharField(
        required=False,
        default='',
        help_text='Optional message to the team leader',
    )


class JoinRequestActionSerializer(serializers.Serializer):
    """
    Validates the action on a join request.
    action must be either 'approve' or 'reject'.
    """
    action = serializers.ChoiceField(
        choices=['approve', 'reject'],
        help_text='Action to take: "approve" or "reject"',
    )


class SkillGapSerializer(serializers.Serializer):
    """Formats the skill-gap report for a team."""
    required = SkillSerializer(many=True)
    present = SkillSerializer(many=True)
    missing = SkillSerializer(many=True)
