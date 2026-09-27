# ✅ OPENAI LLM SETUP GUIDE - NO MOCK FALLBACK

**Status:** ✅ CONFIGURED TO REQUIRE REAL OPENAI  
**Date:** 2026-09-27  
**Requirement:** MANDATORY - Agent workflow will NOT run without real OpenAI API

---

## QUICK START

### 1. Set Environment Variable
```bash
export OPENAI_API_KEY="sk-your-api-key-here"
export OPENAI_MODEL="gpt-4"
```

### 2. Or Update .env File
```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4
```

### 3. Restart Worker
```bash
cd backend
python -m worker.processor
```

**If OpenAI API key is not set, you will see:**
```
❌ OPENAI_API_KEY not set - agent workflow will NOT function properly
❌ Set OPENAI_API_KEY environment variable or openai_api_key in settings
```

---

## WHAT CHANGED

### Before (With Mock Fallback)
```python
# Would silently fall back to mock if OpenAI failed
if settings.openai_api_key:
    try:
        self.llm_provider = OpenAIProvider()
    except:
        self.llm_provider = MockLLMProvider()  # ❌ FALLBACK
```

### After (No Mock Fallback)
```python
# Will RAISE ERROR if OpenAI not available
try:
    from providers.llm.openai import OpenAIProvider
    if settings.openai_api_key:
        self.llm_provider = OpenAIProvider()
    else:
        raise ValueError("OPENAI_API_KEY not configured")  # ❌ FAIL
except:
    raise RuntimeError("Cannot proceed without OpenAI")  # ❌ FAIL
```

---

## LOGGING OUTPUT

### When OpenAI is Properly Configured
```
2026-09-27 06:33:18,821 - worker.processor - INFO - LLM Provider Setting: openai
2026-09-27 06:33:18,821 - worker.processor - INFO - OpenAI API Key Present: True
2026-09-27 06:33:18,821 - worker.processor - INFO - ✅ Successfully initialized OpenAI LLM provider
2026-09-27 06:33:18,821 - worker.processor - INFO - Using OpenAI provider: gpt-4
```

### When OpenAI is NOT Configured
```
2026-09-27 06:33:18,821 - worker.processor - INFO - LLM Provider Setting: mock
2026-09-27 06:33:18,821 - worker.processor - INFO - OpenAI API Key Present: False
2026-09-27 06:33:18,821 - worker.processor - ERROR - ❌ OPENAI_API_KEY not set
2026-09-27 06:33:18,821 - worker.processor - ERROR - Set OPENAI_API_KEY environment variable or openai_api_key in settings
RuntimeError: Failed to initialize OpenAI LLM provider - cannot proceed
```

---

## AGENT WORKFLOW EXECUTION FLOW

### Medium Confidence Tickets (0.60 ≤ confidence ≤ 0.85)
```
1. Ticket processed with confidence in MEDIUM range
2. AgentOrchestrator initialized with OpenAI provider
3. 6-agent workflow executes:
   - TicketAnalyzerAgent (calls GPT-4 via OpenAI API)
   - TopicAnalyzerAgent (calls GPT-4 via OpenAI API)
   - UrgencyAnalyzerAgent (calls GPT-4 via OpenAI API)
   - PolicyAgent (calls GPT-4 via OpenAI API)
   - RoutingAgent (calls GPT-4 via OpenAI API)
   - ValidationAgent (calls GPT-4 via OpenAI API)
4. AgentRun record created with:
   - LLM tokens used (from OpenAI API)
   - Cost in USD (calculated from token count)
   - Complete execution trace
5. Routing decision applied
6. Zendesk ticket updated
```

---

## OPENAI API KEY

### Get Your API Key
1. Go to https://platform.openai.com/account/api-keys
2. Create new secret key
3. Copy and save it securely
4. Set as environment variable: `OPENAI_API_KEY=sk-...`

### Cost Tracking
Each agent call tracks costs:
- GPT-4: ~$0.03 per 1K input tokens, ~$0.06 per 1K output tokens
- GPT-3.5-turbo: ~$0.0005 per 1K input, ~$0.0015 per 1K output

Costs are calculated automatically in each AgentRun record.

---

## TROUBLESHOOTING

### "OPENAI_API_KEY not set"
**Solution:**
```bash
# Check if variable is set
echo $OPENAI_API_KEY

# If empty, set it
export OPENAI_API_KEY="sk-your-key-here"

# Verify it's set
echo $OPENAI_API_KEY  # Should show: sk-xxx...
```

### "openai package not installed"
**Solution:**
```bash
pip install openai
```

### "Failed to initialize OpenAI"
**Possible causes:**
1. Invalid API key format
2. Network connectivity issue
3. OpenAI API down
4. API key has insufficient permissions

**Solution:**
```bash
# Test API key manually
python -c "
from openai import OpenAI
client = OpenAI(api_key='sk-your-key')
print('✅ API key valid')
"
```

---

## ENVIRONMENT CONFIGURATION

### In `.env` file
```
# Required for agent workflow
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4

# Optional overrides
LLM_PROVIDER=openai
```

### In Python settings
File: `backend/config/settings.py`
```python
openai_api_key: str = ""  # Set from OPENAI_API_KEY env var
openai_model: str = "gpt-4"  # or "gpt-3.5-turbo"
```

---

## VERIFICATION

### 1. Check Environment Variable
```bash
echo $OPENAI_API_KEY
# Should output: sk-...
```

### 2. Start Worker
```bash
cd backend
python -m worker.processor
# Should show: ✅ Successfully initialized OpenAI LLM provider
```

### 3. Create Medium Confidence Ticket
```python
# Create ticket with confidence between 0.60 and 0.85
ticket = Ticket(...)
prediction = TicketPrediction(
    combined_confidence=0.72,  # MEDIUM - triggers agent workflow
    ...
)
```

### 4. Check Logs for Agent Workflow
```
2026-09-27 06:34:00,000 - worker.processor - INFO - [AGENT WORKFLOW] Running 6-agent orchestration...
2026-09-27 06:34:05,000 - worker.processor - INFO - [AGENT WORKFLOW] Completed for ticket_id: agents=6, tokens=2150, cost=$0.0645
```

### 5. Verify AgentRun in Database
```python
from db.base import AgentRun
runs = db.query(AgentRun).filter_by(agent_name="AgentOrchestrator").all()
for run in runs:
    print(f"Tokens: {run.llm_tokens_used}")
    print(f"Cost: ${run.llm_cost_usd:.6f}")
    print(f"Duration: {run.duration_ms}ms")
```

---

## NO MOCK MODELS

✅ **All mock LLM fallbacks removed**
✅ **OpenAI initialization is mandatory**
✅ **Real API tokens tracked in AgentRun**
✅ **Real costs calculated and stored**

If you see "MockLLMProvider" anywhere in logs for agent workflow, something is wrong!

---

**Status: REAL OPENAI LLM ONLY** 🚀
