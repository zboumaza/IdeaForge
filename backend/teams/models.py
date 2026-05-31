"""
IdeaForge Team & Membership Models.

THREE MODELS IN THIS FILE:

1. Team — A team associated with an idea
   - Created by the idea author (FR-TM-01)
   - Has required skills that members should have
   - Can be open (anyone can request to join) or closed

2. Membership — Association class linking Users to Teams
   - Tracks role: Leader (manages team) vs Member (executes tasks)
   - Tracks status: Active, Left (voluntarily), Removed (by leader)
   - A user + team combination must be unique (can't join same team twice)

3. JoinRequest — A student's request to join a team
   - Created when a student wants to join an open team (FR-TM-02)
   - Team leader approves or rejects
   - Status: Pending → Approved / Rejected

BUSINESS RULES:
- BR-2: A team must have ≥2 members (including leader) before its plan
         can be set Active
- BR-3: A student may be an active member of at most 3 teams simultaneously
"""

import uuid

from django.conf import settings
from django.db import models

from accounts.models import Skill


class Team(models.Model):
    """
    A team associated with an idea.

    WHO CAN CREATE: Only the idea author (FR-TM-01).
    An idea can have one or more teams.

    required_skills: What skills the team needs (used for skill-gap analysis).
    is_open: If True, students can request to join. If False, invitation only.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    idea = models.ForeignKey(
        'ideas.Idea',
        on_delete=models.CASCADE,
        related_name='teams',
        help_text='The idea this team is working on',
    )
    name = models.CharField(
        max_length=255,
        help_text='Name of the team',
    )
    description = models.TextField(
        blank=True,
        default='',
        help_text='Description of the team and its goals',
    )
    is_open = models.BooleanField(
        default=True,
        help_text='Whether students can request to join this team',
    )
    # ManyToMany with Skill — what skills the team requires
    required_skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name='required_by_teams',
        help_text='Skills this team needs (for skill-gap analysis)',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'teams'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} (for "{self.idea.title}")'

    @property
    def active_member_count(self):
        """Return the number of active members (including leader)."""
        return self.memberships.filter(status=Membership.Status.ACTIVE).count()


class Membership(models.Model):
    """
    Association class linking a User to a Team.

    WHY NOT just a ManyToMany field on Team?
    Because we need EXTRA DATA on the relationship:
    - role: Is this person a Leader or a Member?
    - status: Are they Active, or did they Leave/get Removed?
    - joined_at: When did they join?

    Django's ManyToMany can't store this extra data,
    so we create an explicit "through" model.

    CONSTRAINTS:
    - unique_together ensures a user can't have two memberships in the same team
    - BR-3 is enforced at the SERVICE level (max 3 active teams per student)
    """

    class Role(models.TextChoices):
        LEADER = 'Leader', 'Leader'
        MEMBER = 'Member', 'Member'

    class Status(models.TextChoices):
        ACTIVE = 'Active', 'Active'
        LEFT = 'Left', 'Left'
        REMOVED = 'Removed', 'Removed'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='memberships',
        help_text='The team this membership belongs to',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='memberships',
        help_text='The user who is a member',
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER,
        help_text='Leader manages the team; Member executes tasks',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        help_text='Current status of this membership',
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'memberships'
        # A user can only have ONE membership per team
        unique_together = ('team', 'user')
        ordering = ['-joined_at']

    def __str__(self):
        return f'{self.user.username} → {self.team.name} ({self.role})'


class JoinRequest(models.Model):
    """
    A student's request to join a team.

    FLOW:
    1. Student creates a JoinRequest (status = Pending)
    2. Team Leader sees the request
    3. Leader approves → Membership is created, request status = Approved
    4. Leader rejects → request status = Rejected, no membership created

    CONSTRAINTS:
    - unique_together on (team, user, status='Pending') is enforced
      at the service level to prevent duplicate pending requests
    """

    class Status(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        APPROVED = 'Approved', 'Approved'
        REJECTED = 'Rejected', 'Rejected'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='join_requests',
        help_text='The team the user wants to join',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='join_requests',
        help_text='The user requesting to join',
    )
    message = models.TextField(
        blank=True,
        default='',
        help_text='Optional message from the requester explaining why they want to join',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        help_text='Current status of this join request',
    )
    requested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'join_requests'
        ordering = ['-requested_at']

    def __str__(self):
        return f'{self.user.username} → {self.team.name} ({self.status})'
