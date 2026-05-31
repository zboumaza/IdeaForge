"""
Problem & Solution Proposal Serializers — Convert between Python objects and JSON.

SERIALIZERS IN THIS FILE:

INPUT (what the client sends):
    1. ProblemCreateSerializer — Validates input for reporting a problem
    2. SolutionProposalCreateSerializer — Validates input for proposing a solution

OUTPUT (what we send back):
    3. SolutionProposalSerializer — Read serializer for proposal data
    4. ProblemListSerializer — Lightweight serializer for listing problems
    5. ProblemDetailSerializer — Full detail serializer with nested proposals

WHY SEPARATE SERIALIZERS?
- Create serializers validate INPUT (what the client sends)
- Detail/List serializers format OUTPUT (what we send back)
- This separation keeps validation logic clean and explicit
"""

from rest_framework import serializers

from .models import Problem, SolutionProposal


# ─────────────────────────────────────────────────────────────
# OUTPUT SERIALIZERS (what we send back to the client)
# ─────────────────────────────────────────────────────────────


class SolutionProposalSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for solution proposal data.
    Includes the proposer's username for display.
    """
    proposer_username = serializers.CharField(
        source='proposer.username', read_only=True,
    )

    class Meta:
        model = SolutionProposal
        fields = [
            'id', 'problem', 'proposer', 'proposer_username',
            'description', 'status', 'is_locked', 'proposed_at',
        ]
        read_only_fields = [
            'id', 'problem', 'proposer', 'status',
            'is_locked', 'proposed_at',
        ]


class ProblemListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing problems.
    Used when displaying a list of problems for a task/phase/plan.
    Includes reporter username and proposal count for context.
    """
    reporter_username = serializers.CharField(
        source='reporter.username', read_only=True,
    )
    proposal_count = serializers.SerializerMethodField()

    class Meta:
        model = Problem
        fields = [
            'id', 'title', 'type', 'severity', 'status',
            'reporter', 'reporter_username',
            'task', 'phase', 'plan',
            'proposal_count', 'reported_at',
        ]
        read_only_fields = [
            'id', 'reporter', 'status', 'reported_at',
        ]

    def get_proposal_count(self, obj):
        """Count of solution proposals for this problem."""
        return obj.proposals.count()


class ProblemDetailSerializer(serializers.ModelSerializer):
    """
    Full detail serializer for a single problem.

    Includes:
    - Reporter username
    - Nested list of solution proposals (with proposer info)
    - Context info (task title, phase name, plan title)
    """
    reporter_username = serializers.CharField(
        source='reporter.username', read_only=True,
    )
    proposals = SolutionProposalSerializer(many=True, read_only=True)
    task_title = serializers.CharField(
        source='task.title', read_only=True, default=None,
    )
    phase_name = serializers.CharField(
        source='phase.name', read_only=True, default=None,
    )
    plan_title = serializers.CharField(
        source='plan.title', read_only=True, default=None,
    )

    class Meta:
        model = Problem
        fields = [
            'id', 'reporter', 'reporter_username',
            'task', 'task_title',
            'phase', 'phase_name',
            'plan', 'plan_title',
            'title', 'description', 'type', 'severity', 'status',
            'reported_at', 'proposals',
        ]
        read_only_fields = [
            'id', 'reporter', 'status', 'reported_at',
        ]


# ─────────────────────────────────────────────────────────────
# INPUT SERIALIZERS (what the client sends to us)
# ─────────────────────────────────────────────────────────────


class ProblemCreateSerializer(serializers.Serializer):
    """
    Validates input for reporting a new problem (POST /api/v1/problems).

    Required: title, description, type, severity
    Optional: task, phase, plan (but at least ONE must be provided)

    VALIDATION:
        At least one of task, phase, or plan must be set.
        This is the rule from the spec — a problem must be
        associated with at least one context entity.
    """
    title = serializers.CharField(max_length=255)
    description = serializers.CharField()
    type = serializers.ChoiceField(choices=Problem.ProblemType.choices)
    severity = serializers.ChoiceField(choices=Problem.Severity.choices)
    task = serializers.UUIDField(required=False, allow_null=True)
    phase = serializers.UUIDField(required=False, allow_null=True)
    plan = serializers.UUIDField(required=False, allow_null=True)

    def validate(self, data):
        """
        Cross-field validation: at least one of task, phase, or plan
        must be provided.

        This enforces the spec rule that a problem must always be
        associated with at least one context entity (task, phase, or plan).
        """
        task = data.get('task')
        phase = data.get('phase')
        plan = data.get('plan')

        if not any([task, phase, plan]):
            raise serializers.ValidationError(
                'At least one of task, phase, or plan must be provided.'
            )

        return data


class SolutionProposalCreateSerializer(serializers.Serializer):
    """
    Validates input for submitting a solution proposal
    (POST /api/v1/problems/{id}/proposals).

    Required: description
    That's it — the problem_id comes from the URL, and proposer
    comes from the authenticated user.
    """
    description = serializers.CharField()
