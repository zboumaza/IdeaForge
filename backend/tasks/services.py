"""
Task Service Layer — Business Logic for Task Operations.

ARCHITECTURE RULE: All business logic lives HERE, not in views.
Views are thin: parse request → call service → return response.

BUSINESS RULES ENFORCED:
- BR-4: A task cannot be marked Done if it has unresolved blocking
         sub-tasks (tasks that block this one and are not Done)

STATE MACHINE (SM-01):
    Backlog → InProgress: Assignee starts work
    InProgress → InReview: Assignee marks ready
    InProgress → Blocked: Blocker identified
    Blocked → InProgress: Blocker resolved
    InReview → Done: Leader approves
    InReview → InProgress: Changes requested

RBAC (from spec):
    - Create Task: Leader only
    - Assign Task: Leader only
    - Update Task Status: Member only (assignee does status transitions)
    - Log Effort: Member only (must be assigned to the task)
    - Report Problem: Leader ✓, Member ✓ (not handled here — problems app)
"""

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from plans.models import Phase
from teams.models import Membership

from .models import EffortLog, Resource, SubTask, Task, TaskLink, TaskResource


# ─────────────────────────────────────────────────────────────
# VALID STATE TRANSITIONS (SM-01)
# ─────────────────────────────────────────────────────────────
# Maps each current status to the set of statuses it can transition to.
# Any transition NOT in this map is INVALID and will be rejected.

VALID_TRANSITIONS = {
    Task.Status.BACKLOG: {
        Task.Status.IN_PROGRESS,      # Assignee starts work
    },
    Task.Status.IN_PROGRESS: {
        Task.Status.IN_REVIEW,        # Assignee marks ready for review
        Task.Status.BLOCKED,          # Blocker identified
    },
    Task.Status.IN_REVIEW: {
        Task.Status.DONE,             # Leader approves
        Task.Status.IN_PROGRESS,      # Changes requested
    },
    Task.Status.BLOCKED: {
        Task.Status.IN_PROGRESS,      # Blocker resolved
    },
    Task.Status.DONE: set(),          # Terminal state — no transitions out
}


class TaskService:
    """Handles all business logic related to tasks."""

    # ─────────────────────────────────────────────────────────
    # HELPER: Check if a user is a team leader for the idea
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def _is_leader_for_idea(user, idea):
        """
        Check if a user is a team leader for ANY team under this idea.

        Used for RBAC checks throughout the service.
        The spec says Leaders can create tasks, assign tasks, and accept solutions.
        """
        return Membership.objects.filter(
            team__idea=idea,
            user=user,
            role=Membership.Role.LEADER,
            status=Membership.Status.ACTIVE,
        ).exists()

    @staticmethod
    def _is_member_for_idea(user, idea):
        """
        Check if a user is an active member (any role) for ANY team under this idea.

        Used to verify that the user belongs to the project before
        allowing status updates and effort logging.
        """
        return Membership.objects.filter(
            team__idea=idea,
            user=user,
            status=Membership.Status.ACTIVE,
        ).exists()

    # ─────────────────────────────────────────────────────────
    # CREATE TASK
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def create_task(phase_id, data, actor):
        """
        Create a new task in a phase.

        WHO CAN DO THIS (RBAC): Leader only.
        The spec's RBAC matrix says only Leaders can create tasks.

        Args:
            phase_id: UUID of the phase to add the task to
            data: Dict with title, description, type, priority,
                  estimated_effort, due_date
            actor: The User creating the task

        Returns:
            The created Task instance

        Raises:
            PermissionDenied: If actor is not a leader for this idea
        """
        phase = get_object_or_404(
            Phase.objects.select_related('plan', 'plan__idea'),
            id=phase_id,
        )

        idea = phase.plan.idea

        # RBAC: Only a team leader can create tasks
        if not TaskService._is_leader_for_idea(actor, idea):
            raise PermissionDenied(
                'Only a team leader can create tasks.'
            )

        task = Task.objects.create(
            phase=phase,
            title=data['title'],
            description=data.get('description', ''),
            type=data.get('type', Task.TaskType.OTHER),
            priority=data.get('priority', Task.Priority.MEDIUM),
            status=Task.Status.BACKLOG,
            estimated_effort=data.get('estimated_effort'),
            due_date=data.get('due_date'),
            parent_task_id=data.get('parent_task'),
        )

        return task

    # ─────────────────────────────────────────────────────────
    # ASSIGN TASK
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def assign_task(task_id, assignee_ids, actor):
        """
        Assign users to a task.

        WHO CAN DO THIS (RBAC): Leader only.
        The spec's RBAC matrix says only Leaders can assign tasks.

        This REPLACES the current assignee list with the provided list.
        To add a single assignee, the client should send the full list.

        Args:
            task_id: UUID of the task
            assignee_ids: List of User UUIDs to assign
            actor: The User performing the assignment

        Returns:
            The updated Task instance

        Raises:
            PermissionDenied: If actor is not a leader
            ValidationError: If any assignee_id is not a valid team member
        """
        task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = task.phase.plan.idea

        # RBAC: Only a team leader can assign tasks
        if not TaskService._is_leader_for_idea(actor, idea):
            raise PermissionDenied(
                'Only a team leader can assign tasks.'
            )

        # Validate: each assignee must be an active member of a team
        # under this idea
        from django.contrib.auth import get_user_model
        User = get_user_model()

        valid_users = []
        for uid in assignee_ids:
            user = User.objects.filter(id=uid).first()
            if not user:
                raise ValidationError(
                    f'User with id {uid} does not exist.'
                )

            is_member = Membership.objects.filter(
                team__idea=idea,
                user=user,
                status=Membership.Status.ACTIVE,
            ).exists()

            if not is_member:
                raise ValidationError(
                    f'User "{user.username}" is not an active member '
                    f'of any team for this idea.'
                )

            valid_users.append(user)

        # Replace assignees (set() replaces all, clear+add)
        task.assignees.set(valid_users)

        return task

    # ─────────────────────────────────────────────────────────
    # UPDATE STATUS (with state machine + BR-4)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def update_status(task_id, new_status, actor):
        """
        Update a task's status following the state machine.

        ENFORCES:
        1. State machine (SM-01): Only valid transitions are allowed.
           e.g., Backlog → InProgress is OK, but Backlog → Done is NOT.

        2. BR-4: A task cannot be marked Done if it has unresolved
           blocking tasks. Specifically, if other tasks have a "Blocks"
           link TO this task and those blocking tasks are not Done,
           this task cannot transition to Done.

        WHO CAN DO THIS (RBAC): Assigned members update task status.
        The spec also allows Leaders for InReview → Done (approval).

        Args:
            task_id: UUID of the task
            new_status: The target status string
            actor: The User performing the status change

        Returns:
            The updated Task instance

        Raises:
            PermissionDenied: If actor is not authorized
            ValidationError: If transition is invalid or BR-4 violated
        """
        task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = task.phase.plan.idea

        # RBAC: Must be an active team member or leader
        is_leader = TaskService._is_leader_for_idea(actor, idea)
        is_assignee = task.assignees.filter(id=actor.id).exists()
        is_member = TaskService._is_member_for_idea(actor, idea)

        if not (is_leader or is_assignee or is_member):
            raise PermissionDenied(
                'Only team members or leaders can update task status.'
            )

        current_status = task.status

        # --- State Machine Validation ---
        allowed_next = VALID_TRANSITIONS.get(current_status, set())
        if new_status not in allowed_next:
            raise ValidationError(
                f'Invalid status transition: {current_status} → {new_status}. '
                f'Allowed transitions from {current_status}: '
                f'{", ".join(s for s in allowed_next) if allowed_next else "none (terminal state)"}.'
            )

        # --- BR-4: Cannot mark Done if blocking tasks are unresolved ---
        if new_status == Task.Status.DONE:
            blockers = TaskService.check_blockers(task)
            if blockers:
                blocker_titles = ', '.join(
                    f'"{t.title}"' for t in blockers
                )
                raise ValidationError(
                    f'Cannot mark this task as Done: it is blocked by '
                    f'unresolved tasks: {blocker_titles}. '
                    f'Resolve those tasks first (BR-4).'
                )

        task.status = new_status
        task.save()

        return task

    # ─────────────────────────────────────────────────────────
    # LOG EFFORT
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def log_effort(task_id, data, actor):
        """
        Log effort (hours worked) on a task (FR-TK-04).

        WHO CAN DO THIS (RBAC): Only assigned members.
        You must be assigned to the task to log effort.

        After creating the log entry, the task's actual_effort
        field is recomputed as SUM of all effort logs.

        Args:
            task_id: UUID of the task
            data: Dict with date, hours, notes (optional)
            actor: The User logging effort

        Returns:
            The created EffortLog instance

        Raises:
            PermissionDenied: If actor is not assigned to the task
        """
        task = get_object_or_404(Task, id=task_id)

        # RBAC: Must be assigned to this task
        if not task.assignees.filter(id=actor.id).exists():
            raise PermissionDenied(
                'Only assigned members can log effort on this task.'
            )

        effort_log = EffortLog.objects.create(
            task=task,
            user=actor,
            date=data['date'],
            hours=data['hours'],
            notes=data.get('notes', ''),
        )

        # Recompute the task's actual_effort field
        task.compute_actual_effort()

        return effort_log

    # ─────────────────────────────────────────────────────────
    # CHECK BLOCKERS (BR-4)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def check_blockers(task):
        """
        Check for unresolved tasks that BLOCK this task (BR-4).

        A task is "blocked" if there are TaskLink entries where:
        - source_task → target_task (this task)
        - link_type = "Blocks"
        - source_task.status is NOT "Done"

        In other words: if Task A "Blocks" Task B, then Task B
        cannot be marked Done until Task A is Done.

        Args:
            task: The Task instance to check

        Returns:
            QuerySet of blocking Task instances that are not Done
        """
        # Find all tasks that BLOCK this task (via incoming 'Blocks' links)
        blocking_task_ids = TaskLink.objects.filter(
            target_task=task,
            link_type=TaskLink.LinkType.BLOCKS,
        ).values_list('source_task_id', flat=True)

        # Return the ones that are NOT done (these are the unresolved blockers)
        return Task.objects.filter(
            id__in=blocking_task_ids,
        ).exclude(
            status=Task.Status.DONE,
        )

    # ─────────────────────────────────────────────────────────
    # CREATE SUB-TASK
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def create_subtask(task_id, data, actor):
        """
        Create a sub-task (checklist item) for a task.

        WHO CAN DO THIS: Any active team member or leader.

        Args:
            task_id: UUID of the parent task
            data: Dict with title
            actor: The User creating the sub-task

        Returns:
            The created SubTask instance
        """
        task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = task.phase.plan.idea

        # RBAC: Must be a team member or leader
        if not TaskService._is_member_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team members can create sub-tasks.'
            )

        subtask = SubTask.objects.create(
            task=task,
            title=data['title'],
        )

        return subtask

    # ─────────────────────────────────────────────────────────
    # CREATE TASK LINK
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def create_task_link(task_id, data, actor):
        """
        Create a link between two tasks (FR-TK-05).

        Link types:
        - Blocks: source blocks target (target can't be Done until source is)
        - DependsOn: source depends on target
        - RelatesTo: informational link

        WHO CAN DO THIS: Team leader or any active member.

        Args:
            task_id: UUID of the source task
            data: Dict with target_task (UUID), link_type
            actor: The User creating the link

        Returns:
            The created TaskLink instance

        Raises:
            ValidationError: If linking a task to itself
        """
        source_task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = source_task.phase.plan.idea

        # RBAC: Must be a team member or leader
        if not TaskService._is_member_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team members can create task links.'
            )

        target_task_id = data['target_task']

        # Validation: Cannot link a task to itself
        if str(source_task.id) == str(target_task_id):
            raise ValidationError(
                'A task cannot be linked to itself.'
            )

        # Validate target task exists
        target_task = get_object_or_404(Task, id=target_task_id)

        # Check for duplicate link
        existing = TaskLink.objects.filter(
            source_task=source_task,
            target_task=target_task,
            link_type=data['link_type'],
        ).exists()

        if existing:
            raise ValidationError(
                f'A "{data["link_type"]}" link already exists between '
                f'these two tasks.'
            )

        link = TaskLink.objects.create(
            source_task=source_task,
            target_task=target_task,
            link_type=data['link_type'],
        )

        return link

    # ─────────────────────────────────────────────────────────
    # UPDATE TASK (general fields)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def update_task(task_id, data, actor):
        """
        Update a task's general fields (title, description, priority, etc).

        WHO CAN DO THIS: Leader or assigned member.

        This does NOT handle status changes — use update_status() for that.

        Args:
            task_id: UUID of the task
            data: Dict of fields to update
            actor: The User performing the update

        Returns:
            The updated Task instance
        """
        task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = task.phase.plan.idea

        # RBAC: Leader or assigned member
        is_leader = TaskService._is_leader_for_idea(actor, idea)
        is_assignee = task.assignees.filter(id=actor.id).exists()

        if not is_leader and not is_assignee:
            raise PermissionDenied(
                'Only team leaders or assigned members can update tasks.'
            )

        # Update allowed fields (NOT status — use update_status for that)
        allowed_fields = [
            'title', 'description', 'type', 'priority',
            'estimated_effort', 'due_date',
        ]
        for field in allowed_fields:
            if field in data:
                setattr(task, field, data[field])
        task.save()

        return task

    # ─────────────────────────────────────────────────────────
    # GET TASK DETAIL
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def get_task(task_id):
        """
        Retrieve a task with all related data.

        Uses select_related and prefetch_related to minimize queries.
        """
        return get_object_or_404(
            Task.objects.select_related(
                'phase', 'phase__plan', 'phase__plan__idea', 'parent_task',
            ).prefetch_related(
                'assignees', 'subtasks', 'effort_logs',
                'incoming_links__source_task',
                'outgoing_links__target_task',
                'task_resources__resource',
            ),
            id=task_id,
        )


class ResourceService:
    """
    Handles all business logic related to resources (FR-RM-01, FR-RM-02).

    Resources are typed items (Human, Equipment, Material, Software, Financial)
    that can be attached to tasks with a quantity.
    """

    @staticmethod
    def create_resource(data, actor):
        """
        Create a new resource.

        WHO CAN DO THIS: Any authenticated user.
        Resources are reusable — once created, they can be attached
        to any task.

        Args:
            data: Dict with name, type, unit
            actor: The User creating the resource

        Returns:
            The created Resource instance
        """
        resource = Resource.objects.create(
            name=data['name'],
            type=data['type'],
            unit=data['unit'],
            created_by=actor,
        )
        return resource

    @staticmethod
    def attach_resource_to_task(task_id, data, actor):
        """
        Attach a resource to a task with a quantity (FR-RM-02).

        WHO CAN DO THIS: Team leader or active member for the idea.

        Args:
            task_id: UUID of the task
            data: Dict with resource (UUID), quantity
            actor: The User attaching the resource

        Returns:
            The created TaskResource instance

        Raises:
            PermissionDenied: If actor is not a team member
            ValidationError: If resource is already attached to this task
        """
        task = get_object_or_404(
            Task.objects.select_related('phase__plan__idea'),
            id=task_id,
        )

        idea = task.phase.plan.idea

        # RBAC: Must be a team member or leader
        if not TaskService._is_member_for_idea(actor, idea):
            raise PermissionDenied(
                'Only team members can attach resources to tasks.'
            )

        resource = get_object_or_404(Resource, id=data['resource'])

        # Check for duplicate attachment
        existing = TaskResource.objects.filter(
            task=task,
            resource=resource,
        ).exists()

        if existing:
            raise ValidationError(
                f'Resource "{resource.name}" is already attached to this task.'
            )

        task_resource = TaskResource.objects.create(
            task=task,
            resource=resource,
            quantity=data['quantity'],
        )

        return task_resource

    @staticmethod
    def list_resources():
        """
        List all available resources.

        No RBAC restriction — any authenticated user can browse resources.

        Returns:
            QuerySet of all Resource instances
        """
        return Resource.objects.all()

