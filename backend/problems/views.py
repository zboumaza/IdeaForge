"""
Problem & Solution Views — HTTP Layer for Problem Operations.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request (get data, user, URL params)
- Call the service layer (all business logic lives there)
- Format the response using the spec's envelope format

ENDPOINTS:
    POST   /api/v1/problems                    → Report a problem (Leader/Member)
    GET    /api/v1/problems                    → List all problems
    GET    /api/v1/problems/{id}               → Get problem detail
    POST   /api/v1/problems/{id}/proposals     → Submit a solution proposal
    PATCH  /api/v1/proposals/{id}/accept       → Accept a proposal (Leader only)

RBAC (from spec):
    - Report Problem: Leader ✓, Member ✓
    - Accept Solution: Leader ✓
    - Post Proposal: Leader ✓, Member ✓, Mentor ✓
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    ProblemCreateSerializer,
    ProblemDetailSerializer,
    ProblemListSerializer,
    SolutionProposalCreateSerializer,
    SolutionProposalSerializer,
)
from .services import ProblemService


# ─────────────────────────────────────────────────────────────
# ENVELOPE HELPER
# ─────────────────────────────────────────────────────────────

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
# PROBLEM VIEWS
# ─────────────────────────────────────────────────────────────


class ProblemListCreateView(APIView):
    """
    POST /api/v1/problems — Report a new problem.
    GET  /api/v1/problems — List all problems.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Report a new problem.

        Request body:
        {
            "title": "Database connection timeout",
            "description": "PostgreSQL connections are timing out...",
            "type": "Technical",
            "severity": "High",
            "task": "uuid-of-task",        // optional, but at least one
            "phase": "uuid-of-phase",      // of task/phase/plan must
            "plan": "uuid-of-plan"         // be provided
        }
        """
        serializer = ProblemCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        
        # Determine contextId and context_type
        if data.get('task'):
            contextId = data.get('task')
            data['context_type'] = 'task'
        elif data.get('phase'):
            contextId = data.get('phase')
            data['context_type'] = 'phase'
        else:
            contextId = data.get('plan')
            data['context_type'] = 'plan'

        problem = ProblemService.reportProblem(
            contextId=contextId,
            dto=data,
            actor=request.user,
        )

        return envelope(
            data=ProblemDetailSerializer(problem).data,
            http_status=status.HTTP_201_CREATED,
        )

    def get(self, request):
        """
        List problems with optional filters.

        Query parameters (all optional):
          ?severity=Critical     Filter by severity (Low/Medium/High/Critical)
          ?status=Open           Filter by status (Open/InProgress/Resolved/Closed)
          ?type=Technical        Filter by type (Technical/Resource/Schedule/...)

        Examples:
          GET /api/v1/problems?severity=Critical
          GET /api/v1/problems?status=Open&type=Technical
        """
        problems = ProblemService.list_problems(
            severity=request.query_params.get('severity'),
            status=request.query_params.get('status'),
            problem_type=request.query_params.get('type'),
        )
        return envelope(
            data=ProblemListSerializer(problems, many=True).data,
            meta={'total': problems.count()},
        )


class ProblemDetailView(APIView):
    """
    GET /api/v1/problems/{id} — Get full problem detail with proposals.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, problem_id):
        """Get full details of a problem including all solution proposals."""
        problem = ProblemService.get_problem(problem_id)
        return envelope(data=ProblemDetailSerializer(problem).data)


class SolutionProposalCreateView(APIView):
    """
    POST /api/v1/problems/{id}/proposals — Submit a solution proposal.

    Any team member or mentor can submit a proposal (FR-PS-03).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, problem_id):
        """
        Submit a solution proposal for a problem.

        Request body:
        {
            "description": "We should increase the connection pool size..."
        }
        """
        serializer = SolutionProposalCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        proposal = ProblemService.proposeSolution(
            problemId=problem_id,
            dto=serializer.validated_data,
            actor=request.user,
        )

        return envelope(
            data=SolutionProposalSerializer(proposal).data,
            http_status=status.HTTP_201_CREATED,
        )


class SolutionProposalAcceptView(APIView):
    """
    PATCH /api/v1/proposals/{id}/accept — Accept a solution proposal.

    Only team leaders can accept proposals (RBAC).
    Accepting a proposal resolves the parent problem (FR-PS-04).
    The accepted proposal becomes immutable (BR-8).
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, proposal_id):
        """
        Accept a solution proposal.

        No request body needed — just PATCH to this URL.

        What happens:
        1. This proposal → Accepted + locked (BR-8)
        2. Other proposals for same problem → Rejected
        3. Parent problem → Resolved
        """
        proposal = ProblemService.acceptSolution(
            proposalId=proposal_id,
            actor=request.user,
        )

        return envelope(data=SolutionProposalSerializer(proposal).data)


class ProblemCloseView(APIView):
    """
    PATCH /api/v1/problems/{id}/close — Close a resolved problem.

    STATE MACHINE (SM-02): Resolved → Closed
    Only team leaders can do this — it signals that they have verified
    the accepted solution actually fixed the problem.

    RBAC: Leader only.
    BR-8: Once Closed, the problem is permanently immutable.
    """
    permission_classes = [IsAuthenticated]

    def patch(self, request, problem_id):
        """
        Close a resolved problem.

        No request body needed — just PATCH to this URL.

        State machine transition: Resolved → Closed.
        If the problem is not Resolved, returns 400 Bad Request.
        If the actor is not a Leader, returns 403 Forbidden.
        """
        problem = ProblemService.closeProblem(
            problem_id=problem_id,
            actor=request.user,
        )

        return envelope(data=ProblemDetailSerializer(problem).data)
