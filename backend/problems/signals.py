"""
Problem & Solution Notification Signals.

Connects Problem and SolutionProposal model events to the
NotificationService using Django's post_save signal.

EVENTS HANDLED:
    1. problem.reported → notify team leader(s)
       (NOTE: Critical problems are handled synchronously in
        ProblemService._notifyOnCritical — BR-7. This signal
        handles the standard non-critical notification.)

    2. proposal.submitted → notify problem reporter + team leader

    3. proposal.accepted → notify ALL team members
       (ProblemResolvedEvent from the spec)

    4. problem.closed → notify problem reporter

ARCHITECTURE:
    This follows the Observer pattern from the spec.
    Signals fire automatically whenever a Problem or
    SolutionProposal is saved, keeping views/services
    decoupled from notification logic.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from teams.models import Membership
from notifications.services import NotificationService

from .models import Problem, SolutionProposal


# ─────────────────────────────────────────────────────────────
# 1. PROBLEM REPORTED → notify team leader(s)
# ─────────────────────────────────────────────────────────────

@receiver(post_save, sender=Problem)
def notify_problem_reported(sender, instance, created, **kwargs):
    """
    When a new problem is created, notify all team leaders.

    This handles the STANDARD (non-critical) case.
    Critical problems (BR-7) are handled synchronously inside
    ProblemService._notifyOnCritical() — that fires BEFORE this
    signal runs. To avoid duplicate notifications for Critical
    problems, we skip Critical severity here.
    """
    if not created:
        return

    # Critical problems are already notified synchronously (BR-7)
    # via ProblemService._notifyOnCritical. Skip them here.
    if instance.severity == Problem.Severity.CRITICAL:
        return

    # Find the idea from the problem's context
    idea = _get_idea_from_problem(instance)
    if not idea:
        return

    # Find all team leaders for this idea
    leader_memberships = Membership.objects.filter(
        team__idea=idea,
        role=Membership.Role.LEADER,
        status=Membership.Status.ACTIVE,
    ).select_related('user')

    for membership in leader_memberships:
        NotificationService.create_notification(
            user=membership.user,
            event_type='problem_reported',
            message=(
                f'New problem reported: "{instance.title}" '
                f'(Severity: {instance.severity}) '
                f'— reported by {instance.reporter.username}.'
            ),
        )


# ─────────────────────────────────────────────────────────────
# 2. PROBLEM CLOSED → notify problem reporter
# ─────────────────────────────────────────────────────────────

@receiver(post_save, sender=Problem)
def notify_problem_closed(sender, instance, created, **kwargs):
    """
    When a problem transitions to Closed, notify the reporter.

    SM-02: Resolved → Closed (verification complete).
    The Leader who closed it has verified the solution worked.
    We let the original reporter know.

    We only fire on UPDATE (not create) and only when status=Closed.
    """
    if created:
        return

    if instance.status != Problem.Status.CLOSED:
        return

    NotificationService.create_notification(
        user=instance.reporter,
        event_type='problem_closed',
        message=(
            f'Your problem "{instance.title}" has been closed. '
            f'The solution has been verified.'
        ),
    )


# ─────────────────────────────────────────────────────────────
# 3. PROPOSAL SUBMITTED → notify reporter + team leader
# ─────────────────────────────────────────────────────────────

@receiver(post_save, sender=SolutionProposal)
def notify_proposal_submitted(sender, instance, created, **kwargs):
    """
    When a new proposal is submitted, notify:
    1. The problem reporter (so they know someone is working on it)
    2. The team leader(s) (so they can review and accept/reject)
    """
    if not created:
        return

    problem = instance.problem
    proposer = instance.proposer

    # Notify the problem reporter (unless they proposed it themselves)
    if problem.reporter != proposer:
        NotificationService.create_notification(
            user=problem.reporter,
            event_type='proposal_submitted',
            message=(
                f'{proposer.username} proposed a solution for your '
                f'problem: "{problem.title}".'
            ),
        )

    # Notify team leaders
    idea = _get_idea_from_problem(problem)
    if not idea:
        return

    leader_memberships = Membership.objects.filter(
        team__idea=idea,
        role=Membership.Role.LEADER,
        status=Membership.Status.ACTIVE,
    ).select_related('user')

    for membership in leader_memberships:
        # Skip if leader is the proposer (they already know)
        if membership.user == proposer:
            continue
        NotificationService.create_notification(
            user=membership.user,
            event_type='proposal_submitted',
            message=(
                f'New solution proposed by {proposer.username} '
                f'for problem: "{problem.title}". Review and accept/reject.'
            ),
        )


# ─────────────────────────────────────────────────────────────
# 4. PROPOSAL ACCEPTED → notify ALL team members
#    (ProblemResolvedEvent from the spec)
# ─────────────────────────────────────────────────────────────

@receiver(post_save, sender=SolutionProposal)
def notify_proposal_accepted(sender, instance, created, **kwargs):
    """
    When a proposal is accepted (ProblemResolvedEvent), notify ALL
    team members so everyone knows the problem is resolved.

    This only fires on UPDATE (not create) and only when
    the proposal status is Accepted.
    """
    if created:
        return

    if instance.status != SolutionProposal.Status.ACCEPTED:
        return

    problem = instance.problem

    # Find the idea from the problem context
    idea = _get_idea_from_problem(problem)
    if not idea:
        return

    # Notify ALL active team members for this idea
    all_memberships = Membership.objects.filter(
        team__idea=idea,
        status=Membership.Status.ACTIVE,
    ).select_related('user')

    for membership in all_memberships:
        NotificationService.create_notification(
            user=membership.user,
            event_type='problem_resolved',
            message=(
                f'Problem "{problem.title}" has been resolved! '
                f'Solution by {instance.proposer.username} was accepted.'
            ),
        )


# ─────────────────────────────────────────────────────────────
# HELPER: Resolve Idea from Problem context
# ─────────────────────────────────────────────────────────────

def _get_idea_from_problem(problem):
    """
    Walk the context chain to find the parent Idea.

    Chain:
        task → phase → plan → idea
        phase → plan → idea
        plan → idea

    Returns None if the chain is broken (shouldn't happen in practice).
    """
    try:
        if problem.task_id:
            # task → phase → plan → idea
            task = problem.task
            if task and task.phase and task.phase.plan:
                return task.phase.plan.idea
        if problem.phase_id:
            # phase → plan → idea
            phase = problem.phase
            if phase and phase.plan:
                return phase.plan.idea
        if problem.plan_id:
            # plan → idea
            plan = problem.plan
            if plan:
                return plan.idea
    except Exception:
        pass
    return None
