# Distributed Job Queue

A background job queue built with FastAPI and PostgreSQL, with optional AI failure diagnosis.

## Features
- Priorities and idempotent job submission
- Multiple workers claiming jobs with `FOR UPDATE SKIP LOCKED`
- Retries with exponential backoff and a `dead` state
- Crash recovery using leases and heartbeats
- API key authentication
- LLM suggestion for failed jobs (optional)

## Architecture
```mermaid
flowchart LR
  Client --> API[FastAPI] --> DB[(PostgreSQL)]
  W1[Worker 1] <--> DB
  W2[Worker 2] <--> DB
  API -. failed job .-> LLM
```

## Run
```bash
docker compose up --build --scale worker=2
```
Open http://localhost:8000/docs. The default API key is `dev-key` (local use only).

```bash
curl -X POST localhost:8000/jobs -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"type":"word_count","payload":{"text":"hello job queue"}}'
curl localhost:8000/jobs/1 -H "X-API-Key: dev-key"
```

For AI diagnosis, set `ANTHROPIC_API_KEY` before starting, then call
`POST /jobs/{id}/diagnosis`. It sends the job's error text to the provider.

## Test
```bash
pip install -r requirements.txt
python -m pytest -q
```

## Design decisions and limits
- PostgreSQL is the queue, so there is no separate broker to keep in sync.
- Delivery is at-least-once: handlers with side effects must be idempotent.
- SQLite works for tests and single-worker runs only.
- No database migrations, rate limiting or per-user access yet.
