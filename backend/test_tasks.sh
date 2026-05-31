#!/bin/bash
###############################################################################
# IdeaForge — Part 3: Task Module Test Script
#
# Uses the same patterns as test_plans.sh (which works).
###############################################################################

BASE="http://localhost:8000/api/v1"
TS=$(date +%s)

echo "============================================"
echo "  PART 3: TASK MODULE TESTS"
echo "============================================"
echo ""

# ── STEP 1: Register two users ──
echo ">>> Step 1: Register author and member"
curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"ta${TS}\",\"email\":\"ta${TS}@test.com\",\"password\":\"TestPass123!\",\"password_confirm\":\"TestPass123!\"}" > /dev/null
echo "  Author registered: ta${TS}"

curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"tm${TS}\",\"email\":\"tm${TS}@test.com\",\"password\":\"TestPass123!\",\"password_confirm\":\"TestPass123!\"}" > /dev/null
echo "  Member registered: tm${TS}"
echo ""

# ── STEP 2: Login both users ──
echo ">>> Step 2: Login both users"
LOGIN1=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"ta${TS}\",\"password\":\"TestPass123!\"}")
TOKEN1=$(echo "$LOGIN1" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Author token: ${TOKEN1:0:20}..."

LOGIN2=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"tm${TS}\",\"password\":\"TestPass123!\"}")
TOKEN2=$(echo "$LOGIN2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
MEMBER_ID=$(echo "$LOGIN2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['user']['id'])")
echo "  Member token: ${TOKEN2:0:20}..."
echo "  Member ID: $MEMBER_ID"
echo ""

# ── STEP 3: Create idea ──
echo ">>> Step 3: Create idea"
IDEA_R=$(curl -s -X POST "$BASE/ideas" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"title\":\"Task Test ${TS}\",\"description\":\"Testing task module\"}")
IDEA_ID=$(echo "$IDEA_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Idea ID: $IDEA_ID"
echo ""

# ── STEP 4: Endorse the idea (BR-1) ──
echo ">>> Step 4: Endorse idea"
curl -s -X POST "$BASE/ideas/$IDEA_ID/endorse" \
  -H "Authorization: Bearer $TOKEN2" > /dev/null
echo "  Endorsed ✓"
echo ""

# ── STEP 5: Create team + add member ──
echo ">>> Step 5: Create team and add member"
TEAM_R=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/teams" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"name\":\"Dev Team ${TS}\",\"description\":\"Test team\"}")
TEAM_ID=$(echo "$TEAM_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Team ID: $TEAM_ID"

JOIN_R=$(curl -s -X POST "$BASE/teams/$TEAM_ID/join-requests" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"message":"I want to join"}')
JOIN_ID=$(echo "$JOIN_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

curl -s -X PATCH "$BASE/join-requests/$JOIN_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"action":"approve"}' > /dev/null
echo "  Member joined and approved ✓"
echo ""

# ── STEP 6: Create plan + phase ──
echo ">>> Step 6: Create plan and phase"
PLAN_R=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/plans" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"title":"Dev Plan","start_date":"2026-05-01","end_date":"2026-08-01"}')
PLAN_ID=$(echo "$PLAN_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Plan ID: $PLAN_ID"

PHASE_R=$(curl -s -X POST "$BASE/plans/$PLAN_ID/phases" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"name":"Development Phase","start_date":"2026-05-01","end_date":"2026-06-30"}')
PHASE_ID=$(echo "$PHASE_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Phase ID: $PHASE_ID"
echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 7: Create Tasks (Leader only)"
echo "============================================"

echo ""
echo ">>> 7a: Create Task 1 (Leader) — expect SUCCESS"
T1=$(curl -s -X POST "$BASE/phases/$PHASE_ID/tasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"title":"Implement Login API","description":"Build JWT auth","type":"Development","priority":"High","estimated_effort":"8.00","due_date":"2026-06-01"}')
echo "$T1" | python3 -m json.tool
T1_ID=$(echo "$T1" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Task1 ID: $T1_ID"

echo ""
echo ">>> 7b: Create Task 2 (for blocking test)"
T2=$(curl -s -X POST "$BASE/phases/$PHASE_ID/tasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"title":"Design DB Schema","description":"Design PostgreSQL schema","type":"Design","priority":"Critical","estimated_effort":"4.00","due_date":"2026-05-20"}')
T2_ID=$(echo "$T2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Task2 ID: $T2_ID"

echo ""
echo ">>> 7c: Create task as Member — expect FAIL (403 — Leader only)"
curl -s -X POST "$BASE/phases/$PHASE_ID/tasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"title":"Unauthorized Task"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 8: Get Task Detail"
echo "============================================"
echo ""
curl -s "$BASE/tasks/$T1_ID" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 9: Update Task Fields"
echo "============================================"
echo ""
curl -s -X PATCH "$BASE/tasks/$T1_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"priority":"Critical","estimated_effort":"12.00"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 10: Assign Task (Leader only)"
echo "============================================"

echo ""
echo ">>> 10a: Assign member (Leader) — expect SUCCESS"
curl -s -X PATCH "$BASE/tasks/$T1_ID/assign" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"assignees\":[\"$MEMBER_ID\"]}" | python3 -m json.tool

echo ""
echo ">>> 10b: Assign as Member — expect FAIL (403)"
curl -s -X PATCH "$BASE/tasks/$T1_ID/assign" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d "{\"assignees\":[\"$MEMBER_ID\"]}" | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 11: Status Transitions (SM-01)"
echo "============================================"

echo ""
echo ">>> 11a: Backlog → InProgress — expect SUCCESS"
curl -s -X PATCH "$BASE/tasks/$T1_ID/status" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"status":"InProgress"}' | python3 -m json.tool

echo ""
echo ">>> 11b: InProgress → Done — expect FAIL (invalid transition)"
curl -s -X PATCH "$BASE/tasks/$T1_ID/status" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"status":"Done"}' | python3 -m json.tool

echo ""
echo ">>> 11c: InProgress → InReview — expect SUCCESS"
curl -s -X PATCH "$BASE/tasks/$T1_ID/status" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"status":"InReview"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 12: Task Links + BR-4"
echo "============================================"

echo ""
echo ">>> 12a: Create link — Task2 BLOCKS Task1"
curl -s -X POST "$BASE/tasks/$T2_ID/links" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"target_task\":\"$T1_ID\",\"link_type\":\"Blocks\"}" | python3 -m json.tool

echo ""
echo ">>> 12b: Mark Task1 Done — expect FAIL (BR-4: blocked by Task2)"
curl -s -X PATCH "$BASE/tasks/$T1_ID/status" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"status":"Done"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 13: Effort Logging"
echo "============================================"

echo ""
echo ">>> 13a: Log effort (assignee) — expect SUCCESS"
curl -s -X POST "$BASE/tasks/$T1_ID/effort-logs" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"date":"2026-05-10","hours":"3.50","notes":"Login endpoint work"}' | python3 -m json.tool

echo ""
echo ">>> 13b: Log more effort"
curl -s -X POST "$BASE/tasks/$T1_ID/effort-logs" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"date":"2026-05-11","hours":"4.00","notes":"Auth tests"}' | python3 -m json.tool

echo ""
echo ">>> 13c: Log effort (non-assignee) — expect FAIL (403)"
curl -s -X POST "$BASE/tasks/$T1_ID/effort-logs" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"date":"2026-05-12","hours":"2.00"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 14: Sub-Tasks"
echo "============================================"

echo ""
echo ">>> 14a: Create sub-task 1"
curl -s -X POST "$BASE/tasks/$T1_ID/subtasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"title":"Write unit tests for login"}' | python3 -m json.tool

echo ""
echo ">>> 14b: Create sub-task 2"
curl -s -X POST "$BASE/tasks/$T1_ID/subtasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"title":"Write integration tests"}' | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 15: Final Full Detail"
echo "============================================"
echo ""
echo ">>> Task 1 with all nested data:"
curl -s "$BASE/tasks/$T1_ID" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

echo ""
echo "============================================"
echo "  ✅ ALL TASK MODULE TESTS COMPLETE!"
echo "============================================"
