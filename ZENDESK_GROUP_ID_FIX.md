# Zendesk Group ID Configuration Fix

## Issues Fixed

### 1. Zendesk Group ID Type Mismatch
**Problem**: The system was storing string group IDs like `'billing-group-001'` but Zendesk API requires numeric group IDs.

**Error**: `invalid literal for int() with base 10: 'billing-group-001'`

**Fix**:
- Updated `providers/ticketing/zendesk.py` to validate group IDs are numeric
- Added `_parse_group_id()` method for proper type conversion
- Updated error messages to guide users on proper configuration

### 2. Service Bus Message Completion Error
**Problem**: Using wrong API method to complete messages in Azure Service Bus.

**Error**: `'ServiceBusReceivedMessage' object has no attribute 'complete'`

**Fix**:
- Updated `complete_message()` and `dead_letter_message()` methods to use receiver's methods
- Changed from `message_obj.complete()` to `receiver.complete_message(message_obj)`

### 3. Group ID Configuration Management
**Problem**: Group IDs were hardcoded as strings in routing rules, not using actual Zendesk numeric IDs.

**Fix**:
- Updated `config/settings.py` to accept numeric Zendesk group IDs
- Created mapping in `RoutingRuleEngine` class to use settings values
- Added fallback to database values if settings not configured
- Updated `processor.py` to use settings-based group IDs

## Configuration Required

### Step 1: Get Your Zendesk Group IDs

1. Log in to your Zendesk admin panel
2. Go to **Admin** → **People** → **Groups**
3. For each group, note the numeric ID from the URL or API response

Example Zendesk URLs for groups:
- https://yoursubdomain.zendesk.com/agent/admin/groups/123456 (ID: 123456)

Or use the Zendesk API:
```bash
curl -u you@example.com:your_api_token \
  https://yoursubdomain.zendesk.com/api/v2/groups.json
```

Look for `"id"` field in each group object.

### Step 2: Update Your .env File

Add these environment variables with your actual numeric group IDs:

```
ZENDESK_FRAUD_GROUP_ID=123456
ZENDESK_TECHNICAL_GROUP_ID=234567
ZENDESK_ACCOUNT_GROUP_ID=345678
ZENDESK_BILLING_GROUP_ID=456789
ZENDESK_GENERAL_GROUP_ID=567890
```

### Step 3: Update Database (If Needed)

If you have existing teams in the database with string IDs, either:

**Option A**: Reset database and reseed
```bash
# Delete data (be careful!)
alembic downgrade base
alembic upgrade head
```

**Option B**: Manually update team records
```sql
UPDATE team SET zendesk_group_id = '123456' WHERE name = 'Fraud Team';
UPDATE team SET zendesk_group_id = '234567' WHERE name = 'Technical Support';
UPDATE team SET zendesk_group_id = '345678' WHERE name = 'Account Management';
UPDATE team SET zendesk_group_id = '456789' WHERE name = 'Billing Team';
UPDATE team SET zendesk_group_id = '567890' WHERE name = 'General Inquiries';
```

## Verification

After configuring, verify everything works:

1. **Check logs for proper group ID usage**:
   - Look for: `Assigning ticket X to group 123456`
   - Should be numeric, not `billing-group-001`

2. **Test a ticket routing**:
   - Send a test ticket through the system
   - Verify it gets assigned to the correct Zendesk group
   - Check the Zendesk UI to confirm group assignment

3. **Monitor for errors**:
   - No more `invalid literal for int()` errors
   - No more `'ServiceBusReceivedMessage' object has no attribute 'complete'` errors

## Summary of Code Changes

### Files Modified:
1. **backend/providers/ticketing/zendesk.py**
   - Added validation for numeric group IDs
   - Added `_parse_group_id()` helper method
   - Improved error messages

2. **backend/config/settings.py**
   - Changed group ID fields from `str` to `int` type
   - Added documentation about numeric IDs

3. **backend/services/routing_service.py**
   - Added team-to-group-id mapping from settings
   - Added `get_numeric_group_id()` helper method
   - Updated routing logic to prefer settings-based IDs

4. **backend/worker/processor.py**
   - Updated to use `routing_engine.get_numeric_group_id()`
   - Better fallback handling for group IDs

5. **backend/providers/queue/azure_service_bus.py**
   - Fixed `complete_message()` to use `receiver.complete_message()`
   - Fixed `dead_letter_message()` to use `receiver.dead_letter_message()`

## Common Issues & Troubleshooting

### Issue: Still getting "invalid literal for int()" error
**Solution**: 
- Ensure `.env` file has numeric values (not strings with quotes)
- Restart the application after updating `.env`
- Check database team records have numeric group IDs

### Issue: Tickets not routing to correct group
**Solution**:
- Verify group IDs in `.env` match actual Zendesk group IDs
- Check Zendesk API response to confirm group IDs
- Review logs for the actual group ID being used

### Issue: Service Bus errors persisting
**Solution**:
- Verify Azure Service Bus connection string is correct
- Check queue name is correct: `ticket-processing` (default)
- Ensure credentials have proper permissions
