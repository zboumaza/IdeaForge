"""
IdeaForge Problem & Solution Management Models.

TWO MODELS IN THIS FILE:

1. Problem — An issue reported against a task, phase, or plan
   - State machine (SM-02): Open → InProgress → Resolved → Closed
   - FR-PS-01: Any team member can report a Problem
   - FR-PS-02: Classified by type and severity
   - BR-7: Critical problems auto-notify all leaders + mentors

2. SolutionProposal — A proposed solution for a problem
   - FR-PS-03: Any member (including mentors) can post a proposal
   - FR-PS-04: Team leader marks a proposal as Accepted, closing the problem
   - BR-8: Accepted proposals become read-only (is_locked flag)

VALIDATION:
   - At least one of task, phase, or plan must be set on a Problem.
     This is enforced in the serializer, not at the model level,
     because Django model-level validation doesn't run on save()
     and we want consistent error handling via DRF.
"""

import uuid

from django.conf import settings
from django.db import models


class Problem(models.Model):
    """
    An issue/problem reported against a task, phase, or plan.

    STATE MACHINE (SM-02 from spec):
        Open → InProgress: Solution being worked on
        InProgress → Resolved: Solution accepted
        Open → Resolved: Direct resolution by Leader
        Resolved → Closed: Verification complete (Leader marks it)
        Closed → immutable: No further changes (BR-8)

    CONTEXT:
        A problem is always associated with at least one of:
        - task (most specific — a problem on a particular task)
        - phase (a problem affecting an entire phase)
        - plan (a problem affecting the whole plan)
        This is validated in the serializer.

    BUSINESS RULES:
        - BR-7: If severity is Critical, ALL team leaders AND assigned
                 mentors are notified immediately (synchronously).
    """

    # --- Type choices (FR-PS-02) ---
    class ProblemType(models.TextChoices):
        TECHNICAL = 'Technical', 'Technical'
        RESOURCE = 'Resource', 'Resource'
        SCHEDULE = 'Schedule', 'Schedule'
        INTERPERSONAL = 'Interpersonal', 'Interpersonal'
        EXTERNAL = 'External', 'External'

    # --- Severity choices (FR-PS-02) ---
    class Severity(models.TextChoices):
        LOW = 'Low', 'Low'
        MEDIUM = 'Medium', 'Medium'
        HIGH = 'High', 'High'
        CRITICAL = 'Critical', 'Critical'

    # --- Status choices (SM-02) ---
    class Status(models.TextChoices):
        OPEN = 'Open', 'Open'
        IN_PROGRESS = 'InProgress', 'In Progress'
        RESOLVED = 'Resolved', 'Resolved'
        CLOSED = 'Closed', 'Closed'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reported_problems',
        help_text='The user who reported this problem',
    )

    # --- Context FKs (at least one must be set) ---
    task = models.ForeignKey(
        'tasks.Task',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='problems',
        help_text='The task this problem is about (optional)',
    )
    phase = models.ForeignKey(
        'plans.Phase',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='problems',
        help_text='The phase this problem is about (optional)',
    )
    plan = models.ForeignKey(
        'plans.Plan',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='problems',
        help_text='The plan this problem is about (optional)',
    )

    title = models.CharField(
        max_length=255,
        help_text='Short title describing the problem',
    )
    description = models.TextField(
        help_text='Detailed description of the problem',
    )
    type = models.CharField(
        max_length=20,
        choices=ProblemType.choices,
        help_text='Classification of the problem type',
    )
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        help_text='How severe/urgent the problem is',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        help_text='Current state in the problem state machine',
    )
    reported_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When this problem was first reported',
    )

    class Meta:
        db_table = 'problems'
        ordering = ['-reported_at']

    def __str__(self):
        return f'{self.title} [{self.severity}/{self.status}]'


class SolutionProposal(models.Model):
    """
    A proposed solution for an open problem.

    FLOW:
    1. Team member or mentor posts a proposal (status = Pending)
    2. Team leader reviews proposals
    3. Leader accepts one → status = Accepted, problem → Resolved
       All OTHER proposals for the same problem → Rejected
    4. Accepted proposal is locked (is_locked = True) → BR-8 immutable

    BUSINESS RULES:
        - BR-8: Accepted solution proposals become part of the project
                 knowledge base and cannot be edited. We enforce this
                 with the is_locked flag — the service layer checks
                 this before allowing any update.
    """

    class Status(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        ACCEPTED = 'Accepted', 'Accepted'
        REJECTED = 'Rejected', 'Rejected'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='proposals',
        help_text='The problem this proposal addresses',
    )
    proposer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='solution_proposals',
        help_text='The user who proposed this solution',
    )
    description = models.TextField(
        help_text='Detailed description of the proposed solution',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        help_text='Current status of this proposal',
    )
    is_locked = models.BooleanField(
        default=False,
        help_text='If True, this proposal is immutable (BR-8: accepted proposals cannot be edited)',
    )
    proposed_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When this proposal was submitted',
    )

    class Meta:
        db_table = 'solution_proposals'
        ordering = ['-proposed_at']

    def __str__(self):
        return f'Proposal by {self.proposer.username} for "{self.problem.title}" [{self.status}]'
