"""
Task URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

ENDPOINTS:
    POST   /api/v1/phases/{id}/tasks        → TaskCreateView.post
    GET    /api/v1/tasks/{id}               → TaskDetailView.get
    PATCH  /api/v1/tasks/{id}               → TaskDetailView.patch
    PATCH  /api/v1/tasks/{id}/assign        → TaskAssignView.patch
    PATCH  /api/v1/tasks/{id}/status        → TaskStatusView.patch
    POST   /api/v1/tasks/{id}/effort-logs   → EffortLogCreateView.post
    POST   /api/v1/tasks/{id}/subtasks      → SubTaskCreateView.post
    POST   /api/v1/tasks/{id}/links         → TaskLinkCreateView.post
"""

from django.urls import path

from . import views

app_name = 'tasks'

urlpatterns = [
    # --- Create a task in a phase (Leader only) ---
    path(
        'phases/<uuid:phase_id>/tasks',
        views.TaskCreateView.as_view(),
        name='task-create',
    ),

    # --- Get task detail / Update task fields ---
    path(
        'tasks/<uuid:task_id>',
        views.TaskDetailView.as_view(),
        name='task-detail',
    ),

    # --- Assign users to a task (Leader only) ---
    path(
        'tasks/<uuid:task_id>/assign',
        views.TaskAssignView.as_view(),
        name='task-assign',
    ),

    # --- Update task status (SM-01 + BR-4) ---
    path(
        'tasks/<uuid:task_id>/status',
        views.TaskStatusView.as_view(),
        name='task-status',
    ),

    # --- Log effort on a task (assignee only) ---
    path(
        'tasks/<uuid:task_id>/effort-logs',
        views.EffortLogCreateView.as_view(),
        name='task-effort-log',
    ),

    # --- Create a sub-task (checklist item) ---
    path(
        'tasks/<uuid:task_id>/subtasks',
        views.SubTaskCreateView.as_view(),
        name='task-subtask',
    ),

    # --- Create a link between tasks ---
    path(
        'tasks/<uuid:task_id>/links',
        views.TaskLinkCreateView.as_view(),
        name='task-link',
    ),

    # --- Resource endpoints (Part 4) ---
    path(
        'resources',
        views.ResourceCreateView.as_view(),
        name='resource-create',
    ),
    path(
        'resources/list',
        views.ResourceListView.as_view(),
        name='resource-list',
    ),
    path(
        'tasks/<uuid:task_id>/resources',
        views.TaskResourceCreateView.as_view(),
        name='task-resource-create',
    ),
]
