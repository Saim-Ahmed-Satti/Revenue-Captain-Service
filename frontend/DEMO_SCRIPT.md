# Revenue Captain — Demo Presentation Script

**Duration:** 5–8 minutes  
**Setup:** Backend on `:8000`, dashboard on `:5173`, screen share browser tab.

---

## Introduction (30–45 seconds)

> "Hi — I'm going to walk you through Revenue Captain, a service I built that turns raw recruitment operations data into prioritized action queues.
>
> The operational problem is familiar: recruiters and school partnership teams have dozens of applications and career-office routes to manage, but not every item needs the same attention right now. Some candidates are duplicates. Some routes have bounced emails. Some applications are going stale.
>
> Revenue Captain reads applications, lifecycle events, and school route data, runs a rules engine, and outputs ranked queues — so teams work the highest-impact items first instead of triaging manually."

**What reviewers should notice:** Clear problem framing — prioritization over raw data storage.

---

## Dashboard Overview (45–60 seconds)

> "This is a lightweight demo dashboard I built on top of the API — it's not production UI, but it makes the system easy to show.
>
> At the top, summary cards give me an instant read on workload: how many candidate actions, how many school route actions, total queue size, and how many are high priority.
>
> The system status card confirms the API and database are healthy.
>
> Below that are two ranked queues — candidates on top, school routes below — sorted by priority score, highest first.
>
> At the bottom is the append-only event log. Every worker run is auditable: what was generated, what was deduplicated, what was superseded.
>
> This single view is what an ops lead would want Monday morning: what's broken, what's urgent, and what happened last time we ran the pipeline."

**Action:** Scroll slowly top to bottom.  
**What reviewers should notice:** One screen, no navigation, logic-first layout.

---

## Live Demo Flow (3–4 minutes)

### 1. Open dashboard & health check

**Action:** Open `http://localhost:5173`. Point to the green Healthy indicator.

> "I'll start with a refresh — the dashboard hits `/health`, `/queue`, and `/events` in parallel. Green means the API and SQLite database are up."

**What reviewers should notice:** System is live before any worker run.

---

### 2. First worker run

**Action:** Click **Run Worker**. Wait for the success banner.

> "I'm triggering the evaluation pipeline — same as `POST /worker/run`. The worker loads all applications and school routes, evaluates business rules, scores each action, and persists results idempotently."

**What reviewers should notice:** Success banner with counts — e.g. "Generated 6 actions. Processed 6 applications and 3 school routes."

---

### 3. Candidate queue

**Action:** Scroll to **Candidate Action Queue**. Point to top rows.

> "Candidates are ranked by priority score. The highest items float to the top.
>
> See this **Merge Duplicate** row with the amber highlight and Duplicate badge? That's duplicate detection — when two applications share a name and school or the same artifact URL, the non-canonical one gets a merge action at priority 90, and other rules are skipped for it.
>
> Further down you might see **Follow Up Candidate** or **Close as Stale** — those come from staleness rules based on `submitted_at` and lifecycle events.
>
> **Request Artifact** and **Flag Weak Evidence** handle missing or weak technical proof — that's the missing evidence detection path."

**What reviewers should notice:** Priority numbers, category badges, amber urgent rows.

---

### 4. School route queue

**Action:** Scroll to **School Route Queue**.

> "School routes are a separate queue with their own scoring model — base urgency is lower than candidates, but bounced routes and cost blockers still surface quickly.
>
> This **Retry Contact Route** with the Bounced badge — that's a career office email that failed delivery. The system recommends a retry instead of silently losing the relationship.
>
> **Register Portal** and **Review Cost Blocker** catch administrative blockers that stop placements before they become candidate-level problems."

**What reviewers should notice:** Institution names derived from route IDs, bounced/stale categories.

---

### 5. Event log

**Action:** Scroll to **Event Log**.

> "Every decision is logged. `action_generated` entries show what the worker created. This is append-only — we never mutate history, which matters for compliance and debugging.
>
> Notice the `worker_run_id` ties everything to a single execution."

**What reviewers should notice:** Scrollable recent events, typed event labels.

---

### 6. Idempotent second run (key moment)

**Action:** Click **Run Worker** again.

> "Now I'll run the worker a second time on unchanged data — this is the idempotency test.
>
> See the blue banner: *'No new actions generated. System state unchanged.'* Queue counts didn't jump. We didn't create duplicate rows.
>
> If I scroll the event log, I'll see `action_deduplicated` events — the worker recognized existing action hashes and skipped re-insertion. That's SHA-256 hashing on action type, target, and reason.
>
> In production, this means it's safe to run the worker on a schedule without spamming ops with duplicate tickets."

**What reviewers should notice:** Same queue size, deduplication events, zero `actions_generated` on second run.

---

## Testing Discussion (30–45 seconds)

> "The backend has a focused pytest suite — about ten test modules covering the rules that matter operationally:
>
> - **Duplicate detection** — canonical vs non-canonical applications
> - **Stale candidates** — follow-up and close-as-stale thresholds
> - **Missing evidence** — artifact and weak-evidence rules
> - **Bounced routes** — retry vs escalate logic
> - **School route rules** — portal, cost blocker, relationship staleness
> - **Academy gate** — out-of-scope filtering
> - **Idempotent rerun** — second worker pass creates no duplicate actions
> - **API integration tests** — health, queue, events, worker endpoints
>
> These tests run against in-memory SQLite, so they're fast and isolated. They reduce operational risk because every scoring change is regression-tested before it reaches a queue a human will act on."

---

## Production Improvements (30–45 seconds)

> "For production I'd evolve this in a few directions:
>
> **Data layer:** PostgreSQL instead of SQLite, with read replicas for queue queries.
>
> **Execution:** Redis or SQS for job dispatch, background workers instead of synchronous POST, and distributed locking so only one worker evaluates at a time.
>
> **Observability:** Datadog or similar for worker duration, queue depth, and deduplication rates.
>
> **Frontend:** Auth, role-based views, action completion workflows, filtering by recruiter or school, and real-time updates via WebSockets — but I'd keep the same information hierarchy: summary → queues → audit log."

---

## Closing (15–20 seconds)

> "So Revenue Captain takes messy operational inputs and produces a ranked, auditable action plan. The dashboard makes that tangible in under a minute, and the idempotent worker means it's safe to run repeatedly.
>
> Happy to dive into scoring logic, the rules engine, or any test case — thanks for watching."

---

# Interview Preparation — Concise Answers

### Why build a frontend for a backend assignment?

The backend value is in prioritized queues and idempotent processing — that's hard to appreciate from curl alone. A thin dashboard lets reviewers see ranking, categories, and deduplication in 30 seconds without reading test output.

### Why keep the frontend simple?

It's a demo surface, not a product. Simplicity keeps attention on business logic — scoring, deduplication, audit trails — rather than UI framework choices. Less code also means less to break during a live walkthrough.

### Why avoid charts?

Charts summarize trends; this system answers "what do I do right now?" Tables ranked by priority are more honest for an action queue. Charts would add visual noise without improving the demo narrative.

### How does the dashboard help operational teams?

Summary cards answer "how much work?" Queues answer "what first?" Category badges (Duplicate, Stale, Bounced) route items to the right playbook. The event log answers "why is this here?" and "did we already process this?"

### How does the UI reinforce idempotency?

The second **Run Worker** click shows an explicit idle message, unchanged queue counts, and `action_deduplicated` events in the log. Reviewers don't have to trust the implementation — they can see it.

### How would you evolve this dashboard in production?

Add authentication, action completion/resolution flows, filters and assignment, pagination for large queues, WebSocket refresh, and SLA indicators. Keep the same layout hierarchy; enrich data density and workflows, not visual complexity.
