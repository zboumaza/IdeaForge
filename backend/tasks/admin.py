"""
Task Admin Configuration.

Registers Task, SubTask, TaskLink, and EffortLog models
in Django's admin panel for easy browsing and management.
"""

from django.contrib import admin

from .models import EffortLog, Resource, SubTask, Task, TaskLink, TaskResource


class SubTaskInline(admin.TabularInline):
    """Show sub-tasks inline within the Task admin page."""
    model = SubTask
    extra = 0
    readonly_fields = ['id', 'created_at']


class EffortLogInline(admin.TabularInline):
    """Show effort logs inline within the Task admin page."""
    model = EffortLog
    extra = 0
    readonly_fields = ['id', 'created_at']


class TaskResourceInline(admin.TabularInline):
    """Show attached resources inline within the Task admin page."""
    model = TaskResource
    extra = 0
    readonly_fields = ['id', 'created_at']


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Admin interface for Task model."""
    list_display = [
        'title', 'phase', 'type', 'priority',
        'status', 'estimated_effort', 'actual_effort',
        'due_date', 'created_at',
    ]
    list_filter = ['status', 'type', 'priority', 'created_at']
    search_fields = ['title', 'description', 'phase__name']
    readonly_fields = ['id', 'actual_effort', 'created_at', 'updated_at']
    filter_horizontal = ['assignees']
    inlines = [SubTaskInline, EffortLogInline, TaskResourceInline]


@admin.register(SubTask)
class SubTaskAdmin(admin.ModelAdmin):
    """Admin interface for SubTask model."""
    list_display = ['title', 'task', 'is_done', 'created_at']
    list_filter = ['is_done']
    search_fields = ['title', 'task__title']
    readonly_fields = ['id', 'created_at']


@admin.register(TaskLink)
class TaskLinkAdmin(admin.ModelAdmin):
    """Admin interface for TaskLink model."""
    list_display = ['source_task', 'link_type', 'target_task', 'created_at']
    list_filter = ['link_type']
    search_fields = ['source_task__title', 'target_task__title']
    readonly_fields = ['id', 'created_at']


@admin.register(EffortLog)
class EffortLogAdmin(admin.ModelAdmin):
    """Admin interface for EffortLog model."""
    list_display = ['user', 'task', 'date', 'hours', 'created_at']
    list_filter = ['date']
    search_fields = ['user__username', 'task__title', 'notes']
    readonly_fields = ['id', 'created_at']


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    """Admin interface for Resource model."""
    list_display = ['name', 'type', 'unit', 'created_by', 'created_at']
    list_filter = ['type']
    search_fields = ['name', 'created_by__username']
    readonly_fields = ['id', 'created_at']


@admin.register(TaskResource)
class TaskResourceAdmin(admin.ModelAdmin):
    """Admin interface for TaskResource model."""
    list_display = ['task', 'resource', 'quantity', 'created_at']
    search_fields = ['task__title', 'resource__name']
    readonly_fields = ['id', 'created_at']
