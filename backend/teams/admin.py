"""
Register Team models in Django Admin panel.

This allows administrators to manage Teams, Memberships,
and Join Requests via http://localhost:8000/admin/
"""

from django.contrib import admin

from .models import JoinRequest, Membership, Team


class MembershipInline(admin.TabularInline):
    """
    Show memberships inline on the Team detail page.
    Allows admins to quickly add/remove members from a team.
    """
    model = Membership
    extra = 0
    raw_id_fields = ('user',)


class JoinRequestInline(admin.TabularInline):
    """
    Show join requests inline on the Team detail page.
    """
    model = JoinRequest
    extra = 0
    raw_id_fields = ('user',)
    readonly_fields = ('requested_at',)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    """Admin panel configuration for Teams."""
    list_display = ('name', 'idea', 'is_open', 'active_member_count', 'created_at')
    list_filter = ('is_open', 'created_at')
    search_fields = ('name', 'idea__title')
    readonly_fields = ('created_at',)
    filter_horizontal = ('required_skills',)
    inlines = [MembershipInline, JoinRequestInline]

    def active_member_count(self, obj):
        return obj.active_member_count
    active_member_count.short_description = 'Active Members'


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    """Admin panel configuration for Memberships."""
    list_display = ('user', 'team', 'role', 'status', 'joined_at')
    list_filter = ('role', 'status', 'joined_at')
    search_fields = ('user__username', 'team__name')
    raw_id_fields = ('user', 'team')


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    """Admin panel configuration for Join Requests."""
    list_display = ('user', 'team', 'status', 'requested_at')
    list_filter = ('status', 'requested_at')
    search_fields = ('user__username', 'team__name')
    raw_id_fields = ('user', 'team')
