"""2.0.0: the new operations, one answer in the API's own shape per area."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from helpers import async_client, body_of, client, json_

from allgas import __version__, is_pending_approval

ROOT = Path(__file__).resolve().parent.parent
ID = "8f14e45f-ceea-467a-9f6a-1c0e5b2a77d1"
AT = "2026-12-24T10:00:00.000Z"


def sent(calls):
    return [f"{c.method} {c.url.path.replace('/api/v1', '')}" for c in calls]


def held(action):
    return {
        "status": "pending_approval",
        "approval_id": ID,
        "approve_url": f"https://www.allgas.ai/approvals/{ID}",
        "expires_at": AT,
        "action": action,
        "summary": {"title": "Waiting for a person"},
    }


def test_one_version_everywhere():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'^version = "(.+)"$', pyproject, re.M).group(1) == __version__ == "2.0.0"


def _keyed_writes():
    spec = json.loads((ROOT / "spec" / "openapi.json").read_text(encoding="utf-8"))
    params = spec["components"].get("parameters", {})
    found = [("post", "/webhook_endpoints")]  # its description requires the header
    for path, item in spec["paths"].items():
        for method in ("post", "patch"):
            op = item.get(method)
            # A flow is resumed with the caller's own key, so the SDK never makes one up for it.
            if not op or "Flows" in op.get("tags", []):
                continue
            for p in op.get("parameters", []):
                p = params[p["$ref"].split("/")[-1]] if "$ref" in p else p
                if p["name"].lower() == "idempotency-key" and p.get("required"):
                    found.append((method, path))
    return found


@pytest.mark.parametrize("method,path", _keyed_writes())
def test_sends_a_key_by_itself_where_one_is_required(method, path):
    sdk, calls, _ = client([json_(200, {})])
    ids = {name: ID for name in re.findall(r"\{([^}]+)\}", path)}
    sdk.request(method, path, path_params=ids, body={})
    assert calls[0].headers.get("idempotency-key")


def test_api_keys_are_always_held_and_the_approval_carries_no_key():
    approval = {
        "id": ID,
        "object": "approval",
        "source": "api_hold",
        "status": "succeeded",
        "action": "api_key.create",
        "result": {
            "status": 201,
            "body": {
                "api_key": {"id": ID, "name": "CI", "prefix": "ag_live_ab12", "scopes": ["voice:read"],
                            "mode": "live", "expires_at": AT},
                "message": "The person who approved it saw the key.",
            },
        },
    }
    sdk, calls, _ = client([json_(202, held("api_key.create")), json_(200, approval)])
    res = sdk.organization.create_api_key({"name": "CI", "scopes": ["voice:read"]})
    assert is_pending_approval(res)
    done = sdk.wait_for_approval(res.approval_id, sleep=lambda s: None)
    assert done["status"] == "succeeded"
    assert sent(calls) == ["POST /organization/api_keys", f"GET /approvals/{ID}"]
    assert calls[0].headers.get("idempotency-key")


def test_crm_setup_adds_a_field():
    answer = {"success": True, "field": {"key": "plan", "label": "Plan", "type": "text", "options": [],
                                         "position": 1, "archived": False, "sensitive": False}}
    sdk, calls, _ = client([json_(201, answer)])
    assert sdk.crm.create_field({"label": "Plan", "type": "text"}) == answer
    assert sent(calls) == ["POST /crm/fields"]


def test_webhooks_test_send_and_held_rotation():
    answer = {"object": "webhook_test", "endpoint_id": ID, "event": "webhook.test", "delivered": True,
              "response_status": 200, "error": None, "duration_ms": 80}
    sdk, calls, _ = client([json_(200, answer), json_(202, held("webhook.secret_rotate"))])
    assert sdk.webhooks.test_endpoint(ID) == answer
    assert is_pending_approval(sdk.webhooks.rotate_endpoint_secret(ID))
    assert sent(calls) == [f"POST /webhook_endpoints/{ID}/test", f"POST /webhook_endpoints/{ID}/rotate_secret"]


def test_chat_lists_notes_and_sends_a_file():
    note = {"id": ID, "conversation_id": ID, "author": "Asha", "text": "Call back", "created_at": AT}

    def page(cursor):
        return {"data": [note], "next_cursor": cursor, "has_more": cursor is not None}

    attached = {"message": None, "ai_paused": True, "notice": "The AI is paused."}
    sdk, calls, _ = client([json_(200, page("c2")), json_(200, page(None)), json_(201, attached)])
    assert len(list(sdk.chat.list_all_notes(ID))) == 2
    assert sdk.chat.send_attachment(ID, {"file_url": "https://example.com/a.pdf"}) == attached
    assert calls[2].headers.get("idempotency-key")


def test_campaigns_pause_and_resume():
    sdk, calls, _ = client([json_(200, {"success": True, "data": {"id": ID, "status": "paused"}}),
                            json_(200, {"success": True, "data": {"id": ID, "status": "in_progress"}})])
    sdk.deployments.pause(ID)
    sdk.deployments.resume(ID)
    assert sent(calls) == [f"POST /deployments/{ID}/pause", f"POST /deployments/{ID}/resume"]


def test_agent_versions_list_then_held_rollback():
    listing = {"success": True, "live_version_id": ID, "draft_differs": False,
               "data": [{"id": ID, "version_no": 3, "kind": "publish", "note": None, "created_at": AT,
                         "is_live": True}]}
    sdk, calls, _ = client([json_(200, listing), json_(202, held("assistant.rollback"))])
    assert sdk.assistants.list_versions(ID) == listing
    assert is_pending_approval(sdk.assistants.rollback_version(ID, ID, {"note": "back"}))
    assert sent(calls)[1] == f"POST /assistants/{ID}/versions/{ID}/rollback"


def test_crm_bulk_dry_run_and_held_merge():
    answer = {"success": True, "dry_run": True, "counts": {"updated": 1},
              "rows": [{"id": ID, "name": "Ana", "status": "updated"}]}
    sdk, calls, _ = client([json_(200, answer), json_(202, held("contact.merge"))])
    assert sdk.crm.bulk_update_records({"ids": [ID], "changes": {}, "dry_run": True}) == answer
    assert body_of(calls[0])["dry_run"] is True
    assert is_pending_approval(sdk.crm.merge_records({"keep_id": ID, "remove_id": ID}))


def test_invoices_issuing_can_be_held():
    sdk, calls, _ = client([json_(202, held("invoice.issue"))])
    assert is_pending_approval(sdk.invoices.issue(ID))
    assert sent(calls) == [f"POST /invoices/{ID}/issue"]
    assert calls[0].headers.get("idempotency-key")


def test_permissions_names_the_default_workspace():
    answer = {"object": "permissions", "workspace": {"id": ID, "name": "Acme"}, "credential": "oauth_token",
              "access": "admin", "scopes": ["crm:read"], "test_key": False, "default_workspace_id": ID,
              "approvals": {"filed_by_this_credential": 0, "waiting_for_you": None}}
    sdk, calls, _ = client([json_(200, answer)])
    assert sdk.organization.get_my_permissions() == answer
    assert sent(calls) == ["GET /me/permissions"]


def test_async_has_the_same_new_methods():
    sync, _, _ = client([json_(200, {})])
    other, _, _ = async_client([json_(200, {})])
    for area in ("assistants", "audiences", "chat", "crm", "deployments", "invoices", "organization", "webhooks"):
        names = [n for n in dir(getattr(sync, area)) if not n.startswith("_")]
        assert names == [n for n in dir(getattr(other, area)) if not n.startswith("_")]
