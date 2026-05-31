"""
Admin Console Views — HTTP Layer for Admin User Management.

ARCHITECTURE RULE: Views are THIN.

ENDPOINTS:
    GET   /api/v1/admin/users                  → List all users (filterable)
    PATCH /api/v1/admin/users/{id}/activate     → Activate user
    PATCH /api/v1/admin/users/{id}/deactivate   → Deactivate user
    PATCH /api/v1/admin/users/{id}/role         → Change user role

RBAC: All endpoints require is_admin=True.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import UserSerializer

from .services import AdminService


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """Spec envelope format."""
    return Response(
        {
            'status': 'success' if errors is None else 'error',
            'data': data,
            'errors': errors,
            'meta': meta,
        },
        status=http_status,
    )


class AdminUserListView(APIView):
    """
    GET /api/v1/admin/users — List all users with optional filters.

    Query parameters (all optional):
        ?role=Mentor        Filter by role
        ?is_active=true     Filter by active status
        ?search=john        Search username or email
        ?page=1             Page number
        ?page_size=20       Items per page

    RBAC: Admin only.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all users with optional filters."""
        filters = {
            'role': request.query_params.get('role'),
            'is_active': request.query_params.get('is_active'),
            'search': request.query_params.get('search'),
        }

        users = AdminService.list_users(filters=filters, actor=request.user)

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        total = users.count()
        start = (page - 1) * page_size
        end = start + page_size
        paginated = users[start:end]

        return envelope(
            data=UserSerializer(paginated, many=True).data,
            meta={
                'page': page,
                'page_size': page_size,
                'total': total,
            },
        )


class AdminUserActivateView(APIView):
    """
    PATCH /api/v1/admin/users/{id}/activate — Activate a user.

    RBAC: Admin only.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        """Activate a user account."""
        user = AdminService.activate_user(userId=user_id, actor=request.user)
        return envelope(data=UserSerializer(user).data)


class AdminUserDeactivateView(APIView):
    """
    PATCH /api/v1/admin/users/{id}/deactivate — Deactivate a user.

    RBAC: Admin only.
    Cannot deactivate yourself.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        """Deactivate a user account."""
        user = AdminService.deactivate_user(userId=user_id, actor=request.user)
        return envelope(data=UserSerializer(user).data)


class AdminUserRoleView(APIView):
    """
    PATCH /api/v1/admin/users/{id}/role — Change a user's role.

    Request body:
    {
        "role": "Mentor"   // Student, Mentor, or Admin
    }

    RBAC: Admin only.
    Cannot change your own role.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        """Change a user's platform role."""
        new_role = request.data.get('role')
        if not new_role:
            return envelope(
                errors=[{'field': 'role', 'message': 'This field is required.'}],
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        user = AdminService.change_user_role(
            userId=user_id,
            new_role=new_role,
            actor=request.user,
        )
        return envelope(data=UserSerializer(user).data)
