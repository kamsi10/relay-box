from fastapi.testclient import TestClient

from app.main import app


API_HEADERS = {"X-API-Key": "dev-relaybox-key"}


def create_endpoint(client: TestClient) -> dict:
    response = client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={
            "url": "https://example.com/webhooks/orders",
            "description": "Order events",
        },
    )
    return response.json()


def test_create_endpoint() -> None:
    client = TestClient(app)

    response = client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={
            "url": "https://example.com/webhooks/orders",
            "description": "Order events",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["url"] == "https://example.com/webhooks/orders"
    assert body["description"] == "Order events"
    assert body["is_active"] is True


def test_list_endpoints() -> None:
    client = TestClient(app)
    create_endpoint(client)

    response = client.get("/endpoints", headers=API_HEADERS)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_endpoint() -> None:
    client = TestClient(app)
    endpoint = create_endpoint(client)

    response = client.get(f"/endpoints/{endpoint['id']}", headers=API_HEADERS)

    assert response.status_code == 200
    assert response.json()["id"] == endpoint["id"]


def test_update_endpoint_can_deactivate() -> None:
    client = TestClient(app)
    endpoint = create_endpoint(client)

    response = client.patch(
        f"/endpoints/{endpoint['id']}",
        headers=API_HEADERS,
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_inactive_endpoint_does_not_receive_new_deliveries() -> None:
    client = TestClient(app)
    endpoint = create_endpoint(client)
    client.patch(
        f"/endpoints/{endpoint['id']}",
        headers=API_HEADERS,
        json={"is_active": False},
    )

    client.post(
        "/events",
        headers=API_HEADERS,
        json={"type": "order.created", "data": {"order_id": "ord_123"}},
    )
    response = client.get("/deliveries", headers=API_HEADERS)

    assert response.status_code == 200
    assert response.json() == []


def test_missing_endpoint_returns_404() -> None:
    client = TestClient(app)

    response = client.get("/endpoints/missing", headers=API_HEADERS)

    assert response.status_code == 404
    assert response.json()["detail"] == "Endpoint not found"


def test_missing_api_key_is_rejected() -> None:
    client = TestClient(app)

    response = client.get("/endpoints")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing API key"
