"""
Idea Serializers — Convert between Python objects and JSON.

SERIALIZERS IN THIS FILE:

1. TagSerializer — Simple read/write for tags
2. IdeaListSerializer — Lightweight serializer for listing ideas
   (includes endorsement count, author username, tag names)
3. IdeaDetailSerializer — Full detail serializer for single idea view
4. IdeaCreateSerializer — Validates input for creating a new idea
5. IdeaUpdateSerializer — Validates input for updating an existing idea
6. EndorsementSerializer — Read serializer for endorsement data

WHY SEPARATE LIST vs DETAIL SERIALIZERS?
- List: lightweight, fast — we don't need full description in a list
- Detail: complete data — used when viewing a single idea
- This improves API performance (less data transferred in list views)
"""

from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import Endorsement, Feedback, Idea, Tag


class TagSerializer(serializers.ModelSerializer):
    """
    Serializer for Tag model.
    Used for both reading tags and creating new ones.
    """

    class Meta:
        model = Tag
        fields = ['id', 'name']
        read_only_fields = ['id']


class EndorsementSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for endorsements.
    Shows who endorsed and when.
    """
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Endorsement
        fields = ['id', 'user', 'username', 'created_at']
        read_only_fields = ['id', 'user', 'username', 'created_at']


class IdeaListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing ideas (GET /api/v1/ideas).

    Includes computed fields:
    - author_username: so we don't need a nested user object
    - endorsement_count: how many endorsements
    - tags: list of tag objects
    """
    author_username = serializers.CharField(source='author.username', read_only=True)
    endorsement_count = serializers.SerializerMethodField()
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Idea
        fields = [
            'id', 'title', 'description', 'visibility', 'status',
            'author', 'author_username', 'endorsement_count',
            'tags', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'author', 'status', 'created_at', 'updated_at']

    def get_endorsement_count(self, obj):
        """
        Return the endorsement count.
        Uses prefetched data if available (avoids N+1 queries).
        """
        # If endorsements were prefetched, use len() to avoid extra query
        if hasattr(obj, '_prefetched_objects_cache') and 'endorsements' in obj._prefetched_objects_cache:
            return len(obj._prefetched_objects_cache['endorsements'])
        return obj.endorsements.count()


class IdeaDetailSerializer(serializers.ModelSerializer):
    """
    Full detail serializer for a single idea (GET /api/v1/ideas/{id}).

    Includes everything from the list serializer PLUS:
    - Full author object (not just username)
    - List of endorsements with user info
    """
    author = UserSerializer(read_only=True)
    endorsement_count = serializers.SerializerMethodField()
    endorsements = EndorsementSerializer(many=True, read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = Idea
        fields = [
            'id', 'title', 'description', 'visibility', 'status',
            'author', 'endorsement_count', 'endorsements',
            'tags', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'author', 'status', 'created_at', 'updated_at']

    def get_endorsement_count(self, obj):
        if hasattr(obj, '_prefetched_objects_cache') and 'endorsements' in obj._prefetched_objects_cache:
            return len(obj._prefetched_objects_cache['endorsements'])
        return obj.endorsements.count()


class IdeaCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a new idea (POST /api/v1/ideas).

    Required fields: title, description
    Optional fields: visibility, tag_ids

    WHY a plain Serializer instead of ModelSerializer?
    - We want to accept tag_ids (list of UUIDs) not tag objects
    - The service layer handles the actual creation
    - Keeps validation separate from model logic
    """
    title = serializers.CharField(max_length=255)
    description = serializers.CharField()
    visibility = serializers.ChoiceField(
        choices=Idea.Visibility.choices,
        default=Idea.Visibility.PUBLIC,
        required=False,
    )
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        default=[],
        help_text='List of tag UUIDs to attach to this idea',
    )


class IdeaUpdateSerializer(serializers.Serializer):
    """
    Validates input for updating an idea (PATCH /api/v1/ideas/{id}).

    All fields are optional (it's a PATCH, not a PUT).
    Also accepts an 'action' field for state transitions:
    - action='submit': move from Draft → Submitted
    - action='retract': move from Submitted → Draft
    """
    title = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False)
    visibility = serializers.ChoiceField(
        choices=Idea.Visibility.choices,
        required=False,
    )
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
    )
    action = serializers.ChoiceField(
        choices=['submit', 'retract'],
        required=False,
        help_text='State transition action: "submit" or "retract"',
    )


class FeedbackSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for mentor feedback responses.

    Includes the mentor's username so the frontend can display
    "Feedback by Dr. Smith" without a separate API call.
    """
    author_username = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = Feedback
        fields = [
            'id', 'author', 'author_username', 'idea',
            'content', 'rating', 'created_at',
        ]
        read_only_fields = [
            'id', 'author', 'author_username', 'idea', 'created_at',
        ]


class FeedbackCreateSerializer(serializers.Serializer):
    """
    Validates input for creating mentor feedback (POST /api/v1/ideas/{id}/feedback).

    Required fields: content, rating
    - content: the feedback text (no length limit)
    - rating: integer from 1 to 5

    The idea_id comes from the URL, not from the request body.
    The author is automatically set to the authenticated user.
    """
    content = serializers.CharField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
