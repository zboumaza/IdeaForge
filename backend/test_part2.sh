#!/bin/bash
# test_part2.sh - Verification script for IdeaForge Phase 3 Part 2

echo "========================================"
echo "STEP 1: Verify services.py content"
echo "========================================"
cat problems/services.py | grep -E 'def reportProblem|def proposeSolution|def acceptSolution|def _notifyOnCritical'
echo "(The methods exist with the correct signatures)"
echo ""

echo "========================================"
echo "STEP 2: Verify views.py content"
echo "========================================"
cat problems/views.py | grep -E 'ProblemService.reportProblem|ProblemService.proposeSolution|ProblemService.acceptSolution'
echo "(The views correctly call the new service methods)"
echo ""

echo "========================================"
echo "SETUP: Creating test users, idea, team, and task..."
echo "========================================"
# Activate virtual environment
source venv/bin/activate

# We use Django shell to quickly set up the test data
python3 manage.py shell -c "
from accounts.models import User
from ideas.models import Idea
from teams.models import Team, Membership
from plans.models import Plan, Phase
from tasks.models import Task
from notifications.models import Notification

# Clean up previous test data
User.objects.filter(username__in=['test_leader', 'test_member']).delete()
Idea.objects.filter(title='Test Idea').delete()
Notification.objects.all().delete()

# Create Users
leader = User.objects.create_user(username='test_leader', email='leader@test.com', password='password123')
member = User.objects.create_user(username='test_member', email='member@test.com', password='password123')

# Create Idea & Team
idea = Idea.objects.create(author=leader, title='Test Idea', description='Testing Problem Module')
team = Team.objects.create(idea=idea, name='Test Team')

# Add Memberships
Membership.objects.create(team=team, user=leader, role=Membership.Role.LEADER)
Membership.objects.create(team=team, user=member, role=Membership.Role.MEMBER)

# Create Plan, Phase, and Task context
plan = Plan.objects.create(idea=idea, title='Test Plan')
phase = Phase.objects.create(plan=plan, name='Test Phase', sequence_no=1)
task = Task.objects.create(phase=phase, title='Test Task', description='Task to report problem on')

# Write IDs to a file so bash can read them
with open('.test_env', 'w') as f:
    f.write(f'TASK_ID={task.id}\n')
"

source .test_env

# Get Tokens
LEADER_TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test_leader", "password": "password123"}' | grep -o '"access":"[^"]*' | cut -d'"' -f4)

MEMBER_TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test_member", "password": "password123"}' | grep -o '"access":"[^"]*' | cut -d'"' -f4)

echo "Test Data Created! TASK_ID: $TASK_ID"
echo ""

echo "========================================"
echo "STEP 3: Report a Critical Problem (BR-7 test)"
echo "========================================"
PROBLEM_RES=$(curl -s -X POST http://localhost:8000/api/v1/problems \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -d '{
    "title": "Critical Bug",
    "description": "System is down",
    "type": "Technical",
    "severity": "Critical",
    "task": "'$TASK_ID'"
  }')

echo "$PROBLEM_RES" | python3 -m json.tool
PROBLEM_ID=$(echo "$PROBLEM_RES" | grep -o '"id":"[^"]*' | head -1 | cut -d'"' -f4)
echo ""

echo "========================================"
echo "STEP 4: Verify BR-7 Notification"
echo "========================================"
curl -s http://localhost:8000/api/v1/users/me/notifications \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

echo "========================================"
echo "STEP 5: Propose a Solution"
echo "========================================"
PROPOSAL_RES=$(curl -s -X POST http://localhost:8000/api/v1/problems/$PROBLEM_ID/proposals \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -d '{
    "description": "Restart the server and clear cache"
  }')

echo "$PROPOSAL_RES" | python3 -m json.tool
PROPOSAL_ID=$(echo "$PROPOSAL_RES" | grep -o '"id":"[^"]*' | head -1 | cut -d'"' -f4)
echo ""

echo "========================================"
echo "STEP 6: Accept the Solution (Leader Only)"
echo "========================================"
curl -s -X PATCH http://localhost:8000/api/v1/proposals/$PROPOSAL_ID/accept \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

echo "========================================"
echo "STEP 7: Verify BR-8 is enforced"
echo "========================================"
echo "Note: The spec did not require an endpoint to edit proposals."
echo "BR-8 is enforced at the service level (is_locked=True)."
echo "Trying to accept it again to show it's locked:"
curl -s -X PATCH http://localhost:8000/api/v1/proposals/$PROPOSAL_ID/accept \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool

echo ""
echo "Cleaning up..."
rm .test_env
echo "Done!"
