# Zendesk Ticket Update Implementation Guide

## What Was Fixed

✅ **Created** `/backend/providers/ticketing/zendesk.py` - Complete Zendesk API implementation
✅ **Updated** `/backend/worker/processor.py` - Now calls real Zendesk API after routing
✅ **Created** `/backend/tests/test_zendesk_update.py` - Diagnostic test script

---

## STEP 1: Verify Your .env Configuration

Make sure your `.env` file has ALL these variables:

```bash
# Zendesk Configuration
TICKETING_PROVIDER=zendesk                    # Changed from "mock" to "zendesk"
ZENDESK_SUBDOMAIN=sreenitech                  # Your subdomain (without .zendesk.com)
ZENDESK_EMAIL=sreenitech97@gmail.com/token    # Email with /token suffix
ZENDESK_API_TOKEN=AZrPyiNFdKDK2OYs6o9k6TEFwA9S3WoxjDDtLzLt

# Zendesk Group IDs (from your Zendesk admin)
ZENDESK_BILLING_GROUP_ID=30592305194780
ZENDESK_TECHNICAL_GROUP_ID=30592312262684
ZENDESK_ACCOUNT_GROUP_ID=30592334303260
ZENDESK_FRAUD_GROUP_ID=30592320659868
ZENDESK_GENERAL_GROUP_ID=30592348600860

# Other Providers
QUEUE_PROVIDER=azure_service_bus
LLM_PROVIDER=mock
ML_PROVIDER=mock
```

**CRITICAL:**
- Email format MUST be: `email@domain.com/token` (with /token suffix)
- Group IDs MUST be integers (no quotes)
- Subdomain should NOT include `.zendesk.com`

---

## STEP 2: Run the Zendesk Diagnostic Test

```bash
cd backend

# Run the standalone test
python tests/test_zendesk_update.py
```

### Expected Output:

```
================================================================================
ZENDESK API TEST SUITE
================================================================================

Subdomain: sreenitech
Email    : sreenitech97@gmail.com/token
Base URL : https://sreenitech.zendesk.com/api/v2

--------------------------------------------------------------------------------
TEST 1: Authentication
--------------------------------------------------------------------------------
✅ Auth works!
   Authenticated as: Your Name (your-email@gmail.com)
   User ID: 123456

--------------------------------------------------------------------------------
TEST 2: Get Latest Ticket from our Database
--------------------------------------------------------------------------------
✅ Found ticket in DB: 22
   Subject: My payment failed and I need urgent help
   Status: open

--------------------------------------------------------------------------------
TEST 3: Fetch Ticket from Zendesk
--------------------------------------------------------------------------------
✅ Fetched ticket 22!
   Subject    : My payment failed and I need urgent help
   Status     : open
   Group ID   : None
   Priority   : normal

--------------------------------------------------------------------------------
TEST 4: Update Ticket Group
--------------------------------------------------------------------------------
Updating with group_id=30592305194780, priority=high
✅ Update successful!
   New Group ID : 30592305194780
   New Priority : high
   New Status   : open

--------------------------------------------------------------------------------
TEST 5: Add Internal Comment
--------------------------------------------------------------------------------
✅ Comment added successfully!

================================================================================
TEST SUITE COMPLETE
================================================================================
```

### If You See Errors:

**❌ "Auth failed! Status: 401"**
- Email format wrong (missing /token)
- API token wrong/expired
- Subdomain wrong

**❌ "Failed to fetch ticket! Status: 404"**
- Ticket ID doesn't exist in Zendesk
- Create a test ticket first

**❌ "Update failed! Status: 403"**
- Your account doesn't have permission to assign groups
- Check Zendesk role permissions

---

## STEP 3: Test End-to-End Ticket Routing

### Option A: Using Frontend

1. Start the backend:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

2. Start the frontend:
```bash
cd frontend
npm run dev
```

3. Start the worker:
```bash
cd backend
python -m worker.processor
```

4. Create a test ticket in Zendesk with subject:
   - "My payment failed and I need urgent help"

5. Wait 10-15 seconds for processing

6. Check:
   - Backend logs: `[ZENDESK UPDATE] ✅ Success`
   - Zendesk ticket: Group changed to Billing Team
   - Zendesk ticket: Priority changed to High
   - Zendesk ticket: Internal note with AI decision visible

### Option B: Using API Directly

```bash
# Submit a test ticket via API
curl -X POST http://localhost:8000/api/v1/tickets \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "My payment failed and I need urgent help",
    "description": "I tried to process a payment but it failed. Please help!",
    "requester_name": "Test User",
    "requester_email": "test@example.com",
    "channel": "api"
  }'

# Wait 15 seconds

# Check the database
psql postgresql://postgres:postgres@localhost:5432/ticket_router

SELECT
  t.zendesk_ticket_id,
  t.subject,
  r.assigned_team,
  r.assigned_group_id,
  r.zendesk_priority,
  r.zendesk_updated,
  r.zendesk_update_error
FROM tickets t
LEFT JOIN routing_decisions r ON r.ticket_id = t.id
ORDER BY t.created_at DESC
LIMIT 1;
```

### Expected Database Result:

```
 zendesk_ticket_id |              subject              | assigned_team | assigned_group_id | zendesk_priority | zendesk_updated | zendesk_update_error
-------------------+-----------------------------------+---------------+-------------------+------------------+-----------------+----------------------
                22 | My payment failed and I need urg  | Billing Team  | 30592305194780    | high             | t               | (null)
```

---

## STEP 4: Verify in Zendesk UI

1. Go to your Zendesk dashboard
2. Find the ticket you just created
3. Verify:
   - ✅ **Group** shows "Billing Team" (or assigned team)
   - ✅ **Priority** shows "High" (or correct priority)
   - ✅ **Status** shows "Open"
   - ✅ **Internal notes** show AI decision with:
     - Topic
     - Urgency
     - Confidence percentage
     - Assigned team
     - Reason

---

## STEP 5: Monitor Logs

### Start worker with logs:

```bash
cd backend
python -m worker.processor 2>&1 | tee worker.log
```

### Look for these log patterns:

**SUCCESS:**
```
[ZENDESK UPDATE] Updating ticket 22 → group 30592305194780 priority high
[ZENDESK] ✅ Ticket 22 assigned to group 30592305194780
[ZENDESK] ✅ Comment added to ticket 22
[ZENDESK UPDATE] ✅ Success: ticket 22 assigned to Billing Team
```

**FAILURE:**
```
[ZENDESK UPDATE] ❌ assign_ticket returned False for ticket 22
[ZENDESK] ❌ Failed to assign ticket 22. Status: 403. Response: ...
[ZENDESK UPDATE] ❌ Exception for ticket 22: ...
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Tickets going to dead-letter | Check processor logs for `[ZENDESK UPDATE]` errors |
| Group not updating | Verify `ZENDESK_BILLING_GROUP_ID` is correct integer |
| "401 Unauthorized" | Check email format (must have /token suffix) |
| "403 Forbidden" | Check Zendesk account permissions |
| Comment not appearing | May fail silently but assignment should work |
| No change in Zendesk | Check `zendesk_updated` field is True in DB |

---

## Database Verification

```sql
-- Check zendesk_updated status for all routed tickets
SELECT
  t.zendesk_ticket_id,
  t.subject,
  t.status,
  r.assigned_team,
  r.zendesk_priority,
  r.zendesk_updated,
  r.zendesk_update_error,
  r.created_at
FROM tickets t
LEFT JOIN routing_decisions r ON r.ticket_id = t.id
WHERE r.routing_path != 'human_review'
ORDER BY r.created_at DESC
LIMIT 10;

-- Check for failed updates
SELECT
  t.zendesk_ticket_id,
  r.zendesk_update_error,
  r.created_at
FROM tickets t
LEFT JOIN routing_decisions r ON r.ticket_id = t.id
WHERE r.zendesk_updated = false AND r.zendesk_update_error IS NOT NULL
ORDER BY r.created_at DESC;
```

---

## Important Notes

1. **Group IDs must be integers** - The code converts them: `int(group_id)`
2. **Email format critical** - Must be `email@domain.com/token`
3. **API token expiration** - Zendesk tokens may expire; regenerate if needed
4. **First test uses test group** - Create a low-priority test group first
5. **Internal notes are hidden** - They don't show to customers, only agents see them
6. **No impact if Zendesk fails** - Worker doesn't crash, just marks `zendesk_updated=false`

---

## Next Steps

- ✅ Update .env with `TICKETING_PROVIDER=zendesk`
- ✅ Run `python tests/test_zendesk_update.py`
- ✅ Check all tests pass (all ✅)
- ✅ Restart backend and worker
- ✅ Create test ticket in Zendesk
- ✅ Verify in Zendesk UI and database
- ✅ Check logs for success messages

Happy routing! 🚀
