import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.routes import deliveries
from app.routes.deliveries import delivery_attempts
from app.routes.endpoints import webhook_endpoints
from app.routes.events import event_idempotency_index, events


API_HEADERS = {"X-API-Key": "dev-relaybox-key"}


def clear_state() -> None:
    delivery_attempts.clear()
    events.clear()
    event_idempotency_index.clear()
    webhook_endpoints.clear()


def test_event_creation_queues_delivery_for_each_endpoint() -> None:
    clear_state()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.org/webhooks/orders"},
    )

    response = client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )

    assert response.status_code == 201
    event_id = response.json()["id"]
    assert len(delivery_attempts) == 2
    assert {delivery.event_id for delivery in delivery_attempts} == {event_id}
    assert {delivery.status for delivery in delivery_attempts} == {"queued"}


def test_list_event_deliveries() -> None:
    clear_state()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )
    create_response = client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    event_id = create_response.json()["id"]

    response = client.get(f"/events/{event_id}/deliveries", headers=API_HEADERS)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_id"] == event_id


def test_list_all_deliveries() -> None:
    clear_state()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )
    client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )

    response = client.get("/deliveries", headers=API_HEADERS)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_attempt_delivery_marks_success(monkeypatch) -> None:
    clear_state()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )
    client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    delivery_id = delivery_attempts[0].id

    def fake_post(url: str, json: dict, headers: dict, timeout: float) -> httpx.Response:
        assert url == "https://example.com/webhooks/orders"
        assert json["type"] == "order.created"
        assert headers["X-RelayBox-Event-Id"] == json["id"]
        assert headers["X-RelayBox-Signature"].startswith("sha256=")
        assert timeout == 5.0
        return httpx.Response(status_code=204, text="")

    monkeypatch.setattr(deliveries.httpx, "post", fake_post)

    response = client.post(f"/deliveries/{delivery_id}/attempt", headers=API_HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "delivered"
    assert body["attempt_number"] == 1
    assert body["response_status_code"] == 204
    assert body["error"] is None
    assert body["next_attempt_at"] is None


def test_attempt_delivery_marks_failure_and_schedules_retry(monkeypatch) -> None:
    clear_state()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )
    client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    delivery_id = delivery_attempts[0].id

    def fake_post(url: str, json: dict, headers: dict, timeout: float) -> httpx.Response:
        assert headers["X-RelayBox-Signature"].startswith("sha256=")
        return httpx.Response(status_code=500, text="server error")

    monkeypatch.setattr(deliveries.httpx, "post", fake_post)

    response = client.post(f"/deliveries/{delivery_id}/attempt", headers=API_HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "failed"
    assert body["attempt_number"] == 1
    assert body["response_status_code"] == 500
    assert body["response_body"] == "server error"
    assert body["error"] == "Endpoint returned HTTP 500"
    assert body["next_attempt_at"] is not None
