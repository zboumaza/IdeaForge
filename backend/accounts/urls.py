"""
Account URL Configuration.

Maps URL paths to views. All paths are relative to /api/v1/auth/
(the prefix is added in config/urls.py).

Endpoints:
    POST /api/v1/auth/register  → RegisterView
    POST /api/v1/auth/login     → LoginView
    POST /api/v1/auth/refresh   → RefreshTokenView
    POST /api/v1/auth/logout    → LogoutView
    GET  /api/v1/auth/me        → MeView (get profile)
    PATCH /api/v1/auth/me       → MeView (update profile)
"""

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('register', views.RegisterView.as_view(), name='register'),
    path('login', views.LoginView.as_view(), name='login'),
    path('refresh', views.RefreshTokenView.as_view(), name='refresh'),
    path('logout', views.LogoutView.as_view(), name='logout'),
    path('me', views.MeView.as_view(), name='me'),
]
