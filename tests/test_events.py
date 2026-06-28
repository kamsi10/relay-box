from fastapi.testclient import TestClient

from app.main import app
from app.routes.deliveries import delivery_attempts
from app.routes.endpoints import webhook_endpoints
from app.routes.events import event_idempotency_index, events


API_HEADERS = {"X-API-Key": "dev-relaybox-key"}


def clear_event_state() -> None:
    events.clear()
    event_idempotency_index.clear()


def test_create_event() -> None:
    clear_event_state()
    client = TestClient(app)

    response = client.post(
        "/events",
        headers=API_HEADERS,
        json={
            "type": "order.created",
            "data": {
                "order_id": "ord_123",
                "total": 60,
            },
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["type"] == "order.created"
    assert body["data"]["order_id"] == "ord_123"
    assert body["status"] == "pending"
    assert body["idempotency_key"] is None
    assert body["created_at"]


def test_create_event_with_idempotency_key_returns_same_event() -> None:
    clear_event_state()
    delivery_attempts.clear()
    webhook_endpoints.clear()
    client = TestClient(app)
    headers = API_HEADERS | {"Idempotency-Key": "order-created-ord-123"}
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )

    first_response = client.post(
        "/events",
        headers=headers,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    second_response = client.post(
        "/events",
        headers=headers,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json()["id"] == second_response.json()["id"]
    assert first_response.json()["idempotency_key"] == "order-created-ord-123"
    assert len(events) == 1
    assert len(delivery_attempts) == 1


def test_list_events() -> None:
    clear_event_state()
    client = TestClient(app)
    client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )

    response = client.get("/events", headers=API_HEADERS)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_event() -> None:
    clear_event_state()
    client = TestClient(app)
    create_response = client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    event_id = create_response.json()["id"]

    response = client.get(f"/events/{event_id}", headers=API_HEADERS)

    assert response.status_code == 200
    assert response.json()["id"] == event_id


def test_get_missing_event() -> None:
    clear_event_state()
    client = TestClient(app)

    response = client.get("/events/missing", headers=API_HEADERS)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_missing_api_key_is_rejected() -> None:
    clear_event_state()
    client = TestClient(app)

    response = client.get("/events")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing API key"
