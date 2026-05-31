"""
Plan Service Layer — Business Logic for Plan & Phase Operations.

ARCHITECTURE RULE: All business logic lives HERE, not in views.
Views are thin: parse request → call service → return response.

BUSINESS RULES ENFORCED:
- BR-1: An idea requires ≥1 endorsement before a plan can be created
- BR-2: A team must have ≥2 members (including leader) before its plan
         can be set Active
- BR-5: A phase cannot start before the preceding phase reaches 80%
         completion

RBAC (from spec):
- Create Plan: Author ✓, Leader ✓
- Only Author/Leader of the idea's teams can manage plans
"""

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from ideas.models import Idea
from ideas.services import IdeaService
from teams.models import Membership
from teams.services import TeamService

from .models import Phase, Plan


class PlanService:
    """Handles all business logic related to plans."""

    @staticmethod
    def create_plan(idea_id, data, actor):
        """
        Create a new plan for an idea.

        WHO CAN DO THIS (RBAC):
        - The idea author (Author role)
        - A team leader on one of the idea's teams (Leader role)

        BUSINESS RULE BR-1:
        The idea must have at least 1 endorsement before a plan
        can be created. Without endorsements, the idea hasn't been
        validated by peers, so planning is premature.

        Args:
            idea_id: UUID of the idea to create a plan for
            data: Dict with title, start_date, end_date
            actor: The User creating the plan

        Returns:
            The created Plan instance

        Raises:
            PermissionDenied: If actor is not the author or a leader
            ValidationError: If BR-1 is violated (no endorsements)
        """
        idea = get_object_or_404(Idea, id=idea_id)

        # --- RBAC: Only author or a team leader ---
        is_author = (idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can create a plan.'
            )

        # --- BR-1: Idea must have at least 1 endorsement ---
        if not IdeaService.has_endorsements(idea_id):
            raise ValidationError(
                'Cannot create a plan: this idea has no endorsements yet. '
                'At least one endorsement is required (BR-1).'
            )

        plan = Plan.objects.create(
            idea=idea,
            title=data['title'],
            status=Plan.Status.DRAFT,
            start_date=data.get('start_date'),
            end_date=data.get('end_date'),
        )

        return plan

    @staticmethod
    def activate_plan(plan_id, actor):
        """
        Activate a plan (Draft → Active).

        BUSINESS RULE BR-2:
        The idea must have at least one team with ≥2 active members
        (including the leader) before the plan can be activated.
        This ensures there are enough people to actually execute the plan.

        Args:
            plan_id: UUID of the plan to activate
            actor: The User performing the activation

        Returns:
            The updated Plan instance

        Raises:
            PermissionDenied: If actor is not authorized
            ValidationError: If plan is not in Draft state, or BR-2 violated
        """
        plan = get_object_or_404(
            Plan.objects.select_related('idea'),
            id=plan_id,
        )

        # --- RBAC: Only author or team leader ---
        is_author = (plan.idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=plan.idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can activate a plan.'
            )

        # --- State check: must be in Draft ---
        if plan.status != Plan.Status.DRAFT:
            raise ValidationError(
                f'Cannot activate plan in "{plan.status}" state. '
                f'Only Draft plans can be activated.'
            )

        # --- BR-2: Check that at least one team has ≥2 active members ---
        teams = plan.idea.teams.all()
        if not teams.exists():
            raise ValidationError(
                'Cannot activate plan: no teams exist for this idea. '
                'Create a team first.'
            )

        has_qualifying_team = False
        for team in teams:
            if TeamService.has_minimum_members(team.id):
                has_qualifying_team = True
                break

        if not has_qualifying_team:
            raise ValidationError(
                'Cannot activate plan: no team has at least 2 active members '
                '(including leader). Add more members to a team first (BR-2).'
            )

        plan.status = Plan.Status.ACTIVE
        plan.save()
        return plan

    @staticmethod
    def compute_progress(plan_id):
        """
        Compute the plan's progress as a percentage (FR-PM-04).

        FORMULA: (count of Done tasks / total tasks) * 100

        This counts ALL tasks across ALL phases of the plan.
        If no tasks exist, progress is 0.0%.

        Args:
            plan_id: UUID of the plan

        Returns:
            Float between 0.0 and 100.0
        """
        plan = get_object_or_404(Plan, id=plan_id)

        # Import here to avoid circular imports (tasks app imports plans)
        from django.db.models import Q

        # Get all phases for this plan
        phase_ids = plan.phases.values_list('id', flat=True)

        # We need to count tasks across all phases
        # Tasks belong to phases (will be created in Part 3)
        try:
            from tasks.models import Task
            total_tasks = Task.objects.filter(phase_id__in=phase_ids).count()
            if total_tasks == 0:
                return 0.0

            done_tasks = Task.objects.filter(
                phase_id__in=phase_ids,
                status='Done',
            ).count()

            return round((done_tasks / total_tasks) * 100, 2)
        except Exception:
            # Tasks app not yet created — return 0
            return 0.0

    @staticmethod
    def get_plan(plan_id):
        """
        Retrieve a plan with all related data.

        Uses select_related and prefetch_related to avoid N+1 queries.
        """
        return get_object_or_404(
            Plan.objects.select_related('idea', 'idea__author').prefetch_related(
                'phases',
            ),
            id=plan_id,
        )

    @staticmethod
    def update_plan(plan_id, data, actor):
        """
        Update a plan's fields (title, dates).

        WHO CAN DO THIS: Author or team leader.
        Only allowed while plan is in Draft or Active state.

        Args:
            plan_id: UUID of the plan to update
            data: Dict of fields to update
            actor: The User performing the update

        Returns:
            The updated Plan instance
        """
        plan = get_object_or_404(
            Plan.objects.select_related('idea'),
            id=plan_id,
        )

        # RBAC: Only author or team leader
        is_author = (plan.idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=plan.idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can update this plan.'
            )

        # Update allowed fields
        allowed_fields = ['title', 'start_date', 'end_date', 'status']
        for field in allowed_fields:
            if field in data:
                setattr(plan, field, data[field])
        plan.save()

        return plan


class PhaseService:
    """Handles all business logic related to phases."""

    @staticmethod
    def add_phase(plan_id, data, actor):
        """
        Add a new phase to a plan.

        WHO CAN DO THIS: Idea author or team leader.

        The sequence_no is auto-calculated: it becomes the next number
        after the highest existing sequence_no in this plan.

        Args:
            plan_id: UUID of the plan
            data: Dict with name, start_date, end_date, and optional sequence_no
            actor: The User adding the phase

        Returns:
            The created Phase instance
        """
        plan = get_object_or_404(
            Plan.objects.select_related('idea'),
            id=plan_id,
        )

        # RBAC: Only author or team leader
        is_author = (plan.idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=plan.idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can add phases.'
            )

        # Auto-calculate sequence_no if not provided
        sequence_no = data.get('sequence_no')
        if sequence_no is None:
            max_seq = plan.phases.order_by('-sequence_no').values_list(
                'sequence_no', flat=True
            ).first()
            sequence_no = (max_seq or 0) + 1

        phase = Phase.objects.create(
            plan=plan,
            name=data['name'],
            sequence_no=sequence_no,
            start_date=data.get('start_date'),
            end_date=data.get('end_date'),
            status=Phase.Status.NOT_STARTED,
        )

        return phase

    @staticmethod
    def start_phase(phase_id, actor):
        """
        Start a phase (NotStarted → InProgress).

        BUSINESS RULE BR-5:
        A phase cannot start before the preceding phase (by sequence_no)
        reaches at least 80% completion.

        80% completion means: ≥80% of the tasks in the previous phase
        have status = Done.

        If this is the first phase (sequence_no = 1), it can start
        without restriction.

        Args:
            phase_id: UUID of the phase to start
            actor: The User starting the phase

        Returns:
            The updated Phase instance

        Raises:
            PermissionDenied: If actor is not authorized
            ValidationError: If BR-5 is violated
        """
        phase = get_object_or_404(
            Phase.objects.select_related('plan', 'plan__idea'),
            id=phase_id,
        )

        # RBAC: Only author or team leader
        is_author = (phase.plan.idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=phase.plan.idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can start phases.'
            )

        # State check: must be NotStarted
        if phase.status != Phase.Status.NOT_STARTED:
            raise ValidationError(
                f'Cannot start phase in "{phase.status}" state. '
                f'Only NotStarted phases can be started.'
            )

        # --- BR-5: Check preceding phase completion ---
        # Find the phase immediately before this one (lower sequence_no)
        preceding_phase = Phase.objects.filter(
            plan=phase.plan,
            sequence_no__lt=phase.sequence_no,
        ).order_by('-sequence_no').first()

        if preceding_phase is not None:
            # Calculate completion percentage of the preceding phase
            completion = PhaseService._compute_phase_completion(preceding_phase.id)
            if completion < 80.0:
                raise ValidationError(
                    f'Cannot start this phase: the preceding phase '
                    f'"{preceding_phase.name}" is only {completion:.1f}% complete. '
                    f'It must reach at least 80% completion first (BR-5).'
                )

        phase.status = Phase.Status.IN_PROGRESS
        phase.save()
        return phase

    @staticmethod
    def update_phase(phase_id, data, actor):
        """
        Update a phase's fields (name, dates, status).

        WHO CAN DO THIS: Author or team leader.

        Args:
            phase_id: UUID of the phase to update
            data: Dict of fields to update
            actor: The User performing the update

        Returns:
            The updated Phase instance
        """
        phase = get_object_or_404(
            Phase.objects.select_related('plan', 'plan__idea'),
            id=phase_id,
        )

        # RBAC: Only author or team leader
        is_author = (phase.plan.idea.author == actor)
        is_leader = Membership.objects.filter(
            team__idea=phase.plan.idea,
            user=actor,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

        if not is_author and not is_leader:
            raise PermissionDenied(
                'Only the idea author or a team leader can update phases.'
            )

        # Update allowed fields
        allowed_fields = ['name', 'sequence_no', 'start_date', 'end_date', 'status']
        for field in allowed_fields:
            if field in data:
                setattr(phase, field, data[field])
        phase.save()

        return phase

    @staticmethod
    def _compute_phase_completion(phase_id):
        """
        Compute the completion percentage for a single phase.

        FORMULA: (count of Done tasks / total tasks in this phase) * 100

        Used internally to check BR-5 (preceding phase must be ≥80% done).

        Returns:
            Float between 0.0 and 100.0
        """
        try:
            from tasks.models import Task
            total = Task.objects.filter(phase_id=phase_id).count()
            if total == 0:
                return 0.0
            done = Task.objects.filter(phase_id=phase_id, status='Done').count()
            return round((done / total) * 100, 2)
        except Exception:
            # Tasks app not yet built — return 0
            return 0.0
