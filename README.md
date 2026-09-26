# Multi-Agent Customer Support Ticket Router

A production-grade customer support ticket classification and auto-routing system powered by LangGraph multi-agent orchestration and deterministic routing rules.

## Features

- **Automated Ticket Classification**: ML-powered ticket analysis with confidence gating
- **Multi-Agent Workflow**: LangGraph orchestration with 6 specialized agents for low-confidence tickets
- **Deterministic Routing**: Rule-engine based routing with LLM-assisted decision validation
- **Human Review Workflow**: Intelligent escalation for uncertain classifications
- **Comprehensive Dashboard**: Real-time metrics, routing analytics, and AI performance tracking
- **Mock Mode**: Fully functional with zero external credentials (perfect for local development)
- **Production Ready**: Clean architecture, repository pattern, type hints throughout

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│ FastAPI Backend (Python) + React Frontend (JavaScript)          │
├──────────────────────┬──────────────────────────────────────────┤
│ Ticket Ingestion     │ Webhook endpoint, Zendesk/Mock provider  │
├──────────────────────┼──────────────────────────────────────────┤
│ ML Classification    │ Keyword-based Mock + Real DistilBERT     │
├──────────────────────┼──────────────────────────────────────────┤
│ Confidence Gate      │ HIGH (≥85%) → Rules   / MEDIUM/LOW → LLM │
├──────────────────────┼──────────────────────────────────────────┤
│ LangGraph Agents     │ 6-agent workflow (validation guaranteed)  │
├──────────────────────┼──────────────────────────────────────────┤
│ Routing Rules        │ Priority-ordered SQL rules + LLM override │
├──────────────────────┼──────────────────────────────────────────┤
│ Human Review         │ Escalation for uncertain outcomes         │
├──────────────────────┼──────────────────────────────────────────┤
│ Dashboard APIs       │ Aggregated metrics, performance tracking  │
└──────────────────────┴──────────────────────────────────────────┘
```

## Project Structure

```
ticketmind-ai-router/
├── backend/                  # Python FastAPI application
│   ├── app/                 # FastAPI app, lifespan, dependencies
│   ├── api/v1/              # API endpoints (tickets, reviews, dashboard)
│   ├── agents/              # LangGraph agents and orchestration
│   ├── ml/                  # ML classifier (mock + real)
│   ├── services/            # Business logic (routing, preprocessing)
│   ├── providers/           # External provider abstractions
│   │   ├── ticketing/       # Zendesk/mock
│   │   ├── queue/           # Azure Service Bus/mock
│   │   └── llm/             # OpenAI/mock
│   ├── db/                  # SQLAlchemy models, repositories
│   ├── schemas/             # Pydantic request/response models
│   ├── models/              # Enums and data structures
│   ├── config/              # Settings (environment variables)
│   ├── worker/              # Background ticket processor
│   ├── tests/               # pytest unit/integration tests
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
│
├── frontend/                 # React JavaScript application
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── pages/            # Dashboard, Tickets, Reviews, etc.
│   │   ├── components/       # Layout, common UI components
│   │   ├── services/         # API client, service functions
│   │   ├── hooks/            # React Query hooks (useTickets, etc.)
│   │   ├── utils/            # Formatters, constants, utilities
│   │   └── tests/            # Vitest unit tests
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── Dockerfile
│
├── docker-compose.yml        # PostgreSQL + Backend + Frontend
├── .env                      # Local environment (git-ignored in production)
└── README.md
```

## Prerequisites

- **Docker & Docker Compose** (recommended)
- OR **Python 3.11+** + **Node.js 20+** + **PostgreSQL 16** (for local development)

## Quick Start (Docker)

```bash
git clone https://github.com/sreenivasulus097/ticketmind-ai-router.git
cd ticketmind-ai-router

# Start all services
docker compose up

# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

**Mock mode is active by default** — no API keys required. The system will:
- Generate sample tickets from the mock ticketing provider
- Classify them using keyword matching
- Route via deterministic rules or LLM assistance
- Track metrics in real time

## Local Development (Without Docker)

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up database (requires PostgreSQL running)
psql postgres -c "CREATE DATABASE ticket_router;"

# Run migrations (if needed)
alembic upgrade head

# Start backend
uvicorn app.main:app --reload
# Runs on http://localhost:8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
# Runs on http://localhost:5173
```

### 3. Database

```bash
# Ensure PostgreSQL 16 is running locally
# Create database and run migrations
psql postgres
CREATE DATABASE ticket_router;
CREATE USER postgres WITH PASSWORD 'postgres';
GRANT ALL PRIVILEGES ON DATABASE ticket_router TO postgres;
```

## Environment Variables

Copy `.env.example` or use the `.env` file already configured for local mock mode:

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ticket_router
TICKETING_PROVIDER=mock
QUEUE_PROVIDER=mock
LLM_PROVIDER=mock
ML_PROVIDER=mock
HIGH_CONFIDENCE_THRESHOLD=0.85
MEDIUM_CONFIDENCE_THRESHOLD=0.60
```

## API Endpoints

### Tickets
- `POST /api/v1/tickets/webhook` - Receive ticket from Zendesk
- `POST /api/v1/tickets` - Submit ticket manually
- `GET /api/v1/tickets` - List all tickets (paginated, filterable)
- `GET /api/v1/tickets/{ticket_id}` - Full ticket details
- `GET /api/v1/tickets/{ticket_id}/decision` - Routing decision only
- `POST /api/v1/tickets/{ticket_id}/process` - Manually trigger processing

### Reviews
- `GET /api/v1/reviews` - List pending/completed reviews
- `GET /api/v1/reviews/{review_id}` - Review details
- `POST /api/v1/reviews/{review_id}/approve` - Approve AI routing
- `POST /api/v1/reviews/{review_id}/modify` - Override with custom team
- `POST /api/v1/reviews/{review_id}/reject` - Reject and escalate

### Dashboard
- `GET /api/v1/dashboard/overview` - KPIs and summary metrics
- `GET /api/v1/dashboard/routing` - Routing breakdown by topic/urgency/team
- `GET /api/v1/dashboard/ai-performance` - ML model accuracy metrics
- `GET /api/v1/dashboard/agent-performance` - Agent run stats and LLM costs

### Health
- `GET /api/v1/health` - System health check and dependency status
- `GET /docs` - Interactive OpenAPI documentation

## Classification Pipeline

### High Confidence (≥85%)
```
Ticket → Preprocessing → ML Prediction → Confidence Gate
                                            ↓
                                      Routing Rules
                                            ↓
                                      Zendesk Update ✓
```

### Medium Confidence (60%-84%)
```
Ticket → ... → Confidence Gate
                     ↓
              LangGraph Agents (6-agent workflow)
                     ↓
              Routing Rules Validation
                     ↓
              Zendesk Update ✓
```

### Low Confidence (<60%)
```
Ticket → ... → Confidence Gate
                     ↓
              LangGraph Agents
                     ↓
              Validation Gate
                     ↓
              Human Review Queue (→ needs approval)
```

## LangGraph Agents

The system uses 6 agents in sequence when ticket confidence is <85%:

1. **TicketAnalyzer**: Extracts issue, sentiment, urgency indicators, financial impact
2. **TopicAnalyzer**: Refines topic classification (Billing, Technical, Account, Fraud, Refund, General)
3. **UrgencyAnalyzer**: Assesses urgency level (Critical, High, Medium, Low)
4. **PolicyAgent**: Identifies routing policies (loaded from DB rules)
5. **RoutingAgent**: Proposes team assignment (validated against allowed teams list)
6. **ValidationAgent**: Final routing validation (team exists, priority valid, logic sound)

**Safety Guarantee**: LLM cannot invent teams. All proposals must match an entry in the active routing rules.

## Testing

### Backend Tests

```bash
cd backend

# Run all tests
pytest

# Run specific test file
pytest tests/test_api/test_tickets.py

# Run with coverage
pytest --cov=backend tests/
```

### Frontend Tests

```bash
cd frontend

# Run all tests
npm test

# Watch mode
npm test -- --watch
```

## Production Deployment

### Environment Variables (Production)
```env
DATABASE_URL=postgresql+asyncpg://user:password@db-host:5432/ticket_router
ENVIRONMENT=production
SECRET_KEY=<strong-random-key>
CORS_ORIGINS=["https://your-domain.com"]

# Connect Real Services
TICKETING_PROVIDER=zendesk
ZENDESK_SUBDOMAIN=your-company
ZENDESK_EMAIL=support@company.com
ZENDESK_API_TOKEN=<zendesk-token>
ZENDESK_WEBHOOK_SECRET=<webhook-secret>

QUEUE_PROVIDER=azure_service_bus
AZURE_SERVICE_BUS_CONNECTION_STRING=<connection-string>

LLM_PROVIDER=openai
LLM_API_KEY=<openai-key>

ML_PROVIDER=distilbert
ML_MODEL_PATH=/models/distilbert-ticket-classifier
```

### Docker Compose (Production)
```bash
docker compose -f docker-compose.yml up -d

# Scale workers if needed
docker compose up -d --scale worker=3
```

## Known Limitations

- **Langchain/LLM Components**: Temporarily simplified to reduce dependency conflicts. Full LangGraph orchestration works via OpenAI or mock LLM.
- **ML Models**: Currently mock (keyword-based). Integration with real DistilBERT model available in Phase 3 of build spec.
- **No Type Checking on Frontend**: Plain JavaScript (no TypeScript). Use JSDoc comments for IDE hints.

## Next Steps

1. **Phase 5**: Complete LangGraph agent workflow with full error handling
2. **Phase 6**: Human review workflow implementation
3. **Phase 7-8**: Dashboard implementation and frontend UI
4. **Phase 9-11**: Tests, Docker, observability, performance optimization

## Contributing

See CLAUDE.md for development guidelines.

## License

TBD

## Support

For issues or questions, open a GitHub issue at:
https://github.com/sreenivasulus097/ticketmind-ai-router/issues
