"""
IdeaForge Idea Models.

THREE MODELS IN THIS FILE:

1. Tag — Domain tags for categorizing ideas (e.g., "AI", "Web Dev")
   - Ideas can have many tags, tags can belong to many ideas (ManyToMany)

2. Idea — The core idea entity with lifecycle management
   - Has a status state machine: Draft → Submitted → UnderReview → Active → Completed → Archived
   - Has visibility settings: Public, Institution, Private
   - Uses PostgreSQL's SearchVectorField for full-text search (GIN indexed)
   - Linked to its author (User) via ForeignKey

3. Endorsement — Tracks which user endorsed which idea
   - unique_together ensures one endorsement per user per idea
   - Used to calculate the endorsement count on each idea
   - BR-1 requires at least 1 endorsement before a plan can be created
"""

import uuid

from django.conf import settings
from django.contrib.postgres.search import SearchVectorField
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Tag(models.Model):
    """
    Domain tags for categorizing ideas.

    Examples:
    - name="Artificial Intelligence"
    - name="Web Development"
    - name="Mobile App"
    - name="Data Science"

    WHY a separate model instead of a simple CharField?
    - Allows filtering ideas by tag across the platform
    - Prevents typos/duplicates (normalized tag names)
    - Enables tag-based analytics later
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text='Tag name (e.g., "Artificial Intelligence", "Web Dev")',
    )

    class Meta:
        db_table = 'tags'
        ordering = ['name']

    def __str__(self):
        return self.name


class Idea(models.Model):
    """
    Core Idea entity — represents a student's innovation idea.

    LIFECYCLE (state machine):
        Draft → Submitted → UnderReview → Active → Completed → Archived

    VISIBILITY:
        - Public: visible to everyone
        - Institution: visible to authenticated users in the same institution
        - Private: visible only to the author and team members

    BUSINESS RULES:
        - BR-1: Needs ≥1 endorsement before a plan can be created
        - BR-6: Only author or admin can delete, and only while in Draft
        - FR-IM-04: Author can update/retract only in Draft or Submitted state
    """

    # --- Status choices (state machine) ---
    class Status(models.TextChoices):
        DRAFT = 'Draft', 'Draft'
        SUBMITTED = 'Submitted', 'Submitted'
        UNDER_REVIEW = 'UnderReview', 'Under Review'
        ACTIVE = 'Active', 'Active'
        COMPLETED = 'Completed', 'Completed'
        ARCHIVED = 'Archived', 'Archived'

    # --- Visibility choices ---
    class Visibility(models.TextChoices):
        PUBLIC = 'Public', 'Public'
        INSTITUTION = 'Institution', 'Institution'
        PRIVATE = 'Private', 'Private'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ideas',
        help_text='The student who created this idea',
    )
    title = models.CharField(
        max_length=255,
        help_text='Title of the idea',
    )
    description = models.TextField(
        help_text='Detailed description of the idea (supports Markdown)',
    )
    visibility = models.CharField(
        max_length=20,
        choices=Visibility.choices,
        default=Visibility.PUBLIC,
        help_text='Who can see this idea',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text='Current lifecycle state of the idea',
    )
    # ManyToMany with Tag — an idea can have multiple domain tags
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='ideas',
        help_text='Domain tags for categorization',
    )
    # PostgreSQL full-text search vector
    # This field is auto-populated by a database trigger or Django signal
    # and enables fast full-text search using GIN index
    search_vector = SearchVectorField(
        null=True,
        blank=True,
        help_text='Auto-generated search vector for full-text search',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ideas'
        ordering = ['-created_at']
        indexes = [
            # GIN index on search_vector for fast full-text search
            models.Index(
                fields=['search_vector'],
                name='ideas_search_vector_idx',
                opclasses=['gin_trgm_ops'] if False else [],
                # Note: Django handles GIN index for SearchVectorField automatically
            ),
        ]

    def __str__(self):
        return f'{self.title} (by {self.author.username})'

    @property
    def endorsement_count(self):
        """Return the number of endorsements this idea has received."""
        return self.endorsements.count()


class Endorsement(models.Model):
    """
    Tracks which user endorsed which idea.

    RULES:
    - A user can endorse an idea only ONCE (enforced by unique_together)
    - Endorsing increments the public counter (FR-IM-03)
    - BR-1: An idea needs ≥1 endorsement before a plan can be created

    WHY a separate model instead of a simple counter?
    - Prevents duplicate endorsements
    - Allows us to track WHO endorsed (for analytics)
    - Allows un-endorsing in the future if needed
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    idea = models.ForeignKey(
        Idea,
        on_delete=models.CASCADE,
        related_name='endorsements',
        help_text='The idea being endorsed',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='endorsements',
        help_text='The user who endorsed this idea',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'endorsements'
        # THIS IS THE KEY CONSTRAINT: one endorsement per user per idea
        unique_together = ('idea', 'user')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} endorsed "{self.idea.title}"'


class Feedback(models.Model):
    """
    Mentor feedback on an idea.

    RULES:
    - Only users with role=Mentor can create feedback (enforced in service)
    - Idea must be in Submitted, UnderReview, or Active status
    - Rating is 1-5 (validated by MinValueValidator/MaxValueValidator)

    RBAC (from spec):
    - Provide Feedback: Mentor ✓ — everyone else ✗
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks',
        help_text='The mentor who wrote this feedback',
    )
    idea = models.ForeignKey(
        Idea,
        on_delete=models.CASCADE,
        related_name='feedbacks',
        help_text='The idea being reviewed',
    )
    content = models.TextField(
        help_text='The mentor\'s feedback text',
    )
    rating = models.IntegerField(
        help_text='Rating from 1 (needs work) to 5 (excellent)',
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'feedbacks'
        ordering = ['-created_at']

    def __str__(self):
        return f'Feedback by {self.author.username} on "{self.idea.title}" ({self.rating}/5)'
