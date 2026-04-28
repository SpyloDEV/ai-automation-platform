# AI Automation Platform

![CI](https://github.com/SpyloDEV/ai-automation-platform/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![Code style](https://img.shields.io/badge/code%20style-black-000000)

A production-style backend for an AI automation platform. It is inspired by the
backend concepts behind Zapier, Make, and n8n: authenticated workspaces,
workflow definitions, webhook triggers, ordered actions, background execution,
retry handling, structured logs, and analytics.

The project is intentionally backend-heavy. It focuses on the architecture a
startup would need before adding a visual workflow builder: clear service
boundaries, async SQLAlchemy, Alembic migrations, Redis-backed workers, JWT
security, test coverage, CI, and a clean OpenAPI surface.

## Tech Stack

- Python 3.11+
- FastAPI and Pydantic
- PostgreSQL with SQLAlchemy 2.0 async sessions
- Alembic migrations
- Redis and Celery for background jobs
- JWT authentication with hashed passwords
- Pytest, Ruff, and Black
- Docker and Docker Compose
- GitHub Actions CI

## Feature Overview

- Register, login, JWT access tokens, and current-user endpoint
- Workspaces with owner, admin, and member roles
- Workspace-scoped workflows and permission checks
- Workflow steps with ordered execution, JSON config, retry count, and timeout
- Trigger types: webhook, schedule, manual
- Action types: AI text classification, AI data extraction, HTTP request,
  database write, mock email, notification, delay
- Public webhook endpoint with secret validation and lightweight rate limiting
- Execution engine with step-by-step state, retries, logs, and failure handling
- Execution history, log retrieval, cancellation, and retry endpoints
- Mock AI service with classification, extraction, summary, and confidence
  scoring
- Analytics for workflows, success rates, failures, durations, and action usage

## Architecture

```mermaid
flowchart LR
    Client["API Client"] --> Routes["FastAPI Routes"]
    Webhook["Webhook Event"] --> Routes
    Routes --> Services["Service Layer"]
    Services --> Repositories["Repository Layer"]
    Repositories --> DB[("PostgreSQL")]
    Services --> Queue["Celery Task"]
    Queue --> Redis[("Redis")]
    Redis --> Worker["Worker"]
    Worker --> Engine["Workflow Executor"]
    Engine --> Actions["Action Runners"]
    Actions --> DB
```

Routes handle HTTP concerns and validation. Services own permissions and product
workflows. Repositories isolate database access. The engine loads ordered steps,
passes context forward, records step executions, writes logs, and marks the final
execution state.

## Workflow Execution

Execution starts from either a manual API call or a webhook. In local tests,
executions run inline so behavior is deterministic. In Docker or production-like
mode, the API stores a queued execution and dispatches a Celery job through
Redis.

Each step receives a context object:

```json
{
  "payload": {
    "text": "Invoice INV-100 total 499.00 due date Friday"
  },
  "previous_step": {},
  "steps": {}
}
```

Each completed step updates `previous_step` and stores its named output under
`steps`.

## Example Workflow

```json
{
  "workspace_id": "workspace_123",
  "name": "Inbound Lead Classifier",
  "description": "Webhook -> AI classify text -> mock CRM request -> notification",
  "trigger_type": "webhook",
  "steps": [
    {
      "step_type": "ai_text_classification",
      "name": "Classify inbound text",
      "retry_count": 1,
      "config": {}
    },
    {
      "step_type": "http_request",
      "name": "Send to CRM",
      "retry_count": 2,
      "config": {
        "method": "POST",
        "url": "https://api.example.test/crm/leads",
        "mock_response": {
          "accepted": true,
          "record_id": "lead_demo_001"
        }
      }
    },
    {
      "step_type": "create_notification",
      "name": "Notify ops",
      "config": {
        "title": "New classified lead"
      }
    }
  ]
}
```

## API Examples

Register:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "founder@example.com",
    "password": "SecurePass123!",
    "full_name": "Demo Founder"
  }'
```

Create a workspace:

```bash
curl -X POST http://localhost:8000/api/v1/workspaces \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Automation HQ"}'
```

Create a workflow:

```bash
curl -X POST http://localhost:8000/api/v1/workflows \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "workspace_id": "<workspace_id>",
    "name": "Document Intake Classifier",
    "description": "Classify inbound webhook text and notify ops.",
    "trigger_type": "webhook"
  }'
```

Run manually:

```bash
curl -X POST http://localhost:8000/api/v1/workflows/<workflow_id>/run \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"payload": {"text": "Invoice INV-100 total 499.00 due date Friday"}}'
```

Trigger by webhook:

```bash
curl -X POST http://localhost:8000/api/v1/webhooks/<workflow_id>/<webhook_secret> \
  -H "Content-Type: application/json" \
  -d '{"text": "Contract agreement requires signature by Monday"}'
```

## Example AI Output

```json
{
  "category": "invoice",
  "confidence": 0.92,
  "reason": "Detected invoice number, total amount, and due date"
}
```

## Example Execution Logs

```json
[
  {
    "level": "info",
    "message": "workflow started",
    "metadata": {"workflow_id": "workflow_123"}
  },
  {
    "level": "info",
    "message": "step started",
    "metadata": {"step_name": "Classify inbound text", "attempt": 1}
  },
  {
    "level": "info",
    "message": "step completed",
    "metadata": {"step_name": "Classify inbound text", "attempt": 1}
  },
  {
    "level": "info",
    "message": "workflow completed",
    "metadata": {}
  }
]
```

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Open:

- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Docker Setup

Run the API, PostgreSQL, Redis, and worker:

```bash
make dev
```

Run the worker separately:

```bash
make worker
```

Seed demo data:

```bash
make seed
```

Demo credentials:

- Email: `demo@example.com`
- Password: `DemoPassword123!`

## Testing

```bash
make lint
make test
```

The GitHub Actions workflow runs Ruff, Black, and Pytest on every push and pull
request.

## Folder Structure

```text
app/
  api/routes/       REST route modules
  core/             configuration, security, logging, errors
  db/               SQLAlchemy base and async session
  models/           SQLAlchemy ORM models and enums
  schemas/          Pydantic request and response models
  repositories/     database access layer
  services/         product workflows and permissions
  engine/           executor, step runner, and action implementations
  workers/          Celery app and background tasks
  utils/            small shared utilities
tests/              pytest suite
alembic/            migration environment and versions
scripts/            optional seed script
```

## Why This Is Useful for Startups

Automation platforms need much more than CRUD. They need safe multi-tenant
access, durable execution state, retry semantics, traceable logs, webhook
security, async workers, and useful operational analytics. This project shows
how those backend concerns fit together in a compact but realistic SaaS system.

## Backend Skills Demonstrated

- FastAPI application design with clean route boundaries
- Async SQLAlchemy 2.0 models and repositories
- Alembic migration workflow
- JWT auth and password hashing
- Workspace role checks and tenant isolation
- Workflow engine design with context passing
- Background worker architecture with Celery and Redis
- Error handling, logging, pagination, and OpenAPI quality
- Pytest coverage for product-critical flows
- Dockerized local development and CI-ready quality gates
