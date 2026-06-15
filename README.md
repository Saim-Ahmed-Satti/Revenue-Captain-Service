# Revenue Captain Service

An internal operations engine and API that evaluates candidate applications and school career-office communication routes to generate prioritized next-action queues. 

Developed with **FastAPI**, **SQLite (SQLAlchemy 2.0)**, **Pydantic v2**, and **pytest**.

---

## Architecture Overview

The system is designed using a **Clean Layered Architecture** that separates domain logic, database operations, and API interfaces. This promotes testability, modularity, and future scalability.

### Project Layout
```
├── data/
│   ├── applications.json          # Raw applications source data
│   ├── events.json                # Raw lifecycle events source data
│   └── school_routes.json         # Raw career office routing source data
├── src/
│   ├── api/                       # API layer (FastAPI routers, endpoints, config)
│   ├── db/                        # Database connectivity, WAL setup, and seed scripts
│   ├── domain/                    # Pure business logic, priority scoring, action hashing
│   ├── models/                    # SQLAlchemy declarative models
│   ├── repositories/              # Repository layer isolating SQL/ORM operations
│   ├── schemas/                   # Pydantic serialization and validation schemas
│   └── config.py                  # Environment-overridable settings
├── tests/                         # Isolated Pytest suite running against SQLite in-memory
├── Dockerfile                     # Multi-stage production container
├── docker-compose.yml             # Local orchestration with volumes and health checks
├── requirements.txt               # Pinned package dependency file
└── pyproject.toml                 # Pytest configuration and pythonpath mappings
```

### Flow of Execution (Worker Run)
1. **Trigger**: The worker is triggered via a `POST /worker/run` API request or CLI execution. A unique UUID `worker_run_id` is generated.
2. **Ingest**: In-memory representations of all candidate applications (with their associated events) and school routes are loaded from the database.
3. **Evaluate Candidates**:
   - **Academy Gate**: Bypasses any candidate whose `academy_lane != "entry_level"`, assigning them a `review_out_of_scope` action.
   - **Duplicate Detection**: Flags duplicates (matching candidate name + school, or matching artifact URL). The earliest `submitted_at` application is canonical. Non-canonical duplicates are assigned a `merge_duplicate_application` action and bypass all other rules.
   - **Rule Evaluation**: Verifies missing artifacts (`request_artifact`), weak evidence (`flag_weak_evidence`), missing compensation (`request_compensation_expectation`), contact bounces (`retry_contact`), and candidate staleness.
4. **Evaluate School Routes**:
   - Analyzes bounced offices (`retry_contact_route` or `escalate_school_route` if retries exceed 3).
   - Generates administrative actions for portal requirements (`register_portal`), posting costs (`review_cost_blocker`), and relationship staleness (`refresh_school_relationship`).
5. **Idempotent Storage & Sweep**:
   - Computes a deterministic `action_hash` = `SHA-256(action_type + target_type + target_id + reason)` for each proposed action.
   - If the action hash exists, the worker updates the `worker_run_id` (so it remains active) and skips duplicate insertion. If a previously resolved/superseded action re-occurs, it reactivates it to `pending`.
   - Sweeps and marks any old pending actions not regenerated in this run as `superseded`.
   - Decisions are recorded in the append-only `EventLog` for audit trails.

---

## Business Rules & Priority Scoring

Urgency scores range from **0 to 200+**. Items in the queues are ranked by `priority_score DESC`.

### Candidate Scoring Engine
* **Base Urgency**: `100.0`
* **Artifact Modifiers**: `+20` for having an artifact; `-30` for missing it (request artifact).
* **Technical Quality**: `-20` if evidence contains weak phrases (e.g. "did not provide tests").
* **Missing Compensation**: `-15` (request expectation).
* **Failed Communication**: `+25` if candidate email bounced (requires manual redirect).
* **Staleness**: `+15` if candidate is stale.
* **Academy Gate Penalty**: `-50` for out-of-scope applications.
* **CT Overlap**: `+10` for each hour of timezone overlap $\ge$ 4 hours (e.g., `"08:00-13:00 CT"` = 5 hours = `+50`).
* **Earliest Start**: `+5` if available to start within 14 days.

### School Route Scoring Engine
* **Base Urgency**: `50.0`
* **Route Bounce**: `+30` (critical communication failure).
* **Portal Required**: `+20` (blocks applications).
* **Cost Blocker**: `+25` (commercial agreement needed).
* **Stale Relationship**: `+10` (no contact for $\ge$ 30 days).
* **Retry Penalty**: `-5` per prior retry attempt (reduces spamming dead routes).

---

## Setup & Running Locally

### Prerequisites
* Python 3.11 or 3.12 installed.

### 1. Install Dependencies
```bash
# In the repository root
pip install -r requirements.txt
pip install pytest httpx
```

### 2. Run Database Seeding
The API automatically creates the SQLite database (`revenue_captain.db`) and seeds it with JSON sample files on startup if it is empty. No separate seeding command is required.

### 3. Run the FastAPI Server
```bash
uvicorn src.api.main:app --reload --port 8000
```
The API is now running locally at [http://127.0.0.1:8000](http://127.0.0.1:8000).
* Interactive Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 4. Running the Test Suite
Tests execute against a thread-safe, isolated, in-memory SQLite database using `StaticPool`.
```bash
pytest -v
```

---

## Running with Docker

### Using Docker Compose
Build, run, and seed the entire service with a single command:
```bash
docker-compose up --build
```
This maps a local volume `sqlite_data` to persist the SQLite database file outside the container.
* Health Check: The container exposes a health check that periodically calls `http://localhost:8000/health`.

---

## API Usage & Examples

### 1. GET /health
Retrieves the application status and asserts database connection readiness.
```bash
curl -X GET http://127.0.0.1:8000/health
```
**Example Response:**
```json
{
  "status": "online",
  "database": "healthy",
  "service": "revenue_captain"
}
```

### 2. POST /worker/run
Synchronously triggers the evaluation pipeline. It processes all applications and school routes, generates actions, deduplicates matching hashes, and supersedes outdated entries.
```bash
curl -X POST http://127.0.0.1:8000/worker/run
```
**Example Response:**
```json
{
  "worker_run_id": "cf9e11a0-b46e-420e-bcd1-8d40fb1ba0df",
  "started_at": "2026-06-15T01:23:12.481333Z",
  "completed_at": "2026-06-15T01:23:12.651042Z",
  "actions_generated": 6,
  "actions_deduplicated": 0,
  "applications_processed": 6,
  "school_routes_processed": 3
}
```

### 3. GET /queue
Retrieves the prioritized candidate and school route next-action queues.
```bash
# Fetch both queues
curl -X GET http://127.0.0.1:8000/queue

# Filter for candidates only
curl -X GET "http://127.0.0.1:8000/queue?target_type=candidate"
```
**Example Response (Filtered for candidate):**
```json
{
  "target_type": "candidate",
  "total_count": 1,
  "actions": [
    {
      "id": 1,
      "action_hash": "2f40b2f...",
      "action_type": "request_artifact",
      "target_type": "candidate",
      "target_id": "sample-app-002",
      "reason": "Candidate did not provide a working artifact URL.",
      "priority_score": 55.0,
      "status": "pending",
      "created_at": "2026-06-15T01:23:12.481333Z",
      "worker_run_id": "cf9e11a0-b46e-420e-bcd1-8d40fb1ba0df"
    }
  ]
}
```

### 4. GET /events
Retrieves the append-only audit trail logs. Supports filtering by `run_id`, `target_type`, and `target_id` to inspect why actions were generated or deduplicated.
```bash
curl -X GET "http://127.0.0.1:8000/events?target_id=sample-app-002"
```
**Example Response:**
```json
[
  {
    "id": 2,
    "worker_run_id": "cf9e11a0-b46e-420e-bcd1-8d40fb1ba0df",
    "event_type": "action_generated",
    "target_type": "candidate",
    "target_id": "sample-app-002",
    "detail": "Generated action 'request_artifact' with priority 55.0. Reason: 'Candidate did not provide a working artifact URL.'",
    "created_at": "2026-06-15T01:23:12.481333Z"
  }
]
```

---

## Production Scaling Improvements

For a production deployment handling hundreds of thousands of candidates and complex school routing logic, the following improvements are recommended:

### 1. Database: SQLite to PostgreSQL
* **Why**: SQLite is excellent for file-based lightweight services but lacks multi-connection write scalability. It locks the database file during writes, which can lead to connection timeouts during heavy worker executions.
* **Transition**: Use **PostgreSQL**. Swap the database URL in the environment variables and utilize SQLAlchemy's connection pooling (`pgbouncer` or built-in pool). Set transaction isolation levels to `READ COMMITTED` and use `SELECT FOR UPDATE` advisory locks to prevent concurrent worker instances from running duplicates at the exact same millisecond.

### 2. Background Processing: Distributed Workers
* **Why**: Triggering the evaluation synchronously inside an HTTP threadpool blocks the API response and risks HTTP request timeouts when evaluating thousands of candidates.
* **Transition**: Migrate the evaluation logic into a distributed task queue like **Celery**, **Dramatiq**, or **Temporal.io**. The API endpoint `POST /worker/run` will simply publish a task message and return a `202 Accepted` status with the task ID. Celery workers will consume this message, execute the worker cycle in the background, and update a task status registry.

### 3. Broker & Caching: Redis & RabbitMQ
* **Why**: Distributed workers require a message broker, and the `/queue` retrieval endpoints benefit from caching to avoid repeated complex database aggregations.
* **Transition**: 
  - Use **Redis** as a caching layer for `/queue` responses. Invalidate this cache immediately at the end of a worker run.
  - Use **RabbitMQ** or **AWS SQS** as the message broker for Celery due to their robust transaction guarantees and message persistence.

### 4. Poison Evaluations & Dead-Letter Queues (DLQ)
* **Why**: If a candidate payload has corrupt metadata that causes the worker service to crash during execution, the task will fail, retried, and crash again (retry storm).
* **Transition**: Configure a **Dead-Letter Queue (DLQ)** on the message broker. If a specific worker run task fails execution more than 3 times, move the message to the DLQ, notify the team, and prevent blocking the processing of other candidate queues.

### 5. Container Orchestration: Kubernetes
* **Why**: To scale API and Worker pods independently based on CPU/Memory loads.
* **Transition**: Package and deploy the application in **Kubernetes**:
  - **API Deployment**: Scaled dynamically via Horizontal Pod Autoscaler (HPA) targeting CPU utilization. Exposed via Ingress with TLS.
  - **Worker Deployment**: Scaled based on the backlog size of the RabbitMQ/SQS message queue (using KEDA autoscaler).
  - **CronJob**: Schedule worker executions periodically (e.g. every 5 minutes) by deploying a Kubernetes `CronJob` that publishes a trigger task to the broker.

### 6. Monitoring, Observability, and Alerting
* **Why**: To gain deep visibility into candidate progression rates, processing latencies, and service exceptions.
* **Transition**:
  - **Metrics**: Expose Prometheus metrics (e.g. using `prometheus-fastapi-instrumentator`) for HTTP latencies and custom worker metrics (`actions_generated_total`, `duplicate_candidates_merged_total`, `school_routes_escalated_total`).
  - **Structured Logging**: Log in structured JSON format instead of plain text, and forward logs to Elasticsearch, Datadog, or Grafana Loki.
  - **OpenTelemetry Tracing**: Implement OpenTelemetry tracing to track requests as they cross from the API endpoint, through the database, and into background tasks.
  - **Alerts**: Define Grafana/Alertmanager alerts to notify engineers via **PagerDuty** or Slack if the `/health` endpoint reports unhealthy status, if the background worker fails two consecutive runs, or if DLQ messages are generated.


### AI Disclosure
AI was used purely as a rapid boilerplate framework developer to write routine JSON IO structures and mock edge-case conditional loops. The architectural rules, idempotency state locks, and edge-case routing strategies were designed manually from first-principles software discipline.
