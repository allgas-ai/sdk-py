"""Webhook signature checks.

allgas signs every delivery with ``X-Webhook-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(secret, "<t>.<raw body>")>``
and names the event in ``X-Webhook-Event``.
:func:`verify_webhook` checks the signature in constant time and refuses deliveries whose timestamp is too far from
now, so a captured request cannot be replayed later.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from ._compat import TypedDict
from ._errors import AllgasSdkError

#: Webhook header names, by kind.
WEBHOOK_HEADERS: Dict[str, str] = {
    "signature": "X-Webhook-Signature",
    "event": "X-Webhook-Event",
    "delivery": "X-Webhook-Delivery",
    "timestamp": "X-Webhook-Timestamp",
}
#: Default largest gap, in seconds, between the signed timestamp and now.
DEFAULT_WEBHOOK_TOLERANCE = 300


class WebhookAgentFields(TypedDict, total=False):
    """The fields a call webhook's ``data`` uses to name the agent (``call.completed``, ``call.analyzed``, transcript
    events): ``agent_id`` / ``agent_name``.
    """

    #: The agent (assistant) that handled the call.
    agent_id: Optional[str]
    #: The agent's name, where the event carries one.
    agent_name: Optional[str]


class _WebhookEventBase(TypedDict):
    #: e.g. ``call.completed``, ``contact.created``, ``case.completed``.
    event: str
    #: When this delivery was sent.
    created_at: str
    #: The event's payload. Call events carry the WebhookAgentFields (``agent_id``, ``agent_name``, ...).
    data: Dict[str, Any]


class WebhookEvent(_WebhookEventBase, total=False):
    """The body of a webhook delivery."""

    #: Unique per event, and the same on every retry or redelivery of it: dedupe on it.
    event_id: str
    #: When the event happened.
    occurred_at: str
    #: The organization the event belongs to.
    org_id: str


class AllgasWebhookVerificationError(AllgasSdkError):
    """The delivery's signature is missing, malformed, wrong or too old. Answer the request with a 400."""


def parse_signature_header(header: str) -> Tuple[Optional[int], List[str]]:
    """Splits ``t=...,v1=...`` into its timestamp (None if missing) and v1 signatures."""
    timestamp: Optional[int] = None
    signatures: List[str] = []
    for part in header.split(","):
        k, sep, v = part.partition("=")
        if not sep:
            continue
        k, v = k.strip(), v.strip()
        if k == "t" and re.fullmatch(r"[0-9]+", v):
            timestamp = int(v)
        elif k == "v1" and v:
            signatures.append(v.lower())
    return timestamp, signatures


def sign_webhook_payload(secret: str, timestamp: Union[int, str], payload: Union[str, bytes]) -> str:
    """Hex HMAC-SHA256 of ``<timestamp>.<payload>``, the way allgas signs deliveries."""
    body = payload.encode("utf-8") if isinstance(payload, str) else bytes(payload)
    return hmac.new(secret.encode("utf-8"), f"{timestamp}.".encode("utf-8") + body, hashlib.sha256).hexdigest()


def _read_one(headers: Mapping[str, Any], name: str) -> Optional[str]:
    getter = getattr(headers, "get", None)
    # Case-insensitive mappings (httpx, requests, Starlette, Werkzeug) answer either spelling.
    if callable(getter):
        for candidate in (name, name.lower()):
            value = getter(candidate)
            if isinstance(value, (list, tuple)):
                value = value[0] if value else None
            if value:
                return str(value)
    want = name.lower()
    for k, v in headers.items():
        if isinstance(v, (list, tuple)):
            v = v[0] if v else None
        if str(k).lower() == want and v:
            return str(v)
    return None


def read_webhook_header(headers: Optional[Mapping[str, Any]], kind: str) -> Optional[str]:
    """Reads a webhook header: the ``X-Webhook-*`` name.

    Args:
        headers: The request's headers (any mapping; case-insensitive ones and plain dicts in any case).
        kind: ``"signature"``, ``"event"``, ``"delivery"`` or ``"timestamp"``.

    Returns:
        The header value, or None when it is not set.

    Example::

        event_name = read_webhook_header(request.headers, "event")  # "call.completed"
    """
    if kind not in WEBHOOK_HEADERS:
        raise ValueError(f"Unknown webhook header kind {kind!r}; expected one of {sorted(WEBHOOK_HEADERS)}.")
    if headers is None:
        return None
    return _read_one(headers, WEBHOOK_HEADERS[kind])


def verify_webhook(
    payload: Union[str, bytes],
    header: Optional[str] = None,
    secret: Union[str, Sequence[str]] = "",
    *,
    headers: Optional[Mapping[str, Any]] = None,
    tolerance: float = DEFAULT_WEBHOOK_TOLERANCE,
    now: Optional[float] = None,
) -> WebhookEvent:
    """Checks a webhook delivery and returns its parsed body.

    Args:
        payload: The raw request body, exactly as received (``request.get_data()``, ``await request.body()``).
            Not re-serialised JSON: that changes the bytes that were signed.
        header: The ``X-Webhook-Signature`` value. Or pass ``headers=`` to read it
            from the request's headers.
        secret: The endpoint's signing secret (``whsec_...``). Pass a list while you rotate secrets.
        tolerance: Largest gap between the signed timestamp and now, in seconds. Default 300.
        now: Current unix time (for tests).

    Raises:
        AllgasWebhookVerificationError: the signature is missing, malformed or wrong, or the timestamp is too old
            (or too far in the future).

    Example (Flask)::

        event = verify_webhook(request.get_data(), headers=request.headers, secret=os.environ["ALLGAS_WEBHOOK_SECRET"])
    """
    if not isinstance(payload, (str, bytes, bytearray)):
        raise AllgasWebhookVerificationError(
            "payload must be the raw request body (str or bytes), not parsed JSON: re-serialising changes the bytes "
            "that were signed."
        )
    secrets = [secret] if isinstance(secret, str) else list(secret)
    secrets = [s for s in secrets if s]
    if not secrets:
        raise AllgasWebhookVerificationError("Missing webhook signing secret.")

    value = header if header is not None else read_webhook_header(headers, "signature")
    if not value:
        raise AllgasWebhookVerificationError(
            f"Missing {WEBHOOK_HEADERS['signature']} header."
        )
    timestamp, signatures = parse_signature_header(value)
    if timestamp is None or not signatures:
        raise AllgasWebhookVerificationError(
            f"Malformed {WEBHOOK_HEADERS['signature']} header: expected t=<unix>,v1=<hex>."
        )

    current = time.time() if now is None else now
    if abs(current - timestamp) > tolerance:
        raise AllgasWebhookVerificationError("Webhook timestamp is outside the tolerance window.")

    body = payload.encode("utf-8") if isinstance(payload, str) else bytes(payload)
    ok = False
    for s in secrets:
        expected = sign_webhook_payload(s, timestamp, body).encode("ascii")
        # Check every pair, so the time taken does not reveal which one matched.
        for sig in signatures:
            if hmac.compare_digest(expected, sig.encode("utf-8", "replace")):
                ok = True
    if not ok:
        raise AllgasWebhookVerificationError("Webhook signature does not match.")

    try:
        event: WebhookEvent = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise AllgasWebhookVerificationError("Webhook body is not valid JSON.") from None
    return event
