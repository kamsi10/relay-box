import httpx
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.routes import deliveries
from app.worker import process_due_deliveries


API_HEADERS = {"X-API-Key": "dev-relaybox-key"}


def test_worker_processes_due_delivery(monkeypatch) -> None:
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

    def fake_post(url: str, json: dict, headers: dict, timeout: float) -> httpx.Response:
        return httpx.Response(status_code=204, text="")

    monkeypatch.setattr(deliveries.httpx, "post", fake_post)

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        processed_count = process_due_deliveries(db=db)
    finally:
        db.close()

    assert processed_count == 1
    delivery = client.get("/deliveries", headers=API_HEADERS).json()[0]
    assert delivery["status"] == "delivered"
    assert delivery["attempt_number"] == 1
