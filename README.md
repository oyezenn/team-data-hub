# Team Data Hub

A single-developer web app for tracking team metrics from GitHub, PyPI, and Hacker News. Built with FastAPI, PostgreSQL, React, and Tailwind CSS.

## Architecture Overview

```mermaid
flowchart TB
    subgraph Client["Frontend (React + Vite + Tailwind)"]
        Login[Login Page]
        Dashboard[Dashboard]
        Admin[Admin Panel]
    end

    subgraph API["Backend (FastAPI)"]
        Auth[Auth Router\n/POST demo-login\n/GET me\n/POST logout]
        Dash[Dashboard Router\n/GET items\n/GET summary]
        Adm[Admin Router\n/POST teams\n/PUT sources\n/PATCH roles\n/GET raw-logs]
        Sync[Sync Router\n/POST sync/team\n/POST sync/scheduled]
        Pipeline[Pipeline\nfetchers → storage → processor]
    end

    subgraph Data["Data Layer"]
        PG[(PostgreSQL 16)]
        Raw[(raw_ingestions\nimmutable JSON)]
        Proc[(processed_items\nnormalized metrics)]
    end

    Login --> Auth
    Dashboard --> Dash
    Dashboard --> Sync
    Admin --> Adm
    Admin --> Dash

    Auth --> PG
    Dash --> Proc
    Adm --> PG
    Sync --> Pipeline
    Pipeline --> Raw
    Pipeline --> Proc

    style Client fill:#1e1e2e,color:#cdd6f4
    style API fill:#313244,color:#cdd6f4
    style Data fill:#45475a,color:#cdd6f4
```

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 22+
- PostgreSQL 16 (or use Docker Compose)

### Quick Start with Docker Compose
```bash
# Start all services (PostgreSQL + backend + frontend)
docker-compose up --build

# Access at http://localhost:8000
```

### Manual Development Setup

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Set environment variables
cp ../.env.example .env
# Edit .env with your values

# Run migrations (handled by docker-entrypoint-initdb.d in Docker)
# For manual: psql -d team_data_hub -f db/schema.sql && psql -d team_data_hub -f db/seed.sql

uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev  # Runs on http://localhost:5173 with Vite proxy to backend
```

### Running Tests
```bash
cd backend
# Install test dependencies
pip install pytest pytest-asyncio httpx pytest-mock

# Run all tests
pytest -v

# Run specific test modules
pytest tests/test_fetchers.py -v
pytest tests/test_processor.py -v
pytest tests/test_rbac.py -v
```

### Demo Accounts
| Email | Role | Team |
|-------|------|------|
| admin@demo.local | Admin | Backend Team |
| manager@demo.local | Manager | Frontend Team |
| member@demo.local | Member | Data Team |

## Database Design

### PostgreSQL 16 Schema

**Raw vs Processed Separation:**
- `raw_ingestions`: Immutable, append-only log of every provider response (success or error). Contains full JSON payload, provider name, team_id, status, fetched_at.
- `processed_items`: Normalized, queryable metrics derived from raw data. One row per metric (stars, downloads, mentions) with numeric_value for charting/aggregation.

**Why this separation:**
- Debugging: Full provider responses preserved for troubleshooting
- Reprocessing: Can re-run processor with new logic without re-fetching
- Audit trail: Complete history of what providers returned
- Performance: Aggregation queries run on normalized `processed_items`, not JSONB

**Indexing Strategy:**
```sql
-- raw_ingestions: time-series queries, provider filtering, team scoping
CREATE INDEX idx_raw_ingestions_team_fetched ON raw_ingestions (team_id, fetched_at DESC);
CREATE INDEX idx_raw_ingestions_provider_fetched ON raw_ingestions (provider, fetched_at DESC);

-- processed_items: dashboard queries (team + time range + metric type)
CREATE INDEX idx_processed_items_team_recorded ON processed_items (team_id, recorded_at DESC);
CREATE INDEX idx_processed_items_team_metric_recorded ON processed_items (team_id, metric_type, recorded_at DESC);
```

**Key Constraints:**
- UUID primary keys (globally unique, no enumeration)
- CHECK constraints on `role` (Admin/Manager/Member), `provider` (github/pypi/hackernews), `status` (success/error)
- Foreign keys with CASCADE on org→team, team→raw_ingestions, team→processed_items

## Role Permissions Matrix

| Action | Admin | Manager | Member |
|--------|-------|---------|--------|
| View own team dashboard | ✅ | ✅ | ✅ |
| View other teams in org | ✅ | ❌ | ❌ |
| Filter dashboard by team_id | ✅ | ❌ | ❌ |
| Update own team sources | ✅ | ✅ | ❌ |
| Update any team sources (in org) | ✅ | ❌ | ❌ |
| Create teams (in org) | ✅ | ❌ | ❌ |
| Update user roles (in org) | ✅ | ❌ | ❌ |
| View raw ingestion logs | ✅ | ❌ | ❌ |
| Trigger sync for own team | ✅ | ✅ | ❌ |
| Trigger sync for other teams | ✅ | ❌ | ❌ |
| Scheduled sync (cron) | ✅* | ❌ | ❌ |

*Requires `X-Sync-Secret` header matching `SYNC_CRON_SECRET` env var.

## Scaling to 3,000 Users

### Assumptions
- 3,000 active users across ~100 organisations
- 300 teams, each tracking 1 repo + 1 package + 1 keyword
- Scheduled sync runs hourly (3 providers × 300 teams = 900 API calls/hour)
- Dashboard: 50 concurrent users, 10 requests/second peak

### Architecture Decisions
- **Stateless API**: Horizontal scaling via load balancer (no sticky sessions)
- **Connection pooling**: SQLAlchemy `NullPool` for serverless; `QueuePool` for VMs
- **Read replicas**: Dashboard queries can route to read replicas
- **Caching**: Redis for session validation + dashboard summary (TTL 60s)
- **Async fetchers**: `httpx.AsyncClient` with connection pooling (10 connections)

### Monitoring & Troubleshooting
| Signal | Tool | Alert Threshold |
|--------|------|-----------------|
| API latency (p95) | Prometheus + Grafana | > 500ms |
| Error rate | Structured JSON logs → Loki | > 1% 5xx |
| Sync success rate | Custom metric from `raw_ingestions.status` | < 95% |
| DB connections | pg_stat_activity | > 80% pool |
| Queue depth | Celery/Redis (if async workers) | > 100 pending |

**Troubleshooting flow:**
1. Check `/health` endpoint (DB connectivity)
2. Query `raw_ingestions` for recent `status='error'` → inspect `raw_payload`
3. Check structured logs (request_id correlation) for stack traces
4. Verify provider API status (GitHub rate limit, PyPI 404, HN Algolia)

### Estimated Monthly Cloud Cost (USD / INR)

| Component | Spec | USD/mo | INR/mo (₹83) |
|-----------|------|--------|--------------|
| **App** | 2× Cloud Run (1 vCPU, 512MiB) | $15 | ₹1,245 |
| **DB** | Cloud SQL PostgreSQL (db-f1-micro, 10GB) | $7 | ₹581 |
| **Redis** | Memorystore (basic, 1GB) | $12 | ₹996 |
| **CDN/Static** | Cloud Storage + Cloud CDN | $3 | ₹249 |
| **Logging/Monitoring** | Cloud Logging + Monitoring | $8 | ₹664 |
| **Secrets** | Secret Manager (10 secrets) | $1 | ₹83 |
| **Network** | Egress ~50GB | $4 | ₹332 |
| **Total** | | **~$50** | **~₹4,150** |

*Costs assume GCP us-central1; AWS/Azure comparable. Free tiers may cover dev/small prod.*

## Security Notes

### Secret Hygiene
- All secrets via environment variables (`.env` never committed)
- `SESSION_SECRET` auto-generated in production (32+ bytes)
- Google OAuth credentials in Secret Manager / Docker secrets
- GitHub token optional (rate limit: 60→5000 req/hr)
- `SYNC_CRON_SECRET` required for scheduled sync endpoint

### Input Validation
- Pydantic models on all request bodies
- UUID path parameters (no integer ID enumeration)
- SQLAlchemy ORM (parameterized queries, no raw SQL)
- `tracked_repo`, `tracked_package`, `tracked_keyword` length-limited

### RBAC Enforcement
- Session cookie signed with `itsdangerous.TimestampSigner` (7-day expiry, HttpOnly, Secure, SameSite=Lax)
- Role checks at dependency level (`require_admin`, `require_manager_or_admin`, `require_own_team_or_admin`)
- Admin scoped to organisation (cannot access other orgs' data)
- Manager/Member scoped to team_id from session

### Known Limitations
1. **Single-org Admin scope**: Admin cannot manage users/teams across organisations (by design for Phase 1)
2. **No rate-limit handling for scheduled sync**: Hourly cron may hit GitHub 429 without backoff
3. **No background job queue**: Sync runs synchronously in request (blocks for ~3-5s)
4. **Frontend served by FastAPI**: No separate CDN in single-container deploy
5. **SQLite in tests**: Some PostgreSQL-specific features (JSONB, timezone) not fully exercised
6. **No email/password auth**: Only Google OAuth + demo accounts
7. **No audit logging**: Role changes, source updates not logged separately
8. **No data retention policy**: `raw_ingestions` grows unbounded

---

## Project Structure

```
team-data-hub/
├── backend/
│   ├── app/
│   │   ├── auth.py           # Session, OAuth, RBAC dependencies
│   │   ├── config.py         # Pydantic Settings (env-driven)
│   │   ├── database.py       # SQLAlchemy engine + session
│   │   ├── main.py           # FastAPI app + middleware + routers
│   │   ├── models.py         # SQLAlchemy 2.0 models
│   │   ├── pipeline/
│   │   │   ├── fetchers.py   # GitHub, PyPI, HN async fetchers
│   │   │   ├── processor.py  # JSON → normalized metrics
│   │   │   └── storage.py    # Raw ingestion persistence
│   │   └── routers/
│   │       ├── admin.py      # Team/user management (Admin only)
│   │       ├── auth.py       # Login, session, OAuth
│   │       ├── dashboard.py  # Items, summary (role-scoped)
│   │       └── sync.py       # Manual + scheduled sync
│   ├── db/
│   │   ├── schema.sql        # PostgreSQL DDL
│   │   └── seed.sql          # Demo orgs/teams/users
│   ├── tests/
│   │   ├── test_fetchers.py
│   │   ├── test_processor.py
│   │   ├── test_rbac.py
│   │   └── eval_cases.md     # Evaluation cases + weaknesses
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Charts, Tables, KPI Cards
│   │   ├── contexts/         # AuthContext, ToastContext
│   │   ├── pages/            # Login, Dashboard, AdminPanel
│   │   └── services/         # API client
│   └── package.json
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── .github/workflows/ci.yml
└── pyproject.toml            # Ruff + Black config
```

## CI/CD Pipeline

GitHub Actions (`.github/workflows/ci.yml`):
1. **Checkout** with `fetch-depth: 0` (for gitleaks history scan)
2. **Python 3.11** setup + cache pip
3. **Lint**: `ruff check .` + `black --check .`
4. **Test**: `pytest` with PostgreSQL service container
5. **Secret scan**: `gitleaks detect --source . --verbose`
6. **Docker build**: Verify multi-stage build succeeds

Run locally:
```bash
# Lint + format
ruff check . && black --check .

# Tests
cd backend && pytest -v

# Secret scan
gitleaks detect --source . --verbose

# Docker build
docker build -t team-data-hub .
```