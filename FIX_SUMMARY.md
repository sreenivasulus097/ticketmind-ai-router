# Complete Fix Summary - Zendesk Group ID & Service Bus Issues

## Issues Resolved

### 1. ❌ Zendesk Group ID Type Error
**Error**: `invalid literal for int() with base 10: 'billing-group-001'`

**Root Cause**: System stored string group IDs (e.g., `'billing-group-001'`) but Zendesk API requires numeric group IDs.

**Solution**:
- Updated database models to use `Integer` type for group IDs
- Created Alembic migration (003) to convert existing string IDs to integers
- Added validation in Zendesk provider with better error messages
- Added mapping from team names to numeric IDs in settings

### 2. ❌ Service Bus Message Completion Error  
**Error**: `'ServiceBusReceivedMessage' object has no attribute 'complete'`

**Root Cause**: Using wrong API method for message completion in Azure Service Bus.

**Solution**:
- Updated `complete_message()` to use `receiver.complete_message(msg)` 
- Updated `dead_letter_message()` to use `receiver.dead_letter_message(msg)`
- Fixed context manager usage for proper receiver lifecycle

---

## Files Modified

### Database Models (db/base.py)
```python
# Changed from String to Integer
class Team:
    zendesk_group_id = Column(Integer, nullable=False, unique=True)

class RoutingDecision:
    assigned_group_id = Column(Integer, nullable=False)
```

### Alembic Migrations (alembic/versions/)
- **001_initial_migration.py** - Original schema
- **002_add_unique_pending_review_constraint.py** - Added pending review constraint
- **003_convert_group_ids_to_integer.py** - ✅ NEW: Converts string IDs to integers

### Settings Configuration (config/settings.py)
```python
# Updated type hints for group IDs (accept both int and string from env)
zendesk_fraud_group_id: int = 0
zendesk_technical_group_id: int = 0
zendesk_billing_group_id: int = 0
zendesk_account_group_id: int = 0
zendesk_general_group_id: int = 0
```

### Routing Service (services/routing_service.py)
- Added team-to-group-id mapping from settings
- Added `get_numeric_group_id()` method
- Routes prefer settings-based IDs, fallback to database

### Zendesk Provider (providers/ticketing/zendesk.py)
- Added group ID validation in `assign_ticket()`
- Added `_parse_group_id()` helper method
- Improved error messages for invalid group IDs

### Service Bus Provider (providers/queue/azure_service_bus.py)
- Fixed `complete_message()` to use receiver API
- Fixed `dead_letter_message()` to use receiver API

### Processor (worker/processor.py)
- Updated to use `routing_engine.get_numeric_group_id()`
- Better fallback handling for group IDs

### Team Repository (db/repositories/team_repository.py)
- Updated type hints to accept `int | str`
- Automatic conversion from string to int

---

## Database Migration Instructions

### For Fresh Database Setup (Recommended)
When creating a fresh database:

1. **Set environment variables** with your Zendesk group IDs:
   ```bash
   export ZENDESK_FRAUD_GROUP_ID=123456
   export ZENDESK_TECHNICAL_GROUP_ID=234567
   export ZENDESK_BILLING_GROUP_ID=345678
   export ZENDESK_ACCOUNT_GROUP_ID=456789
   export ZENDESK_GENERAL_GROUP_ID=567890
   ```

2. **Run migrations** (automatically uses new integer types):
   ```bash
   alembic upgrade head
   ```

3. **Application seeds teams** with numeric IDs from settings

### For Existing Database
If you already have data:

1. **Back up your database** first!

2. **Run the new migration**:
   ```bash
   alembic upgrade 003
   ```
   This will:
   - Create temporary integer columns
   - Convert string IDs to integers
   - Handle non-numeric values by setting to 0
   - Drop old string columns
   - Rename new columns to original names

3. **Verify migration success**:
   ```sql
   SELECT name, zendesk_group_id FROM teams;
   -- Should show numeric IDs, not strings like 'billing-group-001'
   ```

---

## Configuration: Getting Zendesk Group IDs

### Method 1: Zendesk Admin UI
1. Log in to Zendesk
2. Go to **Admin** → **People** → **Groups**
3. Click each group to see the numeric ID in the URL
   - Example: `https://yoursubdomain.zendesk.com/agent/admin/groups/123456`
   - ID: `123456`

### Method 2: Zendesk API
```bash
curl -u your_email@example.com:your_api_token \
  https://yoursubdomain.zendesk.com/api/v2/groups.json | jq '.groups[] | {id, name}'
```

### Add to .env File
```env
ZENDESK_FRAUD_GROUP_ID=123456
ZENDESK_TECHNICAL_GROUP_ID=234567
ZENDESK_BILLING_GROUP_ID=345678
ZENDESK_ACCOUNT_GROUP_ID=456789
ZENDESK_GENERAL_GROUP_ID=567890
```

---

## Verification Checklist

After applying all fixes:

- [ ] Database migration runs successfully (`alembic upgrade head`)
- [ ] No "invalid literal for int()" errors in logs
- [ ] No "ServiceBusReceivedMessage" errors in logs
- [ ] Zendesk group IDs are numeric in database:
  ```sql
  SELECT * FROM teams;
  SELECT * FROM routing_decisions LIMIT 5;
  ```
- [ ] Test ticket routing:
  - Send a test ticket
  - Check logs show: "Assigning ticket X to group 123456" (numeric)
  - Verify Zendesk shows correct group assignment
- [ ] Service Bus operations working (if using Azure queue)

---

## Rollback Instructions

If you need to revert changes:

```bash
# Downgrade migration (reverts group IDs to strings)
alembic downgrade 002

# This will recreate string columns and migrate data back
# Then you'll need to remove the code changes manually
```

⚠️ **Note**: After downgrading, you may need to revert code changes in Python files as well.

---

## Key Takeaways

1. **Zendesk requires numeric group IDs** - Never use string identifiers
2. **Database schema now enforces Integer type** - Prevents future mistakes
3. **Settings-based configuration** - Group IDs should come from environment variables
4. **Automatic fallback logic** - If settings missing, falls back to database
5. **Service Bus API fixed** - Uses correct receiver methods for message operations

---

## Support

If issues persist:

1. **Check logs** for detailed error messages
2. **Verify group IDs** are correct numeric values in Zendesk
3. **Verify migration** ran without errors
4. **Check database** to confirm integer conversion
5. **Restart application** after updating .env or running migrations
