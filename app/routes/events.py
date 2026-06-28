from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.database import get_db
from app.models import Event, WebhookEndpoint
from app.routes.deliveries import queue_delivery
from app.schemas import DeliveryAttemptRead, EventCreate, EventRead


router = APIRouter(
    prefix="/events",
    tags=["events"],
    dependencies=[Depends(require_api_key)],
)


@router.post("", response_model=EventRead, status_code=201)
def create_event(
    payload: EventCreate,
    idempotency_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Event:
    if idempotency_key:
        existing_event = db.query(Event).filter(Event.idempotency_key == idempotency_key).first()
        if existing_event:
            return existing_event

    created_at = datetime.now(UTC)
    event = Event(
        id=str(uuid4()),
        type=payload.type,
        data=payload.data,
        status="pending",
        idempotency_key=idempotency_key,
        created_at=created_at,
    )
    db.add(event)

    endpoints = db.query(WebhookEndpoint).filter(WebhookEndpoint.is_active.is_(True)).all()
    for endpoint in endpoints:
        queue_delivery(
            db=db,
            delivery_id=str(uuid4()),
            event_id=event.id,
            endpoint_id=endpoint.id,
            target_url=endpoint.url,
            created_at=created_at,
        )

    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=list[EventRead])
def list_events(db: Session = Depends(get_db)) -> list[Event]:
    return db.query(Event).all()


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: str, db: Session = Depends(get_db)) -> Event:
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return event


@router.get("/{event_id}/deliveries", response_model=list[DeliveryAttemptRead])
def list_event_deliveries(event_id: str, db: Session = Depends(get_db)) -> list:
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    from app.models import DeliveryAttempt

    return db.query(DeliveryAttempt).filter(DeliveryAttempt.event_id == event_id).all()
