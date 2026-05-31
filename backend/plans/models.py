"""
IdeaForge Plan & Phase Models.

TWO MODELS IN THIS FILE:

1. Plan — A project plan linked to an idea
   - Has a status state machine: Draft → Active → Paused → Completed → Cancelled
   - BR-1: Idea must have ≥1 endorsement before a plan can be created
   - BR-2: Team must have ≥2 members before plan can be set Active
   - Progress is auto-computed from tasks (Done / Total * 100)

2. Phase — A named stage within a plan
   - Ordered by sequence_no (e.g., Phase 1: Research, Phase 2: Design)
   - Has start/end dates
   - BR-5: A phase cannot start before the preceding phase reaches 80% completion
"""

import uuid

from django.db import models


class Plan(models.Model):
    """
    A project plan associated with an idea.

    LIFECYCLE (state machine):
        Draft → Active → Paused → Completed → Cancelled

    BUSINESS RULES:
        - BR-1: Idea must have ≥1 endorsement before plan creation
        - BR-2: Team must have ≥2 active members before plan can be activated

    WHO CAN CREATE: Idea author or team leader (RBAC matrix).
    """

    class Status(models.TextChoices):
        DRAFT = 'Draft', 'Draft'
        ACTIVE = 'Active', 'Active'
        PAUSED = 'Paused', 'Paused'
        COMPLETED = 'Completed', 'Completed'
        CANCELLED = 'Cancelled', 'Cancelled'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    idea = models.ForeignKey(
        'ideas.Idea',
        on_delete=models.CASCADE,
        related_name='plans',
        help_text='The idea this plan belongs to',
    )
    title = models.CharField(
        max_length=255,
        help_text='Title of the plan',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text='Current lifecycle state of the plan',
    )
    start_date = models.DateField(
        null=True,
        blank=True,
        help_text='Planned start date',
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text='Planned end date',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'plans'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} (for "{self.idea.title}")'


class Phase(models.Model):
    """
    A named phase/stage within a plan.

    Phases are ordered by sequence_no. Each phase contains tasks.
    Example: Phase 1 "Research", Phase 2 "Design", Phase 3 "Development".

    BUSINESS RULES:
        - BR-5: A phase cannot start before the preceding phase
                 reaches 80% completion.

    STATUS:
        NotStarted → InProgress → Completed
    """

    class Status(models.TextChoices):
        NOT_STARTED = 'NotStarted', 'Not Started'
        IN_PROGRESS = 'InProgress', 'In Progress'
        COMPLETED = 'Completed', 'Completed'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.CASCADE,
        related_name='phases',
        help_text='The plan this phase belongs to',
    )
    name = models.CharField(
        max_length=255,
        help_text='Name of the phase (e.g., "Research", "Design")',
    )
    sequence_no = models.IntegerField(
        help_text='Order of this phase within the plan (1, 2, 3...)',
    )
    start_date = models.DateField(
        null=True,
        blank=True,
        help_text='Planned start date for this phase',
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text='Planned end date for this phase',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NOT_STARTED,
        help_text='Current status of this phase',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'phases'
        ordering = ['sequence_no']

    def __str__(self):
        return f'Phase {self.sequence_no}: {self.name} ({self.plan.title})'
