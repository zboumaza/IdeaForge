"""
Idea Service Layer — Business Logic for Idea Operations.

ARCHITECTURE RULE: All business logic lives HERE, not in views.
Views are thin: parse request → call service → return response.

BUSINESS RULES ENFORCED:
- BR-1: An idea needs ≥1 endorsement before a plan can be created
        (enforced here so the plans module can call this check)
- BR-6: Only the idea author or an admin may permanently delete an idea,
        and only while in Draft state
- FR-IM-03: Students can endorse an idea (one per user per idea)
- FR-IM-04: Author can update/retract only in Draft or Submitted state

STATE MACHINE:
    Draft → Submitted → UnderReview → Active → Completed → Archived
"""

from django.contrib.postgres.search import SearchVector
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import Endorsement, Idea, Tag


class IdeaService:
    """Handles all business logic related to ideas."""

    # --- States in which the author can still edit/retract ---
    EDITABLE_STATES = [Idea.Status.DRAFT, Idea.Status.SUBMITTED]

    @staticmethod
    def create_idea(data, author):
        """
        Create a new idea in Draft status.

        WHO CAN DO THIS: Any authenticated student (Author role).

        Args:
            data: Dict with title, description, visibility, and optional tag_ids
            author: The User creating the idea

        Returns:
            The created Idea instance
        """
        tag_ids = data.pop('tag_ids', [])

        idea = Idea.objects.create(
            author=author,
            title=data['title'],
            description=data['description'],
            visibility=data.get('visibility', Idea.Visibility.PUBLIC),
            status=Idea.Status.DRAFT,
        )

        # Attach tags if provided
        if tag_ids:
            tags = Tag.objects.filter(id__in=tag_ids)
            idea.tags.set(tags)

        # Update the search vector for full-text search
        IdeaService._update_search_vector(idea)

        return idea

    @staticmethod
    def update_idea(idea_id, data, actor):
        """
        Update an existing idea.

        RULES (FR-IM-04):
        - Only the author can update their own idea
        - Only allowed in Draft or Submitted state
        - Admins can also update any idea

        Args:
            idea_id: UUID of the idea to update
            data: Dict of fields to update
            actor: The User performing the update

        Returns:
            The updated Idea instance

        Raises:
            PermissionDenied: If actor is not the author/admin
            ValidationError: If idea is not in an editable state
        """
        idea = get_object_or_404(Idea, id=idea_id)

        # Permission check: only author or admin
        if idea.author != actor and not actor.is_admin:
            raise PermissionDenied('Only the idea author or an admin can update this idea.')

        # State check: only editable in Draft or Submitted
        if idea.status not in IdeaService.EDITABLE_STATES:
            raise ValidationError(
                f'Cannot update idea in "{idea.status}" state. '
                f'Only ideas in Draft or Submitted state can be edited.'
            )

        # Extract tag_ids before updating other fields
        tag_ids = data.pop('tag_ids', None)

        # Update allowed fields
        allowed_fields = ['title', 'description', 'visibility']
        for field in allowed_fields:
            if field in data:
                setattr(idea, field, data[field])
        idea.save()

        # Update tags if provided
        if tag_ids is not None:
            tags = Tag.objects.filter(id__in=tag_ids)
            idea.tags.set(tags)

        # Refresh search vector
        IdeaService._update_search_vector(idea)

        return idea

    @staticmethod
    def submit_idea(idea_id, actor):
        """
        Change idea status from Draft to Submitted.

        This is the first step in the lifecycle — the author is saying
        "I'm done drafting, please review this."

        Args:
            idea_id: UUID of the idea
            actor: The User performing the action

        Returns:
            The updated Idea instance

        Raises:
            PermissionDenied: If actor is not the author
            ValidationError: If idea is not in Draft state
        """
        idea = get_object_or_404(Idea, id=idea_id)

        if idea.author != actor:
            raise PermissionDenied('Only the idea author can submit their idea.')

        if idea.status != Idea.Status.DRAFT:
            raise ValidationError(
                f'Cannot submit idea in "{idea.status}" state. '
                f'Only Draft ideas can be submitted.'
            )

        idea.status = Idea.Status.SUBMITTED
        idea.save()
        return idea

    @staticmethod
    def retract_idea(idea_id, actor):
        """
        Move idea back to Draft from Submitted.

        This allows the author to "take back" a submitted idea to make changes.

        Args:
            idea_id: UUID of the idea
            actor: The User performing the action

        Returns:
            The updated Idea instance

        Raises:
            PermissionDenied: If actor is not the author
            ValidationError: If idea is not in Submitted state
        """
        idea = get_object_or_404(Idea, id=idea_id)

        if idea.author != actor:
            raise PermissionDenied('Only the idea author can retract their idea.')

        if idea.status != Idea.Status.SUBMITTED:
            raise ValidationError(
                f'Cannot retract idea in "{idea.status}" state. '
                f'Only Submitted ideas can be retracted.'
            )

        idea.status = Idea.Status.DRAFT
        idea.save()
        return idea

    @staticmethod
    def delete_idea(idea_id, actor):
        """
        Permanently delete an idea.

        BUSINESS RULE BR-6:
        - Only the idea author or an admin may permanently delete an idea
        - AND only while the idea is in Draft state

        Args:
            idea_id: UUID of the idea to delete
            actor: The User performing the deletion

        Raises:
            PermissionDenied: If actor is not the author/admin
            ValidationError: If idea is not in Draft state
        """
        idea = get_object_or_404(Idea, id=idea_id)

        # BR-6: Only author or admin
        if idea.author != actor and not actor.is_admin:
            raise PermissionDenied('Only the idea author or an admin can delete this idea.')

        # BR-6: Only in Draft state
        if idea.status != Idea.Status.DRAFT:
            raise ValidationError(
                f'Cannot delete idea in "{idea.status}" state. '
                f'Only Draft ideas can be deleted (BR-6).'
            )

        idea.delete()

    @staticmethod
    def endorse_idea(idea_id, actor):
        """
        Endorse an idea (FR-IM-03).

        RULES:
        - One endorsement per user per idea (enforced by unique_together)
        - Increments the public endorsement counter
        - An author cannot endorse their own idea

        Args:
            idea_id: UUID of the idea to endorse
            actor: The User endorsing the idea

        Returns:
            The created Endorsement instance

        Raises:
            ValidationError: If user already endorsed, or is the author
        """
        idea = get_object_or_404(Idea, id=idea_id)

        # Cannot endorse your own idea
        if idea.author == actor:
            raise ValidationError('You cannot endorse your own idea.')

        # Check for duplicate endorsement
        try:
            endorsement = Endorsement.objects.create(
                idea=idea,
                user=actor,
            )
            return endorsement
        except IntegrityError:
            raise ValidationError('You have already endorsed this idea.')

    @staticmethod
    def get_idea(idea_id):
        """
        Retrieve a single idea by ID.

        Returns:
            Idea instance with related author prefetched
        """
        return get_object_or_404(
            Idea.objects.select_related('author').prefetch_related('tags', 'endorsements'),
            id=idea_id,
        )

    @staticmethod
    def list_ideas(filters=None):
        """
        List ideas with optional filters (FR-IM-06).

        SUPPORTED FILTERS:
        - status: filter by lifecycle state
        - visibility: filter by visibility setting
        - tag: filter by tag name
        - search: full-text search on title + description
        - ordering: sort by endorsement count, date, etc.

        Args:
            filters: Dict of filter parameters from query string

        Returns:
            QuerySet of Idea instances
        """
        filters = filters or {}
        queryset = Idea.objects.select_related('author').prefetch_related(
            'tags', 'endorsements'
        )

        # Filter by status
        if filters.get('status'):
            queryset = queryset.filter(status=filters['status'])

        # Filter by visibility
        if filters.get('visibility'):
            queryset = queryset.filter(visibility=filters['visibility'])

        # Filter by tag name
        if filters.get('tag'):
            queryset = queryset.filter(tags__name__icontains=filters['tag'])

        # Filter by author
        if filters.get('author_id'):
            queryset = queryset.filter(author_id=filters['author_id'])

        # Full-text search using PostgreSQL's search vector
        if filters.get('search'):
            queryset = queryset.filter(
                search_vector=filters['search']
            )

        # Ordering
        ordering = filters.get('ordering', '-created_at')
        if ordering == 'endorsements':
            # Sort by endorsement count (most endorsed first)
            from django.db.models import Count
            queryset = queryset.annotate(
                endorse_count=Count('endorsements')
            ).order_by('-endorse_count')
        elif ordering == '-endorsements':
            from django.db.models import Count
            queryset = queryset.annotate(
                endorse_count=Count('endorsements')
            ).order_by('endorse_count')
        else:
            queryset = queryset.order_by(ordering)

        return queryset.distinct()

    @staticmethod
    def has_endorsements(idea_id):
        """
        Check if an idea has at least one endorsement (for BR-1).

        BR-1: An idea requires at least one endorsement before
        a plan can be created. The plans module will call this.

        Returns:
            True if the idea has ≥1 endorsement
        """
        return Endorsement.objects.filter(idea_id=idea_id).exists()

    @staticmethod
    def _update_search_vector(idea):
        """
        Update the search_vector field for full-text search.

        This combines the title (weight A = most important) and
        description (weight B = less important) into a single
        searchable vector.

        PostgreSQL's to_tsvector breaks text into searchable tokens.
        Weighting means title matches rank higher than description matches.
        """
        Idea.objects.filter(id=idea.id).update(
            search_vector=SearchVector('title', weight='A')
            + SearchVector('description', weight='B')
        )


class FeedbackService:
    """
    Business logic for Mentor Feedback on Ideas.

    RBAC (from spec):
        - Provide Feedback: Mentor ✓ — everyone else ✗

    This service checks:
    1. The actor has the Mentor role
    2. The idea is in a reviewable status (Submitted, UnderReview, Active)
    """

    # Statuses in which feedback is allowed
    REVIEWABLE_STATUSES = [
        Idea.Status.SUBMITTED,
        Idea.Status.UNDER_REVIEW,
        Idea.Status.ACTIVE,
    ]

    @staticmethod
    def createFeedback(ideaId, dto, actor):
        """
        Create feedback on an idea.

        WHO CAN DO THIS (RBAC): Mentor ✓ — everyone else ✗

        RULES:
        - Actor must have role=Mentor
        - Idea must be in Submitted, UnderReview, or Active status
        - A mentor CAN leave multiple feedbacks on the same idea

        Args:
            ideaId: UUID of the idea to review
            dto: Dict with 'content' (str) and 'rating' (int 1-5)
            actor: The User providing feedback

        Returns:
            The created Feedback instance

        Raises:
            PermissionDenied: If actor is not a Mentor
            ValidationError: If idea is not in a reviewable status
        """
        from accounts.models import User

        # RBAC: Only mentors can provide feedback
        if actor.role != User.Role.MENTOR:
            raise PermissionDenied(
                'Only users with the Mentor role can provide feedback on ideas.'
            )

        idea = get_object_or_404(Idea, id=ideaId)

        # Status check: idea must be reviewable
        if idea.status not in FeedbackService.REVIEWABLE_STATUSES:
            raise ValidationError(
                f'Cannot provide feedback on an idea in "{idea.status}" status. '
                f'Idea must be in Submitted, UnderReview, or Active status.'
            )

        from .models import Feedback
        feedback = Feedback.objects.create(
            author=actor,
            idea=idea,
            content=dto['content'],
            rating=dto['rating'],
        )
        return feedback

    @staticmethod
    def getFeedbackForIdea(ideaId, actor):
        """
        Get all feedback for an idea.

        WHO CAN DO THIS: Any authenticated user.

        Args:
            ideaId: UUID of the idea
            actor: The authenticated User (used for future visibility checks)

        Returns:
            QuerySet of Feedback instances, newest first
        """
        # Verify the idea exists (404 if not)
        get_object_or_404(Idea, id=ideaId)

        from .models import Feedback
        return Feedback.objects.filter(
            idea_id=ideaId
        ).select_related('author')
