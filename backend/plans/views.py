"""
Plan & Phase Views — HTTP Layer for Plan Operations.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request (get data, user, URL params)
- Call the service layer (all business logic lives there)
- Format the response using the spec's envelope format

ENDPOINTS:
    POST   /api/v1/ideas/{id}/plans        → Create a plan (BR-1 enforced)
    GET    /api/v1/plans/{id}              → Get plan detail with phases
    PATCH  /api/v1/plans/{id}              → Update plan fields
    PATCH  /api/v1/plans/{id}/activate     → Activate plan (BR-2 enforced)
    POST   /api/v1/plans/{id}/phases       → Add a phase to a plan
    PATCH  /api/v1/phases/{id}             → Update a phase
    PATCH  /api/v1/phases/{id}/start       → Start a phase (BR-5 enforced)

RBAC (from spec):
    - Create Plan: Author ✓, Leader ✓
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    PhaseCreateSerializer,
    PhaseDetailSerializer,
    PhaseUpdateSerializer,
    PlanCreateSerializer,
    PlanDetailSerializer,
    PlanListSerializer,
    PlanUpdateSerializer,
)
from .services import PhaseService, PlanService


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


# ─────────────────────────────────────────────────────────────
# PLAN VIEWS
# ─────────────────────────────────────────────────────────────


class PlanCreateView(APIView):
    """
    POST /api/v1/ideas/{id}/plans — Create a plan for an idea.

    Enforces BR-1: idea must have ≥1 endorsement.
    Only the idea author or a team leader can create plans.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, idea_id):
        """
        Create a new plan for an idea.

        Request body:
        {
            "title": "Development Plan",
            "start_date": "2026-05-01",   // optional
            "end_date": "2026-08-01"      // optional
        }
        """
        serializer = PlanCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        plan = PlanService.create_plan(
            idea_id=idea_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=PlanDetailSerializer(plan).data,
            http_status=status.HTTP_201_CREATED,
        )


class PlanListView(APIView):
    """
    GET /api/v1/plans — List all plans.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plans = Plan.objects.select_related('idea').all()
        return envelope(data=PlanListSerializer(plans, many=True).data)

class PlanDetailView(APIView):
    """
    GET   /api/v1/plans/{id} — Get plan detail with phases and progress
    PATCH /api/v1/plans/{id} — Update plan fields (title, dates)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, plan_id):
        """Get full details of a plan including phases and progress."""
        plan = PlanService.get_plan(plan_id)
        return envelope(data=PlanDetailSerializer(plan).data)

    def patch(self, request, plan_id):
        """
        Update a plan's fields.

        Request body (all fields optional):
        {
            "title": "Updated Title",
            "start_date": "2026-06-01",
            "end_date": "2026-09-01"
        }
        """
        serializer = PlanUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        plan = PlanService.update_plan(
            plan_id=plan_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(data=PlanDetailSerializer(plan).data)


class PlanActivateView(APIView):
    """
    PATCH /api/v1/plans/{id}/activate — Activate a plan.

    Enforces BR-2: at least one team must have ≥2 active members.
    Only Draft plans can be activated.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, plan_id):
        """Activate a plan (Draft → Active)."""
        plan = PlanService.activate_plan(
            plan_id=plan_id,
            actor=request.user,
        )

        return envelope(data=PlanDetailSerializer(plan).data)


# ─────────────────────────────────────────────────────────────
# PHASE VIEWS
# ─────────────────────────────────────────────────────────────


class PhaseCreateView(APIView):
    """
    POST /api/v1/plans/{id}/phases — Add a phase to a plan.

    Phases are ordered by sequence_no. If not provided,
    sequence_no is auto-calculated as the next number.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, plan_id):
        """
        Add a new phase to a plan.

        Request body:
        {
            "name": "Research Phase",
            "sequence_no": 1,             // optional, auto-calculated
            "start_date": "2026-05-01",   // optional
            "end_date": "2026-06-01"      // optional
        }
        """
        serializer = PhaseCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        phase = PhaseService.add_phase(
            plan_id=plan_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=PhaseDetailSerializer(phase).data,
            http_status=status.HTTP_201_CREATED,
        )


class PhaseDetailView(APIView):
    """
    PATCH /api/v1/phases/{id} — Update a phase's fields.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, phase_id):
        """
        Update a phase's fields (name, dates, sequence_no).

        Request body (all fields optional):
        {
            "name": "Updated Phase Name",
            "start_date": "2026-06-01",
            "end_date": "2026-07-01"
        }
        """
        serializer = PhaseUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        phase = PhaseService.update_phase(
            phase_id=phase_id,
            data=serializer.validated_data,
            actor=request.user,
        )

        return envelope(data=PhaseDetailSerializer(phase).data)


class PhaseStartView(APIView):
    """
    PATCH /api/v1/phases/{id}/start — Start a phase.

    Enforces BR-5: preceding phase must be ≥80% complete.
    Only NotStarted phases can be started.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, phase_id):
        """Start a phase (NotStarted → InProgress)."""
        phase = PhaseService.start_phase(
            phase_id=phase_id,
            actor=request.user,
        )

        return envelope(data=PhaseDetailSerializer(phase).data)
