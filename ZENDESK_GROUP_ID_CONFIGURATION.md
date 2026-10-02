# Zendesk Group ID Configuration Guide

## Current Status ✅

The database migration now works **even without Zendesk group IDs configured**. Default placeholder IDs are used:

| Team | Default ID | Placeholder |
|------|-----------|-------------|
| Fraud Team | 1001 | Safe default |
| Technical Support | 1002 | Safe default |
| Billing Team | 1003 | Safe default |
| Account Management | 1004 | Safe default |
| General Inquiries | 1005 | Safe default |

---

## Step 1: Run Fresh Migration ✅

Now you can run the migration without errors:

```bash
cd backend
alembic upgrade head
```

This will:
- Create all tables with BIGINT group ID columns
- Seed teams with **default placeholder IDs** (1001-1005)
- Create routing rules using default IDs
- Application can run and process tickets

---

## Step 2: Get Your Actual Zendesk Group IDs 🔑

To replace placeholder IDs with **your real Zendesk group IDs**:

### Method 1: Zendesk Admin Panel
1. **Log in to Zendesk**: https://yoursubdomain.zendesk.com/
2. Go to **Admin** → **People** → **Groups**
3. Click each group to see the ID in the URL:
   ```
   https://yoursubdomain.zendesk.com/agent/admin/groups/123456
   ID = 123456
   ```
4. Note the IDs for your teams

### Method 2: Zendesk API
```bash
curl -u your_email@example.com:your_api_token \
  https://yoursubdomain.zendesk.com/api/v2/groups.json | jq '.groups[] | {id, name}'
```

**Example Output:**
```json
{
  "id": 361234567890,
  "name": "Billing Team"
}
```

---

## Step 3: Update .env File

Add your **actual Zendesk group IDs** to `.env`:

```env
# BEFORE (causes validation error)
ZENDESK_FRAUD_GROUP_ID=
ZENDESK_TECHNICAL_GROUP_ID=
ZENDESK_BILLING_GROUP_ID=
ZENDESK_ACCOUNT_GROUP_ID=
ZENDESK_GENERAL_GROUP_ID=

# AFTER (with real IDs)
ZENDESK_FRAUD_GROUP_ID=361234567890
ZENDESK_TECHNICAL_GROUP_ID=361234567891
ZENDESK_BILLING_GROUP_ID=361234567892
ZENDESK_ACCOUNT_GROUP_ID=361234567893
ZENDESK_GENERAL_GROUP_ID=361234567894
```

---

## Step 4: Update Database Records 📝

Once you have real IDs, update the database tables:

### Option A: Update via SQL (Recommended)
```sql
UPDATE teams SET zendesk_group_id = 361234567890 WHERE name = 'Fraud Team';
UPDATE teams SET zendesk_group_id = 361234567891 WHERE name = 'Technical Support';
UPDATE teams SET zendesk_group_id = 361234567892 WHERE name = 'Billing Team';
UPDATE teams SET zendesk_group_id = 361234567893 WHERE name = 'Account Management';
UPDATE teams SET zendesk_group_id = 361234567894 WHERE name = 'General Inquiries';
```

### Option B: Delete and Reseed
```bash
# Stop application
# Delete all data
alembic downgrade base

# Restart with new .env values
alembic upgrade head

# Application will automatically seed with real IDs from .env
```

---

## Step 5: Restart Application 🚀

```bash
# Stop the application
# Update .env file (Step 3)
# Update database (Step 4)
# Restart application
```

---

## Verification

### Check Database
```sql
SELECT name, zendesk_group_id FROM teams;
```

**Should show real IDs, not 1001-1005:**
```
name                | zendesk_group_id
--------------------|------------------
Fraud Team          | 361234567890
Technical Support   | 361234567891
Billing Team        | 361234567892
Account Management  | 361234567893
General Inquiries   | 361234567894
```

### Check Application Logs
```
When assigning tickets to Zendesk, should see:
"Assigning ticket X to group 361234567890"
NOT "Assigning ticket X to group 1003"
```

---

## How It Works

### Default Behavior (No .env IDs)
1. Settings check `.env` for group IDs
2. Find empty values (None)
3. Use safe placeholder IDs (1001-1005)
4. System functions normally with placeholders

### With Real IDs (.env configured)
1. Settings read from `.env`
2. Use actual Zendesk group IDs
3. Tickets routed to correct Zendesk groups
4. No more placeholder IDs in the system

---

## Troubleshooting

### Issue: "Unable to parse string as an integer"
**Cause**: `.env` has empty values or invalid format
**Solution**: 
- Remove quotes: `ZENDESK_FRAUD_GROUP_ID=361234567890` (not `"361234567890"`)
- Use only numbers, no dashes or letters
- Don't leave blank, either delete the line or set a number

### Issue: Tickets routing to wrong group
**Cause**: Database still has placeholder IDs
**Solution**: Update via SQL (Step 4, Option A)

### Issue: Can't find group IDs in Zendesk
**Check**:
- You have admin permissions in Zendesk
- You're looking at the right subdomain
- Groups actually exist in your Zendesk account

---

## Safety Notes

- **Placeholder IDs (1001-1005)** are always valid in code
- Zendesk may reject tickets sent to non-existent groups
- Update database to match your actual group IDs
- Test with one group ID first, then update others
- No data loss when updating group IDs

---

## Timeline

| Step | Status | Action |
|------|--------|--------|
| 1 | ✅ Done | Migration runs successfully |
| 2 | 🔄 In Progress | Get your Zendesk group IDs |
| 3 | 📋 Next | Update `.env` file |
| 4 | 📋 Next | Update database records |
| 5 | 🚀 Final | Restart and verify |

---

## Quick Reference

**Current Configuration:**
- Settings accept group IDs from `.env`
- Defaults to 1001-1005 if `.env` is empty
- Database uses BIGINT (64-bit) for any valid ID size
- Zendesk provider validates numeric IDs

**Next Step:**
1. Get real Zendesk group IDs from https://yoursubdomain.zendesk.com/agent/admin/groups
2. Update `.env` file
3. Update database
4. Restart application

---

**Commit**: `6fb7e0d` - "Fix: Make Zendesk group IDs optional with safe defaults"
