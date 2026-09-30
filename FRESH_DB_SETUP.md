# Fresh Database Setup - Permanent Fix

## ✅ What's Fixed

The database schema now **permanently enforces numeric Zendesk group IDs**. When you delete and recreate your database with fresh migrations, you won't encounter the group ID type errors again.

### Schema Changes
- **Team table**: `zendesk_group_id` is now `INTEGER` (not STRING)
- **RoutingDecision table**: `assigned_group_id` is now `INTEGER` (not STRING)
- **Migration 003** handles automatic conversion if needed

---

## 🚀 Fresh Database Setup Steps

### Step 1: Stop Application
```bash
# Stop your running application
# (Ctrl+C in terminal or stop Docker container)
```

### Step 2: Get Your Zendesk Group IDs

**Log in to Zendesk Admin Panel:**
1. Go to https://yoursubdomain.zendesk.com/agent/admin/groups
2. For each group (Fraud, Technical, Billing, Account, General), click it
3. Note the numeric ID from the URL (e.g., `/groups/123456`)

**Or use API:**
```bash
curl -u your_email@example.com:your_api_token \
  https://yoursubdomain.zendesk.com/api/v2/groups.json | jq '.groups[] | {id, name}'
```

### Step 3: Delete Old Database
```bash
# Example for PostgreSQL (adjust for your DB type)
dropdb ticket_router
createdb ticket_router
```

### Step 4: Set Environment Variables

**Option A: Add to .env file**
```bash
# .env file in project root
ZENDESK_FRAUD_GROUP_ID=123456
ZENDESK_TECHNICAL_GROUP_ID=234567
ZENDESK_BILLING_GROUP_ID=345678
ZENDESK_ACCOUNT_GROUP_ID=456789
ZENDESK_GENERAL_GROUP_ID=567890
```

**Option B: Set in terminal**
```bash
export ZENDESK_FRAUD_GROUP_ID=123456
export ZENDESK_TECHNICAL_GROUP_ID=234567
export ZENDESK_BILLING_GROUP_ID=345678
export ZENDESK_ACCOUNT_GROUP_ID=456789
export ZENDESK_GENERAL_GROUP_ID=567890
```

### Step 5: Run Migrations
```bash
cd backend
alembic upgrade head
```

This will:
1. ✅ Create schema with new INTEGER type for group IDs
2. ✅ Create routing tables with numeric IDs
3. ✅ Create human review tables
4. ✅ Create all indexes and constraints

### Step 6: Start Application
```bash
# Application will:
# 1. Load settings with numeric group IDs
# 2. Seed default teams with numeric IDs
# 3. Seed default routing rules
```

### Step 7: Verify Setup
```bash
# Check in your database
SELECT name, zendesk_group_id FROM teams;
```

Expected output:
```
name                 | zendesk_group_id
---------------------|------------------
Fraud Team           | 123456
Technical Support    | 234567
Billing Team         | 345678
Account Management   | 456789
General Inquiries    | 567890
```

---

## ✅ Verification

After setup, verify everything works:

```bash
# Check logs for successful initialization
tail -f application.log | grep -i "zendesk_group_id"

# Should see messages like:
# "Team 'Fraud Team' initialized with group ID 123456"
# NOT "Fraud Team with group ID fraud-group-001"
```

---

## 🎯 What This Fixes

### Before (Old System)
- ❌ Group IDs stored as strings: `'billing-group-001'`
- ❌ Zendesk API calls failed with `int() conversion error`
- ❌ Required manual database cleanup after each fresh start

### After (New System)
- ✅ Group IDs stored as integers: `345678`
- ✅ Database schema enforces numeric type
- ✅ Fresh database always uses correct type
- ✅ No more conversion errors
- ✅ Better API compatibility

---

## 🔄 Database Migration Path

```
001 Initial Schema (with old STRING group IDs)
  ↓
002 Add Pending Review Constraint
  ↓
003 Convert Group IDs to INTEGER ← Handles migration automatically
  ↓
✅ Fresh Setup (starts with INTEGER type directly)
```

When you run fresh migrations (`001` → `002` → `003`):
- Migration 003 is smart enough to handle both:
  - **Fresh start**: Creates INTEGER columns directly
  - **Existing data**: Converts STRING to INTEGER safely

---

## 💾 Complete Fresh Setup Example

```bash
#!/bin/bash

# 1. Stop application
# (manual or via Docker)

# 2. Delete database
dropdb ticket_router
createdb ticket_router

# 3. Set environment (add to .env or export)
export ZENDESK_FRAUD_GROUP_ID=123456
export ZENDESK_TECHNICAL_GROUP_ID=234567
export ZENDESK_BILLING_GROUP_ID=345678
export ZENDESK_ACCOUNT_GROUP_ID=456789
export ZENDESK_GENERAL_GROUP_ID=567890

# 4. Run migrations
cd backend
alembic upgrade head

# 5. Verify
psql -d ticket_router -c "SELECT name, zendesk_group_id FROM teams;"

# 6. Start application
python -m worker.main
```

---

## 🚨 Common Issues

### Issue: "Group ID must be numeric" error still appearing
**Solution**: 
- Verify `.env` file has numeric values (no quotes)
- Restart application after updating `.env`
- Check migration ran: `alembic current`

### Issue: Teams table has mixed string/integer group IDs
**Cause**: Migration partially applied or data inconsistency
**Solution**:
```bash
# Option 1: Reset completely
dropdb ticket_router
createdb ticket_router
alembic upgrade head

# Option 2: Manually fix (if data is valuable)
UPDATE teams SET zendesk_group_id = 123456 WHERE name = 'Fraud Team';
UPDATE teams SET zendesk_group_id = 234567 WHERE name = 'Technical Support';
# etc...
```

### Issue: Migration says "already exists"
**Solution**:
```bash
# Check migration status
alembic current
alembic history

# If stuck, downgrade and retry
alembic downgrade 002
alembic upgrade head
```

---

## ✨ Key Differences from Old Setup

| Aspect | Old | New |
|--------|-----|-----|
| Group ID Type | String | Integer |
| Storage | `'billing-group-001'` | `345678` |
| Database Check | Manual cleanup | Automatic enforcement |
| Fresh Setup | Needed manual fixes | Works perfectly out-of-box |
| Zendesk Errors | "invalid literal for int()" | None (validated) |

---

## 📋 Checklist for New Setup

- [ ] Zendesk group IDs obtained from admin
- [ ] `.env` file updated with numeric IDs
- [ ] Old database deleted
- [ ] Fresh database created
- [ ] `alembic upgrade head` runs successfully
- [ ] Teams table shows numeric IDs
- [ ] Application starts without group ID errors
- [ ] Test ticket routes to correct Zendesk group

---

## 🎓 Why This Matters

Zendesk's API strictly requires **numeric group IDs** as integers. The previous system tried to use string identifiers which don't work with the API. This permanent fix ensures:

1. **Database enforces correctness** - Can't accidentally store wrong type
2. **Configuration-driven** - Numeric IDs come from environment variables
3. **Zero manual cleanup** - Fresh database always works
4. **Future-proof** - No group ID type issues ever again

---

For more details, see [FIX_SUMMARY.md](FIX_SUMMARY.md)
