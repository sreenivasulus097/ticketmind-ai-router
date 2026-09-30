# BigInteger Fix for Zendesk Group IDs - URGENT

## Problem
❌ **Error**: `invalid input for query argument $6: 30592305194780 (value out of int32 range)`

**Cause**: Group IDs were stored as 32-bit INTEGER in database, but PostgreSQL INT can only hold values up to 2,147,483,647. The value 30592305194780 exceeds this limit.

**Solution**: Use 64-bit BIGINT instead of INT.

---

## Quick Fix - Do This Now

### Step 1: Backup Your Database (IMPORTANT!)
```bash
# Create backup before migration
pg_dump -U postgres ticket_router > ticket_router_backup.sql
```

### Step 2: Get Your Zendesk Group IDs from .env File
Check your `.env` file for these values:
```bash
grep ZENDESK_.*_GROUP_ID .env
```

You should see something like:
```
ZENDESK_FRAUD_GROUP_ID=123456
ZENDESK_TECHNICAL_GROUP_ID=234567
ZENDESK_BILLING_GROUP_ID=345678
ZENDESK_ACCOUNT_GROUP_ID=456789
ZENDESK_GENERAL_GROUP_ID=567890
```

**Verify**: These IDs must be numeric and between 1 and 9,223,372,036,854,775,807 (64-bit max).

### Step 3: Run the Fixed Migration
```bash
cd backend
alembic upgrade 003
```

This will:
- Add temporary BIGINT columns
- Convert data from STRING to BIGINT
- Drop old STRING columns
- Rename new columns

### Step 4: Restart Application
```bash
# Stop running application
# Then start it again
```

### Step 5: Verify Fix
Check the logs:
```bash
# Should see: "Assigning ticket X to group 345678" (numeric, not string)
# NOT: "Assigning ticket X to group billing-group-001"
```

---

## If Fix Doesn't Work

### Issue: Migration fails
**Check**:
```sql
-- Check if columns still exist
SELECT column_name, data_type FROM information_schema.columns 
WHERE table_name='teams' AND column_name LIKE '%group%';

-- Check if migration was applied
SELECT version FROM alembic_version;
```

**Solution**:
```bash
# Downgrade and try again
alembic downgrade 002
alembic upgrade 003
```

### Issue: Still getting "value out of range" errors
**Check**:
1. Is .env file actually being loaded?
2. Are group IDs numeric values?
3. Did application restart after migration?

**Solution**:
```bash
# Check what values are being used
python -c "from config.settings import settings; print(settings.zendesk_billing_group_id)"

# Should print a number like: 345678
# NOT: 0 or None
```

---

## Technical Details

### What Changed
- **Database Model**: `INTEGER` → `BigInteger` (32-bit → 64-bit)
- **Migration**: Uses BIGINT for PostgreSQL
- **Python**: No change (int is already arbitrary precision)

### Why BIGINT?
- PostgreSQL INTEGER = 32-bit (max: 2,147,483,647)
- **30,592,305,194,780** requires 64-bit
- BIGINT = 64-bit (max: 9,223,372,036,854,775,807)
- Safe for any current/future Zendesk group ID

### Affected Tables
- `teams.zendesk_group_id`
- `routing_decisions.assigned_group_id`

---

## After Successful Migration

Your database should show:
```sql
SELECT column_name, data_type FROM information_schema.columns 
WHERE table_name='teams' AND column_name='zendesk_group_id';

-- Result:
-- zendesk_group_id | bigint
```

---

## Prevention for Next Time

When you recreate database fresh:
1. Set `.env` with numeric group IDs BEFORE running migrations
2. Run: `alembic upgrade head`
3. Migration 003 will create BIGINT columns correctly from start
4. No conversion needed, no data loss possible

---

## Support

If the migration still fails after these steps:
1. Check PostgreSQL error messages carefully
2. Verify `.env` values are numeric
3. Ensure migration 003 file wasn't modified
4. Try: `alembic heads` to check current state

Commit: `503a2e3` - "Fix: Use BigInteger (64-bit) for Zendesk group IDs"
