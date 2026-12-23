"""Hand-written types: response wrapper and approval names."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, Mapping, Optional, TypeVar, Union

from ._generated.schemas import ApiHold, Approval, McpConfirmationApproval, OutboundHoldApproval

T = TypeVar("T")

#: A held API request (`source: 'api_hold'`), as GET /approvals/{id} returns it to the caller that made it.
ApprovalHold = ApiHold

#: Anything GET /approvals and GET /approvals/{id} can answer. Check `source` before reading other fields:
#: 'api_hold' (ApprovalHold), 'outbound_hold' (a message or call held for a person), 'mcp_confirmation' (an AI
#: client's request waiting for the person it acts for). An Operator approval has no `source`.
AnyApproval = Union[Approval, ApiHold, OutboundHoldApproval, McpConfirmationApproval]


@dataclass
class AllgasResponse(Generic[T]):
    """A response together with its HTTP status and headers."""

    data: T
    status: int
    headers: Mapping[str, str] = field(repr=False)
    #: X-Request-Id.
    request_id: Optional[str] = None
    #: True when the API replayed a saved answer for the same Idempotency-Key.
    idempotent_replayed: bool = False
