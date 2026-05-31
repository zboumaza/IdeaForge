#!/bin/bash
# ================================================================
# test_phase4_part2.sh — Verification for Phase 4 Part 2
#                        Analytics Endpoints
# ================================================================

set -e
BASE="http://localhost:8000/api/v1"
PASS=0
FAIL=0

check() {
    local desc="$1" condition="$2"
    if eval "$condition"; then
        echo "  ✅ PASS: $desc"
        PASS=$((PASS+1))
    else
        echo "  ❌ FAIL: $desc"
        FAIL=$((FAIL+1))
    fi
}

echo "========================================"
echo "SETUP: Creating users, idea, team, plan, tasks"
echo "========================================"

source venv/bin/activate
python3 manage.py shell -c "
from accounts.models import User
from ideas.models import Idea, Endorsement, Feedback, Tag
from teams.models import Team, Membership
from plans.models import Plan, Phase
from tasks.models import Task
from problems.models import Problem

# Clean up previous test data
User.objects.filter(username__startswith='ana_').delete()

# Create users
author = User.objects.create_user(username='ana_author', email='ana_author@test.com', password='password123')
mentor = User.objects.create_user(username='ana_mentor', email='ana_mentor@test.com', password='password123')
mentor.role = 'Mentor'
mentor.save()
admin = User.objects.create_user(username='ana_admin', email='ana_admin@test.com', password='password123')
admin.is_admin = True
admin.role = 'Admin'
admin.save()
member = User.objects.create_user(username='ana_member', email='ana_member@test.com', password='password123')

# Create tag
tag, _ = Tag.objects.get_or_create(name='AI')

# Create idea (Active status for analytics)
idea = Idea.objects.create(
    author=author, title='Analytics Test Idea',
    description='Testing analytics', status='Active'
)
idea.tags.add(tag)

# Create endorsements
Endorsement.objects.create(idea=idea, user=mentor)
Endorsement.objects.create(idea=idea, user=member)

# Create team + members
team = Team.objects.create(idea=idea, name='Analytics Team')
Membership.objects.create(team=team, user=author, role='Leader')
Membership.objects.create(team=team, user=member, role='Member')

# Create plan + phase + tasks
plan = Plan.objects.create(idea=idea, title='Analytics Plan', status='Active')
phase = Phase.objects.create(plan=plan, name='Phase 1', sequence_no=1)
Task.objects.create(phase=phase, title='Task 1', status='Done')
Task.objects.create(phase=phase, title='Task 2', status='Done')
Task.objects.create(phase=phase, title='Task 3', status='InProgress')
Task.objects.create(phase=phase, title='Task 4', status='Backlog')

# Create problem
Problem.objects.create(
    reporter=member, task=Task.objects.filter(phase=phase).first(),
    title='Test Problem', description='A test problem',
    type='Technical', severity='High', status='Open'
)

# Mentor gives feedback (for portfolio test)
Feedback.objects.create(author=mentor, idea=idea, content='Great work!', rating=4)

print(f'Setup complete. Idea ID: {idea.id}')
print(f'Author: {author.id}')
print(f'Mentor: {mentor.id}')
print(f'Admin: {admin.id}')
" 2>&1 | tail -5

echo ""
echo "========================================"
echo "STEP 1: Get tokens"
echo "========================================"

AUTHOR_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"ana_author","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Author token: ${AUTHOR_TOKEN:0:20}..."

MENTOR_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"ana_mentor","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Mentor token: ${MENTOR_TOKEN:0:20}..."

ADMIN_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"ana_admin","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Admin token: ${ADMIN_TOKEN:0:20}..."

MEMBER_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"ana_member","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Member token: ${MEMBER_TOKEN:0:20}..."

# Get idea ID
IDEA_ID=$(curl -s -X GET "$BASE/ideas?status=Active" \
  -H "Authorization: Bearer $AUTHOR_TOKEN" | python3 -c "
import sys,json
ideas = json.load(sys.stdin)['data']
for i in ideas:
    if i['title'] == 'Analytics Test Idea':
        print(i['id'])
        break
")
echo "  Idea ID: $IDEA_ID"

echo ""
echo "========================================"
echo "TEST 1: Idea-level analytics (Author)"
echo "========================================"

IDEA_ANA=$(curl -s -X GET "$BASE/analytics/ideas/$IDEA_ID" \
  -H "Authorization: Bearer $AUTHOR_TOKEN")
ANA_STATUS=$(echo "$IDEA_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
ENDORSEMENTS=$(echo "$IDEA_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['total_endorsements'])")
TEAM_SIZE=$(echo "$IDEA_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['team_size'])")
COMPLETION=$(echo "$IDEA_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['task_completion_rate'])")
OPEN_PROBS=$(echo "$IDEA_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['open_problems'])")

echo "  Total endorsements: $ENDORSEMENTS"
echo "  Team size: $TEAM_SIZE"
echo "  Task completion rate: $COMPLETION%"
echo "  Open problems: $OPEN_PROBS"
check "Analytics returns success" "[ '$ANA_STATUS' = 'success' ]"
check "Endorsements = 2" "[ '$ENDORSEMENTS' = '2' ]"
check "Team size = 2" "[ '$TEAM_SIZE' = '2' ]"
check "Task completion = 50.0%" "[ '$COMPLETION' = '50.0' ]"
check "Open problems = 1" "[ '$OPEN_PROBS' = '1' ]"

echo ""
echo "========================================"
echo "TEST 2: RBAC — Member cannot see idea analytics"
echo "========================================"

MEMBER_ANA=$(curl -s -X GET "$BASE/analytics/ideas/$IDEA_ID" \
  -H "Authorization: Bearer $MEMBER_TOKEN")
MEMBER_ANA_STATUS=$(echo "$MEMBER_ANA" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Member denied idea analytics" "[ '$MEMBER_ANA_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 3: Mentor portfolio"
echo "========================================"

PORTFOLIO=$(curl -s -X GET "$BASE/analytics/mentor/portfolio" \
  -H "Authorization: Bearer $MENTOR_TOKEN")
PORT_STATUS=$(echo "$PORTFOLIO" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
PORT_COUNT=$(echo "$PORTFOLIO" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['data']))")
PORT_TITLE=$(echo "$PORTFOLIO" | python3 -c "import sys,json; print(json.load(sys.stdin)['data'][0]['title'])")

echo "  Status: $PORT_STATUS"
echo "  Ideas in portfolio: $PORT_COUNT"
echo "  First idea title: $PORT_TITLE"
check "Portfolio returns success" "[ '$PORT_STATUS' = 'success' ]"
check "Portfolio has 1 idea" "[ '$PORT_COUNT' = '1' ]"
check "Correct idea in portfolio" "[ '$PORT_TITLE' = 'Analytics Test Idea' ]"

echo ""
echo "========================================"
echo "TEST 4: RBAC — Student cannot see mentor portfolio"
echo "========================================"

STUDENT_PORT=$(curl -s -X GET "$BASE/analytics/mentor/portfolio" \
  -H "Authorization: Bearer $AUTHOR_TOKEN")
STUDENT_PORT_STATUS=$(echo "$STUDENT_PORT" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Student denied mentor portfolio" "[ '$STUDENT_PORT_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 5: Platform analytics (Admin)"
echo "========================================"

PLATFORM=$(curl -s -X GET "$BASE/admin/analytics/platform" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
PLAT_STATUS=$(echo "$PLATFORM" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
ACTIVE_PROJ=$(echo "$PLATFORM" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['total_active_projects'])")

echo "  Status: $PLAT_STATUS"
echo "  Active projects: $ACTIVE_PROJ"
echo "  Full response:"
echo "$PLATFORM" | python3 -m json.tool 2>/dev/null | head -20
check "Platform analytics returns success" "[ '$PLAT_STATUS' = 'success' ]"
check "At least 1 active project" "[ '$ACTIVE_PROJ' -ge 1 ]"

echo ""
echo "========================================"
echo "TEST 6: RBAC — Non-admin cannot see platform analytics"
echo "========================================"

NONADMIN_PLAT=$(curl -s -X GET "$BASE/admin/analytics/platform" \
  -H "Authorization: Bearer $AUTHOR_TOKEN")
NONADMIN_STATUS=$(echo "$NONADMIN_PLAT" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Non-admin denied platform analytics" "[ '$NONADMIN_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "RESULTS"
echo "========================================"
echo "  Passed: $PASS"
echo "  Failed: $FAIL"
if [ $FAIL -eq 0 ]; then
    echo "  🎉 ALL TESTS PASSED!"
else
    echo "  ⚠️  Some tests failed."
fi
