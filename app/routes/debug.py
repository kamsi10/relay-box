from typing import Any

from fastapi import APIRouter, Response, status


router = APIRouter(prefix="/debug", tags=["debug"])

received_webhooks: list[dict[str, Any]] = []


@router.post("/webhook-receiver", status_code=status.HTTP_204_NO_CONTENT)
def receive_webhook(payload: dict[str, Any]) -> Response:
    received_webhooks.append(payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/received-webhooks")
def list_received_webhooks() -> list[dict[str, Any]]:
    return received_webhooks
