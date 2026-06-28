from fastapi.testclient import TestClient

from app.main import app
from app.routes.debug import received_webhooks


def test_debug_webhook_receiver_stores_payload() -> None:
    received_webhooks.clear()
    client = TestClient(app)

    response = client.post(
        "/debug/webhook-receiver",
        json={"id": "evt_123", "type": "order.created", "data": {"order_id": "ord_123"}},
    )

    assert response.status_code == 204
    assert received_webhooks == [
        {"id": "evt_123", "type": "order.created", "data": {"order_id": "ord_123"}}
    ]


def test_list_received_webhooks() -> None:
    received_webhooks.clear()
    received_webhooks.append({"id": "evt_123"})
    client = TestClient(app)

    response = client.get("/debug/received-webhooks")

    assert response.status_code == 200
    assert response.json() == [{"id": "evt_123"}]
