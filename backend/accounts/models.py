"""
IdeaForge User and Skill models.

USER MODEL:
- Extends AbstractBaseUser + PermissionsMixin (gives us password hashing,
  JWT compatibility, and Django's permission system)
- Uses UUID as primary key (spec requirement — better for distributed systems
  and doesn't expose sequential IDs)
- All fields match the spec's `users` table exactly

SKILL MODEL:
- Represents a skill that users can declare they have
- Connected to User via ManyToMany (a user can have many skills,
  a skill can belong to many users)
- Will be used later by the Teams module for skill-gap analysis
"""

import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import CustomUserManager


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for IdeaForge.

    WHY AbstractBaseUser instead of AbstractUser?
    - AbstractUser comes with fields we don't need (first_name, last_name)
    - AbstractBaseUser gives us full control over exactly which fields exist
    - We add PermissionsMixin to get Django's permission/group system
      (needed for admin panel access)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Unique identifier for this user'
    )
    username = models.CharField(
        max_length=50,
        unique=True,
        help_text='Required. 50 characters or fewer.'
    )
    email = models.EmailField(
        max_length=255,
        unique=True,
        help_text='Required. Must be a valid email address.'
    )
    # password field is inherited from AbstractBaseUser (stored as password_hash)
    bio = models.TextField(
        blank=True,
        null=True,
        help_text='Optional biography/description'
    )
    avatar_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text='URL to the user\'s avatar image'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Whether this user account is active'
    )
    is_admin = models.BooleanField(
        default=False,
        help_text='Whether this user has administrator privileges'
    )
    # is_staff is required by Django's admin panel
    is_staff = models.BooleanField(
        default=False,
        help_text='Whether this user can access the admin panel'
    )

    # --- Platform role (RBAC) ---
    class Role(models.TextChoices):
        STUDENT = 'Student', 'Student'
        MENTOR = 'Mentor', 'Mentor'
        ADMIN = 'Admin', 'Admin'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text='Platform role for RBAC: Student, Mentor, or Admin'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ManyToMany relationship with Skill
    # A user can declare multiple skills; a skill can belong to many users
    skills = models.ManyToManyField(
        'Skill',
        blank=True,
        related_name='users',
        help_text='Skills this user has declared'
    )

    # Tell Django to use our custom manager
    objects = CustomUserManager()

    # USERNAME_FIELD: the field used to log in (must be unique)
    USERNAME_FIELD = 'username'
    # REQUIRED_FIELDS: fields prompted when creating superuser via CLI
    # (username is already required because it's USERNAME_FIELD)
    REQUIRED_FIELDS = ['email']

    class Meta:
        db_table = 'users'  # Match the spec's table name exactly
        ordering = ['-created_at']  # Newest users first

    def __str__(self):
        return self.username


class Skill(models.Model):
    """
    Represents a skill that users can declare and teams can require.

    Examples:
    - name="Python", domain="Programming"
    - name="UI Design", domain="Design"
    - name="Data Analysis", domain="Research"

    Used for:
    - User profiles (what skills they have)
    - Team requirements (what skills are needed)
    - Skill-gap analysis (what's missing from a team)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text='Name of the skill (e.g., Python, UI Design)'
    )
    domain = models.CharField(
        max_length=100,
        help_text='Domain/category of the skill (e.g., Programming, Design)'
    )

    class Meta:
        db_table = 'skills'
        ordering = ['domain', 'name']

    def __str__(self):
        return f'{self.name} ({self.domain})'
