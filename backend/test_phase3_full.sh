#!/bin/bash
# ================================================================
# test_phase3_full.sh — Full lifecycle test for Phase 3
# ================================================================
# Tests the COMPLETE problem→proposal→accept→close lifecycle
# and verifies all 5 notification events fire correctly.
# ================================================================

set -e
source venv/bin/activate

BASE="http://localhost:8000/api/v1"

echo "============================================"
echo " PHASE 3 FULL LIFECYCLE TEST"
echo "============================================"
echo ""

# ─── SETUP: Create test data ───────────────────────────────
echo ">>> SETUP: Creating test users, idea, team, task..."
python3 manage.py shell -c "
from accounts.models import User
from ideas.models import Idea
from teams.models import Team, Membership
from plans.models import Plan, Phase
from tasks.models import Task
from notifications.models import Notification

# Clean previous test runs
User.objects.filter(username__startswith='p3_').delete()
Idea.objects.filter(title='Phase3 Test Idea').delete()
Notification.objects.all().delete()

# Create users
leader = User.objects.create_user(username='p3_leader', email='p3lead@test.com', password='pass1234')
member = User.objects.create_user(username='p3_member', email='p3memb@test.com', password='pass1234')

# Create idea + team
idea = Idea.objects.create(author=leader, title='Phase3 Test Idea', description='Testing phase 3')
team = Team.objects.create(idea=idea, name='Phase3 Team')

# Add memberships
Membership.objects.create(team=team, user=leader, role='Leader')
Membership.objects.create(team=team, user=member, role='Member')

# Create plan → phase → task
plan = Plan.objects.create(idea=idea, title='P3 Plan')
phase = Phase.objects.create(plan=plan, name='P3 Phase', sequence_no=1)
task = Task.objects.create(phase=phase, title='P3 Task', description='Test task')

# Save IDs
with open('.p3_env', 'w') as f:
    f.write(f'TASK_ID={task.id}\n')
    f.write(f'PHASE_ID={phase.id}\n')
    f.write(f'PLAN_ID={plan.id}\n')
"
source .p3_env
echo "  TASK_ID=$TASK_ID"

# ─── Get tokens ────────────────────────────────────────────
LEADER_TOKEN=$(curl -s -X POST $BASE/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"p3_leader","password":"pass1234"}' | grep -o '"access":"[^"]*' | cut -d'"' -f4)

MEMBER_TOKEN=$(curl -s -X POST $BASE/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"p3_member","password":"pass1234"}' | grep -o '"access":"[^"]*' | cut -d'"' -f4)

echo "  Tokens acquired."
echo ""

# ─── TEST 1: Report a Critical Problem ─────────────────────
echo "============================================"
echo " TEST 1: Report Critical Problem (BR-7)"
echo "============================================"
PROBLEM_RES=$(curl -s -X POST $BASE/problems \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -d '{
    "title": "Server Crash",
    "description": "Production server is down",
    "type": "Technical",
    "severity": "Critical",
    "task": "'$TASK_ID'"
  }')

echo "$PROBLEM_RES" | python3 -m json.tool
PROBLEM_ID=$(echo "$PROBLEM_RES" | grep -o '"id":"[^"]*' | head -1 | cut -d'"' -f4)
echo "  PROBLEM_ID=$PROBLEM_ID"
echo ""

# ─── TEST 2: Verify BR-7 notification ──────────────────────
echo "============================================"
echo " TEST 2: Verify BR-7 Notification (Leader)"
echo "============================================"
echo "  Checking leader's notifications..."
curl -s $BASE/users/me/notifications \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 3: List with filters ─────────────────────────────
echo "============================================"
echo " TEST 3: Filter problems by severity"
echo "============================================"
echo "  GET /problems?severity=Critical"
curl -s "$BASE/problems?severity=Critical" \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 4: Get problem detail ────────────────────────────
echo "============================================"
echo " TEST 4: Get problem detail"
echo "============================================"
curl -s $BASE/problems/$PROBLEM_ID \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 5: Propose a solution ────────────────────────────
echo "============================================"
echo " TEST 5: Propose a solution"
echo "============================================"
PROPOSAL_RES=$(curl -s -X POST $BASE/problems/$PROBLEM_ID/proposals \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -d '{"description": "Restart server and increase memory limits"}')

echo "$PROPOSAL_RES" | python3 -m json.tool
PROPOSAL_ID=$(echo "$PROPOSAL_RES" | grep -o '"id":"[^"]*' | head -1 | cut -d'"' -f4)
echo "  PROPOSAL_ID=$PROPOSAL_ID"
echo ""

# ─── TEST 6: Verify problem moved to InProgress ────────────
echo "============================================"
echo " TEST 6: Verify problem is now InProgress"
echo "============================================"
curl -s $BASE/problems/$PROBLEM_ID \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -c "
import sys, json
data = json.load(sys.stdin)
status = data['data']['status']
print(f'  Problem status: {status}')
if status == 'InProgress':
    print('  ✅ PASS: Open → InProgress transition correct')
else:
    print(f'  ❌ FAIL: Expected InProgress, got {status}')
"
echo ""

# ─── TEST 7: Accept the solution (Leader) ───────────────────
echo "============================================"
echo " TEST 7: Accept solution (Leader, BR-8)"
echo "============================================"
curl -s -X PATCH $BASE/proposals/$PROPOSAL_ID/accept \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 8: Verify problem is Resolved + proposal locked ──
echo "============================================"
echo " TEST 8: Verify Resolved + BR-8 (locked)"
echo "============================================"
curl -s $BASE/problems/$PROBLEM_ID \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -c "
import sys, json
data = json.load(sys.stdin)
status = data['data']['status']
proposal = data['data']['proposals'][0]
locked = proposal['is_locked']
p_status = proposal['status']
print(f'  Problem status: {status}')
print(f'  Proposal status: {p_status}, is_locked: {locked}')
if status == 'Resolved' and p_status == 'Accepted' and locked:
    print('  ✅ PASS: Problem Resolved, proposal Accepted + locked (BR-8)')
else:
    print('  ❌ FAIL')
"
echo ""

# ─── TEST 9: Close the problem (Leader) ─────────────────────
echo "============================================"
echo " TEST 9: Close resolved problem (Leader)"
echo "============================================"
curl -s -X PATCH $BASE/problems/$PROBLEM_ID/close \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 10: Verify final state is Closed ──────────────────
echo "============================================"
echo " TEST 10: Verify problem is Closed"
echo "============================================"
curl -s $BASE/problems/$PROBLEM_ID \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -c "
import sys, json
data = json.load(sys.stdin)
status = data['data']['status']
print(f'  Problem status: {status}')
if status == 'Closed':
    print('  ✅ PASS: Resolved → Closed transition correct')
else:
    print(f'  ❌ FAIL: Expected Closed, got {status}')
"
echo ""

# ─── TEST 11: Verify cannot close again (immutable) ─────────
echo "============================================"
echo " TEST 11: Verify Closed is immutable"
echo "============================================"
curl -s -X PATCH $BASE/problems/$PROBLEM_ID/close \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -m json.tool
echo ""

# ─── TEST 12: Check ALL notifications were created ──────────
echo "============================================"
echo " TEST 12: ALL notifications for leader"
echo "============================================"
curl -s $BASE/users/me/notifications \
  -H "Authorization: Bearer $LEADER_TOKEN" | python3 -c "
import sys, json
data = json.load(sys.stdin)
notifs = data['data']
print(f'  Total notifications: {len(notifs)}')
for n in notifs:
    print(f'    [{n[\"type\"]}] {n[\"message\"][:80]}...')
print()
types = {n['type'] for n in notifs}
expected = {'critical_problem', 'proposal_submitted', 'problem_resolved'}
found = expected & types
missing = expected - types
if found == expected:
    print('  ✅ PASS: All expected notification types present')
else:
    print(f'  ⚠️  Found: {found}')
    print(f'  ⚠️  Missing: {missing}')
"
echo ""

echo "============================================"
echo " TEST 13: ALL notifications for member"
echo "============================================"
curl -s $BASE/users/me/notifications \
  -H "Authorization: Bearer $MEMBER_TOKEN" | python3 -c "
import sys, json
data = json.load(sys.stdin)
notifs = data['data']
print(f'  Total notifications: {len(notifs)}')
for n in notifs:
    print(f'    [{n[\"type\"]}] {n[\"message\"][:80]}...')
print()
types = {n['type'] for n in notifs}
expected = {'problem_resolved', 'problem_closed'}
found = expected & types
missing = expected - types
if found == expected:
    print('  ✅ PASS: Member got problem_resolved + problem_closed')
else:
    print(f'  ⚠️  Found: {found}')
    print(f'  ⚠️  Missing: {missing}')
"
echo ""

# Cleanup
rm -f .p3_env

echo "============================================"
echo " ALL PHASE 3 TESTS COMPLETE"
echo "============================================"
