"""
Idea URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/
(the prefix is added in config/urls.py).

Endpoints:
    POST   /api/v1/ideas              → IdeaListCreateView.post
    GET    /api/v1/ideas              → IdeaListCreateView.get
    GET    /api/v1/ideas/{id}         → IdeaDetailView.get
    PATCH  /api/v1/ideas/{id}         → IdeaDetailView.patch
    DELETE /api/v1/ideas/{id}         → IdeaDetailView.delete
    POST   /api/v1/ideas/{id}/endorse → IdeaEndorseView.post
    POST   /api/v1/ideas/{id}/feedback → IdeaFeedbackView.post (Mentor only)
    GET    /api/v1/ideas/{id}/feedback → IdeaFeedbackView.get
    GET    /api/v1/tags               → TagListCreateView.get
    POST   /api/v1/tags               → TagListCreateView.post
"""

from django.urls import path

from . import views

app_name = 'ideas'

urlpatterns = [
    # Idea list and create
    path('ideas', views.IdeaListCreateView.as_view(), name='idea-list-create'),

    # Idea detail, update, delete
    path('ideas/<uuid:idea_id>', views.IdeaDetailView.as_view(), name='idea-detail'),

    # Endorse an idea
    path('ideas/<uuid:idea_id>/endorse', views.IdeaEndorseView.as_view(), name='idea-endorse'),

    # Mentor feedback on an idea
    path('ideas/<uuid:idea_id>/feedback', views.IdeaFeedbackView.as_view(), name='idea-feedback'),

    # Tags
    path('tags', views.TagListCreateView.as_view(), name='tag-list-create'),
]

