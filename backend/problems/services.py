"""
Problem & Solution Service Layer — Business Logic.

ARCHITECTURE RULE: All business logic lives HERE, not in views.
Views are thin: parse request → call service → return response.

BUSINESS RULES ENFORCED:
- BR-7: Critical problems auto-notify all team leaders + assigned mentors
        (will be fully implemented in Phase 3 Part 2)
- BR-8: Accepted solution proposals become immutable (is_locked = True)

STATE MACHINE (SM-02):
    Open → InProgress: Solution being worked on
    InProgress → Resolved: Solution accepted
    Open → Resolved: Direct resolution by Leader
    Resolved → Closed: Verification complete

RBAC (from spec):
    - Report Problem: Leader ✓, Member ✓
    - Accept Solution: Leader ✓ only
    - Provide Feedback / Post Proposal: Mentor ✓, Leader ✓, Member ✓
"""

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from plans.models import Phase, Plan
from tasks.models import Task
from teams.models import Membership
from notifications.services import NotificationService

from .models import Problem, SolutionProposal


class ProblemService:
    """Handles all business logic related to problems and solution proposals."""

    # ─────────────────────────────────────────────────────────
    # HELPER: Check if a user is a team member/leader for an idea
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def _get_idea_from_context(task_id=None, phase_id=None, plan_id=None):
        """
        Resolve the Idea from the problem's context (task, phase, or plan).

        A problem is always linked to at least one of task, phase, or plan.
        We follow the chain to find the parent Idea, which we need for
        RBAC checks (checking team membership).

        Chain:
            task → phase → plan → idea
            phase → plan → idea
            plan → idea
        """
        if task_id:
            task = get_object_or_404(
                Task.objects.select_related('phase__plan__idea'),
                id=task_id,
            )
            return task.phase.plan.idea
        elif phase_id:
            phase = get_object_or_404(
                Phase.objects.select_related('plan__idea'),
                id=phase_id,
            )
            return phase.plan.idea
        elif plan_id:
            plan = get_object_or_404(
                Plan.objects.select_related('idea'),
                id=plan_id,
            )
            return plan.idea
        else:
            raise ValidationError(
                'At least one of task, phase, or plan must be provided.'
            )

    @staticmethod
    def _is_leader_for_idea(user, idea):
        """Check if a user is a team leader for any team under this idea."""
        return Membership.objects.filter(
            team__idea=idea,
            user=user,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

    @staticmethod
    def _is_member_for_idea(user, idea):
        """Check if a user is an active member (any role) for any team under this idea."""
        return Membership.objects.filter(
            team__idea=idea,
            user=user,
            status=Membership.Status.ACTIVE,
        ).exists()

    # ─────────────────────────────────────────────────────────
    # REPORT A PROBLEM (FR-PS-01)
    # ─────────────────────────────────────────────────────────

    @classmethod
    def reportProblem(cls, contextId, dto, actor):
        """
        Report a new problem against a task, phase, or plan.

        WHO CAN DO THIS (RBAC): Leader ✓, Member ✓
        The spec's RBAC matrix says Leaders and Members can report problems.

        BUSINESS RULES:
            - BR-7: If severity is Critical, all team leaders and assigned
                     mentors are notified.

        Args:
            contextId: UUID of the task, phase, or plan.
            dto: Dict with title, description, type, severity, context_type (task, phase, or plan)
            actor: The User reporting the problem

        Returns:
            The created Problem instance
        """
        # Determine which context this is
        context_type = dto.get('context_type', 'task')
        task_id = contextId if context_type == 'task' else None
        phase_id = contextId if context_type == 'phase' else None
        plan_id = contextId if context_type == 'plan' else None

        idea = cls._get_idea_from_context(
            task_id=task_id,
            phase_id=phase_id,
            plan_id=plan_id,
        )

        # RBAC: Only team leaders and members can report problems
        if not ProblemService._is_member_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team members or leaders can report problems.'
            )

        # Create the problem
        problem = Problem.objects.create(
            reporter=actor,
            task_id=task_id,
            phase_id=phase_id,
            plan_id=plan_id,
            title=dto['title'],
            description=dto['description'],
            type=dto['type'],
            severity=dto['severity'],
            status=Problem.Status.OPEN,
        )

        # BR-7: If severity is Critical, notify leaders and mentors immediately
        if dto['severity'] == Problem.Severity.CRITICAL:
            cls._notifyOnCritical(problem)

        return problem

    # ─────────────────────────────────────────────────────────
    # BR-7: Critical problem notification
    # ─────────────────────────────────────────────────────────

    @classmethod
    def _notifyOnCritical(cls, problem):
        """
        BR-7: A problem marked Critical automatically notifies
        all team leaders and assigned mentors.

        This sends in-app notifications to:
        1. All team leaders for teams under this idea
        2. All mentors assigned to this idea (if mentor tracking exists)

        This happens synchronously.
        """
        idea = cls._get_idea_from_context(
            task_id=problem.task_id,
            phase_id=problem.phase_id,
            plan_id=problem.plan_id,
        )

        # Find all team leaders for this idea
        leader_memberships = Membership.objects.filter(
            team__idea=idea,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).select_related('user')

        message = (
            f'🚨 CRITICAL Problem reported: "{problem.title}" '
            f'— reported by {problem.reporter.username}. '
            f'Type: {problem.type}, Severity: {problem.severity}.'
        )

        for membership in leader_memberships:
            NotificationService.create_notification(
                user=membership.user,
                event_type='critical_problem',
                message=message,
            )

    # ─────────────────────────────────────────────────────────
    # SUBMIT SOLUTION PROPOSAL (FR-PS-03)
    # ─────────────────────────────────────────────────────────

    @classmethod
    def proposeSolution(cls, problemId, dto, actor):
        """
        Submit a solution proposal for an open problem.

        WHO CAN DO THIS (RBAC): Leader ✓, Member ✓, Mentor ✓
        The spec says "any member (including mentors) can post a proposal."

        Args:
            problemId: UUID of the problem
            dto: Dict with description
            actor: The User proposing the solution

        Returns:
            The created SolutionProposal instance

        Raises:
            ValidationError: If the problem is already resolved or closed
        """
        problem = get_object_or_404(
            Problem.objects.select_related('task__phase__plan__idea',
                                           'phase__plan__idea',
                                           'plan__idea'),
            id=problemId,
        )

        # Cannot propose solutions for resolved/closed problems
        if problem.status not in (Problem.Status.OPEN, Problem.Status.IN_PROGRESS):
            raise ValidationError(
                f'Cannot submit proposals for a problem that is '
                f'already {problem.status}. Must be Open or InProgress.'
            )

        # Set status to InProgress if it was Open
        if problem.status == Problem.Status.OPEN:
            problem.status = Problem.Status.IN_PROGRESS
            problem.save()

        proposal = SolutionProposal.objects.create(
            problem=problem,
            proposer=actor,
            description=dto['description'],
        )

        return proposal

    # ─────────────────────────────────────────────────────────
    # ACCEPT PROPOSAL (FR-PS-04 + BR-8)
    # ─────────────────────────────────────────────────────────

    @classmethod
    def acceptSolution(cls, proposalId, actor):
        """
        Accept a solution proposal, resolving the parent problem.

        WHO CAN DO THIS (RBAC): Leader only.
        The spec says "Team leader marks a proposal as Accepted."

        WHAT HAPPENS:
        1. The accepted proposal → status = Accepted, is_locked = True (BR-8)
        2. All OTHER proposals for the same problem → status = Rejected
        3. The parent problem → status = Resolved
        4. ProblemResolvedEvent is fired (handled via signals typically, but documented here)

        BR-8: Accepted proposals become part of the project knowledge base
              and cannot be edited. The is_locked flag enforces this.

        Args:
            proposalId: UUID of the proposal to accept
            actor: The User accepting the proposal (must be leader)

        Returns:
            The accepted SolutionProposal instance

        Raises:
            PermissionDenied: If actor is not a team leader
            ValidationError: If proposal is already accepted/rejected
        """
        proposal = get_object_or_404(
            SolutionProposal.objects.select_related(
                'problem__task__phase__plan__idea',
                'problem__phase__plan__idea',
                'problem__plan__idea',
            ),
            id=proposalId,
        )

        problem = proposal.problem

        # Cannot accept if proposal is not Pending
        if proposal.status != SolutionProposal.Status.PENDING:
            raise ValidationError(
                f'This proposal is already {proposal.status} '
                f'and cannot be accepted.'
            )

        # Resolve the idea for RBAC check
        idea = ProblemService._get_idea_from_context(
            task_id=problem.task_id,
            phase_id=problem.phase_id,
            plan_id=problem.plan_id,
        )

        # RBAC: Only team leaders can accept proposals
        if not ProblemService._is_leader_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team leaders can accept solution proposals.'
            )

        # 1. Accept this proposal and lock it (BR-8: immutable)
        proposal.status = SolutionProposal.Status.ACCEPTED
        proposal.is_locked = True
        proposal.save()

        # 2. Reject all other pending proposals for this problem
        SolutionProposal.objects.filter(
            problem=problem,
            status=SolutionProposal.Status.PENDING,
        ).exclude(
            id=proposal.id,
        ).update(
            status=SolutionProposal.Status.REJECTED,
        )

        # 3. Resolve the parent problem
        problem.status = Problem.Status.RESOLVED
        problem.save()

        return proposal

    # ─────────────────────────────────────────────────────────
    # CLOSE PROBLEM (SM-02: Resolved → Closed)
    # ─────────────────────────────────────────────────────────

    @classmethod
    def closeProblem(cls, problem_id, actor):
        """
        Close a Resolved problem — final step of the state machine.

        STATE MACHINE (SM-02):
            Resolved → Closed: Verification complete (Leader marks it)

        WHO CAN DO THIS (RBAC): Leader only.
        The Leader verifies the solution worked and permanently closes
        the problem. After this, the problem is immutable.

        VALID TRANSITIONS:
            Resolved → Closed  ✓
            Any other state    ✗ (raises ValidationError)

        Args:
            problem_id: UUID of the problem to close
            actor: The User closing the problem (must be a Leader)

        Returns:
            The closed Problem instance

        Raises:
            PermissionDenied: If actor is not a team leader
            ValidationError: If problem is not in Resolved status
        """
        problem = get_object_or_404(
            Problem.objects.select_related(
                'task__phase__plan__idea',
                'phase__plan__idea',
                'plan__idea',
            ),
            id=problem_id,
        )

        # RBAC: Only team leaders can close problems
        idea = cls._get_idea_from_context(
            task_id=problem.task_id,
            phase_id=problem.phase_id,
            plan_id=problem.plan_id,
        )

        if not cls._is_leader_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team leaders can close a resolved problem.'
            )

        # State machine: only Resolved problems can be closed
        if problem.status != Problem.Status.RESOLVED:
            raise ValidationError(
                f'Cannot close a problem that is currently "{problem.status}". '
                f'Only Resolved problems can be closed.'
            )

        problem.status = Problem.Status.CLOSED
        problem.save()

        return problem

    # ─────────────────────────────────────────────────────────
    # READ OPERATIONS
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def list_problems(severity=None, status=None, problem_type=None):
        """
        List problems with optional filters.

        FR-PS-06: Filterable by severity, status, and type.
        No RBAC restriction — any authenticated user can browse problems.

        Args:
            severity: Optional filter — 'Low', 'Medium', 'High', 'Critical'
            status:   Optional filter — 'Open', 'InProgress', 'Resolved', 'Closed'
            problem_type: Optional filter — 'Technical', 'Resource', etc.

        Returns:
            Filtered QuerySet of Problem objects
        """
        qs = Problem.objects.select_related(
            'reporter',
        ).prefetch_related(
            'proposals',
        ).all()

        if severity:
            qs = qs.filter(severity=severity)
        if status:
            qs = qs.filter(status=status)
        if problem_type:
            qs = qs.filter(type=problem_type)

        return qs

    @staticmethod
    def get_problem(problem_id):
        """
        Retrieve a single problem with all related data.

        Uses select_related and prefetch_related to minimize queries.
        Includes the full list of proposals with proposer info.
        """
        return get_object_or_404(
            Problem.objects.select_related(
                'reporter', 'task', 'phase', 'plan',
            ).prefetch_related(
                'proposals__proposer',
            ),
            id=problem_id,
        )
