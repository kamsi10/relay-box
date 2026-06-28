from fastapi.testclient import TestClient

from app.main import app
from app.routes.endpoints import webhook_endpoints


API_HEADERS = {"X-API-Key": "dev-relaybox-key"}


def test_create_endpoint() -> None:
    webhook_endpoints.clear()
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
    webhook_endpoints.clear()
    client = TestClient(app)
    client.post(
        "/endpoints",
        headers=API_HEADERS,
        json={"url": "https://example.com/webhooks/orders"},
    )

    response = client.get("/endpoints", headers=API_HEADERS)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_missing_api_key_is_rejected() -> None:
    webhook_endpoints.clear()
    client = TestClient(app)

    response = client.get("/endpoints")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing API key"
