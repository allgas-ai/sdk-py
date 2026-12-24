"""Not a test module: test_types.py runs mypy over it. Each `# type: ignore[code]` marks an error mypy must report
(--warn-unused-ignores fails the run if it does not)."""
from __future__ import annotations

from typing import Union

from typing_extensions import assert_type

from allgas import AsyncAllgas, Allgas, PendingApproval, SyncPaginator, WebhookEvent, verify_webhook
from allgas.types import (
    AgentSummary,
    AnyApproval,
    CallSummary,
    CaseStarted,
    CreateCallResponse,
    ListCallsResponse,
    MoveCrmRecordStageResponse,
    OrganizationMember,
    RetrieveCallResponse,
    SearchCrmRecordsBody,
    SearchCrmRecordsResponse,
    SendChatMessageResponse,
    StartChatConversationResponse,
    V1ChatContact,
    V1ChatConversation,
    V1ChatMessage,
    WebhookEndpoint,
)


def sync_checks(client: Allgas) -> None:
    listed = client.calls.list(limit=10)
    assert_type(listed, ListCallsResponse)
    assert_type(listed["data"][0], CallSummary)

    created = client.calls.create({"agent_id": "f", "to_number": "1", "country_code": "1"})
    assert_type(created, Union[CreateCallResponse, PendingApproval])
    if isinstance(created, PendingApproval):
        assert_type(created.approval_id, str)

    assert_type(client.agents.list_all(), SyncPaginator[AgentSummary])
    assert_type(client.chat.conversations.list_all(), SyncPaginator[V1ChatConversation])
    assert_type(client.chat.conversations.list_all_messages("c1"), SyncPaginator[V1ChatMessage])
    assert_type(client.chat.contacts.list_all(), SyncPaginator[V1ChatContact])

    # Chat start/send and case start can be held for approval too.
    sent = client.chat.conversations.send("c1", {"text": "hi"})
    assert_type(sent, Union[SendChatMessageResponse, PendingApproval])
    assert_type(client.chat.conversations.start({}), Union[StartChatConversationResponse, PendingApproval])
    assert_type(client.cases.start("a1"), Union[CaseStarted, PendingApproval])

    # Generated from the rest of the spec (G4): CRM, webhooks, organization, sales.
    assert_type(client.webhooks.list_all_endpoints(), SyncPaginator[WebhookEndpoint])
    assert_type(client.organization.list_all_members(), SyncPaginator[OrganizationMember])
    query: SearchCrmRecordsBody = {"q": "asha"}
    assert_type(client.crm.search_records(query), SearchCrmRecordsResponse)
    assert_type(client.crm.move_record_stage("r1", {"stage": "won"}), Union[MoveCrmRecordStageResponse, PendingApproval])
    assert_type(client.approvals.retrieve("p1"), AnyApproval)
    assert_type(client.approvals.list_all(), SyncPaginator[AnyApproval])
    assert_type(client.wait_for_approval("p1"), AnyApproval)

    assert client.sales.experimental is True

    assert_type(verify_webhook("{}", "t=1,v1=00", "whsec_x"), WebhookEvent)

    got = client.request("get", "/calls/{call_uuid}", path_params={"call_uuid": "x"})
    assert_type(got, RetrieveCallResponse)

    client.assistants.add_knowledge_base_document("a", {"name": "Refund policy"}, files={"file": b"x"})

    client.calls.create()  # type: ignore[call-arg]
    client.calls.create({"agent_id": "f"})  # type: ignore[typeddict-item]
    client.calls.list(limit="ten")  # type: ignore[arg-type]
    client.request("get", "/calls/{call_uuid}")  # type: ignore[call-overload]
    client.request("get", "/nope")  # type: ignore[call-overload]


async def async_checks(client: AsyncAllgas) -> None:
    got = await client.calls.retrieve("x")
    assert_type(got, RetrieveCallResponse)
    async for agent in client.agents.list_all():
        assert_type(agent, AgentSummary)
