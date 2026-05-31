"""
Team Service Layer — Business Logic for Team & Membership Operations.

ARCHITECTURE RULE: All business logic lives HERE, not in views.

BUSINESS RULES ENFORCED:
- BR-2: A team must have ≥2 members (including leader) before its plan
         can be set Active (checked by plans module, helper method here)
- BR-3: A student may be an active member of at most 3 teams simultaneously
- FR-TM-01: Only the idea author can create teams for their idea
- FR-TM-02: Students request to join; team leader approves or rejects
- FR-TM-04: A member can leave; leader can remove with justification
- FR-TM-05: Skill-gap report: required skills minus present skills
"""

from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import Skill
from ideas.models import Idea

from .models import JoinRequest, Membership, Team


# Maximum number of teams a student can be active in simultaneously
MAX_ACTIVE_TEAMS = 3


class TeamService:
    """Handles all business logic related to teams and memberships."""

    @staticmethod
    def create_team(idea_id, data, actor):
        """
        Create a new team for an idea (FR-TM-01).

        WHO CAN DO THIS: Only the idea author.

        When a team is created, the author is automatically added as
        the Team Leader (first member).

        Args:
            idea_id: UUID of the idea
            data: Dict with name, description, is_open, required_skill_ids
            actor: The User creating the team

        Returns:
            The created Team instance

        Raises:
            PermissionDenied: If actor is not the idea author
        """
        idea = get_object_or_404(Idea, id=idea_id)

        # Only the idea author can create teams
        if idea.author != actor:
            raise PermissionDenied('Only the idea author can create teams for this idea.')

        # Extract skill IDs before creating the team
        required_skill_ids = data.pop('required_skill_ids', [])

        team = Team.objects.create(
            idea=idea,
            name=data['name'],
            description=data.get('description', ''),
            is_open=data.get('is_open', True),
        )

        # Set required skills
        if required_skill_ids:
            skills = Skill.objects.filter(id__in=required_skill_ids)
            team.required_skills.set(skills)

        # The creator automatically becomes the Team Leader
        Membership.objects.create(
            team=team,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        )

        return team

    @staticmethod
    def get_team(team_id):
        """
        Retrieve a team with all related data.

        Uses select_related and prefetch_related to avoid N+1 queries:
        - select_related: single FK lookups (idea, idea.author)
        - prefetch_related: reverse FK / M2M lookups (memberships, skills)
        """
        return get_object_or_404(
            Team.objects.select_related('idea', 'idea__author').prefetch_related(
                'memberships__user',
                'required_skills',
                'join_requests__user',
            ),
            id=team_id,
        )

    @staticmethod
    def request_join(team_id, actor, message=''):
        """
        Create a join request for a team (FR-TM-02).

        BUSINESS RULES:
        - BR-3: A student may be an active member of at most 3 teams
        - Team must be open (is_open=True)
        - User cannot already be an active member
        - User cannot have a pending request for this team

        Args:
            team_id: UUID of the team to join
            actor: The User requesting to join
            message: Optional message explaining why they want to join

        Returns:
            The created JoinRequest instance

        Raises:
            ValidationError: If any business rule is violated
        """
        team = get_object_or_404(Team, id=team_id)

        # Check: team must be open
        if not team.is_open:
            raise ValidationError('This team is not accepting join requests.')

        # Check: user is not already an active member
        if Membership.objects.filter(
            team=team, user=actor, status=Membership.Status.ACTIVE
        ).exists():
            raise ValidationError('You are already an active member of this team.')

        # Check BR-3: max 3 active teams
        active_team_count = Membership.objects.filter(
            user=actor, status=Membership.Status.ACTIVE
        ).count()
        if active_team_count >= MAX_ACTIVE_TEAMS:
            raise ValidationError(
                f'You are already an active member of {MAX_ACTIVE_TEAMS} teams. '
                f'You must leave a team before joining a new one (BR-3).'
            )

        # Check: no existing pending request for this team
        if JoinRequest.objects.filter(
            team=team, user=actor, status=JoinRequest.Status.PENDING
        ).exists():
            raise ValidationError('You already have a pending join request for this team.')

        join_request = JoinRequest.objects.create(
            team=team,
            user=actor,
            message=message,
            status=JoinRequest.Status.PENDING,
        )

        return join_request

    @staticmethod
    def approve_join(request_id, actor):
        """
        Approve a join request (FR-TM-02).

        WHO CAN DO THIS: Only the Team Leader.

        When approved:
        1. JoinRequest status → Approved
        2. A new Membership is created (role=Member, status=Active)

        We re-check BR-3 at approval time too, because the requester
        might have joined other teams while waiting for approval.

        Args:
            request_id: UUID of the JoinRequest
            actor: The User approving (must be team leader)

        Returns:
            The updated JoinRequest instance

        Raises:
            PermissionDenied: If actor is not the team leader
            ValidationError: If request is not pending, or BR-3 violated
        """
        join_request = get_object_or_404(
            JoinRequest.objects.select_related('team', 'user'),
            id=request_id,
        )

        # Must be pending
        if join_request.status != JoinRequest.Status.PENDING:
            raise ValidationError(
                f'This request is already {join_request.status}.'
            )

        # Only team leader can approve
        is_leader = Membership.objects.filter(
            team=join_request.team,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_leader:
            raise PermissionDenied('Only the team leader can approve join requests.')

        # Re-check BR-3 for the requester at approval time
        active_team_count = Membership.objects.filter(
            user=join_request.user, status=Membership.Status.ACTIVE
        ).count()
        if active_team_count >= MAX_ACTIVE_TEAMS:
            raise ValidationError(
                f'The requester is already an active member of {MAX_ACTIVE_TEAMS} teams (BR-3). '
                f'Cannot approve.'
            )

        # Approve the request
        join_request.status = JoinRequest.Status.APPROVED
        join_request.save()

        # Create the membership
        try:
            Membership.objects.create(
                team=join_request.team,
                user=join_request.user,
                role=Membership.Role.MEMBER,
                status=Membership.Status.ACTIVE,
            )
        except IntegrityError:
            raise ValidationError('User is already a member of this team.')

        return join_request

    @staticmethod
    def reject_join(request_id, actor):
        """
        Reject a join request.

        WHO CAN DO THIS: Only the Team Leader.

        Args:
            request_id: UUID of the JoinRequest
            actor: The User rejecting

        Returns:
            The updated JoinRequest instance
        """
        join_request = get_object_or_404(
            JoinRequest.objects.select_related('team'),
            id=request_id,
        )

        if join_request.status != JoinRequest.Status.PENDING:
            raise ValidationError(
                f'This request is already {join_request.status}.'
            )

        # Only team leader can reject
        is_leader = Membership.objects.filter(
            team=join_request.team,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_leader:
            raise PermissionDenied('Only the team leader can reject join requests.')

        join_request.status = JoinRequest.Status.REJECTED
        join_request.save()
        return join_request

    @staticmethod
    def remove_member(team_id, user_id, actor):
        """
        Remove a member from a team (FR-TM-04).

        WHO CAN DO THIS:
        - The member themselves (leaving voluntarily → status=Left)
        - The team leader (removing someone → status=Removed)

        RULES:
        - Leader cannot remove themselves (they must transfer leadership first)
        - Cannot remove someone who is not an active member

        Args:
            team_id: UUID of the team
            user_id: UUID of the user to remove
            actor: The User performing the action

        Returns:
            The updated Membership instance
        """
        membership = get_object_or_404(
            Membership,
            team_id=team_id,
            user_id=user_id,
            status=Membership.Status.ACTIVE,
        )

        # Case 1: Member leaving voluntarily
        if str(membership.user_id) == str(actor.id):
            if membership.role == Membership.Role.LEADER:
                raise ValidationError(
                    'Team leaders cannot leave. Transfer leadership first.'
                )
            membership.status = Membership.Status.LEFT
            membership.save()
            return membership

        # Case 2: Leader removing someone
        is_leader = Membership.objects.filter(
            team_id=team_id,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_leader:
            raise PermissionDenied('Only the team leader can remove members.')

        # Leader cannot remove themselves via this path
        if membership.role == Membership.Role.LEADER:
            raise ValidationError('Cannot remove the team leader.')

        membership.status = Membership.Status.REMOVED
        membership.save()
        return membership

    @staticmethod
    def get_skill_gap(team_id):
        """
        Calculate the skill gap for a team (FR-TM-05).

        FORMULA: Skills needed (required_skills) MINUS skills present
                 (union of all active members' declared skills)

        Returns:
            Dict with:
            - required: list of required skill objects
            - present: list of skills that active members have
            - missing: list of skills still needed (the gap)
        """
        team = get_object_or_404(
            Team.objects.prefetch_related('required_skills'),
            id=team_id,
        )

        # Get all required skills
        required_skills = set(team.required_skills.all())

        # Get all skills from active members
        active_members = Membership.objects.filter(
            team=team, status=Membership.Status.ACTIVE
        ).values_list('user_id', flat=True)

        from accounts.models import User
        present_skills = set(
            Skill.objects.filter(users__id__in=active_members)
        )

        # The gap is required minus present
        missing_skills = required_skills - present_skills

        return {
            'required': list(required_skills),
            'present': list(present_skills),
            'missing': list(missing_skills),
        }

    @staticmethod
    def has_minimum_members(team_id):
        """
        Check if a team has at least 2 active members (for BR-2).

        BR-2: A team must have ≥2 members (including leader) before
        its plan can be set Active. The plans module will call this.

        Returns:
            True if the team has ≥2 active members
        """
        count = Membership.objects.filter(
            team_id=team_id,
            status=Membership.Status.ACTIVE,
        ).count()
        return count >= 2
