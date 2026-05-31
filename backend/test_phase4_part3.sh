#!/bin/bash
# ================================================================
# test_phase4_part3.sh — Verification for Phase 4 Part 3
#                        Direct Messaging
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
echo "SETUP: Creating users and team"
echo "========================================"

source venv/bin/activate
python3 manage.py shell -c "
from accounts.models import User
from ideas.models import Idea
from teams.models import Team, Membership

# Clean up
User.objects.filter(username__startswith='msg_').delete()

# Create users
alice = User.objects.create_user(username='msg_alice', email='msg_alice@test.com', password='password123')
bob = User.objects.create_user(username='msg_bob', email='msg_bob@test.com', password='password123')
charlie = User.objects.create_user(username='msg_charlie', email='msg_charlie@test.com', password='password123')

# Create an idea + team with alice as leader and bob as member
idea = Idea.objects.create(author=alice, title='Msg Test Idea', description='For messaging test', status='Active')
team = Team.objects.create(idea=idea, name='Msg Team')
Membership.objects.create(team=team, user=alice, role='Leader')
Membership.objects.create(team=team, user=bob, role='Member')
# charlie is NOT a member

print(f'Alice: {alice.id}')
print(f'Bob: {bob.id}')
print(f'Charlie: {charlie.id}')
print(f'Team: {team.id}')
" 2>&1 | tail -5

echo ""
echo "========================================"
echo "STEP 1: Get tokens"
echo "========================================"

ALICE_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"msg_alice","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Alice token: ${ALICE_TOKEN:0:20}..."

BOB_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"msg_bob","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Bob token: ${BOB_TOKEN:0:20}..."

CHARLIE_TOKEN=$(curl -s -X POST "$BASE/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"msg_charlie","password":"password123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access'])")
echo "  Charlie token: ${CHARLIE_TOKEN:0:20}..."

# Get user IDs and team ID (strip Django shell auto-import noise)
BOB_ID=$(python3 manage.py shell -c "from accounts.models import User; print(User.objects.get(username='msg_bob').id)" 2>/dev/null | tail -1)
ALICE_ID=$(python3 manage.py shell -c "from accounts.models import User; print(User.objects.get(username='msg_alice').id)" 2>/dev/null | tail -1)
TEAM_ID=$(python3 manage.py shell -c "from teams.models import Team; print(Team.objects.get(name='Msg Team').id)" 2>/dev/null | tail -1)
echo "  Bob ID: $BOB_ID"
echo "  Alice ID: $ALICE_ID"
echo "  Team ID: $TEAM_ID"

echo ""
echo "========================================"
echo "TEST 1: Alice sends direct message to Bob"
echo "========================================"

DM_RES=$(curl -s -X POST "$BASE/messages/direct" \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"recipient_id\":\"$BOB_ID\",\"content\":\"Hey Bob, how is the task going?\"}")
DM_STATUS=$(echo "$DM_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
DM_SENDER=$(echo "$DM_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['sender_username'])")
DM_RECIP=$(echo "$DM_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['recipient_username'])")
echo "  Sender: $DM_SENDER → Recipient: $DM_RECIP"
check "Direct message sent successfully" "[ '$DM_STATUS' = 'success' ]"
check "Sender is msg_alice" "[ '$DM_SENDER' = 'msg_alice' ]"
check "Recipient is msg_bob" "[ '$DM_RECIP' = 'msg_bob' ]"

echo ""
echo "========================================"
echo "TEST 2: Bob replies to Alice"
echo "========================================"

REPLY_RES=$(curl -s -X POST "$BASE/messages/direct" \
  -H "Authorization: Bearer $BOB_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"recipient_id\":\"$ALICE_ID\",\"content\":\"Going great! Almost done.\"}")
REPLY_STATUS=$(echo "$REPLY_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Bob's reply sent successfully" "[ '$REPLY_STATUS' = 'success' ]"

echo ""
echo "========================================"
echo "TEST 3: Get conversation (Alice sees both messages)"
echo "========================================"

CONV_RES=$(curl -s -X GET "$BASE/messages/direct/$BOB_ID" \
  -H "Authorization: Bearer $ALICE_TOKEN")
CONV_STATUS=$(echo "$CONV_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
CONV_COUNT=$(echo "$CONV_RES" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['data']))")
FIRST_MSG=$(echo "$CONV_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data'][0]['content'])")
echo "  Messages in conversation: $CONV_COUNT"
echo "  First message: $FIRST_MSG"
check "Conversation returns success" "[ '$CONV_STATUS' = 'success' ]"
check "2 messages in conversation" "[ '$CONV_COUNT' = '2' ]"

echo ""
echo "========================================"
echo "TEST 4: Alice sends team message"
echo "========================================"

TEAM_MSG_RES=$(curl -s -X POST "$BASE/messages/team/$TEAM_ID" \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Team standup at 3pm today!"}')
TEAM_MSG_STATUS=$(echo "$TEAM_MSG_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
TEAM_NAME=$(echo "$TEAM_MSG_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['team_name'])")
echo "  Team name: $TEAM_NAME"
check "Team message sent successfully" "[ '$TEAM_MSG_STATUS' = 'success' ]"
check "Team name is Msg Team" "[ '$TEAM_NAME' = 'Msg Team' ]"

echo ""
echo "========================================"
echo "TEST 5: Bob (team member) reads team messages"
echo "========================================"

TEAM_READ_RES=$(curl -s -X GET "$BASE/messages/team/$TEAM_ID" \
  -H "Authorization: Bearer $BOB_TOKEN")
TEAM_READ_STATUS=$(echo "$TEAM_READ_RES" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
TEAM_READ_COUNT=$(echo "$TEAM_READ_RES" | python3 -c "import sys,json; print(len(json.load(sys.stdin)['data']))")
check "Bob can read team messages" "[ '$TEAM_READ_STATUS' = 'success' ]"
check "1 team message exists" "[ '$TEAM_READ_COUNT' = '1' ]"

echo ""
echo "========================================"
echo "TEST 6: Charlie (NOT member) denied team message send"
echo "========================================"

CHARLIE_SEND=$(curl -s -X POST "$BASE/messages/team/$TEAM_ID" \
  -H "Authorization: Bearer $CHARLIE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Hey team!"}')
CHARLIE_STATUS=$(echo "$CHARLIE_SEND" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Non-member denied team send" "[ '$CHARLIE_STATUS' = 'error' ]"

echo ""
echo "========================================"
echo "TEST 7: Charlie denied team message read"
echo "========================================"

CHARLIE_READ=$(curl -s -X GET "$BASE/messages/team/$TEAM_ID" \
  -H "Authorization: Bearer $CHARLIE_TOKEN")
CHARLIE_READ_STATUS=$(echo "$CHARLIE_READ" | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
check "Non-member denied team read" "[ '$CHARLIE_READ_STATUS' = 'error' ]"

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
