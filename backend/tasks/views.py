"""
Task Views — HTTP Layer for Task Operations.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request (get data, user, URL params)
- Call the service layer (all business logic lives there)
- Format the response using the spec's envelope format

ENDPOINTS:
    POST   /api/v1/phases/{id}/tasks        → Create a task (Leader only)
    GET    /api/v1/tasks/{id}               → Get task detail
    PATCH  /api/v1/tasks/{id}               → Update task fields
    PATCH  /api/v1/tasks/{id}/assign        → Assign users (Leader only)
    PATCH  /api/v1/tasks/{id}/status        → Update status (SM-01 + BR-4)
    POST   /api/v1/tasks/{id}/effort-logs   → Log effort (assignee only)
    POST   /api/v1/tasks/{id}/subtasks      → Create sub-task
    POST   /api/v1/tasks/{id}/links         → Create task link

RBAC (from spec):
    - Create Task: Leader ✓
    - Assign Task: Leader ✓
    - Update Task Status: Member ✓
    - Log Effort: Member ✓ (must be assignee)
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    EffortLogCreateSerializer,
    EffortLogSerializer,
    ResourceCreateSerializer,
    ResourceSerializer,
    SubTaskCreateSerializer,
    SubTaskSerializer,
    TaskAssignSerializer,
    TaskCreateSerializer,
    TaskDetailSerializer,
    TaskLinkCreateSerializer,
    TaskLinkSerializer,
    TaskResourceCreateSerializer,
    TaskResourceSerializer,
    TaskStatusSerializer,
    TaskUpdateSerializer,
)
from .services import ResourceService, TaskService


# ─────────────────────────────────────────────────────────────
# ENVELOPE HELPER
# ─────────────────────────────────────────────────────────────

def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """
    Helper to format ALL responses in the spec's envelope format.

    Every API response looks like:
    {
        "status": "success" | "error",
        "data": {...} | null,
        "errors": [...] | null,
        "meta": {...} | null
    }
    """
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
    """
    Convert DRF's error format to the spec's error format.
    DRF: {"field": ["error1"]}  →  Spec: [{"field": "field", "message": "error1"}]
    """
    errors = []
    for field, messages in serializer_errors.items():
        for message in messages:
            errors.append({'field': field, 'message': str(message)})
    return errors


# ─────────────────────────────────────────────────────────────
# TASK VIEWS
# ─────────────────────────────────────────────────────────────


class TaskCreateView(APIView):
    """
    POST /api/v1/phases/{id}/tasks — Create a task in a phase.
    GET  /api/v1/phases/{id}/tasks — List all tasks in a phase.

    Only team leaders can create tasks (RBAC).
    New tasks always start in Backlog status.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, phase_id):
        """List all tasks for a phase."""
        from .models import Task
        from plans.models import Phase
        from django.shortcuts import get_object_or_404
        get_object_or_404(Phase, id=phase_id)
        tasks = Task.objects.filter(phase_id=phase_id).prefetch_related(
            'assignees', 'subtasks', 'effort_logs',
        ).order_by('created_at')
        return envelope(
            data=TaskDetailSerializer(tasks, many=True).data,
        )

    def post(self, request, phase_id):
        """
        Create a new task in a phase.

        Request body:
        {
            "title": "Implement login API",
            "description": "Build JWT-based authentication endpoint",
            "type": "Development",              // optional
            "priority": "High",                 // optional
            "estimated_effort": 8.0,            // optional, hours
            "due_date": "2026-06-15",           // optional
            "parent_task": "uuid-of-parent"     // optional, for nesting
        }
        """
        serializer = TaskCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        task = TaskService.create_task(
            phase_id=phase_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=TaskDetailSerializer(task).data,
            http_status=status.HTTP_201_CREATED,
        )


class TaskDetailView(APIView):
    """
    GET   /api/v1/tasks/{id} — Get full task detail
    PATCH /api/v1/tasks/{id} — Update task fields (not status)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        """Get full details of a task including subtasks, links, effort logs."""
        task = TaskService.get_task(task_id)
        return envelope(data=TaskDetailSerializer(task).data)

    def patch(self, request, task_id):
        """
        Update a task's fields (title, description, priority, etc).

        This does NOT handle status changes — use /status endpoint.

        Request body (all fields optional):
        {
            "title": "Updated title",
            "priority": "Critical",
            "estimated_effort": 12.0
        }
        """
        serializer = TaskUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        task = TaskService.update_task(
            task_id=task_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(data=TaskDetailSerializer(task).data)


class TaskAssignView(APIView):
    """
    PATCH /api/v1/tasks/{id}/assign — Assign users to a task.

    Only team leaders can assign tasks (RBAC).
    Sends a list of user UUIDs that REPLACES the current assignee list.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, task_id):
        """
        Assign users to a task.

        Request body:
        {
            "assignees": [
                "uuid-of-user-1",
                "uuid-of-user-2"
            ]
        }
        """
        serializer = TaskAssignSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        task = TaskService.assign_task(
            task_id=task_id,
            assignee_ids=serializer.validated_data['assignees'],
            actor=request.user,
        )

        return envelope(data=TaskDetailSerializer(task).data)


class TaskStatusView(APIView):
    """
    PATCH /api/v1/tasks/{id}/status — Update task status.

    Enforces:
    - State machine (SM-01): Only valid transitions allowed
    - BR-4: Cannot mark Done if blocking tasks are unresolved
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, task_id):
        """
        Update a task's status.

        Request body:
        {
            "status": "InProgress"
        }

        Valid transitions (SM-01):
            Backlog → InProgress
            InProgress → InReview / Blocked
            InReview → Done / InProgress
            Blocked → InProgress
        """
        serializer = TaskStatusSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        task = TaskService.update_status(
            task_id=task_id,
            new_status=serializer.validated_data['status'],
            actor=request.user,
        )

        return envelope(data=TaskDetailSerializer(task).data)


class EffortLogCreateView(APIView):
    """
    POST /api/v1/tasks/{id}/effort-logs — Log effort on a task.

    Only assigned members can log effort (RBAC).
    After logging, the task's actual_effort is recomputed.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        """
        Log effort (hours worked) on a task.

        Request body:
        {
            "date": "2026-06-10",
            "hours": 3.5,
            "notes": "Worked on API endpoint implementation"   // optional
        }
        """
        serializer = EffortLogCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        effort_log = TaskService.log_effort(
            task_id=task_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=EffortLogSerializer(effort_log).data,
            http_status=status.HTTP_201_CREATED,
        )


class SubTaskCreateView(APIView):
    """
    POST /api/v1/tasks/{id}/subtasks — Create a sub-task (checklist item).

    Any active team member can create sub-tasks.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        """
        Create a sub-task for a task.

        Request body:
        {
            "title": "Write unit tests for auth module"
        }
        """
        serializer = SubTaskCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        subtask = TaskService.create_subtask(
            task_id=task_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=SubTaskSerializer(subtask).data,
            http_status=status.HTTP_201_CREATED,
        )


class TaskLinkCreateView(APIView):
    """
    POST /api/v1/tasks/{id}/links — Create a link between two tasks.

    Link types: Blocks, DependsOn, RelatesTo (FR-TK-05).
    The task in the URL becomes the source_task.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        """
        Create a link from this task to another task.

        Request body:
        {
            "target_task": "uuid-of-target-task",
            "link_type": "Blocks"
        }

        Link types:
        - "Blocks": This task blocks the target (target can't be Done first)
        - "DependsOn": This task depends on the target
        - "RelatesTo": Informational link
        """
        serializer = TaskLinkCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        link = TaskService.create_task_link(
            task_id=task_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=TaskLinkSerializer(link).data,
            http_status=status.HTTP_201_CREATED,
        )


# ─────────────────────────────────────────────────────────────
# RESOURCE VIEWS (Part 4)
# ─────────────────────────────────────────────────────────────


class ResourceCreateView(APIView):
    """
    POST /api/v1/resources — Create a new resource.

    Any authenticated user can create resources.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Create a resource.

        Request body:
        {
            "name": "Senior Developer",
            "type": "Human",
            "unit": "hours"
        }
        """
        serializer = ResourceCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        resource = ResourceService.create_resource(
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=ResourceSerializer(resource).data,
            http_status=status.HTTP_201_CREATED,
        )


class ResourceListView(APIView):
    """
    GET /api/v1/resources — List all available resources.

    No RBAC restriction — any authenticated user can browse.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all resources."""
        resources = ResourceService.list_resources()
        return envelope(
            data=ResourceSerializer(resources, many=True).data,
        )


class TaskResourceCreateView(APIView):
    """
    POST /api/v1/tasks/{id}/resources — Attach a resource to a task.

    Team members and leaders can attach resources.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        """
        Attach a resource to a task.

        Request body:
        {
            "resource": "uuid-of-resource",
            "quantity": 2.5
        }
        """
        serializer = TaskResourceCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        task_resource = ResourceService.attach_resource_to_task(
            task_id=task_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=TaskResourceSerializer(task_resource).data,
            http_status=status.HTTP_201_CREATED,
        )
