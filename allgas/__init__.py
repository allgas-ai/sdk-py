"""Python SDK for the allgas API (https://api.allgas.ai/api/v1).

    from allgas import Allgas
    client = Allgas()  # reads ALLGAS_API_KEY
    for call in client.calls.list_all(status="completed"):
        print(call["call_uuid"])
"""
from . import types
from ._approval import PendingApproval, is_pending_approval
from ._client import Allgas, AsyncAllgas
from ._core import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRY_WAIT,
    DEFAULT_API_VERSION,
    honours_idempotency_key,
    idempotency_key,
)
from ._errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    AllgasApprovalTimeoutError,
    AllgasConnectionError,
    AllgasError,
    AllgasFieldError,
    AllgasSdkError,
    AllgasTimeoutError,
    InternalServerError,
    NotFoundError,
    PayloadTooLargeError,
    PaymentRequiredError,
    PermissionDeniedError,
    RateLimitError,
    code_for_status,
    parse_retry_after,
)
from ._generated.routes import AUTO_IDEMPOTENCY_ROUTES, IDEMPOTENT_WRITE_ROUTES
from ._pagination import AsyncPaginator, SyncPaginator
from ._types import AnyApproval, ApprovalHold, AllgasResponse
from ._version import __version__
from ._webhooks import (
    DEFAULT_WEBHOOK_TOLERANCE,
    WEBHOOK_HEADERS,
    AllgasWebhookVerificationError,
    WebhookAgentFields,
    WebhookEvent,
    parse_signature_header,
    read_webhook_header,
    sign_webhook_payload,
    verify_webhook,
)

__all__ = [
    "AUTO_IDEMPOTENCY_ROUTES",
    "DEFAULT_BASE_URL",
    "DEFAULT_WEBHOOK_TOLERANCE",
    "IDEMPOTENT_WRITE_ROUTES",
    "DEFAULT_MAX_RETRY_WAIT",
    "DEFAULT_API_VERSION",
    "WEBHOOK_HEADERS",
    "AnyApproval",
    "ApprovalHold",
    "AsyncAllgas",
    "AsyncPaginator",
    "AuthenticationError",
    "BadRequestError",
    "ConflictError",
    "AllgasApprovalTimeoutError",
    "AllgasConnectionError",
    "AllgasError",
    "AllgasFieldError",
    "AllgasResponse",
    "AllgasSdkError",
    "AllgasTimeoutError",
    "AllgasWebhookVerificationError",
    "InternalServerError",
    "NotFoundError",
    "PayloadTooLargeError",
    "PaymentRequiredError",
    "PendingApproval",
    "PermissionDeniedError",
    "RateLimitError",
    "SyncPaginator",
    "WebhookAgentFields",
    "WebhookEvent",
    "__version__",
    "code_for_status",
    "honours_idempotency_key",
    "idempotency_key",
    "is_pending_approval",
    "parse_retry_after",
    "parse_signature_header",
    "read_webhook_header",
    "sign_webhook_payload",
    "types",
    "verify_webhook",
]
