"""
Task Module Serializers — Convert between Python objects and JSON.

SERIALIZERS IN THIS FILE:

INPUT (what the client sends):
    1. TaskCreateSerializer — Validates input for creating a task
    2. TaskUpdateSerializer — Validates input for updating task fields
    3. TaskStatusSerializer — Validates input for status transitions
    4. TaskAssignSerializer — Validates input for assigning users
    5. EffortLogCreateSerializer — Validates input for logging effort
    6. SubTaskCreateSerializer — Validates input for creating sub-tasks
    7. TaskLinkCreateSerializer — Validates input for linking tasks

OUTPUT (what we send back):
    8. SubTaskSerializer — Read serializer for sub-task data
    9. TaskLinkSerializer — Read serializer for task link data
    10. EffortLogSerializer — Read serializer for effort log data
    11. TaskListSerializer — Lightweight serializer for listing tasks
    12. TaskDetailSerializer — Full detail serializer with nested data

WHY SEPARATE SERIALIZERS?
- Create/Update serializers validate INPUT (what the client sends)
- Detail/List serializers format OUTPUT (what we send back)
- This separation keeps validation logic clean and explicit
"""

from decimal import Decimal

from rest_framework import serializers

from .models import EffortLog, Resource, SubTask, Task, TaskLink, TaskResource


# ─────────────────────────────────────────────────────────────
# OUTPUT SERIALIZERS (what we send back to the client)
# ─────────────────────────────────────────────────────────────


class SubTaskSerializer(serializers.ModelSerializer):
    """Read-only serializer for sub-task data."""

    class Meta:
        model = SubTask
        fields = ['id', 'title', 'is_done', 'created_at']
        read_only_fields = ['id', 'created_at']


class TaskLinkSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for task links.
    Includes the title of the linked task for display purposes.
    """
    source_task_title = serializers.CharField(
        source='source_task.title', read_only=True,
    )
    target_task_title = serializers.CharField(
        source='target_task.title', read_only=True,
    )

    class Meta:
        model = TaskLink
        fields = [
            'id', 'source_task', 'source_task_title',
            'target_task', 'target_task_title',
            'link_type', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class EffortLogSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for effort log entries.
    Includes the username for display.
    """
    username = serializers.CharField(
        source='user.username', read_only=True,
    )

    class Meta:
        model = EffortLog
        fields = [
            'id', 'task', 'user', 'username',
            'date', 'hours', 'notes', 'created_at',
        ]
        read_only_fields = ['id', 'task', 'user', 'created_at']


class AssigneeSerializer(serializers.Serializer):
    """
    Lightweight serializer for displaying assignees.
    Shows just the id and username — no sensitive data.
    """
    id = serializers.UUIDField()
    username = serializers.CharField()


class TaskResourceSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for task-resource associations.
    Shows the resource details and allocated quantity.
    """
    resource_name = serializers.CharField(
        source='resource.name', read_only=True,
    )
    resource_type = serializers.CharField(
        source='resource.type', read_only=True,
    )
    resource_unit = serializers.CharField(
        source='resource.unit', read_only=True,
    )

    class Meta:
        model = TaskResource
        fields = [
            'id', 'task', 'resource',
            'resource_name', 'resource_type', 'resource_unit',
            'quantity', 'created_at',
        ]
        read_only_fields = ['id', 'task', 'created_at']


class TaskListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing tasks.
    Used when displaying a list of tasks in a phase.
    Includes assignee names and sub-task count for context.
    """
    assignees = AssigneeSerializer(many=True, read_only=True)
    subtask_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'type', 'priority', 'status',
            'estimated_effort', 'actual_effort', 'due_date',
            'assignees', 'subtask_count',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'actual_effort', 'created_at', 'updated_at']

    def get_subtask_count(self, obj):
        """Count of sub-tasks for this task."""
        return obj.subtasks.count()


class TaskDetailSerializer(serializers.ModelSerializer):
    """
    Full detail serializer for a single task.

    Includes:
    - Nested list of assignees (id + username)
    - Nested list of sub-tasks
    - Nested list of effort logs
    - Incoming links (tasks that block/depend-on this one)
    - Outgoing links (tasks this one blocks/depends-on)
    - Phase and plan info for context
    """
    assignees = AssigneeSerializer(many=True, read_only=True)
    subtasks = SubTaskSerializer(many=True, read_only=True)
    effort_logs = EffortLogSerializer(many=True, read_only=True)
    incoming_links = TaskLinkSerializer(many=True, read_only=True)
    outgoing_links = TaskLinkSerializer(many=True, read_only=True)
    task_resources = TaskResourceSerializer(many=True, read_only=True)
    phase_name = serializers.CharField(
        source='phase.name', read_only=True,
    )
    plan_title = serializers.CharField(
        source='phase.plan.title', read_only=True,
    )
    parent_task_title = serializers.CharField(
        source='parent_task.title', read_only=True, default=None,
    )

    class Meta:
        model = Task
        fields = [
            'id', 'phase', 'phase_name', 'plan_title',
            'title', 'description', 'type', 'priority', 'status',
            'estimated_effort', 'actual_effort', 'due_date',
            'assignees', 'subtasks', 'effort_logs',
            'incoming_links', 'outgoing_links',
            'task_resources',
            'parent_task', 'parent_task_title',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'phase', 'actual_effort',
            'created_at', 'updated_at',
        ]


# ─────────────────────────────────────────────────────────────
# INPUT SERIALIZERS (what the client sends to us)
# ─────────────────────────────────────────────────────────────


class TaskCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a new task (POST /api/v1/phases/{id}/tasks).

    Required: title
    Optional: description, type, priority, estimated_effort, due_date,
              parent_task (UUID of parent for sub-task nesting)
    """
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, default='')
    type = serializers.ChoiceField(
        choices=Task.TaskType.choices, required=False,
    )
    priority = serializers.ChoiceField(
        choices=Task.Priority.choices, required=False,
    )
    estimated_effort = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, allow_null=True,
    )
    due_date = serializers.DateField(required=False, allow_null=True)
    parent_task = serializers.UUIDField(required=False, allow_null=True)


class TaskUpdateSerializer(serializers.Serializer):
    """
    Validates input for updating task fields (PATCH /api/v1/tasks/{id}).

    All fields optional (it's a PATCH, not PUT).
    This does NOT handle status changes — use TaskStatusSerializer for that.
    """
    title = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False)
    type = serializers.ChoiceField(
        choices=Task.TaskType.choices, required=False,
    )
    priority = serializers.ChoiceField(
        choices=Task.Priority.choices, required=False,
    )
    estimated_effort = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, allow_null=True,
    )
    due_date = serializers.DateField(required=False, allow_null=True)


class TaskStatusSerializer(serializers.Serializer):
    """
    Validates input for status transitions (PATCH /api/v1/tasks/{id}/status).

    The service layer validates that the transition is valid
    according to the state machine (SM-01) and BR-4.
    """
    status = serializers.ChoiceField(choices=Task.Status.choices)


class TaskAssignSerializer(serializers.Serializer):
    """
    Validates input for assigning users (PATCH /api/v1/tasks/{id}/assign).

    Accepts a list of user UUIDs. This REPLACES the current assignee list.
    """
    assignees = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=True,
        help_text='List of user UUIDs to assign to this task',
    )


class EffortLogCreateSerializer(serializers.Serializer):
    """
    Validates input for logging effort (POST /api/v1/tasks/{id}/effort-logs).

    Required: date, hours
    Optional: notes
    """
    date = serializers.DateField()
    hours = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal('0.01'),
    )
    notes = serializers.CharField(required=False, default='')


class SubTaskCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a sub-task (POST /api/v1/tasks/{id}/subtasks).

    Required: title
    """
    title = serializers.CharField(max_length=255)


class TaskLinkCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a task link (POST /api/v1/tasks/{id}/links).

    Required: target_task (UUID), link_type
    """
    target_task = serializers.UUIDField()
    link_type = serializers.ChoiceField(choices=TaskLink.LinkType.choices)


# ─────────────────────────────────────────────────────────────
# RESOURCE SERIALIZERS (Part 4)
# ─────────────────────────────────────────────────────────────


class ResourceSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for resources.
    Shows all resource data including creator username.
    """
    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True,
    )

    class Meta:
        model = Resource
        fields = [
            'id', 'name', 'type', 'unit',
            'created_by', 'created_by_username', 'created_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at']


class ResourceCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a resource (POST /api/v1/resources).

    Required: name, type, unit
    """
    name = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(choices=Resource.ResourceType.choices)
    unit = serializers.CharField(max_length=50)


class TaskResourceCreateSerializer(serializers.Serializer):
    """
    Validates input for attaching a resource to a task
    (POST /api/v1/tasks/{id}/resources).

    Required: resource (UUID), quantity
    """
    resource = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
