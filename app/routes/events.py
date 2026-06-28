from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException

from app.auth import require_api_key
from app.routes.deliveries import delivery_attempts, queue_delivery
from app.routes.endpoints import webhook_endpoints
from app.schemas import DeliveryAttemptRead, EventCreate, EventRead


router = APIRouter(
    prefix="/events",
    tags=["events"],
    dependencies=[Depends(require_api_key)],
)

events: list[EventRead] = []
event_idempotency_index: dict[str, EventRead] = {}


@router.post("", response_model=EventRead, status_code=201)
def create_event(
    payload: EventCreate,
    idempotency_key: str | None = Header(default=None),
) -> EventRead:
    if idempotency_key and idempotency_key in event_idempotency_index:
        return event_idempotency_index[idempotency_key]

    created_at = datetime.now(UTC)
    event = EventRead(
        id=str(uuid4()),
        type=payload.type,
        data=payload.data,
        status="pending",
        idempotency_key=idempotency_key,
        created_at=created_at,
    )
    events.append(event)

    if idempotency_key:
        event_idempotency_index[idempotency_key] = event

    for endpoint in webhook_endpoints:
        if endpoint.is_active:
            queue_delivery(
                delivery_id=str(uuid4()),
                event_id=event.id,
                endpoint_id=endpoint.id,
                created_at=created_at,
            )

    return event


@router.get("", response_model=list[EventRead])
def list_events() -> list[EventRead]:
    return events


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: str) -> EventRead:
    for event in events:
        if event.id == event_id:
            return event

    raise HTTPException(status_code=404, detail="Event not found")


@router.get("/{event_id}/deliveries", response_model=list[DeliveryAttemptRead])
def list_event_deliveries(event_id: str) -> list[DeliveryAttemptRead]:
    event_exists = any(event.id == event_id for event in events)
    if not event_exists:
        raise HTTPException(status_code=404, detail="Event not found")

    return [delivery for delivery in delivery_attempts if delivery.event_id == event_id]
