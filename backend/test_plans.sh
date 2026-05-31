#!/bin/bash
# ============================================================
# Part 1: Plan Module — Curl Test Script
#
# Tests all Plan and Phase endpoints with business rule enforcement.
# URLs have NO trailing slashes (matching our url patterns).
# ============================================================

BASE="http://localhost:8000/api/v1"

echo "============================================"
echo "  Part 1: Plan Module Tests"
echo "============================================"

# --- 1. Register user1 (idea author) ---
echo ""
echo ">>> Step 1: Register user1 (idea author)"
curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "planauthor2",
    "email": "planauthor2@test.com",
    "password": "TestPass123!",
    "password_confirm": "TestPass123!"
  }' | python3 -m json.tool

# --- 2. Login user1 ---
echo ""
echo ">>> Step 2: Login user1"
LOGIN1=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "planauthor2",
    "password": "TestPass123!"
  }')
echo "$LOGIN1" | python3 -m json.tool
TOKEN1=$(echo "$LOGIN1" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "TOKEN1: ${TOKEN1:0:30}..."

# --- 3. Create an idea ---
echo ""
echo ">>> Step 3: Create an idea"
IDEA_RESPONSE=$(curl -s -X POST "$BASE/ideas" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "title": "AI Study Assistant",
    "description": "An AI-powered study assistant for students"
  }')
echo "$IDEA_RESPONSE" | python3 -m json.tool
IDEA_ID=$(echo "$IDEA_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "IDEA_ID: $IDEA_ID"

# --- 4. Try to create plan WITHOUT endorsement (should FAIL — BR-1) ---
echo ""
echo ">>> Step 4: Create plan WITHOUT endorsement (should FAIL — BR-1)"
curl -s -X POST "$BASE/ideas/$IDEA_ID/plans" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "title": "Development Plan v1",
    "start_date": "2026-05-01",
    "end_date": "2026-08-01"
  }' | python3 -m json.tool

# --- 5. Register user2, login, and endorse ---
echo ""
echo ">>> Step 5: Register and login user2 (endorser)"
curl -s -X POST "$BASE/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "endorser2",
    "email": "endorser2@test.com",
    "password": "TestPass123!",
    "password_confirm": "TestPass123!"
  }' > /dev/null

LOGIN2=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "endorser2",
    "password": "TestPass123!"
  }')
TOKEN2=$(echo "$LOGIN2" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "TOKEN2: ${TOKEN2:0:30}..."

echo ""
echo ">>> Step 5b: Endorse the idea"
curl -s -X POST "$BASE/ideas/$IDEA_ID/endorse" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" | python3 -m json.tool

# --- 6. Create plan WITH endorsement (should SUCCEED) ---
echo ""
echo ">>> Step 6: Create plan WITH endorsement (should SUCCEED)"
PLAN_RESPONSE=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/plans" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "title": "Development Plan v1",
    "start_date": "2026-05-01",
    "end_date": "2026-08-01"
  }')
echo "$PLAN_RESPONSE" | python3 -m json.tool
PLAN_ID=$(echo "$PLAN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "PLAN_ID: $PLAN_ID"

# --- 7. Get plan detail ---
echo ""
echo ">>> Step 7: Get plan detail"
curl -s -X GET "$BASE/plans/$PLAN_ID" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

# --- 8. Create a team ---
echo ""
echo ">>> Step 8: Create a team for the idea"
TEAM_RESPONSE=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/teams" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "name": "Core Team",
    "description": "The main development team"
  }')
echo "$TEAM_RESPONSE" | python3 -m json.tool
TEAM_ID=$(echo "$TEAM_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "TEAM_ID: $TEAM_ID"

# --- 9. Try to activate plan with only 1 member (should FAIL — BR-2) ---
echo ""
echo ">>> Step 9: Activate plan with 1 member (should FAIL — BR-2)"
curl -s -X PATCH "$BASE/plans/$PLAN_ID/activate" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

# --- 10. Add second member to team ---
echo ""
echo ">>> Step 10: User2 requests to join team"
JOIN_RESPONSE=$(curl -s -X POST "$BASE/teams/$TEAM_ID/join-requests" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN2" \
  -d '{"message": "I want to help!"}')
echo "$JOIN_RESPONSE" | python3 -m json.tool
JOIN_ID=$(echo "$JOIN_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "JOIN_ID: $JOIN_ID"

echo ""
echo ">>> Step 10b: Author approves join request"
curl -s -X PATCH "$BASE/join-requests/$JOIN_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"action": "approve"}' | python3 -m json.tool

# --- 11. Activate plan with 2 members (should SUCCEED) ---
echo ""
echo ">>> Step 11: Activate plan with 2 members (should SUCCEED)"
curl -s -X PATCH "$BASE/plans/$PLAN_ID/activate" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

# --- 12. Add phases ---
echo ""
echo ">>> Step 12: Add Phase 1 (Research)"
PHASE1_RESPONSE=$(curl -s -X POST "$BASE/plans/$PLAN_ID/phases" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "name": "Research Phase",
    "start_date": "2026-05-01",
    "end_date": "2026-05-31"
  }')
echo "$PHASE1_RESPONSE" | python3 -m json.tool
PHASE1_ID=$(echo "$PHASE1_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "PHASE1_ID: $PHASE1_ID"

echo ""
echo ">>> Step 12b: Add Phase 2 (Design)"
PHASE2_RESPONSE=$(curl -s -X POST "$BASE/plans/$PLAN_ID/phases" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{
    "name": "Design Phase",
    "start_date": "2026-06-01",
    "end_date": "2026-06-30"
  }')
echo "$PHASE2_RESPONSE" | python3 -m json.tool
PHASE2_ID=$(echo "$PHASE2_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "PHASE2_ID: $PHASE2_ID"

# --- 13. Start Phase 1 (first phase, no restriction) ---
echo ""
echo ">>> Step 13: Start Phase 1 (first phase — should SUCCEED)"
curl -s -X PATCH "$BASE/phases/$PHASE1_ID/start" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

# --- 14. Try to start Phase 2 (BR-5) ---
echo ""
echo ">>> Step 14: Start Phase 2 (Phase 1 not 80% — should FAIL BR-5)"
curl -s -X PATCH "$BASE/phases/$PHASE2_ID/start" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

# --- 15. Get plan detail with phases ---
echo ""
echo ">>> Step 15: Get plan detail (shows phases)"
curl -s -X GET "$BASE/plans/$PLAN_ID" \
  -H "Authorization: Bearer $TOKEN1" | python3 -m json.tool

echo ""
echo "============================================"
echo "  All Plan Module Tests Complete!"
echo "============================================"
