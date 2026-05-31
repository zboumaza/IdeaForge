#!/bin/bash
###############################################################################
# IdeaForge — Part 4: Resource Module Test Script
###############################################################################

BASE="http://localhost:8000/api/v1"
TS=$(date +%s)

echo "============================================"
echo "  PART 4: RESOURCE MODULE TESTS"
echo "============================================"
echo ""

# ── Setup: Register, login, create idea/team/plan/phase/task ──
echo ">>> Setup: Creating test data..."
curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"ra${TS}\",\"email\":\"ra${TS}@test.com\",\"password\":\"TestPass123!\",\"password_confirm\":\"TestPass123!\"}" > /dev/null

curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"rm${TS}\",\"email\":\"rm${TS}@test.com\",\"password\":\"TestPass123!\",\"password_confirm\":\"TestPass123!\"}" > /dev/null

LOGIN1=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"ra${TS}\",\"password\":\"TestPass123!\"}")
TOKEN1=$(echo "$LOGIN1" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")

LOGIN2=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"rm${TS}\",\"password\":\"TestPass123!\"}")
TOKEN2=$(echo "$LOGIN2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")

# Create idea + endorse + team + member
IDEA_R=$(curl -s -X POST "$BASE/ideas" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"title\":\"Resource Test ${TS}\",\"description\":\"Testing resources\"}")
IDEA_ID=$(echo "$IDEA_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

curl -s -X POST "$BASE/ideas/$IDEA_ID/endorse" \
  -H "Authorization: Bearer $TOKEN2" > /dev/null

TEAM_R=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/teams" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"name\":\"Res Team ${TS}\",\"description\":\"Test\"}")
TEAM_ID=$(echo "$TEAM_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

JOIN_R=$(curl -s -X POST "$BASE/teams/$TEAM_ID/join-requests" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"message":"Join"}')
JOIN_ID=$(echo "$JOIN_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
curl -s -X PATCH "$BASE/join-requests/$JOIN_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"action":"approve"}' > /dev/null

# Create plan + phase + task
PLAN_R=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/plans" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"title":"Res Plan","start_date":"2026-05-01","end_date":"2026-08-01"}')
PLAN_ID=$(echo "$PLAN_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

PHASE_R=$(curl -s -X POST "$BASE/plans/$PLAN_ID/phases" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"name":"Dev Phase","start_date":"2026-05-01","end_date":"2026-06-30"}')
PHASE_ID=$(echo "$PHASE_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

TASK_R=$(curl -s -X POST "$BASE/phases/$PHASE_ID/tasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"title":"Login API","type":"Development","priority":"High","estimated_effort":"8.00"}')
TASK_ID=$(echo "$TASK_R" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

echo "  Setup complete!"
echo "  Task ID: $TASK_ID"
echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 1: Create Resources (POST /resources)"
echo "============================================"

echo ""
echo ">>> 1a: Create Human resource"
R1=$(curl -s -X POST "$BASE/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"name":"Senior Developer","type":"Human","unit":"hours"}')
echo "$R1" | python3 -m json.tool
R1_ID=$(echo "$R1" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Resource 1 ID: $R1_ID"

echo ""
echo ">>> 1b: Create Equipment resource"
R2=$(curl -s -X POST "$BASE/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"name":"GPU Server","type":"Equipment","unit":"instances"}')
R2_ID=$(echo "$R2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Resource 2 ID: $R2_ID"

echo ""
echo ">>> 1c: Create Software resource"
R3=$(curl -s -X POST "$BASE/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"name":"Figma License","type":"Software","unit":"licenses"}')
R3_ID=$(echo "$R3" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Resource 3 ID: $R3_ID"

echo ""
echo ">>> 1d: Create Financial resource"
R4=$(curl -s -X POST "$BASE/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"name":"AWS Credits","type":"Financial","unit":"USD"}')
R4_ID=$(echo "$R4" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "  Resource 4 ID: $R4_ID"

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 2: List Resources (GET /resources/list)"
echo "============================================"
echo ""
curl -s "$BASE/resources/list" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 3: Attach Resources to Task"
echo "============================================"

echo ""
echo ">>> 3a: Attach Senior Developer × 2 hours"
curl -s -X POST "$BASE/tasks/$TASK_ID/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"resource\":\"$R1_ID\",\"quantity\":\"2.00\"}" | python3 -m json.tool

echo ""
echo ">>> 3b: Attach GPU Server × 1 instance"
curl -s -X POST "$BASE/tasks/$TASK_ID/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d "{\"resource\":\"$R2_ID\",\"quantity\":\"1.00\"}" | python3 -m json.tool

echo ""
echo ">>> 3c: Attach AWS Credits × 50 USD"
curl -s -X POST "$BASE/tasks/$TASK_ID/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"resource\":\"$R4_ID\",\"quantity\":\"50.00\"}" | python3 -m json.tool

echo ""
echo ">>> 3d: Attach same resource again — expect FAIL (duplicate)"
curl -s -X POST "$BASE/tasks/$TASK_ID/resources" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d "{\"resource\":\"$R1_ID\",\"quantity\":\"5.00\"}" | python3 -m json.tool

echo ""

# ═══════════════════════════════════════════════
echo "============================================"
echo "  TEST 4: Task Detail Shows Resources"
echo "============================================"
echo ""
curl -s "$BASE/tasks/$TASK_ID" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

echo ""
echo "============================================"
echo "  ✅ ALL RESOURCE MODULE TESTS COMPLETE!"
echo "============================================"
