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

<!-- lead-level-notes:start -->

## Lead-Level Architecture Notes

### Problem

Automation products need to handle external triggers, user-defined workflow steps, retries, execution logs, and AI actions without tying everything to one synchronous request. The difficult part is execution state and observability, not the CRUD around workflows.

### Solution

The backend models workspaces, workflows, triggers, steps, executions, logs, and analytics. Webhooks enqueue background executions, the engine runs steps in order, and mock AI/actions make the architecture runnable without paid integrations.

### Architecture Overview

This is a portfolio/simulation project, but it is structured around the same boundaries a production team would care about:

- Frontend/client: External clients or frontend apps.
- Backend API: FastAPI routes stay thin and delegate business rules to services.
- Database: PostgreSQL is the source of truth for relational state, ownership, and auditability.
- Redis: Used where the project needs queues, Pub/Sub, cache-ready paths, or rate-limit-ready primitives.
- Background jobs: Workflow execution is asynchronous by design. Step retries are tracked near execution state so failed automations can be inspected and retried safely.
- Integrations: Mock providers are kept behind service boundaries so real vendors can be added without changing API contracts.
- Runtime flow: Requests validate identity and tenant access first, then call services that persist state, emit logs, and enqueue async work when needed.

Key components:

- FastAPI workflow and webhook API
- PostgreSQL for workflows, steps, executions, and logs
- Redis broker plus worker for async execution
- Execution engine with action runners
- Mock AI and mock HTTP integrations
- Workspace RBAC and webhook secret validation

### Mermaid Diagrams

#### System Overview

```mermaid
flowchart LR
  Client[API clients] --> API[FastAPI backend]
  SDK[SDKs or integrations] --> API
  API --> DB[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> Logs[Audit and execution logs]
  Redis --> Async[Workers or realtime consumers]
  Async --> DB
  API --> Mock[Mock external integrations]
```

#### Workflow Execution Flow

```mermaid
sequenceDiagram
  participant Trigger as Webhook/manual trigger
  participant API
  participant DB as PostgreSQL
  participant Redis
  participant Worker
  participant Engine
  Trigger->>API: Start workflow execution
  API->>DB: Create queued execution
  API->>Redis: Enqueue execution job
  Worker->>Engine: Run ordered steps with context
  Engine->>DB: Write step outputs and logs
  Worker->>DB: Mark execution completed or failed
```

### Lead-Level Engineering Decisions

- FastAPI keeps the API surface explicit, typed, and easy to document through OpenAPI.
- PostgreSQL is used for durable relational state because the core domain depends on ownership, filtering, constraints, and audit history.
- Service and repository layers keep route handlers small and make permission checks, workflows, and business rules easier to test.
- Redis is used for lightweight async coordination, Pub/Sub, cache-ready access patterns, or rate limiting depending on the product shape.
- Pydantic schemas define clear input/output contracts and avoid leaking ORM details into HTTP responses.
- Docker Compose keeps the local runtime close to a real deployment without hiding the moving parts.
- The project would need Kafka or another event stream when message volume, replay, ordering, or cross-service consumers outgrow Redis queues or Pub/Sub.
- Kubernetes would make sense once multiple API/worker replicas, autoscaling, secrets management, and rollout strategy become operational concerns.
- Object storage becomes necessary when user-uploaded files, exports, or artifacts should not live on local disk.

### Production Considerations

- Rate limiting should be applied to authentication, public ingestion, webhook, and API-key protected endpoints.
- Important POST endpoints should support idempotency keys when clients may retry after timeouts.
- Workers should record retry attempts, terminal failures, and enough context for support/debugging.
- Structured logging should include request IDs, actor IDs, tenant/workspace IDs, and resource IDs where safe.
- Health checks should distinguish process health from dependency readiness for database, Redis, and workers.
- Error responses should stay consistent and avoid leaking internal exception details.
- Pagination and filtering should be mandatory for list endpoints that can grow with customer usage.
- Validation should happen at the API boundary and again inside domain services for sensitive state transitions.
- Audit logs should be append-only from the application's point of view and easy to filter by actor/action/resource.

### Security Considerations

- JWT secrets and database credentials belong in environment variables or a secret manager, never in source code.
- Passwords should be hashed with a slow password hashing algorithm and never logged.
- API keys should be shown only once, stored hashed, scoped to the smallest useful surface, and revocable.
- RBAC or workspace membership checks should happen before returning or mutating tenant-owned resources.
- Tenant/workspace isolation should be tested with explicit cross-tenant access attempts.
- Input validation should cover request bodies, path parameters, uploaded files, and integration payloads.
- Safe defaults matter: deny by default, keep production actions stricter, and prefer explicit allow lists.
- The most important security boundary in this project is workspace permissions and webhook secret validation.

### Observability

- Request logs should capture method, path, status, latency, and correlation ID.
- Domain logs should capture state transitions such as queued, processing, completed, failed, revoked, or retried.
- Audit logs explain who changed what and when.
- Metrics/analytics endpoints provide a product-facing view of usage, failure rates, and operational health.
- `/health` gives a basic load balancer check; production would add dependency checks and build/version metadata.
- Error tracking can be mocked locally, but production should send exceptions to Sentry or a similar system.
- Realtime log streams, where present, are for operator feedback and should not replace persisted logs.

### Scaling Strategy

- MVP: one API instance, one PostgreSQL database, one Redis instance, and one worker process is enough to validate the product shape.
- Next step: run multiple API replicas, separate worker queues by workload, and add indexes for tenant ID, status, timestamps, and foreign keys.
- Caching: cache read-heavy reference data carefully and keep invalidation tied to writes or versioned configs.
- Queues: keep short jobs on Redis; move to Kafka, Redpanda, or a managed queue when replay, ordering, or long retention are needed.
- Database: use connection pooling, query plans, and read replicas before introducing unnecessary data stores.
- Horizontal scaling should preserve tenant isolation, idempotency, and clear ownership of background jobs.
- This system would most likely need a stronger event backbone when high webhook volume or long-running workflow steps.

### Future Improvements

- Add durable step-level idempotency keys
- Add a visual workflow editor schema contract
- Move high-volume webhook ingestion to Kafka or a stream processor
- Kubernetes manifests or Helm charts once runtime topology matters.
- OpenTelemetry traces across API, workers, database calls, and external integrations.
- Sentry or another error tracker for production exception triage.
- Prometheus and Grafana dashboards for latency, queue depth, throughput, and failure rates.
- More contract and integration tests around permission boundaries and failure paths.

<!-- lead-level-notes:end -->
