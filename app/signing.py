import hashlib
import hmac
import json
from typing import Any


def build_signature_headers(
    *,
    event_id: str,
    payload: dict[str, Any],
    secret: str,
) -> dict[str, str]:
    payload_bytes = json.dumps(
        payload,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()

    return {
        "X-RelayBox-Event-Id": event_id,
        "X-RelayBox-Signature": f"sha256={digest}",
    }
