#!/bin/bash
# ================================================================
# test_phase4_part4.sh — Verification for Phase 4 Part 4
#                        Admin Console Endpoints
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
echo "SETUP: Creating admin and target users"
echo "========================================"

source venv/bin/activate
python3 manage.py shell -c "
from accounts.models import User
User.objects.filter(username__startswith='adm_').delete()

admin = User.objects.create_user(username='adm_admin', email='adm_admin@test.com', password='password123')
admin.is_admin = True
admin.role = 'Admin'
admin.save()

target = User.objects.create_user(username='adm_target', email='adm_target@test.com', password='password123')
student = User.objects.create_user(username='adm_student', email='adm_student@test.com', password='password123')

print(f'Admin: {admin.id}')
print(f'Target: {target.id}')
print(f'Student: {student.id}')
" 2>&1 | tail -4

echo ""
echo "========================================"
echo "STEP 1: Get tokens"
echo "========================================"

ADMIN_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"adm_admin","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Admin token: ${ADMIN_TOKEN:0:20}..."

STUDENT_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"adm_student","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Student token: ${STUDENT_TOKEN:0:20}..."

TARGET_ID=$(python3 manage.py shell -c "from accounts.models import User; print(User.objects.get(username='adm_target').id)" 2>/dev/null | tail -1)
echo "  Target ID: $TARGET_ID"

echo ""
echo "========================================"
echo "TEST 1: Admin lists all users"
echo "========================================"

LIST_RES=$(curl -s -X GET "$BASE/admin/users" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
LIST_STATUS=$(echo "$LIST_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
LIST_TOTAL=$(echo "$LIST_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['meta']['total'])")
echo "  Total users: $LIST_TOTAL"
check "Admin can list users" "[ '$LIST_STATUS' = 'success' ]"
check "Total users >= 3" "[ '$LIST_TOTAL' -ge 3 ]"

echo ""
echo "========================================"
echo "TEST 2: RBAC — Student denied user list"
echo "========================================"

STUDENT_LIST=$(curl -s -X GET "$BASE/admin/users" \
  -H "Authorization: Bearer $STUDENT_TOKEN")
STUDENT_LIST_STATUS=$(echo "$STUDENT_LIST" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Student denied user list" "[ '$STUDENT_LIST_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 3: Admin deactivates target user"
echo "========================================"

DEACT_RES=$(curl -s -X PATCH "$BASE/admin/users/$TARGET_ID/deactivate" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
DEACT_STATUS=$(echo "$DEACT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
DEACT_ACTIVE=$(echo "$DEACT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['is_active'])")
echo "  is_active: $DEACT_ACTIVE"
check "Deactivation succeeded" "[ '$DEACT_STATUS' = 'success' ]"
check "User is now inactive" "[ '$DEACT_ACTIVE' = 'False' ]"

echo ""
echo "========================================"
echo "TEST 4: Admin reactivates target user"
echo "========================================"

ACT_RES=$(curl -s -X PATCH "$BASE/admin/users/$TARGET_ID/activate" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
ACT_STATUS=$(echo "$ACT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
ACT_ACTIVE=$(echo "$ACT_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['is_active'])")
echo "  is_active: $ACT_ACTIVE"
check "Activation succeeded" "[ '$ACT_STATUS' = 'success' ]"
check "User is now active" "[ '$ACT_ACTIVE' = 'True' ]"

echo ""
echo "========================================"
echo "TEST 5: Admin changes target role to Mentor"
echo "========================================"

ROLE_RES=$(curl -s -X PATCH "$BASE/admin/users/$TARGET_ID/role" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"Mentor"}')
ROLE_STATUS=$(echo "$ROLE_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
NEW_ROLE=$(echo "$ROLE_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['role'])")
echo "  New role: $NEW_ROLE"
check "Role change succeeded" "[ '$ROLE_STATUS' = 'success' ]"
check "Role is now Mentor" "[ '$NEW_ROLE' = 'Mentor' ]"

echo ""
echo "========================================"
echo "TEST 6: Admin cannot deactivate self"
echo "========================================"

ADMIN_ID=$(python3 manage.py shell -c "from accounts.models import User; print(User.objects.get(username='adm_admin').id)" 2>/dev/null | tail -1)
SELF_DEACT=$(curl -s -X PATCH "$BASE/admin/users/$ADMIN_ID/deactivate" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
SELF_DEACT_STATUS=$(echo "$SELF_DEACT" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Admin cannot deactivate self" "[ '$SELF_DEACT_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 7: Admin cannot change own role"
echo "========================================"

SELF_ROLE=$(curl -s -X PATCH "$BASE/admin/users/$ADMIN_ID/role" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"Student"}')
SELF_ROLE_STATUS=$(echo "$SELF_ROLE" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Admin cannot change own role" "[ '$SELF_ROLE_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 8: Filter users by role"
echo "========================================"

FILTER_RES=$(curl -s -X GET "$BASE/admin/users?role=Mentor" \
  -H "Authorization: Bearer $ADMIN_TOKEN")
FILTER_STATUS=$(echo "$FILTER_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
FILTER_COUNT=$(echo "$FILTER_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['meta']['total'])")
echo "  Mentors found: $FILTER_COUNT"
check "Filter by role works" "[ '$FILTER_STATUS' = 'success' ]"
check "At least 1 mentor found" "[ '$FILTER_COUNT' -ge 1 ]"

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
