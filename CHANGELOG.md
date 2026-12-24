# Changelog

## 2.0.0

Matches the current API: **393 operations**, up from 332. No client method was removed or renamed, and no positional
argument moved.

### Breaks running code

- `crm.get_stage_gate` now requires `to`. The API already refused a call without it. Change: pass `to="<stage>"`.
- 26 type names are gone from `allgas.types`, so importing one fails. Change the import:
  - `FlowAgentSetupResponse`, `FlowCampaignLaunchResponse`, `FlowContactImportResponse` and
    `FlowWorkspaceSetupResponse`: use `FlowResult`.
  - Their 16 parts (`...ResponseChecksItem`, `...ResponseStepsItem`, `...ResponseStepsItemApproval`,
    `...ResponseStepsItemError`): use `FlowResultChecksItem`, `FlowResultStepsItem`, `FlowResultStepsItemApproval`,
    `FlowResultStepsItemError`.
  - `SendPaymentLinkResponse`: use `PaymentLink`. `SendPaymentLinkResponseDelivery`: use `PaymentLinkDelivery`.
  - `GetSetupTemplateResponse` and `ListSetupTemplatesResponseDataItem`: use `SetupTemplate`.
  - `StartCaseRequestSubject`: use `CaseSubject`. `StartCaseRequestParticipantsItem`: use `CaseParticipantInput`.

### Breaks only type checking

- Most answers that were `Dict[str, Any]` are now named `TypedDict`s, and some named ones changed name, including the
  items of the chat paginators (`V1ChatConversation`, `V1ChatMessage`, `V1ChatContact`). Change: update your
  annotations to the new names, or drop them and let the type be inferred.
- Many request bodies that were `Dict[str, Any]` are now `TypedDict`s (`chat`, `settings`, `integrations` and more).
  Change: write the dict in the call, or annotate your variable with the body type from `allgas.types`; fix the
  keys mypy reports.
- Fields inside bodies are narrower: for example `links` on CRM records is a map of strings, not a list, and several
  reasons and states are fixed lists. Change: send the shape in the type.
- `add_case_party` bodies require `role`. Inside bodies, `agents.test` `subject` needs `type` and `ref`,
  `crm.query_records` `sort` needs `key`, and `flows.agent_setup` `agent` needs `name` and `voice`. Change: add them.
- Fixed lists instead of any string: `status` on `deployments.list`, `type` and `channel` on `chat.contacts.list`
  (and their `list_all`). `limit` on `crm.get_record_timeline` is an `int`. Change: pass one of the listed values, or
  an `int`.
- `approvals.retrieve`, `wait_for_approval`, `approvals.wait` and `approvals.list_all` can answer two more kinds,
  `outbound_hold` and `mcp_confirmation`, which have no `case_id` or `question` (`approvals.list` too). Change: check
  `approval.get("source")` before reading a field. The new type `AnyApproval` names all four; type checkers do not
  narrow it by `source`, so use `cast(ApprovalHold, approval)` after the check.
- The `summary` of a held request is an object, not a string: read `summary["title"]`.
- `knowledge.get_workspace_map` `omitted` is now a list of `{section, needs_scope}`, not of strings. Change: read
  `["section"]`.
- Some answer fields can now be `None` or missing, for example `calls.list` `call_uuid`, many `created_at` and
  `updated_at`, the price fields of `phone_numbers.rent`, a case's participants and steps, an agent's
  `draft`, a chat `conversation` and `message`, and `webhooks.create_endpoint` `secret`. Change: check before use.
- Some answer fields can hold new values: webhook event names, do-not-call sources, contact timeline kinds, alert
  `urgent_kinds`, a CRM case `stage_kind` (`lead`), an AI note `visibility` (`agent`) and the status `stopping` after
  `deployments.stop` or `stop_inbound`. Change: keep a default branch.
- An assistant's `max_call_duration_minutes` is a `float`, not an `int`.
- Agency client limits: `monthly_minutes` and `monthly_spend_minor` are gone, in answers and in what you send. The API does not know these names.
  Change: use `monthly_minutes_cap` and `monthly_spend_cap_credits` (the second is in credits).
- `"import_csv"` is no longer an upload purpose and `"invited"` is no longer a client status. Change: remove them.
- May now answer `PendingApproval`: `assistants.update`, `assistants.create_share_link`, `crm.update_case_party`,
  `integrations.set_meta_pages`. Change: check `is_pending_approval(res)` first. `headless.create_handoff` and
  `headless.send_payment_link` no longer do; you can drop that check.

### Check your code

- `webhooks.create_endpoint`, `update_endpoint`, `delete_endpoint` and `rotate_endpoint_secret` can now answer a
  `PendingApproval`. Check `is_pending_approval(res)` before reading a field.
- The signing `secret` of a new or rotated webhook endpoint is now an optional key. An API key gets it as before. A
  member's token gets `secret_note` instead, and an approved request never returns it.
- More approval `action` values.
- API keys in lists now carry `mode` (`live` or `test`).

### Fixed

- Request bodies and answers that named no field, or were plain dicts, now have their fields typed.

### Behaviour change

- `wait_for_approval` no longer returns a held message or call (`source: "outbound_hold"`) at `approved`: it waits
  until it is sent or fails.
- The API now requires an `Idempotency-Key` on `headless.create_handoff`, `headless.create_upload`,
  `headless.complete_upload`, `headless.create_test_call` and `headless.send_payment_link`, as it already did on
  `chat.conversations.start` and `send`. The SDK sends one by itself; with `auto_idempotency=False` you must pass your
  own on each of them.
- 40 more `POST` and `PATCH` writes (assistants, agents, contacts, audiences, approvals, webhook endpoints and more)
  now get an automatic `Idempotency-Key` and are retried after a network error, 408, 429, 502, 503 or 504. Pass
  `idempotency_key=False`, or `max_retries=0`, to keep a call from being retried. `integrations.set_meta_pages` (a PUT,
  already retried) now gets a key too.

### Added

- API keys: `organization.create_api_key` (always waits for a person; the key is shown once to whoever approves it,
  never to your code) and `organization.revoke_api_key`. `organization.get_my_permissions`.
  With an organization API key: `create_api_key` and `chat.take_over_conversation` answer 403, because they need a
  person's own access, and a key can revoke only itself.
- CRM setup: `crm.create_field`, `update_field`, `delete_field`, `create_stage`, `update_stage`, `delete_stage`.
- CRM records: `crm.delete_record`, `merge_records`, `bulk_update_records`.
- Chat: `chat.assign_conversation`, `take_over_conversation`, `hand_back_conversation`, `close_conversation`,
  `reopen_conversation`, `send_attachment`, `list_notes`, `list_all_notes`, `add_note`, `set_conversation_labels`,
  `list_labels`, `list_templates`.
- Campaigns: `deployments.pause`, `resume`, `update_schedule`.
- Live calls: `calls.hang_up`, `transfer` (can answer `PendingApproval`), `listen_to`. `calls.create` takes `from_number`.
- `calls.search_transcripts`, and files of many calls or contacts: `calls.create_export`, `get_export`,
  `get_export_link`.
- Broadcasts: `chat.list_broadcasts`, `list_all_broadcasts`, `get_broadcast`, `create_broadcast`, `start_broadcast` and
  `resume_broadcast` (both wait for approval), `pause_broadcast`, `cancel_broadcast`.
- `agency.preview_client_close` and `close_client` (always waits for approval; closing cannot be undone).
- `assistants.create` and `generate` take `channel: "chat"`.
- Agent versions: `assistants.list_versions`, `get_version`, `diff_version`, `rollback_version`, `unpublish`,
  `rename_knowledge_document`, `remove_knowledge_document`.
- Invoices: `invoices.create`, `update`, `issue`, `send`, `void`. Invoice lines also carry their kind, catalog item and
  tax settings.
- `audiences.update`, `audiences.unarchive`, `headless.list_previews`, `list_all_previews`,
  `integrations.decide_trigger_batch`.
- `phone_numbers.search_available` takes `type`, `region` and `contains`.
- `assistants.update_share_link`, `crm.list_document_templates`, `webhooks.get_delivery`, 12 `list_all...` paginators and
  new optional arguments on many list and write methods.

## 1.0.0

The SDK moves to the allgas name. Hard cutover: no old names are kept.

- PyPI distribution `allgas-ai` (was `allgasnobrakes`); import package `allgas` (the `finn` and `agnb` packages are gone). Repository: github.com/allgas-ai/sdk-py.
- Clients are `Allgas` and `AsyncAllgas` only (no `Finn`, `Client`, `Agnb` aliases; `client.finns` is gone). Errors are `AllgasSdkError`, `AllgasError`, `AllgasConnectionError`, `AllgasTimeoutError`, `AllgasApprovalTimeoutError`, `AllgasWebhookVerificationError`; the neutral aliases (`SdkError`, `ApiError`, ...) are gone.
- Environment: only `ALLGAS_API_KEY`, `ALLGAS_API_BASE_URL` (and `ALLGAS_WEBHOOK_SECRET` in the examples). `AGNB_*` and `FINN_*` are no longer read.
- Default base URL `https://api.allgas.ai/api/v1`; User-Agent `allgas-python/<version>`; keys start `ag_live_` / `ag_test_` / `ag_oat_`.
- Webhooks: only the `X-Webhook-*` headers are read. `LEGACY_WEBHOOK_HEADERS`, `WEBHOOK_SIGNATURE_HEADER`, `WEBHOOK_EVENT_HEADER` and the `finn_id` / `finn_name` event fields are removed.
- Requests send only `Api-Version` / `X-Org-Id`; `RENAMED_REQUEST_HEADERS` is removed.
- Error codes are `agent_*`; `RENAMED_ERROR_CODES`, `neutral_error_code`, `legacy_error_code` and `legacy_code` are removed.
- `finn_id` is `agent_id` (`deployments.stop_inbound` path, call and deployment bodies). `DEFAULT_FINN_VERSION` is removed; use `DEFAULT_API_VERSION`.

Covers the whole live API: **332 operations**, up from 166. None were removed.

- New areas: `agency`, `audit_log`, `flows`, `headless` (hand-offs, uploads, test calls, previews, payment links), `integrations`,
  `invoices`, `knowledge`, `settings`.
- More in existing areas: CRM cases, pipelines and record relations on `crm`; revenue items, signals and accounts on
  `sales` (still experimental); `assistants.publish`, `agents.rename` and `calls.get_recording_url`, which answers a short-lived link to a call's recording.
- Every `POST` and `PATCH` the API dedupes now gets an automatic `Idempotency-Key` and is retried, and so does a `PUT` or
  `DELETE` that may be held for approval. The lists (`IDEMPOTENT_WRITE_ROUTES`, `AUTO_IDEMPOTENCY_ROUTES`) are generated
  from the spec instead of kept by hand. `flows` never gets an automatic key: you resume a flow with your own.
- Many more writes may answer `pending_approval`, and their return types say so.

## 0.7.1

- Vendored OpenAPI spec (`servers`, error `doc_url`s, examples) uses `api.allgasnobrakes.ai` / `www.allgasnobrakes.ai` (hirefinn.ai expires 2027-01-03). No code change; the default base URL was already `https://api.allgasnobrakes.ai/v1`.

## 0.7.0

Campaign contacts, open campaigns and call variables. Needs the 2026-12-07 backend release.

### Added

- `client.deployments.add_contacts(id, body)`: add contacts to a running campaign (`POST /v1/deployments/{id}/contacts`).
  Sends an `Idempotency-Key` automatically, so retries are safe. Async client too.
- `open` flag on campaign (deployment) create and in responses: an open campaign can start with no contacts and waits
  for its first one (`waiting_for_first_contact`).
- `CreateCallRequest.variables` (placeholder values for the agent prompt) and `recipient_timezone`; `country_code` is
  optional when the number has a leading `+`.

## 0.6.0

The SDK moves to the All Gas No Brakes name. Nothing you use today breaks.

- Published as `allgasnobrakes` on PyPI (was `hirefinn`). Install the new distribution; the code is the same.
- New import name `agnb` with `Agnb` and `AsyncAgnb`: `from agnb import Agnb`. They are the same classes as
  `finn.Finn` / `finn.Client` and `finn.AsyncFinn`; `import finn` keeps working.
- Reads `AGNB_API_KEY` and `AGNB_API_BASE_URL` from the environment first, then the older `FINN_API_KEY` and
  `FINN_API_BASE_URL`.
- Default base URL is now `https://api.allgasnobrakes.ai/v1` (the same API as `https://api.hirefinn.ai/v1`).

## 0.5.3

The default API base URL can be set with the `FINN_API_BASE_URL` environment variable (falls back to `https://api.hirefinn.ai/v1`), so the SDK can point at the All Gas No Brakes API host without code changes.

## 0.5.2

Neutral `wsk_` key prefixes and `/v1/assistants` aliases accepted: the SDK shows `wsk_live_` / `wsk_test_` / `wsk_oat_` keys
(the older `finn_` ones keep working), calls `/v1/assistants`, and sends `Api-Version` / `X-Org-Id`. Needs the 11-29 backend
release (live).

### Added

- `client.assistants`: the Finns resource under its new name and path, `/v1/assistants`. Same methods (`list`,
  `retrieve`, `get_flow`, ...). Types follow the spec's new names (`finn.types.Assistant`, `AssistantSummary`, ...);
  the old names stay as aliases of the new ones.
- Neutral names for the same classes, so `except` and `isinstance` work with either: `Client` (`Finn`), `AsyncClient`
  (`AsyncFinn`), `SdkError`, `ApiError`, `ApiConnectionError`, `ApiTimeoutError`, `ApprovalTimeoutError`,
  `WebhookVerificationError`, `FieldError`; `DEFAULT_API_VERSION`.
- `FinnError.has_code(code)` matches a renamed error code by its old or its new name (`finn_not_found` /
  `assistant_not_found`, ...), and `FinnError.legacy_code` gives the old name. `RENAMED_ERROR_CODES`,
  `neutral_error_code()` and `legacy_error_code()` export the mapping.
- `WebhookAgentFields` types `agent_id` / `agent_name`, which the API now sends beside `finn_id` / `finn_name` in call
  events' `data`.

### Changed

- Docs only: the `api_key` help and README show the new key prefixes (`wsk_live_...`, `wsk_test_...`, `wsk_oat_...`) and
  name the older `finn_...` ones, which keep working. The client sends any key as given; it never checks the prefix.
- Requests send `Api-Version` and `X-Org-Id` instead of `Finn-Version` and `Finn-Org` (the API accepts both names but
  rejects a request carrying both with different values, so the SDK sends only the new ones). A `Finn-Version` or
  `Finn-Org` passed in `default_headers` or `extra_headers` is sent under its new name.
- The Finns resource calls `/v1/assistants` instead of `/v1/finns`. Errors from it now carry the neutral codes
  (`assistant_not_found`, `assistant_not_yours`, `assistant_in_use`, ...): compare with `e.has_code()` to accept both.

### Deprecated

- `client.finns`: the same object as `client.assistants`; the first access per process emits a `DeprecationWarning`.

## 0.5.1

### Added

- Webhooks accept the neutral header names Finn now sends alongside the old ones: `X-Webhook-Signature`, `X-Webhook-Event`,
  `X-Webhook-Delivery`, `X-Webhook-Timestamp`. `verify_webhook()` reads `X-Webhook-Signature` first and falls back to
  `X-Finn-Signature`, so it works against servers that send either or both.
- `read_webhook_header(headers, "signature" | "event" | "delivery" | "timestamp")` reads any webhook header the same way, and
  `WEBHOOK_HEADERS` / `LEGACY_WEBHOOK_HEADERS` export both sets of names.

### Deprecated

- `WEBHOOK_SIGNATURE_HEADER` and `WEBHOOK_EVENT_HEADER` (still `X-Finn-Signature` / `X-Finn-Event`). The `X-Finn-*` names will be
  retired at a later date; use `WEBHOOK_HEADERS` or `read_webhook_header()`.

## 0.5.0 (2026-11-25)

### Added

- `finn.crm.list_forms()` now has a typed response (`ListCrmFormsResponse` / `forms[i]["discovery"]`). Each form carries `discovery`: true when it is a discovery
  questionnaire (a section group marked as discovery, or its discovery flow on). Needs the 2026-11-25 backend release (live); older
  servers simply omit the field.

## 0.4.0 (2026-11-08)

First release on PyPI since 0.2.0 (0.3.0 was tagged in the repo but never uploaded).

### Added

- Operations added to the API since 0.3.0, all live: `finn.webhooks.test_endpoint`, `redeliver_delivery`,
  `rotate_endpoint_secret`; `finn.agents.archive`; `finn.organization.get_usage`; `finn.dialer.mark_follow_up_done`,
  `set_call_disposition`, `add_call_note`; `finn.chat.get_agent`, `update_agent`, `test_agent`. The SDK covers 165 of
  165 operations.
- Case events page: `finn.cases.list_events(id, after=, limit=)` returns `{"events", "next_after"}`, and
  `finn.cases.list_all_events(id)` walks every page (new `after` strategy).
- `WebhookEvent` has the envelope's optional `event_id` (the dedupe key), `occurred_at` and `org_id`.
- Requests send `Finn-Version: 2026-11-01` by default (`DEFAULT_FINN_VERSION`; `version=None` sends none).

### Changed

- Spec refreshed: error responses use the nested `{"error": {"code", "message", ...}}` shape the API returns,
  `rotate_secret` takes an optional `Idempotency-Key`, case-event paging.
- Pagination no longer stops on an empty page that still carries a cursor. The API filters some lists after paging
  (cases a member token may not see, chat notes), so `cases` and chat message lists could end early. A cursor that
  does not move, or an empty offset/page page, still ends the list.
- Legacy error bodies that name fields as a string list (for example `unsupported_field`) now fill `FinnError.fields`.
- Retries: the waits of one request (backoff and `Retry-After`) add up to at most `max_retry_wait`, default 20 s;
  a retry that would go past it throws the last error instead.
- The new dialer and chat agent writes retry on 502/503/504 when they carry an `Idempotency-Key` (the API dedupes them).
- Webhooks: documented and tested the 24 h two-signature header during secret rotation.
- README: quickstart no longer reads `call_uuid` on the approval branch, test keys get `403 test_mode` on outward
  actions, full list of writes that can answer an approval hold, `pip install hirefinn`.

## 0.3.0 (not uploaded to PyPI)

- A method for every operation in the API spec (154/154), generated from `spec/openapi.json`.
- `webhooks.create_endpoint` gets an automatic `Idempotency-Key` and is retried.
