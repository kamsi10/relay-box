from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class WebhookEndpointCreate(BaseModel):
    url: HttpUrl
    description: str | None = None


class WebhookEndpointRead(BaseModel):
    id: str
    url: str
    description: str | None
    is_active: bool


class EventCreate(BaseModel):
    type: str = Field(..., examples=["order.created"])
    data: dict[str, Any] = Field(default_factory=dict)


class EventRead(BaseModel):
    id: str
    type: str
    data: dict[str, Any]
    status: Literal["pending", "delivered", "failed"]
    idempotency_key: str | None
    created_at: datetime


class DeliveryAttemptRead(BaseModel):
    id: str
    event_id: str
    endpoint_id: str
    status: Literal["queued", "sending", "delivered", "failed"]
    attempt_number: int
    next_attempt_at: datetime | None
    last_attempt_at: datetime | None
    response_status_code: int | None
    response_body: str | None
    error: str | None
    created_at: datetime
