"""
Analytics Views — HTTP Layer for Analytics Endpoints.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request
- Call the service layer
- Format the response

ENDPOINTS:
    GET /api/v1/analytics/ideas/{id}       → Idea-level analytics (Author/Admin)
    GET /api/v1/analytics/mentor/portfolio  → Mentor portfolio dashboard
    GET /api/v1/admin/analytics/platform    → Platform-wide analytics (Admin only)

RBAC:
    - Idea analytics: Author ✓, Admin ✓
    - Mentor portfolio: Mentor ✓
    - Platform analytics: Admin ✓
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import AnalyticsService


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """
    Helper to format ALL responses in the spec's envelope format.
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


class IdeaAnalyticsView(APIView):
    """
    GET /api/v1/analytics/ideas/{id} — Idea-level analytics.

    Returns:
    - Total endorsements and endorsement history by week
    - Team size (active member count)
    - Task completion rate (%)
    - Plan progress (%)
    - Number of open problems

    RBAC: Idea author ✓, Admin ✓
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, idea_id):
        """Get analytics for a specific idea."""
        data = AnalyticsService.get_idea_analytics(
            ideaId=idea_id,
            actor=request.user,
        )
        return envelope(data=data)


class MentorPortfolioView(APIView):
    """
    GET /api/v1/analytics/mentor/portfolio — Mentor portfolio dashboard.

    Returns a list of all ideas the mentor has given feedback on,
    with stats for each: title, status, team size, task completion rate,
    open problems count.

    RBAC: Mentor ✓
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get portfolio dashboard for the authenticated mentor."""
        data = AnalyticsService.get_mentor_portfolio(actor=request.user)
        return envelope(data=data)


class PlatformAnalyticsView(APIView):
    """
    GET /api/v1/admin/analytics/platform — Platform-wide analytics.

    Returns:
    - Total active and completed projects
    - Completion rate (%)
    - Domain distribution (ideas per tag)
    - Tasks created per day (last 30 days)
    - Most active teams (top 10 by task count)

    RBAC: Admin ✓
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get platform-wide analytics (admin only)."""
        data = AnalyticsService.get_platform_analytics(actor=request.user)
        return envelope(data=data)
