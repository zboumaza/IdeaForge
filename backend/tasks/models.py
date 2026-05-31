"""
IdeaForge Task & Resource Module Models.

SIX MODELS IN THIS FILE:

1. Task — A work item within a phase
   - Has a status state machine: Backlog → InProgress → InReview → Done / Blocked
   - BR-4: Cannot be marked Done if it has unresolved blocking sub-tasks
   - Supports assignees (ManyToMany with User)
   - Tracks estimated vs actual effort (FR-TK-04)
   - Supports parent_task for one-level nesting (FR-TK-03)

2. SubTask — A simple checklist item within a task
   - One level of nesting only (FR-TK-03)
   - Has a title and is_done boolean

3. TaskLink — Relationships between tasks (FR-TK-05)
   - Types: Blocks, DependsOn, RelatesTo
   - source_task "blocks" target_task means target can't proceed
     until source is done

4. EffortLog — Time tracking for tasks (FR-TK-04)
   - Logged by assignees
   - Tracks date, hours, and optional notes
   - Task's actual_effort is computed as SUM of all effort logs

5. Resource — A reusable resource (FR-RM-01)
   - Types: Human, Equipment, Material, Software, Financial
   - Has a name, type, unit, and creator

6. TaskResource — Association linking resources to tasks (FR-RM-02)
   - Tracks quantity of a resource allocated to a task
"""

import uuid

from django.conf import settings
from django.db import models


class Task(models.Model):
    """
    A work item within a phase of a plan.

    STATE MACHINE (SM-01 from spec):
        Backlog → InProgress: Assignee starts work
        InProgress → InReview: Assignee marks ready for review
        InProgress → Blocked: Blocker identified
        Blocked → InProgress: Blocker resolved
        InReview → Done: Leader approves
        InReview → InProgress: Changes requested

    BUSINESS RULES:
        - BR-4: Cannot be marked Done if it has unresolved blocking
                 sub-tasks (checked in TaskService.update_status)

    RBAC:
        - Create Task: Leader only
        - Assign Task: Leader only
        - Update Task Status: Member only (assignee)
        - Log Effort: Member only (assignee)
    """

    class TaskType(models.TextChoices):
        DEVELOPMENT = 'Development', 'Development'
        RESEARCH = 'Research', 'Research'
        DESIGN = 'Design', 'Design'
        TESTING = 'Testing', 'Testing'
        MANAGEMENT = 'Management', 'Management'
        OTHER = 'Other', 'Other'

    class Priority(models.TextChoices):
        LOW = 'Low', 'Low'
        MEDIUM = 'Medium', 'Medium'
        HIGH = 'High', 'High'
        CRITICAL = 'Critical', 'Critical'

    class Status(models.TextChoices):
        BACKLOG = 'Backlog', 'Backlog'
        IN_PROGRESS = 'InProgress', 'In Progress'
        IN_REVIEW = 'InReview', 'In Review'
        DONE = 'Done', 'Done'
        BLOCKED = 'Blocked', 'Blocked'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    phase = models.ForeignKey(
        'plans.Phase',
        on_delete=models.CASCADE,
        related_name='tasks',
        help_text='The phase this task belongs to',
    )
    title = models.CharField(
        max_length=255,
        help_text='Title of the task',
    )
    description = models.TextField(
        blank=True,
        default='',
        help_text='Detailed description of what needs to be done',
    )
    type = models.CharField(
        max_length=20,
        choices=TaskType.choices,
        default=TaskType.OTHER,
        help_text='Type of work this task involves',
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        help_text='Priority level of this task',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.BACKLOG,
        help_text='Current status in the task state machine',
    )
    estimated_effort = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Estimated effort in hours',
    )
    actual_effort = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        help_text='Actual effort in hours (computed from effort logs)',
    )
    due_date = models.DateField(
        null=True,
        blank=True,
        help_text='Due date for this task',
    )
    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='assigned_tasks',
        help_text='Users assigned to work on this task',
    )
    parent_task = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='child_tasks',
        help_text='Parent task (for one-level nesting, FR-TK-03)',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tasks'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.title} [{self.status}]'

    def compute_actual_effort(self):
        """
        Recompute actual_effort from the sum of all EffortLog entries.
        Called after each effort log is created.
        """
        from django.db.models import Sum
        total = self.effort_logs.aggregate(
            total=Sum('hours')
        )['total'] or 0
        self.actual_effort = total
        self.save(update_fields=['actual_effort'])


class SubTask(models.Model):
    """
    A simple checklist sub-item within a task (FR-TK-03).

    This is a lightweight model — just a title and a done flag.
    Used for breaking a task into smaller actionable items.

    Example:
        Task: "Set up CI/CD pipeline"
        SubTasks:
            - "Configure GitHub Actions" (done: True)
            - "Write deployment script" (done: False)
            - "Set up staging environment" (done: False)

    BUSINESS RULE BR-4:
        If a task has sub-tasks with is_done=False, and those sub-tasks
        are related to blocking TaskLinks, the parent task cannot be
        marked as Done.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='subtasks',
        help_text='The parent task this sub-task belongs to',
    )
    title = models.CharField(
        max_length=255,
        help_text='Title of the sub-task',
    )
    is_done = models.BooleanField(
        default=False,
        help_text='Whether this sub-task is completed',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'subtasks'
        ordering = ['created_at']

    def __str__(self):
        status = '✓' if self.is_done else '○'
        return f'{status} {self.title}'


class TaskLink(models.Model):
    """
    Relationships between tasks (FR-TK-05).

    Link types:
    - Blocks: source_task BLOCKS target_task
      (target can't be Done until source is Done)
    - DependsOn: source_task DEPENDS ON target_task
      (source can't start until target is Done)
    - RelatesTo: source_task RELATES TO target_task
      (informational link, no enforcement)

    BUSINESS RULE BR-4 uses 'Blocks' links:
        A task cannot be marked Done if it has unresolved
        blocking tasks (tasks that block it and are not Done).
    """

    class LinkType(models.TextChoices):
        BLOCKS = 'Blocks', 'Blocks'
        DEPENDS_ON = 'DependsOn', 'Depends On'
        RELATES_TO = 'RelatesTo', 'Relates To'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    source_task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='outgoing_links',
        help_text='The source task in the relationship',
    )
    target_task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='incoming_links',
        help_text='The target task in the relationship',
    )
    link_type = models.CharField(
        max_length=20,
        choices=LinkType.choices,
        help_text='Type of relationship between the two tasks',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'task_links'
        # Prevent duplicate links between the same pair with the same type
        unique_together = ('source_task', 'target_task', 'link_type')

    def __str__(self):
        return f'{self.source_task.title} —{self.link_type}→ {self.target_task.title}'


class EffortLog(models.Model):
    """
    Time tracking record for a task (FR-TK-04).

    Each log entry records:
    - WHO worked (user — must be an assignee of the task)
    - WHICH task they worked on
    - WHAT DATE they worked
    - HOW MANY HOURS they spent
    - NOTES about what they did (optional)

    After each effort log is saved, the task's actual_effort
    field is recomputed as the SUM of all logs for that task.
    This lets us compare estimated_effort vs actual_effort.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='effort_logs',
        help_text='The task this effort was logged for',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='effort_logs',
        help_text='The user who logged this effort',
    )
    date = models.DateField(
        help_text='The date this work was performed',
    )
    hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text='Number of hours worked',
    )
    notes = models.TextField(
        blank=True,
        default='',
        help_text='Optional notes about the work performed',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'effort_logs'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.hours}h on {self.task.title} ({self.date})'


class Resource(models.Model):
    """
    A reusable resource that can be attached to tasks (FR-RM-01).

    Resources are categorized by type:
    - Human: People/roles (e.g., "Senior Developer", "UX Researcher")
    - Equipment: Hardware/devices (e.g., "GPU Server", "Testing Device")
    - Material: Physical materials (e.g., "Whiteboard", "Sticky Notes")
    - Software: Tools/licenses (e.g., "Figma License", "AWS Credits")
    - Financial: Budget items (e.g., "Development Budget")

    Resources are created once and can be attached to multiple tasks
    via the TaskResource association model.
    """

    class ResourceType(models.TextChoices):
        HUMAN = 'Human', 'Human'
        EQUIPMENT = 'Equipment', 'Equipment'
        MATERIAL = 'Material', 'Material'
        SOFTWARE = 'Software', 'Software'
        FINANCIAL = 'Financial', 'Financial'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(
        max_length=255,
        help_text='Name of the resource (e.g., "Senior Developer")',
    )
    type = models.CharField(
        max_length=20,
        choices=ResourceType.choices,
        help_text='Category of resource',
    )
    unit = models.CharField(
        max_length=50,
        help_text='Unit of measurement (e.g., "hours", "pieces", "USD")',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_resources',
        help_text='The user who created this resource',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'resources'
        ordering = ['type', 'name']

    def __str__(self):
        return f'{self.name} ({self.type}, {self.unit})'


class TaskResource(models.Model):
    """
    Association model linking a Resource to a Task (FR-RM-02).

    Tracks HOW MUCH of a resource is allocated to a task.

    Example:
        Task: "Implement Login API"
        Resources:
            - "Senior Developer" × 2 (hours)
            - "AWS Credits" × 50 (USD)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='task_resources',
        help_text='The task this resource is allocated to',
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='task_allocations',
        help_text='The resource being allocated',
    )
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Quantity of the resource allocated',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'task_resources'
        # A resource can only be attached once to a given task
        unique_together = ('task', 'resource')

    def __str__(self):
        return f'{self.resource.name} × {self.quantity} → {self.task.title}'
