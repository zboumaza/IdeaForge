"""
Analytics Service Layer — Read-only aggregation queries.

THREE METHODS:

1. get_idea_analytics(ideaId, actor)
   - For idea authors
   - Returns: endorsements over time, team size, task completion rate,
     plan progress, open problems count

2. get_mentor_portfolio(actor)
   - For mentors only
   - Returns: list of ideas the mentor has reviewed, with stats for each

3. get_platform_analytics(actor)
   - For admins only
   - Returns: active/completed projects, completion rate, domain distribution,
     tasks per day, most active teams

All data is returned ready for charting: time-series data uses
{date, value} format, distributions use {label, count} format.
"""

from datetime import timedelta

from django.db.models import Count, F, Q
from django.db.models.functions import TruncWeek, TruncDay
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from ideas.models import Endorsement, Feedback, Idea
from plans.models import Plan
from problems.models import Problem
from tasks.models import Task
from teams.models import Membership, Team


class AnalyticsService:
    """
    Read-only analytics queries.

    No data is mutated — these are pure SELECT + GROUP BY queries
    that aggregate data from across the platform.
    """

    # ─────────────────────────────────────────────────────────
    # 1. IDEA-LEVEL ANALYTICS (FR-AR-01)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def get_idea_analytics(ideaId, actor):
        """
        Get analytics for a single idea.

        WHO CAN DO THIS: The idea author (FR-AR-01).

        Returns dict with:
        - total_endorsements: int
        - endorsement_history: [{date, value}] grouped by week
        - team_size: int (active members across all teams)
        - task_completion_rate: float (0-100)
        - plan_progress: float (0-100)
        - open_problems: int

        Args:
            ideaId: UUID of the idea
            actor: The authenticated User
        """
        idea = get_object_or_404(Idea, id=ideaId)

        # RBAC: Only the idea author or admin can see analytics
        if idea.author != actor and not actor.is_admin:
            raise PermissionDenied(
                'Only the idea author or an admin can view idea analytics.'
            )

        # --- 1. Endorsements ---
        total_endorsements = idea.endorsements.count()

        # Endorsement history: group by week for charting
        # TruncWeek groups dates by ISO week, Count counts per group
        endorsement_history = list(
            Endorsement.objects.filter(idea=idea)
            .annotate(week=TruncWeek('created_at'))
            .values('week')
            .annotate(value=Count('id'))
            .order_by('week')
        )
        # Format for frontend: [{date: "2026-04-28", value: 3}, ...]
        endorsement_history = [
            {'date': entry['week'].strftime('%Y-%m-%d'), 'value': entry['value']}
            for entry in endorsement_history
        ]

        # --- 2. Team size ---
        # Count ALL active members across ALL teams for this idea
        team_size = Membership.objects.filter(
            team__idea=idea,
            status=Membership.Status.ACTIVE,
        ).count()

        # --- 3. Task completion rate ---
        # Get all tasks across all phases of all plans for this idea
        all_tasks = Task.objects.filter(
            phase__plan__idea=idea,
            parent_task__isnull=True,  # Only count parent tasks, not sub-tasks
        )
        total_tasks = all_tasks.count()
        done_tasks = all_tasks.filter(status=Task.Status.DONE).count()
        task_completion_rate = (
            round((done_tasks / total_tasks) * 100, 1)
            if total_tasks > 0
            else 0.0
        )

        # --- 4. Plan progress ---
        # Average progress across all plans for the idea
        # Progress = done tasks / total tasks per plan
        plans = Plan.objects.filter(idea=idea)
        if plans.exists():
            plan_done = Task.objects.filter(
                phase__plan__idea=idea, status=Task.Status.DONE
            ).count()
            plan_total = Task.objects.filter(phase__plan__idea=idea).count()
            plan_progress = (
                round((plan_done / plan_total) * 100, 1)
                if plan_total > 0
                else 0.0
            )
        else:
            plan_progress = 0.0

        # --- 5. Open problems ---
        open_problems = Problem.objects.filter(
            Q(task__phase__plan__idea=idea)
            | Q(phase__plan__idea=idea)
            | Q(plan__idea=idea),
            status__in=[Problem.Status.OPEN, Problem.Status.IN_PROGRESS],
        ).count()

        return {
            'idea_id': str(idea.id),
            'idea_title': idea.title,
            'total_endorsements': total_endorsements,
            'endorsement_history': endorsement_history,
            'team_size': team_size,
            'task_completion_rate': task_completion_rate,
            'plan_progress': plan_progress,
            'open_problems': open_problems,
        }

    # ─────────────────────────────────────────────────────────
    # 2. MENTOR PORTFOLIO (FR-AR-02)
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def get_mentor_portfolio(actor):
        """
        Get portfolio dashboard for a mentor.

        WHO CAN DO THIS: Users with role=Mentor (FR-AR-02).

        Returns a list of all ideas the mentor has given feedback on,
        with stats for each idea.

        Args:
            actor: The authenticated User (must be Mentor)
        """
        from accounts.models import User

        if actor.role != User.Role.MENTOR:
            raise PermissionDenied(
                'Only mentors can access the portfolio dashboard.'
            )

        # Get all unique ideas this mentor has given feedback on
        feedback_idea_ids = (
            Feedback.objects.filter(author=actor)
            .values_list('idea_id', flat=True)
            .distinct()
        )
        ideas = Idea.objects.filter(id__in=feedback_idea_ids)

        portfolio = []
        for idea in ideas:
            # Team size
            team_size = Membership.objects.filter(
                team__idea=idea,
                status=Membership.Status.ACTIVE,
            ).count()

            # Task completion rate
            all_tasks = Task.objects.filter(
                phase__plan__idea=idea,
                parent_task__isnull=True,
            )
            total_tasks = all_tasks.count()
            done_tasks = all_tasks.filter(status=Task.Status.DONE).count()
            task_completion_rate = (
                round((done_tasks / total_tasks) * 100, 1)
                if total_tasks > 0
                else 0.0
            )

            # Open problems
            open_problems = Problem.objects.filter(
                Q(task__phase__plan__idea=idea)
                | Q(phase__plan__idea=idea)
                | Q(plan__idea=idea),
                status__in=[Problem.Status.OPEN, Problem.Status.IN_PROGRESS],
            ).count()

            portfolio.append({
                'idea_id': str(idea.id),
                'title': idea.title,
                'status': idea.status,
                'team_size': team_size,
                'task_completion_rate': task_completion_rate,
                'open_problems': open_problems,
            })

        return portfolio

    # ─────────────────────────────────────────────────────────
    # 3. PLATFORM ANALYTICS (FR-AR-03) — Admin only
    # ─────────────────────────────────────────────────────────

    @staticmethod
    def get_platform_analytics(actor):
        """
        Get institution-wide platform analytics.

        WHO CAN DO THIS: Admins only (FR-AR-03).

        Returns dict with:
        - total_active_projects: ideas in Active status
        - total_completed_projects: ideas in Completed status
        - completion_rate: completed / (active + completed) as %
        - domain_distribution: [{label, count}] ideas per tag
        - tasks_per_day: [{date, value}] last 30 days
        - most_active_teams: [{team_name, idea_title, task_count}] top 10

        Args:
            actor: The authenticated User (must be admin)
        """
        if not actor.is_admin:
            raise PermissionDenied(
                'Only administrators can access platform analytics.'
            )

        # --- 1. Active and completed projects ---
        total_active = Idea.objects.filter(status=Idea.Status.ACTIVE).count()
        total_completed = Idea.objects.filter(status=Idea.Status.COMPLETED).count()
        denominator = total_active + total_completed
        completion_rate = (
            round((total_completed / denominator) * 100, 1)
            if denominator > 0
            else 0.0
        )

        # --- 2. Domain distribution ---
        # Count ideas per tag (domain tag)
        domain_distribution = list(
            Idea.objects.filter(
                status__in=[Idea.Status.ACTIVE, Idea.Status.COMPLETED,
                            Idea.Status.SUBMITTED, Idea.Status.UNDER_REVIEW]
            )
            .values(label=F('tags__name'))
            .annotate(count=Count('id', distinct=True))
            .exclude(label__isnull=True)
            .order_by('-count')
        )

        # --- 3. Tasks created per day (last 30 days) ---
        thirty_days_ago = timezone.now() - timedelta(days=30)
        tasks_per_day = list(
            Task.objects.filter(created_at__gte=thirty_days_ago)
            .annotate(day=TruncDay('created_at'))
            .values('day')
            .annotate(value=Count('id'))
            .order_by('day')
        )
        tasks_per_day = [
            {'date': entry['day'].strftime('%Y-%m-%d'), 'value': entry['value']}
            for entry in tasks_per_day
        ]

        # --- 4. Most active teams (by task count) ---
        most_active_teams = list(
            Team.objects.annotate(
                task_count=Count('idea__plans__phases__tasks')
            )
            .filter(task_count__gt=0)
            .order_by('-task_count')[:10]
            .values('name', 'idea__title', 'task_count')
        )
        most_active_teams = [
            {
                'team_name': t['name'],
                'idea_title': t['idea__title'],
                'task_count': t['task_count'],
            }
            for t in most_active_teams
        ]

        return {
            'total_active_projects': total_active,
            'total_completed_projects': total_completed,
            'completion_rate': completion_rate,
            'domain_distribution': domain_distribution,
            'tasks_per_day': tasks_per_day,
            'most_active_teams': most_active_teams,
        }
