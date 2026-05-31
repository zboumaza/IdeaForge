"""
Admin Console Service Layer — Business Logic for User Management.

ALL methods require is_admin=True on the actor.

FOUR METHODS:

1. list_users(filters, actor) — List all users with optional filters
2. activate_user(userId, actor) — Set is_active=True
3. deactivate_user(userId, actor) — Set is_active=False
4. change_user_role(userId, new_role, actor) — Change user's platform role
"""

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import User


class AdminService:
    """Handles all admin-only user management operations."""

    @staticmethod
    def _require_admin(actor):
        """
        Guard method — raises PermissionDenied if actor is not admin.

        WHY a shared method?
        Every admin endpoint needs this same check. Centralizing it
        avoids repeating the check in every method and ensures
        consistent error messages.
        """
        if not actor.is_admin:
            raise PermissionDenied(
                'Only administrators can perform this action.'
            )

    @staticmethod
    def list_users(filters=None, actor=None):
        """
        List all users with optional filters.

        WHO CAN DO THIS: Admin only.

        FILTERS (all optional):
        - role: filter by platform role (Student, Mentor, Admin)
        - is_active: filter by active status (true/false)
        - search: search by username or email (partial match)

        Args:
            filters: Dict of filter parameters
            actor: The authenticated User (must be admin)

        Returns:
            QuerySet of User instances
        """
        AdminService._require_admin(actor)

        filters = filters or {}
        queryset = User.objects.all()

        # Filter by role
        if filters.get('role'):
            queryset = queryset.filter(role=filters['role'])

        # Filter by active status
        if filters.get('is_active') is not None:
            is_active = filters['is_active']
            if isinstance(is_active, str):
                is_active = is_active.lower() == 'true'
            queryset = queryset.filter(is_active=is_active)

        # Search by username or email
        if filters.get('search'):
            from django.db.models import Q
            search = filters['search']
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
            )

        return queryset.order_by('-created_at')

    @staticmethod
    def activate_user(userId, actor):
        """
        Activate a user account (set is_active=True).

        WHO CAN DO THIS: Admin only.

        Args:
            userId: UUID of the user to activate
            actor: The authenticated User (must be admin)

        Returns:
            The updated User instance
        """
        AdminService._require_admin(actor)

        user = get_object_or_404(User, id=userId)

        if user.is_active:
            raise ValidationError('User is already active.')

        user.is_active = True
        user.save(update_fields=['is_active'])
        return user

    @staticmethod
    def deactivate_user(userId, actor):
        """
        Deactivate a user account (set is_active=False).

        WHO CAN DO THIS: Admin only.

        RULES:
        - Cannot deactivate yourself (prevent admin lockout)

        Args:
            userId: UUID of the user to deactivate
            actor: The authenticated User (must be admin)

        Returns:
            The updated User instance
        """
        AdminService._require_admin(actor)

        user = get_object_or_404(User, id=userId)

        # Safety: prevent self-deactivation
        if user.id == actor.id:
            raise ValidationError(
                'You cannot deactivate your own account.'
            )

        if not user.is_active:
            raise ValidationError('User is already deactivated.')

        user.is_active = False
        user.save(update_fields=['is_active'])
        return user

    @staticmethod
    def change_user_role(userId, new_role, actor):
        """
        Change a user's platform role.

        WHO CAN DO THIS: Admin only.

        VALID ROLES: Student, Mentor, Admin

        RULES:
        - Cannot change your own role (prevent privilege escalation issues)
        - new_role must be a valid choice

        Args:
            userId: UUID of the user
            new_role: The new role string (Student, Mentor, Admin)
            actor: The authenticated User (must be admin)

        Returns:
            The updated User instance
        """
        AdminService._require_admin(actor)

        user = get_object_or_404(User, id=userId)

        # Safety: prevent self-role-change
        if user.id == actor.id:
            raise ValidationError(
                'You cannot change your own role.'
            )

        # Validate role
        valid_roles = [choice[0] for choice in User.Role.choices]
        if new_role not in valid_roles:
            raise ValidationError(
                f'Invalid role "{new_role}". Valid roles: {", ".join(valid_roles)}'
            )

        user.role = new_role
        # Also sync is_admin flag with Admin role
        user.is_admin = (new_role == User.Role.ADMIN)
        user.save(update_fields=['role', 'is_admin'])
        return user
