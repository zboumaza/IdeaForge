"""
Analytics URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

ENDPOINTS:
    GET /api/v1/analytics/ideas/{id}       → IdeaAnalyticsView (Author/Admin)
    GET /api/v1/analytics/mentor/portfolio  → MentorPortfolioView (Mentor)
    GET /api/v1/admin/analytics/platform    → PlatformAnalyticsView (Admin)
"""

from django.urls import path

from . import views

app_name = 'analytics'

urlpatterns = [
    # Idea-level analytics (for authors)
    path(
        'analytics/ideas/<uuid:idea_id>',
        views.IdeaAnalyticsView.as_view(),
        name='idea-analytics',
    ),

    # Mentor portfolio dashboard
    path(
        'analytics/mentor/portfolio',
        views.MentorPortfolioView.as_view(),
        name='mentor-portfolio',
    ),

    # Platform-wide analytics (admin only)
    path(
        'admin/analytics/platform',
        views.PlatformAnalyticsView.as_view(),
        name='platform-analytics',
    ),
]
