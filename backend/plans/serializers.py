"""
Plan & Phase Serializers — Convert between Python objects and JSON.

SERIALIZERS IN THIS FILE:

1. PhaseDetailSerializer — Read serializer for phase data
2. PlanListSerializer — Lightweight serializer for listing plans
3. PlanDetailSerializer — Full detail serializer with nested phases + progress
4. PlanCreateSerializer — Validates input for creating a new plan
5. PlanUpdateSerializer — Validates input for updating a plan
6. PhaseCreateSerializer — Validates input for adding a phase
7. PhaseUpdateSerializer — Validates input for updating a phase

WHY SEPARATE SERIALIZERS?
- Create/Update serializers validate INPUT (what the client sends)
- Detail/List serializers format OUTPUT (what we send back)
- This separation keeps validation logic clean and explicit
"""

from rest_framework import serializers

from .models import Phase, Plan


class PhaseDetailSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for phases.
    Shows all phase data including status and dates.
    """

    class Meta:
        model = Phase
        fields = [
            'id', 'name', 'sequence_no',
            'start_date', 'end_date', 'status',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PlanListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing plans.
    Includes the idea title and a computed progress field.
    """
    idea_title = serializers.CharField(source='idea.title', read_only=True)
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = [
            'id', 'title', 'status', 'idea', 'idea_title',
            'start_date', 'end_date', 'progress',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'idea', 'created_at', 'updated_at']

    def get_progress(self, obj):
        """Compute progress percentage from tasks."""
        from .services import PlanService
        return PlanService.compute_progress(obj.id)


class PlanDetailSerializer(serializers.ModelSerializer):
    """
    Full detail serializer for a single plan.

    Includes:
    - Nested list of phases (ordered by sequence_no)
    - Computed progress percentage
    - Idea title for context
    """
    idea_title = serializers.CharField(source='idea.title', read_only=True)
    phases = PhaseDetailSerializer(many=True, read_only=True)
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = [
            'id', 'title', 'status', 'idea', 'idea_title',
            'start_date', 'end_date', 'progress', 'phases',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'idea', 'created_at', 'updated_at']

    def get_progress(self, obj):
        """Compute progress percentage from tasks."""
        from .services import PlanService
        return PlanService.compute_progress(obj.id)


class PlanCreateSerializer(serializers.Serializer):
    """
    Validates input for creating a new plan (POST /api/v1/ideas/{id}/plans).

    Required: title
    Optional: start_date, end_date

    WHY a plain Serializer instead of ModelSerializer?
    - The service layer handles creation (including BR-1 check)
    - We want clean validation separate from model logic
    """
    title = serializers.CharField(max_length=255)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)


class PlanUpdateSerializer(serializers.Serializer):
    """
    Validates input for updating a plan (PATCH /api/v1/plans/{id}).

    All fields optional (it's a PATCH, not PUT).
    """
    title = serializers.CharField(max_length=255, required=False)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=Plan.Status.choices,
        required=False,
    )


class PhaseCreateSerializer(serializers.Serializer):
    """
    Validates input for adding a phase (POST /api/v1/plans/{id}/phases).

    Required: name
    Optional: sequence_no (auto-calculated if omitted), start_date, end_date
    """
    name = serializers.CharField(max_length=255)
    sequence_no = serializers.IntegerField(required=False)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)


class PhaseUpdateSerializer(serializers.Serializer):
    """
    Validates input for updating a phase (PATCH /api/v1/phases/{id}).

    All fields optional (it's a PATCH).
    """
    name = serializers.CharField(max_length=255, required=False)
    sequence_no = serializers.IntegerField(required=False)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=Phase.Status.choices,
        required=False,
    )
