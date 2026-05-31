#!/bin/bash
# ================================================================
# test_phase4_part1.sh — Verification for Phase 4 Part 1
#                        Mentor Feedback System
# ================================================================
# Tests:
# 1. Create a mentor user and a student user
# 2. Student creates an idea and submits it
# 3. RBAC: Student tries to post feedback → should be DENIED
# 4. Mentor posts feedback → should SUCCEED
# 5. GET feedback → should return the feedback
# 6. Idea in Draft status → mentor feedback should be DENIED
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
echo "SETUP: Creating test data via Django ORM"
echo "========================================"

source venv/bin/activate
python3 manage.py shell -c "
from accounts.models import User

# Clean up previous test data
User.objects.filter(username__in=['p4_student','p4_mentor']).delete()

# Create student user (role=Student is default)
student = User.objects.create_user(
    username='p4_student',
    email='p4_student@test.com',
    password='password123',
)
print(f'Student created: {student.id} role={student.role}')

# Create mentor user (role=Mentor)
mentor = User.objects.create_user(
    username='p4_mentor',
    email='p4_mentor@test.com',
    password='password123',
)
mentor.role = 'Mentor'
mentor.save()
print(f'Mentor created: {mentor.id} role={mentor.role}')
"

echo ""
echo "========================================"
echo "STEP 1: Get tokens for both users"
echo "========================================"

STUDENT_RES=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"p4_student","password":"password123"}')
STUDENT_TOKEN=$(echo "$STUDENT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Student token: ${STUDENT_TOKEN:0:20}..."

MENTOR_RES=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"p4_mentor","password":"password123"}')
MENTOR_TOKEN=$(echo "$MENTOR_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Mentor token: ${MENTOR_TOKEN:0:20}..."

echo ""
echo "========================================"
echo "STEP 2: Student creates an idea (starts as Draft)"
echo "========================================"

IDEA_RES=$(curl -s -X POST "$BASE/ideas" \
  -H "Authorization: Bearer $STUDENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"AI Study Assistant","description":"An AI-powered tool that helps students study more effectively."}')
IDEA_ID=$(echo "$IDEA_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
IDEA_STATUS=$(echo "$IDEA_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['status'])")
echo "  Idea ID: $IDEA_ID"
check "Idea created in Draft status" "[ '$IDEA_STATUS' = 'Draft' ]"

echo ""
echo "========================================"
echo "TEST 1: Mentor cannot review Draft idea"
echo "========================================"

DRAFT_RES=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/feedback" \
  -H "Authorization: Bearer $MENTOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Looks promising!","rating":4}')
DRAFT_STATUS=$(echo "$DRAFT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
echo "  Response: $DRAFT_RES" | head -c 200
echo ""
check "Feedback on Draft idea is rejected" "[ '$DRAFT_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "STEP 3: Student submits the idea (Draft → Submitted)"
echo "========================================"

SUBMIT_RES=$(curl -s -X PATCH "$BASE/ideas/$IDEA_ID" \
  -H "Authorization: Bearer $STUDENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"action":"submit"}')
NEW_STATUS=$(echo "$SUBMIT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['status'])")
check "Idea is now Submitted" "[ '$NEW_STATUS' = 'Submitted' ]"

echo ""
echo "========================================"
echo "TEST 2: Student (non-mentor) tries to give feedback → DENIED"
echo "========================================"

STUDENT_FB_RES=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/feedback" \
  -H "Authorization: Bearer $STUDENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Great idea!","rating":5}')
STUDENT_FB_STATUS=$(echo "$STUDENT_FB_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
echo "  Response: $STUDENT_FB_RES" | head -c 200
echo ""
check "Student feedback is rejected (RBAC)" "[ '$STUDENT_FB_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 3: Mentor gives feedback on Submitted idea → SUCCESS"
echo "========================================"

MENTOR_FB_RES=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/feedback" \
  -H "Authorization: Bearer $MENTOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Excellent concept! Consider adding spaced repetition algorithms.","rating":4}')
MENTOR_FB_STATUS=$(echo "$MENTOR_FB_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
MENTOR_FB_RATING=$(echo "$MENTOR_FB_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['rating'])")
MENTOR_FB_AUTHOR=$(echo "$MENTOR_FB_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['author_username'])")
echo "  Response status: $MENTOR_FB_STATUS"
echo "  Rating: $MENTOR_FB_RATING"
echo "  Author: $MENTOR_FB_AUTHOR"
check "Mentor feedback created successfully" "[ '$MENTOR_FB_STATUS' = 'success' ]"
check "Rating is 4" "[ '$MENTOR_FB_RATING' = '4' ]"
check "Author is p4_mentor" "[ '$MENTOR_FB_AUTHOR' = 'p4_mentor' ]"

echo ""
echo "========================================"
echo "TEST 4: GET all feedback for the idea"
echo "========================================"

GET_FB_RES=$(curl -s -X GET "$BASE/ideas/$IDEA_ID/feedback" \
  -H "Authorization: Bearer $STUDENT_TOKEN")
GET_FB_STATUS=$(echo "$GET_FB_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
GET_FB_COUNT=$(echo "$GET_FB_RES" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['data']))")
echo "  Response status: $GET_FB_STATUS"
echo "  Feedback count: $GET_FB_COUNT"
check "GET feedback returns success" "[ '$GET_FB_STATUS' = 'success' ]"
check "Exactly 1 feedback returned" "[ '$GET_FB_COUNT' = '1' ]"

echo ""
echo "========================================"
echo "TEST 5: Invalid rating (out of range) → REJECTED"
echo "========================================"

BAD_RATING_RES=$(curl -s -X POST "$BASE/ideas/$IDEA_ID/feedback" \
  -H "Authorization: Bearer $MENTOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Test","rating":10}')
BAD_RATING_STATUS=$(echo "$BAD_RATING_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Rating=10 is rejected" "[ '$BAD_RATING_STATUS' = 'error' ]"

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
