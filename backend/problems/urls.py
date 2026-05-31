"""
Problem & Solution URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

ENDPOINTS:
    POST   /api/v1/problems                    → ProblemListCreateView.post
    GET    /api/v1/problems                    → ProblemListCreateView.get
    GET    /api/v1/problems/{id}               → ProblemDetailView.get
    POST   /api/v1/problems/{id}/proposals     → SolutionProposalCreateView.post
    PATCH  /api/v1/proposals/{id}/accept       → SolutionProposalAcceptView.patch
    PATCH  /api/v1/problems/{id}/close         → ProblemCloseView.patch  [SM-02: Resolved→Closed]
"""

from django.urls import path

from . import views

app_name = 'problems'

urlpatterns = [
    # --- List problems / Report a new problem ---
    path(
        'problems',
        views.ProblemListCreateView.as_view(),
        name='problem-list',
    ),

    # --- Get problem detail ---
    path(
        'problems/<uuid:problem_id>',
        views.ProblemDetailView.as_view(),
        name='problem-detail',
    ),

    # --- Submit a solution proposal for a problem ---
    path(
        'problems/<uuid:problem_id>/proposals',
        views.SolutionProposalCreateView.as_view(),
        name='proposal-create',
    ),

    # --- Accept a solution proposal (Leader only) ---
    path(
        'proposals/<uuid:proposal_id>/accept',
        views.SolutionProposalAcceptView.as_view(),
        name='proposal-accept',
    ),

    # --- Close a resolved problem (Leader only) — SM-02: Resolved → Closed ---
    path(
        'problems/<uuid:problem_id>/close',
        views.ProblemCloseView.as_view(),
        name='problem-close',
    ),
]
