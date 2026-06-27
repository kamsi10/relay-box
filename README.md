# RelayBox

RelayBox is a backend learning project: a webhook delivery platform that accepts events, stores them, and eventually delivers them to registered webhook URLs using background jobs.

## What we are building first

The first checkpoint is intentionally small:

- A FastAPI application
- A `/health` endpoint
- Project settings loaded from environment variables
- Docker Compose config for PostgreSQL and Redis
- A test for the health endpoint

Once this foundation works, we will add database models, webhook endpoints, events, delivery attempts, workers, retries, and API-key authentication.

## Requirements

- Python 3.12
- Git
- Docker Desktop, for PostgreSQL and Redis

## Run locally without Docker

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project:

```bash
pip install -e ".[dev]"
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Open:

- API health check: http://127.0.0.1:8000/health
- Interactive API docs: http://127.0.0.1:8000/docs

## Run infrastructure with Docker

After Docker Desktop is installed and running:

```bash
docker compose up -d postgres redis
```

Later, once the app uses the database and queue, this will run the supporting services for local development.

## Run tests

```bash
pytest
```

## Learning Notes

FastAPI is the web framework. It receives HTTP requests and returns HTTP responses.

PostgreSQL will store durable data: endpoints, events, delivery attempts, and API keys.

Redis will act as a fast background-job queue. The API will create work, and a worker process will do the slow delivery work separately.
