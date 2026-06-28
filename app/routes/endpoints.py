from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_api_key
from app.database import get_db
from app.models import WebhookEndpoint
from app.schemas import WebhookEndpointCreate, WebhookEndpointRead, WebhookEndpointUpdate


router = APIRouter(
    prefix="/endpoints",
    tags=["endpoints"],
    dependencies=[Depends(require_api_key)],
)


@router.post("", response_model=WebhookEndpointRead, status_code=201)
def create_endpoint(
    payload: WebhookEndpointCreate,
    db: Session = Depends(get_db),
) -> WebhookEndpoint:
    endpoint = WebhookEndpoint(
        id=str(uuid4()),
        url=str(payload.url),
        description=payload.description,
        is_active=True,
    )
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)
    return endpoint


@router.get("", response_model=list[WebhookEndpointRead])
def list_endpoints(db: Session = Depends(get_db)) -> list[WebhookEndpoint]:
    return db.query(WebhookEndpoint).all()


@router.get("/{endpoint_id}", response_model=WebhookEndpointRead)
def get_endpoint(endpoint_id: str, db: Session = Depends(get_db)) -> WebhookEndpoint:
    endpoint = db.get(WebhookEndpoint, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    return endpoint


@router.patch("/{endpoint_id}", response_model=WebhookEndpointRead)
def update_endpoint(
    endpoint_id: str,
    payload: WebhookEndpointUpdate,
    db: Session = Depends(get_db),
) -> WebhookEndpoint:
    endpoint = db.get(WebhookEndpoint, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")

    update_data = payload.model_dump(exclude_unset=True)
    if "url" in update_data and update_data["url"] is not None:
        endpoint.url = str(update_data["url"])
    if "description" in update_data:
        endpoint.description = update_data["description"]
    if "is_active" in update_data and update_data["is_active"] is not None:
        endpoint.is_active = update_data["is_active"]

    db.commit()
    db.refresh(endpoint)
    return endpoint
