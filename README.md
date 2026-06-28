# RelayBox

RelayBox is a backend learning project: a webhook delivery platform that accepts events, stores them, and delivers them to registered webhook URLs using a local background worker.

The project is intentionally local-first:

- FastAPI for the HTTP API
- SQLite for local persistence
- SQLAlchemy for database models and queries
- A separate worker process for background delivery attempts
- pytest for automated tests

## Features

- API-key protected endpoints
- Webhook endpoint registration and deactivation
- Event ingestion
- Idempotency keys for safe client retries
- Delivery attempt records
- Retry scheduling with backoff
- Webhook signing with HMAC-SHA256
- Debug webhook receiver for local testing
- SQLite-backed persistence
- Local background worker

## Requirements

- Python 3.12+
- Git

## Setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project:

```bash
pip install -e ".[dev]"
```

## Run The API

Terminal 1:

```bash
python -m uvicorn app.main:app --reload
```

Open:

- Health check: http://127.0.0.1:8000/health
- Interactive API docs: http://127.0.0.1:8000/docs

The API uses this local database by default:

```txt
relaybox.db
```

## Run The Worker

Terminal 2:

```bash
python -m app.worker
```

The worker scans for due delivery attempts and sends webhooks in the background.

## API Key

Protected routes require this header:

```txt
X-API-Key: dev-relaybox-key
```

## Local Demo Flow

1. Start the API.
2. Start the worker.
3. In `/docs`, create an endpoint:

```json
{
  "url": "http://127.0.0.1:8000/debug/webhook-receiver",
  "description": "Local debug receiver"
}
```

4. Create an event:

```json
{
  "type": "order.created",
  "data": {
    "order_id": "ord_123",
    "total": 60
  }
}
```

5. Wait a few seconds for the worker.
6. Check `GET /debug/received-webhooks`.

You should see the delivered webhook payload.

## Run Tests

```bash
pytest
```

Tests use a temporary in-memory SQLite database, so they do not affect `relaybox.db`.
