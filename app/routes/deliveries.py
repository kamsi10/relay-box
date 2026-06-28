from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.config import get_settings
from app.database import get_db
from app.models import DeliveryAttempt, Event, WebhookEndpoint
from app.schemas import DeliveryAttemptRead
from app.signing import build_signature_headers


router = APIRouter(
    prefix="/deliveries",
    tags=["deliveries"],
    dependencies=[Depends(require_api_key)],
)

RETRY_DELAYS = [
    timedelta(minutes=1),
    timedelta(minutes=5),
    timedelta(minutes=30),
]


@router.get("", response_model=list[DeliveryAttemptRead])
def list_deliveries(db: Session = Depends(get_db)) -> list[DeliveryAttempt]:
    return db.query(DeliveryAttempt).all()


@router.post("/{delivery_id}/attempt", response_model=DeliveryAttemptRead)
def attempt_delivery(
    delivery_id: str,
    db: Session = Depends(get_db),
) -> DeliveryAttempt:
    delivery = _find_delivery(db, delivery_id)
    event = _find_event(db, delivery.event_id)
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
        response = httpx.post(delivery.target_url, json=payload, headers=headers, timeout=5.0)
    except httpx.HTTPError as exc:
        _mark_failed(delivery, attempted_at, error=str(exc))
        db.commit()
        db.refresh(delivery)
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

    db.commit()
    db.refresh(delivery)
    return delivery


def queue_delivery(
    *,
    db: Session,
    delivery_id: str,
    event_id: str,
    endpoint_id: str,
    target_url: str,
    created_at: datetime,
) -> DeliveryAttempt:
    delivery = DeliveryAttempt(
        id=delivery_id,
        event_id=event_id,
        endpoint_id=endpoint_id,
        target_url=target_url,
        status="queued",
        attempt_number=0,
        next_attempt_at=created_at,
        last_attempt_at=None,
        response_status_code=None,
        response_body=None,
        error=None,
        created_at=created_at,
    )
    db.add(delivery)
    return delivery


def _find_delivery(db: Session, delivery_id: str) -> DeliveryAttempt:
    delivery = db.get(DeliveryAttempt, delivery_id)
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")

    return delivery


def _find_event(db: Session, event_id: str) -> Event:
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return event


def _find_endpoint(db: Session, endpoint_id: str) -> WebhookEndpoint:
    endpoint = db.get(WebhookEndpoint, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    return endpoint


def _mark_failed(delivery: DeliveryAttempt, attempted_at: datetime, error: str) -> None:
    delivery.status = "failed"
    delivery.error = error

    retry_index = delivery.attempt_number - 1
    if retry_index < len(RETRY_DELAYS):
        delivery.next_attempt_at = attempted_at + RETRY_DELAYS[retry_index]
    else:
        delivery.next_attempt_at = None
