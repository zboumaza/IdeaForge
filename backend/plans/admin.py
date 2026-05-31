"""
Plan & Phase Admin Configuration.

Registers Plan and Phase models in Django's admin panel
for easy browsing and management.
"""

from django.contrib import admin

from .models import Phase, Plan


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """Admin interface for Plan model."""
    list_display = ['title', 'idea', 'status', 'start_date', 'end_date', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'idea__title']
    readonly_fields = ['id', 'created_at', 'updated_at']


@admin.register(Phase)
class PhaseAdmin(admin.ModelAdmin):
    """Admin interface for Phase model."""
    list_display = ['name', 'plan', 'sequence_no', 'status', 'start_date', 'end_date']
    list_filter = ['status']
    search_fields = ['name', 'plan__title']
    readonly_fields = ['id', 'created_at', 'updated_at']
