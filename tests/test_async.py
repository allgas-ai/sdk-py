"""AsyncAllgas parity: the same core paths as the sync client."""
from __future__ import annotations

import asyncio

import pytest
from helpers import async_client, json_

from allgas import AllgasConnectionError, NotFoundError, PendingApproval
import httpx


def run(coro):
    return asyncio.run(coro)


def test_async_headers_query_and_body():
    async def go():
        sdk, calls, _ = async_client([json_(202, {"success": True, "data": {}})], org="org-a", version="2026-11-01")
        await sdk.calls.create({"agent_id": "f", "to_number": "1", "country_code": "1"})
        await sdk.calls.list(status="completed", limit=5)
        await sdk.close()
        return calls

    calls = run(go())
    assert calls[0].headers["authorization"] == "Bearer ag_live_test_key"
    assert calls[0].headers["x-org-id"] == "org-a"
    assert calls[0].headers["api-version"] == "2026-11-01"
    assert calls[0].headers["idempotency-key"]
    assert str(calls[1].url) == "https://api.allgas.ai/api/v1/calls?status=completed&limit=5"


def test_async_retries_honour_retry_after_and_keep_the_key():
    async def go():
        sdk, calls, sleeps = async_client(
            [json_(429, {"error": "rate_limited"}, {"retry-after": "2"}), json_(201, {"id": "a"})]
        )
        out = await sdk.agents.create({"name": "A"})
        return out, calls, sleeps

    out, calls, sleeps = run(go())
    assert out == {"id": "a"}
    assert sleeps == [2]
    assert calls[0].headers["idempotency-key"] == calls[1].headers["idempotency-key"]


def test_async_errors_and_connection_errors():
    async def go():
        a, a_calls, _ = async_client([json_(404, {"error": "agent_not_found", "message": "No such Allgas"})])
        with pytest.raises(NotFoundError) as ei:
            await a.assistants.retrieve("x")
        assert ei.value.has_code("agent_not_found")
        assert str(a_calls[0].url) == "https://api.allgas.ai/api/v1/assistants/x"
        b, calls, _ = async_client([httpx.ConnectError("down")], max_retries=1)
        with pytest.raises(AllgasConnectionError):
            await b.wallet.retrieve()
        return calls

    assert len(run(go())) == 2


def test_async_pagination_and_pending_approval():
    async def go():
        sdk, _, _ = async_client([
            json_(200, {"data": [{"id": "a"}], "next_cursor": "c1", "has_more": True}),
            json_(200, {"data": [{"id": "b"}], "next_cursor": None, "has_more": False}),
        ])
        ids = [a["id"] async for a in sdk.agents.list_all()]
        held, _, _ = async_client([json_(202, {"status": "pending_approval", "approval_id": "h1", "approve_url": "u"})])
        res = await held.phone_numbers.rent({"phone_number": "+14155550142"})  # type: ignore[typeddict-unknown-key]
        return ids, res

    ids, res = run(go())
    assert ids == ["a", "b"]
    assert isinstance(res, PendingApproval) and res.approval_id == "h1"


def test_async_wait_for_approval():
    async def go():
        sdk, _, _ = async_client([json_(200, {"id": "h", "status": "pending"}), json_(200, {"id": "h", "status": "declined"})])
        waits = []

        async def sleep(s):
            waits.append(s)

        out = await sdk.wait_for_approval("h", interval=2, sleep=sleep)
        return out, waits

    out, waits = run(go())
    assert out["status"] == "declined"
    assert waits == [2]


def test_async_context_manager_closes_its_own_client():
    async def go():
        from allgas import AsyncAllgas

        async with AsyncAllgas(api_key="ag_live_x") as sdk:
            inner = sdk._client
        return inner.is_closed

    assert run(go()) is True
