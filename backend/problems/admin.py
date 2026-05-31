"""
Admin registration for Problem & Solution Management models.

Provides a convenient admin interface for browsing/debugging
Problems and SolutionProposals.
"""

from django.contrib import admin

from .models import Problem, SolutionProposal


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    """Admin view for Problems."""

    list_display = ('title', 'type', 'severity', 'status', 'reporter', 'reported_at')
    list_filter = ('type', 'severity', 'status')
    search_fields = ('title', 'description')
    readonly_fields = ('id', 'reported_at')
    raw_id_fields = ('reporter', 'task', 'phase', 'plan')


@admin.register(SolutionProposal)
class SolutionProposalAdmin(admin.ModelAdmin):
    """Admin view for Solution Proposals."""

    list_display = ('problem', 'proposer', 'status', 'is_locked', 'proposed_at')
    list_filter = ('status', 'is_locked')
    search_fields = ('description',)
    readonly_fields = ('id', 'proposed_at')
    raw_id_fields = ('problem', 'proposer')
