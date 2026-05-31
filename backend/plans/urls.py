"""
Plan & Phase URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

Endpoints:
    POST   /api/v1/ideas/{id}/plans        → PlanCreateView.post
    GET    /api/v1/plans/{id}              → PlanDetailView.get
    PATCH  /api/v1/plans/{id}              → PlanDetailView.patch
    PATCH  /api/v1/plans/{id}/activate     → PlanActivateView.patch
    POST   /api/v1/plans/{id}/phases       → PhaseCreateView.post
    PATCH  /api/v1/phases/{id}             → PhaseDetailView.patch
    PATCH  /api/v1/phases/{id}/start       → PhaseStartView.patch
"""

from django.urls import path

from . import views

app_name = 'plans'

urlpatterns = [
    # --- Plan endpoints ---
    # Create a plan for an idea (BR-1 enforced)
    path(
        'ideas/<uuid:idea_id>/plans',
        views.PlanCreateView.as_view(),
        name='plan-create',
    ),

    # List all plans
    path(
        'plans',
        views.PlanListView.as_view(),
        name='plan-list',
    ),

    # Get plan detail / Update plan
    path(
        'plans/<uuid:plan_id>',
        views.PlanDetailView.as_view(),
        name='plan-detail',
    ),

    # Activate a plan (BR-2 enforced)
    path(
        'plans/<uuid:plan_id>/activate',
        views.PlanActivateView.as_view(),
        name='plan-activate',
    ),

    # --- Phase endpoints ---
    # Add phase to plan
    path(
        'plans/<uuid:plan_id>/phases',
        views.PhaseCreateView.as_view(),
        name='phase-create',
    ),

    # Update phase
    path(
        'phases/<uuid:phase_id>',
        views.PhaseDetailView.as_view(),
        name='phase-detail',
    ),

    # Start a phase (BR-5 enforced)
    path(
        'phases/<uuid:phase_id>/start',
        views.PhaseStartView.as_view(),
        name='phase-start',
    ),
]
