from uuid import uuid4

from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.schemas import WebhookEndpointCreate, WebhookEndpointRead


router = APIRouter(
    prefix="/endpoints",
    tags=["endpoints"],
    dependencies=[Depends(require_api_key)],
)

webhook_endpoints: list[WebhookEndpointRead] = []


@router.post("", response_model=WebhookEndpointRead, status_code=201)
def create_endpoint(payload: WebhookEndpointCreate) -> WebhookEndpointRead:
    endpoint = WebhookEndpointRead(
        id=str(uuid4()),
        url=str(payload.url),
        description=payload.description,
        is_active=True,
    )
    webhook_endpoints.append(endpoint)
    return endpoint


@router.get("", response_model=list[WebhookEndpointRead])
def list_endpoints() -> list[WebhookEndpointRead]:
    return webhook_endpoints
