"""
Idea Views — HTTP Layer for Idea Operations.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request (get data, user, URL params)
- Call the service layer (all business logic lives there)
- Format the response using the spec's envelope format

ENDPOINTS:
    POST   /api/v1/ideas              → Create a new idea
    GET    /api/v1/ideas              → List/search ideas (with filters)
    GET    /api/v1/ideas/{id}         → Get idea detail
    PATCH  /api/v1/ideas/{id}         → Update idea (or submit/retract)
    DELETE /api/v1/ideas/{id}         → Delete idea (BR-6)
    POST   /api/v1/ideas/{id}/endorse → Endorse an idea

RBAC (from spec):
    - Submit Idea: Author ✓, Leader ✓
    - Edit Own Idea: Author ✓, Admin ✓
    - View Public Idea: Everyone ✓
    - Endorse Idea: Author ✓, Leader ✓
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Tag
from .serializers import (
    FeedbackCreateSerializer,
    FeedbackSerializer,
    IdeaCreateSerializer,
    IdeaDetailSerializer,
    IdeaListSerializer,
    IdeaUpdateSerializer,
    TagSerializer,
)
from .services import FeedbackService, IdeaService


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """
    Helper to format ALL responses in the spec's envelope format.

    Every API response looks like:
    {
        "status": "success" | "error",
        "data": {...} | null,
        "errors": [...] | null,
        "meta": {...} | null
    }
    """
    return Response(
        {
            'status': 'success' if errors is None else 'error',
            'data': data,
            'errors': errors,
            'meta': meta,
        },
        status=http_status,
    )


def format_serializer_errors(serializer_errors):
    """
    Convert DRF's error format to the spec's error format.
    DRF: {"field": ["error1"]}  →  Spec: [{"field": "field", "message": "error1"}]
    """
    errors = []
    for field, messages in serializer_errors.items():
        for message in messages:
            errors.append({'field': field, 'message': str(message)})
    return errors


class IdeaListCreateView(APIView):
    """
    POST /api/v1/ideas — Create a new idea
    GET  /api/v1/ideas — List/search ideas with filters

    Authentication required for both endpoints.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Create a new idea.

        The authenticated user automatically becomes the author.
        Ideas always start in Draft status.

        Request body:
        {
            "title": "My Idea",
            "description": "Detailed description...",
            "visibility": "Public",        // optional, defaults to Public
            "tag_ids": ["uuid1", "uuid2"]   // optional
        }
        """
        serializer = IdeaCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        idea = IdeaService.create_idea(
            data=serializer.validated_data,
            author=request.user,
        )

        return envelope(
            data=IdeaDetailSerializer(idea).data,
            http_status=status.HTTP_201_CREATED,
        )

    def get(self, request):
        """
        List ideas with optional filters.

        Query parameters:
        - status: Draft, Submitted, UnderReview, Active, Completed, Archived
        - visibility: Public, Institution, Private
        - tag: filter by tag name (partial match)
        - search: full-text search on title + description
        - ordering: created_at, -created_at, endorsements, -endorsements
        - page: page number (default: 1)
        - page_size: items per page (default: 20)

        Example: GET /api/v1/ideas?status=Active&tag=AI&ordering=endorsements
        """
        # Extract filter params from query string
        filters = {
            'status': request.query_params.get('status'),
            'visibility': request.query_params.get('visibility'),
            'tag': request.query_params.get('tag'),
            'search': request.query_params.get('search'),
            'author_id': request.query_params.get('author_id'),
            'ordering': request.query_params.get('ordering', '-created_at'),
        }

        ideas = IdeaService.list_ideas(filters)

        # Simple pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 20))
        total = ideas.count()
        start = (page - 1) * page_size
        end = start + page_size
        paginated_ideas = ideas[start:end]

        return envelope(
            data=IdeaListSerializer(paginated_ideas, many=True).data,
            meta={
                'page': page,
                'page_size': page_size,
                'total': total,
            },
        )


class IdeaDetailView(APIView):
    """
    GET    /api/v1/ideas/{id} — Get full idea details
    PATCH  /api/v1/ideas/{id} — Update idea or perform state transition
    DELETE /api/v1/ideas/{id} — Delete idea (BR-6)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, idea_id):
        """Get full details of a single idea."""
        idea = IdeaService.get_idea(idea_id)
        return envelope(data=IdeaDetailSerializer(idea).data)

    def patch(self, request, idea_id):
        """
        Update an idea or perform a state transition.

        For field updates:
        {
            "title": "Updated Title",
            "description": "Updated description"
        }

        For state transitions:
        {"action": "submit"}   — Draft → Submitted
        {"action": "retract"}  — Submitted → Draft
        """
        serializer = IdeaUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        action = data.pop('action', None)

        # Handle state transitions
        if action == 'submit':
            idea = IdeaService.submit_idea(idea_id, request.user)
            return envelope(data=IdeaDetailSerializer(idea).data)

        if action == 'retract':
            idea = IdeaService.retract_idea(idea_id, request.user)
            return envelope(data=IdeaDetailSerializer(idea).data)

        # Handle field updates
        idea = IdeaService.update_idea(idea_id, data, request.user)
        return envelope(data=IdeaDetailSerializer(idea).data)

    def delete(self, request, idea_id):
        """
        Delete an idea (BR-6).

        Only the author or admin can delete, and only while in Draft state.
        """
        IdeaService.delete_idea(idea_id, request.user)
        return envelope(
            data={'message': 'Idea deleted successfully.'},
            http_status=status.HTTP_200_OK,
        )


class IdeaEndorseView(APIView):
    """
    POST /api/v1/ideas/{id}/endorse — Endorse an idea.

    One endorsement per user per idea.
    Cannot endorse your own idea.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, idea_id):
        """Endorse an idea."""
        IdeaService.endorse_idea(idea_id, request.user)

        # Return updated idea with new endorsement count
        idea = IdeaService.get_idea(idea_id)
        return envelope(
            data=IdeaDetailSerializer(idea).data,
            http_status=status.HTTP_201_CREATED,
        )


class TagListCreateView(APIView):
    """
    GET  /api/v1/tags — List all tags
    POST /api/v1/tags — Create a new tag (admin only)

    Tags are used to categorize ideas by domain.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all available tags."""
        tags = Tag.objects.all()
        return envelope(data=TagSerializer(tags, many=True).data)

    def post(self, request):
        """Create a new tag. Any authenticated user can create tags."""
        serializer = TagSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()
        return envelope(
            data=serializer.data,
            http_status=status.HTTP_201_CREATED,
        )


class IdeaFeedbackView(APIView):
    """
    POST /api/v1/ideas/{id}/feedback — Submit mentor feedback
    GET  /api/v1/ideas/{id}/feedback — List all feedback for an idea

    RBAC:
        POST: Mentor ✓ — everyone else ✗
        GET:  Any authenticated user ✓

    WHY one view for both?
    - They share the same URL path, just different HTTP methods
    - POST creates feedback, GET reads it
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, idea_id):
        """
        Submit feedback on an idea (Mentor only).

        Request body:
        {
            "content": "Great idea! Consider adding...",
            "rating": 4
        }
        """
        serializer = FeedbackCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        feedback = FeedbackService.createFeedback(
            ideaId=idea_id,
            dto=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=FeedbackSerializer(feedback).data,
            http_status=status.HTTP_201_CREATED,
        )

    def get(self, request, idea_id):
        """
        List all feedback for an idea.

        Any authenticated user can read feedback.
        Returns an array of feedback objects, newest first.
        """
        feedbacks = FeedbackService.getFeedbackForIdea(
            ideaId=idea_id,
            actor=request.user,
        )

        return envelope(
            data=FeedbackSerializer(feedbacks, many=True).data,
        )
