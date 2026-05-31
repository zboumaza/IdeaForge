"""
Register accounts models in Django Admin panel.

This lets you manage Users and Skills through Django's built-in
admin interface at http://localhost:8000/admin/
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Skill, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom admin panel configuration for our User model.

    We override BaseUserAdmin because our User model has different
    fields than Django's default User.
    """
    # Columns shown in the user list page
    list_display = ('username', 'email', 'is_admin', 'is_active', 'created_at')

    # Filters in the right sidebar
    list_filter = ('is_admin', 'is_active', 'created_at')

    # Fields shown when EDITING an existing user
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Profile', {'fields': ('bio', 'avatar_url', 'skills')}),
        ('Permissions', {'fields': ('is_active', 'is_admin', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )

    # Fields shown when CREATING a new user via admin
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'is_admin'),
        }),
    )

    # Read-only fields (can't be edited)
    readonly_fields = ('created_at', 'updated_at')

    # Fields to search by in the admin search bar
    search_fields = ('username', 'email')

    # Default ordering
    ordering = ('-created_at',)

    # ManyToMany fields use a horizontal filter widget
    filter_horizontal = ('skills', 'groups', 'user_permissions')


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    """Admin panel configuration for Skills."""
    list_display = ('name', 'domain')
    list_filter = ('domain',)
    search_fields = ('name', 'domain')
