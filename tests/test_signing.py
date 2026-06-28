from app.signing import build_signature_headers


def test_build_signature_headers_are_stable() -> None:
    payload = {
        "id": "evt_123",
        "type": "order.created",
        "data": {"order_id": "ord_123"},
    }

    first = build_signature_headers(
        event_id="evt_123",
        payload=payload,
        secret="secret",
    )
    second = build_signature_headers(
        event_id="evt_123",
        payload=payload,
        secret="secret",
    )

    assert first == second
    assert first["X-RelayBox-Event-Id"] == "evt_123"
    assert first["X-RelayBox-Signature"].startswith("sha256=")
