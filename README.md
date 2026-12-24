# allgas Python SDK

Python client for the [allgas API](https://www.allgas.ai/docs) (`https://api.allgas.ai/api/v1`): calls, assistants,
voices, phone numbers, audiences, campaigns, wallet, do-not-call, CRM, Operator cases, approvals, agents, chat,
workspace settings, integrations and more.

- Sync (`Allgas`) and async (`AsyncAllgas`) clients on [httpx](https://www.python-httpx.org/), the only dependency.
- Typed: every request body, query parameter and response in the spec is a `TypedDict` (`allgas.types`), generated
  from the API's OpenAPI spec.
- Retries with backoff on network errors, 408, 429, 502, 503 and 504, honouring `Retry-After`; writes only when it is safe.
- `verify_webhook()` for signed webhook deliveries.
- Automatic `Idempotency-Key` on spending and outward writes, kept the same across retries.
- One iterator over every list style (cursor, offset, page, before, after).
- Typed exceptions for the API's error shapes; held writes come back as `PendingApproval`.

Python 3.9 or newer.

## Install

```sh
pip install allgas-ai
```

The distribution is called `allgas-ai`; you import `allgas`.

## Quickstart

```python
from allgas import Allgas, PendingApproval

client = Allgas()  # reads ALLGAS_API_KEY; or Allgas(api_key="ag_live_...")
# Note: test keys (ag_test_...) can read and build, but outward actions such as calls.create answer 403 `test_mode`.

# Place a call
call = client.calls.create({"agent_id": "8f14e45f-...", "to_number": "4155550142", "country_code": "1"})
if isinstance(call, PendingApproval):
    print("Waiting for a person to approve:", call.approve_url)
    outcome = client.wait_for_approval(call.approval_id)
    print(outcome["status"])  # succeeded | failed | declined | expired
else:
    call_uuid = call["data"]["call_uuid"]
    # Read it back
    c = client.calls.retrieve(call_uuid)
    print(c["data"]["status"])

# Every completed call, page by page under the hood
for summary in client.calls.list_all(status="completed", limit=100):
    print(summary["call_uuid"])

# A case's events, oldest first (pages follow next_after)
for event in client.cases.list_all_events("5c1e8f3a-9b2d-4a7e-8c6f-1d3b5a7e9f20"):
    print(event["seq"], event["type"])

# CRM
rec = client.contacts.create({"kind": "contact", "name": "Ada Lovelace", "phone": "+14155550142"})
client.contacts.add_note(rec["contact"]["id"], {"text": "Asked for a callback on Monday."})  # create/retrieve answer {"contact": {...}}
```

Async:

```python
import asyncio
from allgas import AsyncAllgas

async def main() -> None:
    async with AsyncAllgas() as client:
        agents = await client.agents.list(limit=20)
        async for conv in client.chat.conversations.list_all():
            print(conv["id"])

asyncio.run(main())
```

Use the client as a context manager (`with Allgas() as client:`) or call `client.close()` to release connections.

## Client options

| Option | Default | |
| --- | --- | --- |
| `api_key` | env `ALLGAS_API_KEY` | `ag_live_...` org key, `ag_test_...` test key, or OAuth `ag_oat_...` token |
| `base_url` | env `ALLGAS_API_BASE_URL`, else `https://api.allgas.ai/api/v1` | |
| `org` | none | `X-Org-Id` header, for tokens that can use more than one org |
| `version` | `"2026-11-01"` | `Api-Version` header (`DEFAULT_API_VERSION`, the version this SDK was built against); `None` sends none |
| `max_retries` | `2` | Retries after the first attempt |
| `timeout` | `60` | Seconds per attempt |
| `auto_idempotency` | `True` | Generate `Idempotency-Key` on spending/outward writes |
| `max_retry_after` | `60` | Longest `Retry-After` (seconds) to wait out; longer raises |
| `max_retry_wait` | `20` | Most seconds one request waits between its retries, `Retry-After` included |
| `default_headers` | none | Sent on every request |
| `http_client` | new `httpx.Client` | Bring your own (proxies, custom transport); the SDK does not close it |

Every method also takes the per-request keyword options `idempotency_key`, `org`, `version`, `max_retries`,
`timeout` and `extra_headers`, which override the client's setting for that call only. `extra_headers` can never
replace `Authorization`.

## Resources

| Attribute | Methods |
| --- | --- |
| `calls` | `create`, `list`, `list_all`, `retrieve`, `get_recording_url` |
| `assistants` | `list`, `list_all`, `create`, `retrieve`, `update`, `delete`, `list_knowledge_base`, `add_knowledge_base_document`, `post_call_analysis` |
| `voices` | `list`, `list_all`, `retrieve` |
| `phone_numbers` | `list`, `list_all`, `search_available`, `rent`, `retrieve`, `release` |
| `audiences` | `list`, `list_all`, `create`, `retrieve`, `archive`, `list_contacts`, `list_all_contacts`, `add_contacts`, `remove_contact` |
| `deployments` | `list`, `list_all`, `create_outbound`, `create_inbound`, `retrieve`, `stop`, `add_contacts`, `stop_inbound`, `analytics` |
| `wallet` | `retrieve`, `list_transactions`, `list_all_transactions` |
| `do_not_call` | `list`, `list_all`, `add`, `remove` |
| `contacts` | `list`, `list_all`, `create`, `retrieve`, `update`, `timeline`, `timeline_all`, `add_note`, `list_kinds`, `list_fields` |
| `cases` | `list`, `list_all`, `retrieve`, `list_events`, `list_all_events`, `start` |
| `approvals` | `list`, `list_all`, `retrieve`, `decide`, `approve`, `reject`, `wait` |
| `agents` | `list`, `list_all`, `create`, `draft`, `retrieve`, `save_draft`, `validate`, `test`, `publish`, `drive_test` |
| `chat` | `list_channels`; `chat.conversations`: `list`, `list_all`, `start`, `retrieve`, `list_messages`, `list_all_messages`, `send`; `chat.contacts`: `list`, `list_all`, `retrieve`, `update` |

### Coverage

<!-- generated:coverage:start (scripts/generate.py; do not edit by hand) -->
The SDK covers **393 of 393** operations in the spec (Allgas API v1):
74 through the hand-written methods above and 319 through generated ones, listed here.

| Property | Generated methods |
|---|---|
| `client.calls` | `hang_up`, `transfer`, `listen_to`, `search_transcripts`, `create_export`, `get_export`, `get_export_link` |
| `client.assistants` | `generate`, `get_flow`, `enable_flow`, `disable_flow`, `get_settings`, `get_variables`, `update_variables`, `update_handbook`, `update_speech_settings`, `update_draft`, `duplicate`, `get_share_link`, `create_share_link`, `update_share_link`, `get_stats`, `get_outcomes`, `publish`, `list_versions`, `get_version`, `diff_version`, `rollback_version`, `unpublish`, `rename_knowledge_document`, `remove_knowledge_document` |
| `client.audiences` | `update`, `unarchive` |
| `client.deployments` | `update_schedule`, `pause`, `resume` |
| `client.agents` | `rename`, `archive` |
| `client.chat` | `assign_conversation`, `send_attachment`, `close_conversation`, `reopen_conversation`, `hand_back_conversation`, `take_over_conversation`, `list_notes`, `list_all_notes`, `add_note`, `set_conversation_labels`, `list_labels`, `list_templates`, `list_broadcasts`, `list_all_broadcasts`, `create_broadcast`, `get_broadcast`, `start_broadcast`, `resume_broadcast`, `pause_broadcast`, `cancel_broadcast`, `get_agent`, `update_agent`, `test_agent` |
| `client.crm` | `get_setup`, `get_setup_plan`, `get_setup_doctor`, `dry_run_stage_gate`, `simulate_journey`, `get_filter_schema`, `search_records`, `query_records`, `count_records`, `count_records_by_stage`, `get_record`, `update_record`, `delete_record`, `merge_records`, `bulk_update_records`, `create_field`, `update_field`, `delete_field`, `create_stage`, `update_stage`, `delete_stage`, `get_record_timeline`, `get_stage_gate`, `list_record_documents`, `list_record_files`, `attach_file`, `get_forms_checklist`, `list_form_submissions`, `list_form_drafts`, `list_forms`, `list_follow_ups`, `list_all_follow_ups`, `get_follow_up_stats`, `get_my_work`, `list_document_templates`, `list_views`, `save_view`, `get_summary`, `get_stage_counts`, `get_speed`, `list_duplicates`, `ask`, `add_note`, `create_follow_up`, `update_follow_up`, `create_record`, `set_stage_check`, `assign_reference_no`, `set_document_status`, `save_form_draft`, `draft_document`, `move_record_stage`, `submit_form`, `create_form_link`, `create_upload_link`, `guess_import_columns`, `import_records`, `list_cases`, `list_all_cases`, `create_case`, `list_pipelines`, `get_case`, `update_case`, `move_case_stage`, `get_case_stage_gate`, `list_case_documents`, `get_case_forms_checklist`, `get_case_timeline`, `list_case_follow_ups`, `list_all_case_follow_ups`, `list_case_parties`, `add_case_party`, `update_case_party`, `remove_case_party`, `list_record_cases`, `list_record_relations`, `link_record_relation`, `unlink_record_relation` |
| `client.dialer` | `list_sessions`, `list_all_sessions`, `get_session`, `get_analytics`, `list_follow_ups`, `list_all_follow_ups`, `get_lead_brief`, `mark_follow_up_done`, `set_call_disposition`, `add_call_note` |
| `client.webhooks` | `list_endpoints`, `list_all_endpoints`, `create_endpoint`, `get_endpoint`, `update_endpoint`, `delete_endpoint`, `list_deliveries`, `list_all_deliveries`, `list_event_types`, `test_endpoint`, `redeliver_delivery`, `rotate_endpoint_secret`, `get_delivery` |
| `client.organization` | `list_my_organizations`, `get_my_permissions`, `get`, `list_members`, `list_all_members`, `list_integrations`, `list_all_integrations`, `list_api_keys`, `list_all_api_keys`, `create_api_key`, `get_usage`, `revoke_api_key` |
| `client.audit_log` | `list` |
| `client.invoices` | `list`, `list_all`, `create`, `get`, `update`, `record_payment`, `set_case`, `issue`, `send`, `void`, `get_contact_balance` |
| `client.agency` | `get`, `list_clients`, `list_all_clients`, `create_client`, `get_client`, `preview_client_close`, `close_client`, `suspend_client`, `resume_client`, `get_client_limits`, `set_client_limits`, `patch_client_limits`, `list_limits`, `list_all_limits`, `set_limits`, `get_usage`, `list_templates`, `list_template_pushes`, `list_all_template_pushes`, `push_template`, `get_template_push`, `list_signups`, `list_all_signups`, `approve_signup`, `reject_signup` |
| `client.settings` | `list_member_performance`, `remove_member`, `set_member_role`, `list_invitations`, `invite_member`, `revoke_invitation`, `list_sales_teams`, `create_sales_team`, `rename_sales_team`, `delete_sales_team`, `set_sales_team_members`, `set_sales_team_chat`, `list_team_views`, `set_team_view`, `list_branches`, `create_branch`, `branches_from_teams`, `set_branch_visibility`, `compare_branches`, `update_branch`, `delete_branch`, `set_branch_members`, `set_branch_teams`, `get_profile`, `update_profile`, `rename_workspace`, `set_logo`, `set_timezone`, `set_require_mfa`, `get_layout`, `set_layout`, `list_layout_scopes`, `set_role_layout`, `set_team_layout`, `set_person_layout`, `get_sso`, `verify_sso_domain`, `get_billing`, `list_plan_invoices`, `get_plan_invoice_pdf`, `get_billing_details`, `set_billing_details`, `get_billing_history`, `get_billing_history_all`, `check_minutes`, `get_auto_reload`, `set_auto_reload`, `list_do_not_call`, `add_do_not_call`, `check_do_not_call`, `remove_do_not_call`, `get_whats_new`, `get_alert_settings`, `update_alert_settings` |
| `client.integrations` | `list_connections`, `get_catalog`, `request_app`, `get_connection`, `rename_connection`, `remove_connection`, `get_activity`, `start_connect`, `start_shopify_connect`, `start_reconnect`, `test_connection`, `set_connection_settings`, `replay_event`, `get_meta_lead_ads`, `list_meta_pages`, `set_meta_pages`, `list_meta_forms`, `set_meta_form`, `send_meta_test_lead`, `list_triggers`, `get_sheet_columns`, `set_trigger`, `get_trigger_options`, `list_trigger_events`, `replay_trigger_event`, `list_trigger_batches`, `decide_trigger_batch` |
| `client.headless` | `list_handoffs`, `list_all_handoffs`, `create_handoff`, `get_handoff`, `send_payment_link`, `create_upload`, `get_upload`, `complete_upload`, `create_test_call`, `get_test_call`, `list_previews`, `list_all_previews`, `create_preview`, `revoke_preview` |
| `client.knowledge` | `get_workspace_map`, `explain_why`, `list_ai_notes`, `list_all_ai_notes`, `create_ai_note`, `update_ai_note`, `forget_ai_note`, `list_setup_templates`, `get_setup_template`, `preview_setup_template` |
| `client.flows` | `agent_setup`, `contact_import`, `campaign_launch`, `workspace_setup` |
| `client.sales` (experimental) | `list_plays`, `list_play_runs`, `list_all_play_runs`, `list_prospects`, `list_all_prospects`, `run_play`, `list_drafts`, `list_all_drafts`, `update_draft`, `skip_draft`, `list_threads`, `list_all_threads`, `get_thread`, `get_revenue_contact_brief`, `get_revenue_account_brief`, `list_revenue_meetings`, `list_revenue_signals`, `list_revenue_accounts`, `get_revenue_icp`, `get_revenue_agent_metric`, `get_revenue_ask_metric`, `get_revenue_usage`, `list_revenue_items`, `decide_revenue_item` |
<!-- generated:coverage:end -->

Generated methods are named after the spec's `operationId` without the area's noun, in snake_case, the same names
as the TypeScript SDK (`getAssistantFlow` is `client.assistants.get_flow`, `searchCrmRecords` is `client.crm.search_records`).
List operations that page by `cursor` also get a `list_all...` paginator. `client.sales` is **experimental**: the Sales
API (`/sales`, `/revenue`) is switched on per organization, so its calls answer an error until it is on for yours, and its
names and shapes may change without a major version.

Several areas are in beta and switched on per organization (`agency`, `flows`, `headless`, `integrations`, `invoices`,
`knowledge`, `settings`, `audit_log`, CRM cases): until one is on for yours, its calls answer an error that says so.

`client.calls.get_recording_url(call_uuid)` answers a short-lived signed link, not the audio: fetch it promptly, without
your API key.

Path parameters are positional, the request body is the next positional argument (a dict), and query parameters
are keyword arguments (`from` is spelled `from_`). Knowledge-base uploads take `files=`:

```python
with open("policy.pdf", "rb") as f:
    client.assistants.add_knowledge_base_document(agent_id, {"name": "Refund policy"}, files={"file": f})
```

Endpoints newer than this SDK go through `request` (typed by method and path) or
`request_with_response` (untyped, returns status, headers and request id):

```python
call = client.request("get", "/calls/{call_uuid}", path_params={"call_uuid": call_uuid})
res = client.request_with_response("get", "/wallet")
print(res.status, res.request_id, res.idempotent_replayed, res.data)
```

## Retries

Failed attempts are retried up to `max_retries` times on network errors, 408, 429, 502, 503, 504 and
`409 idempotency_in_progress`, waiting `Retry-After` when the API sends it and otherwise backing off exponentially
(0.5 s, 1 s, 2 s ... up to 8 s, with jitter). A `Retry-After` longer than `max_retry_after` raises at once. A `500`
is not retried. The waits of one request add up to at most `max_retry_wait` (default 20 s): a retry that would go past
it is not made, and the last error is raised.

Only requests that are safe to repeat are retried: `GET`, `PUT`, `DELETE`, and `POST`/`PATCH` writes that carry an
`Idempotency-Key` **on a route that dedupes by it** (`allgas.IDEMPOTENT_WRITE_ROUTES`, generated from the spec). Other
`POST`s, such as `crm.search_records` or `agents.validate` (they only read or check), are sent once even with a key,
because the API ignores the key there. Check with `allgas.honours_idempotency_key(method, path)`.

## Idempotency keys

The SDK adds a random `Idempotency-Key` to every `POST` and `PATCH` the API dedupes, and to a `PUT` or `DELETE` that may
be held for approval (`allgas.AUTO_IDEMPOTENCY_ROUTES`), and keeps it across retries. That covers placing calls, renting
numbers, starting campaigns, sending chats, and CRM and settings writes. Pass your own to make a retry from your side
safe too, or `False` to send none:

```python
client.calls.create(body, idempotency_key=f"order-{order_id}")
client.calls.create(body, idempotency_key=False)
```

A key you pass to a route outside `IDEMPOTENT_WRITE_ROUTES` is sent, but the API ignores it there, so the SDK does not
retry that request.

The API requires a key on `headless.create_handoff`, `headless.create_upload`, `headless.complete_upload`,
`headless.create_test_call`, `headless.send_payment_link`, `chat.conversations.start`, `chat.conversations.send`,
`chat.send_attachment` and `chat.add_note`.
The SDK sends one by itself; with `auto_idempotency=False` you must pass your own on each of them.

`client.flows` never gets an automatic key. A flow is a dry run by default; a real run (`"dry_run": False`) needs your
own key, because sending the same key and body again is how you carry on after an approval.

## Webhooks

We sign each delivery with `X-Webhook-Signature: t=<unix>,v1=<hex HMAC-SHA256(secret, "<t>.<raw body>")>`
The event name is in `X-Webhook-Event`; `read_webhook_header(request.headers, "event")` reads it.
`verify_webhook` checks it in constant time, refuses timestamps more than 300 s from now, and returns the parsed
event. Pass the **raw** body, not re-serialised JSON.

`webhooks.create_endpoint` returns the signing `secret` once, to an API key. A member's token gets `secret_note`
instead.

```python
import os
from flask import Flask, request
from allgas import AllgasWebhookVerificationError, verify_webhook

app = Flask(__name__)

@app.post("/webhook")
def webhook():
    try:
        event = verify_webhook(request.get_data(), headers=request.headers, secret=os.environ["ALLGAS_WEBHOOK_SECRET"])
    except AllgasWebhookVerificationError:
        return "", 400
    print(event["event"], event["data"])
    return "", 200
```

Options: `tolerance=` (seconds, default 300), and `secret=` can be a list while you rotate secrets.

When you rotate an endpoint's secret (`webhooks.rotate_endpoint_secret`), we sign with both the new and the old
secret for 24 hours: `t=<unix>,v1=<new>,v1=<old>`. `verify_webhook` accepts a delivery when **any** `v1` signature
matches **any** secret you pass, so `secret=[new_secret, old_secret]` keeps working through the switch.

## Errors

Every API error raises `allgas.AllgasError` (or a subclass by status: `BadRequestError`, `AuthenticationError`,
`PaymentRequiredError`, `PermissionDeniedError`, `NotFoundError`, `ConflictError`, `PayloadTooLargeError`,
`RateLimitError`, `InternalServerError`). Branch on `code`, never on the message.

```python
from allgas import AllgasError, NotFoundError

try:
    client.assistants.retrieve(agent_id)
except NotFoundError:
    ...
except AllgasError as e:
    print(e.status, e.code, e.message, e.request_id)
    print(e.fields)          # per-field problems on invalid_request
    print(e.required_scope)  # on insufficient_scope
    print(e.action_url)      # dashboard page that fixes it (insufficient_credits, ...)
    print(e.retry_after, e.doc_url, e.details)
```

No HTTP answer at all raises `AllgasConnectionError` (`AllgasTimeoutError` when an attempt timed out).
`AllgasSdkError` is the base of everything the SDK raises.

`e.code` is what the API sent (for example `agent_not_found`); `e.has_code("agent_not_found")` compares it.

## Approvals

Outward and spending writes from OAuth and MCP callers may be held for a person to approve. They answer HTTP 202,
which the SDK returns as a `PendingApproval` (`approval_id`, `approve_url`, `expires_at`, `action`, `summary`).
Placing a call, renting or releasing a number, starting or stopping a campaign, publishing an agent, sending a chat,
removing a member and more can be held; the return types of those methods include `PendingApproval`, so check `isinstance(res, PendingApproval)` (a type checker follows it) or `is_pending_approval(res)` before reading fields such as `res["id"]`.
`client.wait_for_approval(id)` polls until the approval stops waiting and returns it; for a held API request, `status`
ends as `succeeded`, `failed`, `declined` or `expired`, and `result` holds the request's own answer.

A secret made by an approved request is not in any answer your code gets. `organization.create_api_key` always waits,
and the key is shown once, to the person who approves it: the approval's `result` has only its name, prefix and scopes.
The same holds for the signing secret of a webhook endpoint created or rotated after an approval.

`client.approvals` also lists other things that wait for a person, so check `source` first: `api_hold` (a held API
request), `outbound_hold` (a held message or call), `mcp_confirmation` (an AI client's request), and no `source` for
an Operator approval. `approved` is not the end for a held message or call (`wait_for_approval` waits until it is sent
or fails), nor for an AI client's request (`wait_for_approval` returns it: nothing runs until that client asks again).
Type checkers do not narrow by `source`, so name the type after the check:

```python
from typing import cast
from allgas.types import ApprovalHold

approval = client.approvals.retrieve("appr_1")
if approval.get("source") == "api_hold":
    hold = cast(ApprovalHold, approval)
    print(hold["action"], hold["status"])
```

## Pagination

`list_all(...)` methods return a paginator: iterate it for items, `.pages()` for raw pages, `.to_list(limit)` to
collect. Async paginators work with `async for` and `await .to_list()`.

## Regenerating from the spec

The spec is vendored in `spec/openapi.json`. To refresh it from a local checkout of the backend (prod branch):

```sh
BACKEND=../backend ./scripts/pull-spec.sh
# or from the live API (any file or URL works):
python scripts/generate.py https://api.allgas.ai/api/v1/openapi.json
```

`scripts/generate.py` (standard library only) writes `allgas/_generated/`: TypedDicts for every schema, a resource
method for every operation and typed overloads for `request()`. The hand-written `RESOURCES` table in the script
keeps the original method names; every other operation gets a generated method on the resource for its tag (the
`TAGS` table), and the README coverage table above is rewritten. It fails if an operation's tag has no `TAGS` entry,
if a generated name is already taken, or if `RESOURCES` names an operation the spec lacks.

`python scripts/check_drift.py` compares the SDK with the live spec (`https://api.allgas.ai/api/v1/openapi.json`)
and fails when the spec has any operation the SDK has no method for, or the SDK calls one the spec dropped. There is
no allow-list of uncovered operations. CI runs it on every PR.

## Development

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
```

The tests use `httpx.MockTransport` and never touch the network; one of them type-checks a sample with mypy.

Releases go to PyPI from a GitHub release via Trusted Publishing; see
[RELEASING.md](https://github.com/allgas-ai/sdk-py/blob/main/RELEASING.md).
