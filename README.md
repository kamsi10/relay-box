# RelayBox

RelayBox is a local-first webhook delivery backend built with FastAPI, SQLite, SQLAlchemy, and a background worker.

It lets clients register webhook endpoints, submit events, and have those events delivered asynchronously with delivery tracking, retry scheduling, idempotency keys, and signed webhook payloads.

## Why This Project

Webhook delivery systems are common in payment platforms, notification systems, integration platforms, and internal event-driven services. RelayBox focuses on backend concerns that show up in real systems:

- Durable event storage
- Background processing
- Delivery audit logs
- Safe request retries with idempotency keys
- HMAC-signed webhook payloads
- Retry scheduling after failed deliveries

## Features

- API-key authentication with `X-API-Key`
- Webhook endpoint registration, lookup, update, and deactivation
- Event ingestion with optional `Idempotency-Key`
- SQLite persistence through SQLAlchemy models
- Delivery attempt records with response metadata
- Target URL snapshots for historical delivery accuracy
- HMAC-SHA256 signatures on outbound webhook requests
- Retry scheduling with backoff
- Local background worker for due deliveries
- Debug webhook receiver for local end-to-end demos
- pytest coverage for API, delivery, signing, and worker behavior

## Tech Stack

- Python 3.12+
- FastAPI
- SQLite
- SQLAlchemy
- Pydantic
- httpx
- pytest

## Architecture

```txt
Client
  |
  | POST /events
  v
FastAPI API
  |
  | stores event + queued delivery attempts
  v
SQLite database
  ^
  | scans due deliveries
  |
Background worker
  |
  | signed HTTP POST
  v
Webhook endpoint
```

## Getting Started

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

## Run Locally

Start the API in one terminal:

```bash
python -m uvicorn app.main:app --reload
```

Start the worker in a second terminal:

```bash
python -m app.worker
```

Open the API docs:

```txt
http://127.0.0.1:8000/docs
```

The app uses a local SQLite database file:

```txt
relaybox.db
```

## Authentication

Protected endpoints require:

```txt
X-API-Key: dev-relaybox-key
```

## Demo Flow

Use the interactive docs at `http://127.0.0.1:8000/docs`.

1. Create a webhook endpoint:

```json
{
  "url": "http://127.0.0.1:8000/debug/webhook-receiver",
  "description": "Local debug receiver"
}
```

2. Create an event:

```json
{
  "type": "order.created",
  "data": {
    "order_id": "ord_123",
    "total": 60
  }
}
```

3. Wait a few seconds for the worker to process the queued delivery.

4. Check received webhook payloads:

```txt
GET /debug/received-webhooks
```

## API Overview

```txt
GET    /health
POST   /endpoints
GET    /endpoints
GET    /endpoints/{endpoint_id}
PATCH  /endpoints/{endpoint_id}
POST   /events
GET    /events
GET    /events/{event_id}
GET    /events/{event_id}/deliveries
GET    /deliveries
POST   /deliveries/{delivery_id}/attempt
POST   /debug/webhook-receiver
GET    /debug/received-webhooks
```

## Key Design Choices

### Idempotency

`POST /events` accepts an optional `Idempotency-Key` header. Reusing the same key returns the original event instead of creating duplicate events and duplicate delivery attempts.

### Delivery Attempts

Each event creates delivery attempt records for active endpoints. Delivery attempts store status, response codes, response bodies, error messages, attempt counts, and retry timing.

### Target URL Snapshots

Each delivery stores a `target_url` snapshot. This preserves the exact destination used for that delivery even if the endpoint URL changes later.

### Webhook Signing

Outbound webhook requests include:

```txt
X-RelayBox-Event-Id
X-RelayBox-Signature
```

The signature is generated with HMAC-SHA256 so receivers can verify payload authenticity.

## Testing

```bash
pytest
```

Tests use an in-memory SQLite database, so they do not modify the local `relaybox.db` file.
