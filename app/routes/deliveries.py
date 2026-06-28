from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_api_key
from app.config import get_settings
from app.routes.endpoints import webhook_endpoints
from app.schemas import DeliveryAttemptRead, EventRead, WebhookEndpointRead
from app.signing import build_signature_headers


router = APIRouter(
    prefix="/deliveries",
    tags=["deliveries"],
    dependencies=[Depends(require_api_key)],
)

delivery_attempts: list[DeliveryAttemptRead] = []

RETRY_DELAYS = [
    timedelta(minutes=1),
    timedelta(minutes=5),
    timedelta(minutes=30),
]


@router.get("", response_model=list[DeliveryAttemptRead])
def list_deliveries() -> list[DeliveryAttemptRead]:
    return delivery_attempts


@router.post("/{delivery_id}/attempt", response_model=DeliveryAttemptRead)
def attempt_delivery(delivery_id: str) -> DeliveryAttemptRead:
    delivery = _find_delivery(delivery_id)
    event = _find_event(delivery.event_id)
    endpoint = _find_endpoint(delivery.endpoint_id)
    settings = get_settings()
    attempted_at = datetime.now(UTC)

    delivery.status = "sending"
    delivery.attempt_number += 1
    delivery.last_attempt_at = attempted_at

    payload = {
        "id": event.id,
        "type": event.type,
        "data": event.data,
        "created_at": event.created_at.isoformat(),
    }
    headers = build_signature_headers(
        event_id=event.id,
        payload=payload,
        secret=settings.webhook_secret,
    )

    try:
        response = httpx.post(endpoint.url, json=payload, headers=headers, timeout=5.0)
    except httpx.HTTPError as exc:
        _mark_failed(delivery, attempted_at, error=str(exc))
        return delivery

    delivery.response_status_code = response.status_code
    delivery.response_body = response.text[:500]

    if 200 <= response.status_code < 300:
        delivery.status = "delivered"
        delivery.error = None
        delivery.next_attempt_at = None
    else:
        _mark_failed(
            delivery,
            attempted_at,
            error=f"Endpoint returned HTTP {response.status_code}",
        )

    return delivery


def queue_delivery(
    *,
    delivery_id: str,
    event_id: str,
    endpoint_id: str,
    created_at: datetime,
) -> DeliveryAttemptRead:
    delivery = DeliveryAttemptRead(
        id=delivery_id,
        event_id=event_id,
        endpoint_id=endpoint_id,
        status="queued",
        attempt_number=0,
        next_attempt_at=created_at,
        last_attempt_at=None,
        response_status_code=None,
        response_body=None,
        error=None,
        created_at=created_at,
    )
    delivery_attempts.append(delivery)
    return delivery


def _find_delivery(delivery_id: str) -> DeliveryAttemptRead:
    for delivery in delivery_attempts:
        if delivery.id == delivery_id:
            return delivery

    raise HTTPException(status_code=404, detail="Delivery not found")


def _find_event(event_id: str) -> EventRead:
    from app.routes.events import events

    for event in events:
        if event.id == event_id:
            return event

    raise HTTPException(status_code=404, detail="Event not found")


def _find_endpoint(endpoint_id: str) -> WebhookEndpointRead:
    for endpoint in webhook_endpoints:
        if endpoint.id == endpoint_id:
            return endpoint

    raise HTTPException(status_code=404, detail="Endpoint not found")


def _mark_failed(delivery: DeliveryAttemptRead, attempted_at: datetime, error: str) -> None:
    delivery.status = "failed"
    delivery.error = error

    retry_index = delivery.attempt_number - 1
    if retry_index < len(RETRY_DELAYS):
        delivery.next_attempt_at = attempted_at + RETRY_DELAYS[retry_index]
    else:
        delivery.next_attempt_at = None
