# Revenue Captain — Demo Dashboard

A minimal React dashboard for demonstrating the Revenue Captain backend during interviews and walkthroughs. This is **not** intended for production use.

## Prerequisites

- Node.js 18+ and npm
- Revenue Captain backend running on `http://127.0.0.1:8000`

## Quick Start

### 1. Start the backend

From the repository root:

```bash
# Create venv and install dependencies (first time only)
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt

# Run API server
uvicorn src.api.main:app --reload --port 8000
```

Or with Docker:

```bash
docker compose up
```

### 2. Start the frontend

```bash
cd frontend
npm install
cp .env.example .env   # optional — defaults to http://127.0.0.1:8000
npm run dev
```

Open **http://localhost:5173** in your browser.

## Demo Flow

1. **Refresh Data** — loads health, both queues, and the audit event log.
2. **Run Worker** — triggers `POST /worker/run`, then auto-refreshes all data.
3. **First run** — queues populate with prioritized candidate and school route actions.
4. **Second run** — shows idempotency: *"No new actions generated. System state unchanged."* and `action_deduplicated` entries in the event log.

### What to highlight

| UI area | Demo point |
|---------|------------|
| Summary cards | Total workload and high-priority count at a glance |
| Candidate queue | Duplicate merge, stale follow-ups, missing evidence |
| School route queue | Bounced routes, portal requirements, cost blockers |
| Amber row highlights | Urgent actions (duplicates, bounces, stale) |
| Category badges | Duplicate / Stale / Bounced / Evidence |
| Event log | Append-only audit trail with deduplication events |

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Backend API base URL |

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Development server on port 5173 |
| `npm run build` | Production build to `dist/` |
| `npm run preview` | Preview production build |

## Project Structure

```
frontend/
├── src/
│   ├── components/     # UI components
│   ├── services/       # API client
│   ├── types/          # TypeScript interfaces
│   ├── utils/          # Formatting and label helpers
│   ├── App.tsx         # Main dashboard
│   └── main.tsx        # Entry point
├── index.html
├── package.json
├── tailwind.config.js
└── vite.config.ts
```

## API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | System status card |
| GET | `/queue` | Candidate and school route queues |
| GET | `/events` | Worker audit event log |
| POST | `/worker/run` | Trigger evaluation pipeline |

No backend modifications are required — CORS is already configured to allow all origins.
