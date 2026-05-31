#!/bin/bash
# ================================================================
# test_phase4_part5.sh — Verification for Phase 4 Part 5
#                        Notification Preferences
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
echo "SETUP: Creating user"
echo "========================================"

source venv/bin/activate
python3 manage.py shell -c "
from accounts.models import User
User.objects.filter(username='pref_user').delete()
user = User.objects.create_user(username='pref_user', email='pref_user@test.com', password='password123')
print(f'User: {user.id}')
" 2>&1 | tail -2

echo ""
echo "========================================"
echo "STEP 1: Get token"
echo "========================================"

TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"pref_user","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Token: ${TOKEN:0:20}..."

echo ""
echo "========================================"
echo "TEST 1: GET preferences (auto-created with all True)"
echo "========================================"

PREFS=$(curl -s -X GET "$BASE/notifications/preferences" \
  -H "Authorization: Bearer $TOKEN")
PREFS_STATUS=$(echo "$PREFS" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
IDEA_UPD=$(echo "$PREFS" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['idea_updates'])")
MSG_UPD=$(echo "$PREFS" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['message_updates'])")
echo "  idea_updates: $IDEA_UPD"
echo "  message_updates: $MSG_UPD"
check "GET preferences returns success" "[ '$PREFS_STATUS' = 'success' ]"
check "idea_updates defaults to True" "[ '$IDEA_UPD' = 'True' ]"
check "message_updates defaults to True" "[ '$MSG_UPD' = 'True' ]"

echo ""
echo "========================================"
echo "TEST 2: PATCH — disable idea_updates"
echo "========================================"

PATCH_RES=$(curl -s -X PATCH "$BASE/notifications/preferences" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"idea_updates": false}')
PATCH_STATUS=$(echo "$PATCH_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
NEW_IDEA=$(echo "$PATCH_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['idea_updates'])")
STILL_MSG=$(echo "$PATCH_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['message_updates'])")
echo "  idea_updates: $NEW_IDEA"
echo "  message_updates: $STILL_MSG (unchanged)"
check "PATCH succeeded" "[ '$PATCH_STATUS' = 'success' ]"
check "idea_updates now False" "[ '$NEW_IDEA' = 'False' ]"
check "message_updates still True" "[ '$STILL_MSG' = 'True' ]"

echo ""
echo "========================================"
echo "TEST 3: Preference integration — idea notification skipped"
echo "========================================"

# Create a notification with idea_ prefix — should be skipped
python3 manage.py shell -c "
from accounts.models import User
from notifications.services import NotificationService

user = User.objects.get(username='pref_user')

# This should be SKIPPED (idea_updates is False)
result = NotificationService.create_notification(
    user=user,
    event_type='idea_endorsed',
    message='Your idea was endorsed!'
)
print(f'idea_endorsed result: {result}')

# This should be CREATED (message_updates is still True)
result2 = NotificationService.create_notification(
    user=user,
    event_type='message_received',
    message='You have a new message!'
)
print(f'message_received result: {result2}')

# This should ALWAYS go through (BR-7 critical)
result3 = NotificationService.create_notification(
    user=user,
    event_type='problem_critical',
    message='CRITICAL: Server is down!'
)
print(f'problem_critical result: {result3}')
" 2>&1 | tail -4

# Count notifications
NOTIFS=$(curl -s -X GET "$BASE/users/me/notifications" \
  -H "Authorization: Bearer $TOKEN")
NOTIF_TOTAL=$(echo "$NOTIFS" | python3 -c "import sys,json; print(json.load(sys.stdin)['meta']['total'])")
echo "  Total notifications: $NOTIF_TOTAL"
check "2 notifications created (idea skipped, message+critical passed)" "[ '$NOTIF_TOTAL' = '2' ]"

# Verify the types of notifications received
NOTIF_TYPES=$(echo "$NOTIFS" | python3 -c "
import sys,json
data = json.load(sys.stdin)['data']
types = sorted([n['type'] for n in data])
print(','.join(types))
")
echo "  Notification types: $NOTIF_TYPES"
check "Correct notification types" "[ '$NOTIF_TYPES' = 'message_received,problem_critical' ]"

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
