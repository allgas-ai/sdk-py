"""Every operation in the spec is a resource method (G4): each one sends the right method and path, sync and async."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple
from urllib.parse import urlsplit

import pytest
from helpers import async_client, body_of, client, json_

from allgas import PendingApproval

ROOT = Path(__file__).resolve().parent.parent


def _load_generator() -> Any:
    spec = importlib.util.spec_from_file_location("sdk_generate_g4", ROOT / "scripts" / "generate.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


GEN = _load_generator()
SPEC = json.loads((ROOT / "spec" / "openapi.json").read_text("utf-8"))
OPS = GEN.load_ops(GEN.TypeGen(SPEC))


def _methods() -> Iterator[Tuple[Tuple[str, ...], Dict[str, Any]]]:
    def walk(res: Dict[str, Any], trail: Tuple[str, ...]) -> Iterator[Tuple[Tuple[str, ...], Dict[str, Any]]]:
        here = trail + (res["attr"],)
        for child in res.get("children", []):
            yield from walk(child, here)
        for m in res["methods"]:
            if "pager" not in m:
                yield here + (m["name"],), m

    for r in GEN.build_resources(SPEC):
        yield from walk(r, ())


METHODS = list(_methods())


def _args(op: Any, rename: Dict[str, str]) -> Tuple[List[Any], Dict[str, Any], str]:
    """Positional args, keyword args and the expected path for a call to `op`."""
    args: List[Any] = []
    path = op.path
    for i, p in enumerate(op.path_params):
        value = f"p{i}"
        args.append(value)
        path = path.replace("{" + p["name"] + "}", value)
    if op.body_type and op.body_required:
        args.append({})
    kwargs = {GEN.snake(w): "q" for w, _, req in op.query if req}
    return args, kwargs, path


def _resolve(sdk: Any, trail: Tuple[str, ...]) -> Any:
    obj = sdk
    for attr in trail:
        obj = getattr(obj, attr)
    return obj


def test_the_sdk_has_a_method_for_every_operation_in_the_spec():
    covered = {m["op"] for _, m in METHODS}
    assert covered == set(OPS)


@pytest.mark.parametrize("trail,entry", METHODS, ids=[".".join(t) for t, _ in METHODS])
def test_each_method_sends_its_operation(trail, entry):
    op = OPS[entry["op"]]
    args, kwargs, path = _args(op, entry.get("rename", {}))
    sdk, calls, _ = client([json_(200, {"ok": True})])
    _resolve(sdk, trail)(*args, **kwargs)
    assert calls[0].method == op.method.upper()
    assert urlsplit(str(calls[0].url)).path == "/api/v1" + path

    asdk, acalls, _ = async_client([json_(200, {"ok": True})])
    asyncio.run(_resolve(asdk, trail)(*args, **kwargs))
    assert acalls[0].method == op.method.upper()
    assert urlsplit(str(acalls[0].url)).path == "/api/v1" + path


def test_crm_record_writes_send_the_body_and_honour_idempotency_keys():
    sdk, calls, _ = client([json_(201, {"id": "r1"})])
    out = sdk.crm.add_note("r1", {"body": "Called back"}, idempotency_key="k-1")
    assert out == {"id": "r1"}
    assert body_of(calls[0]) == {"body": "Called back"}
    assert calls[0].headers["idempotency-key"] == "k-1"


def test_held_crm_writes_answer_a_pending_approval():
    held = {"status": "pending_approval", "approval_id": "h1", "approve_url": "https://www.allgas.ai/a/h1"}
    sdk, calls, _ = client([json_(202, held)])
    out = sdk.crm.move_record_stage("r1", {"stage": "won"})
    assert isinstance(out, PendingApproval)
    assert out.approval_id == "h1"
    assert urlsplit(str(calls[0].url)).path == "/api/v1/crm/records/r1/stage_moves"


def test_cursor_pagination_on_new_lists():
    sdk, calls, _ = client([
        json_(200, {"data": [{"id": "w1"}], "next_cursor": "c2", "has_more": True}),
        json_(200, {"data": [{"id": "w2"}], "next_cursor": None, "has_more": False}),
    ])
    assert [e["id"] for e in sdk.webhooks.list_all_endpoints(limit=1)] == ["w1", "w2"]
    assert "cursor=c2" in str(calls[1].url)


def test_org_header_comes_from_the_org_option_not_a_method_argument():
    sdk, calls, _ = client([json_(200, {"data": []})], org="org-a")
    sdk.assistants.get_flow("f1", org="org-b")
    assert calls[0].headers["x-org-id"] == "org-b"
    for _, entry in METHODS:
        for name in ("x_org_id", "api_version"):
            assert name not in str(OPS[entry["op"]].headers)


def test_sales_is_marked_experimental():
    sdk, _, _ = client([json_(200, {})])
    assert sdk.sales.experimental is True
    assert "Experimental" in (type(sdk.sales).__doc__ or "")
    assert "Experimental" in (sdk.sales.run_play.__doc__ or "")
    assert not getattr(sdk.crm, "experimental", False)


def test_generated_names_mirror_the_typescript_sdk():
    # Same names as sdk-ts (scripts/generate.mjs), in snake_case.
    from allgas._generated import OPERATIONS

    assert OPERATIONS["getAssistantFlow"] == ("get", "/assistants/{assistant_id}/flow", "assistants.get_flow", False)
    assert OPERATIONS["searchCrmRecords"][2] == "crm.search_records"
    assert OPERATIONS["listWebhookEndpoints"][2] == "webhooks.list_endpoints"
    assert OPERATIONS["listEventTypes"][2] == "webhooks.list_event_types"
    assert OPERATIONS["getOrganization"][2] == "organization.get"
    assert OPERATIONS["runSalesPlay"] == ("post", "/sales/plays/{slug}/run", "sales.run_play", True)
    assert OPERATIONS["createCall"][2] == "calls.create"  # hand-written names are kept
    assert len(OPERATIONS) == len(OPS)
    assert OPERATIONS["listCrmCases"][2] == "crm.list_cases"
    assert OPERATIONS["getAlertSettings"][2] == "settings.get_alert_settings"
    assert OPERATIONS["integrationsStartConnect"][2] == "integrations.start_connect"
    assert OPERATIONS["downloadCallRecording"][2] == "calls.get_recording_url"
    assert OPERATIONS["addDeploymentContacts"][2] == "deployments.add_contacts"  # R4b D1, same as sdk-ts
    # Rolling out (flag-gated, from open backend PRs); same names as sdk-ts.
    assert OPERATIONS["testWebhookEndpoint"][2] == "webhooks.test_endpoint"
    assert OPERATIONS["redeliverWebhookDelivery"][2] == "webhooks.redeliver_delivery"
    assert OPERATIONS["rotateWebhookEndpointSecret"][2] == "webhooks.rotate_endpoint_secret"
    assert OPERATIONS["archiveAgent"][2] == "agents.archive"
    assert OPERATIONS["getUsage"][2] == "organization.get_usage"
    assert OPERATIONS["markDialerFollowUpDone"][2] == "dialer.mark_follow_up_done"
    assert OPERATIONS["setDialerCallDisposition"][2] == "dialer.set_call_disposition"
    assert OPERATIONS["addDialerCallNote"][2] == "dialer.add_call_note"
    assert OPERATIONS["getChatAgent"][2] == "chat.get_agent"
    assert OPERATIONS["updateChatAgent"][2] == "chat.update_agent"
    assert OPERATIONS["testChatAgent"][2] == "chat.test_agent"
    assert {k for k, v in OPERATIONS.items() if v[3]} == {
        o.op_id for o in OPS.values() if o.raw["tags"][0] == "Sales"
    }


def test_strip_noun_removes_whole_words_only():
    assert GEN.strip_noun("getAgentFlow", ["Agent"]) == "getFlow"
    assert GEN.strip_noun("askCrm", ["Crm"]) == "ask"
    assert GEN.strip_noun("duplicateAgent", ["Agent"]) == "duplicate"
    assert GEN.strip_noun("getAgentsX", ["Agent"]) == "getAgentsX"


def test_readme_coverage_is_current():
    readme = (ROOT / "README.md").read_text("utf-8")
    assert f"The SDK covers **{len(OPS)} of {len(OPS)}** operations" in readme
    assert "| `client.sales` (experimental) |" in readme


def test_method_names_are_snake_case():
    for trail, _ in METHODS:
        assert all(re.fullmatch(r"[a-z][a-z0-9_]*", part) for part in trail), trail


# ---------------------------------------------------------------- old query spellings, and output that must compile


def test_an_old_query_spelling_is_not_a_second_argument():
    sdk, calls, _ = client([json_(200, {})])
    sdk.deployments.stop("d1", stop_mode="immediate")
    sdk.contacts.list(page_size=5)
    assert dict(calls[0].url.params) == {"stop_mode": "immediate"}
    assert dict(calls[1].url.params) == {"page_size": "5"}


def _generate(tmp_path, *names):
    """Runs a copy of the generator, in a scratch tree, on one operation with these query parameters
    (`(name, deprecated)` pairs)."""
    work = tmp_path / "repo"
    (work / "scripts").mkdir(parents=True)
    (work / "spec").mkdir()
    (work / "scripts" / "generate.py").write_text((ROOT / "scripts" / "generate.py").read_text())
    spec = {"info": {}, "paths": {"/calls": {"get": {
        "operationId": "getThing", "tags": ["Calls"], "responses": {},
        "parameters": [{"name": n, "in": "query", "deprecated": d, "schema": {"type": "string"}} for n, d in names],
    }}}}
    # RESOURCES names operations this one-operation spec lacks: drop them, so only the generated method is left.
    script = (
        "import sys; sys.path.insert(0, 'scripts'); import generate; generate.RESOURCES.clear(); "
        "generate.TAGS['Calls'].update(attr='calls', doc='Calls.'); sys.argv = ['generate', 'in.json']; generate.main()"
    )
    (work / "in.json").write_text(json.dumps(spec))
    proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, cwd=work)
    return proc, work / "allgas" / "_generated"


def test_the_generator_drops_a_deprecated_query_parameter_with_the_same_python_name(tmp_path):
    proc, out = _generate(tmp_path, ("stop_mode", False), ("stopMode", True))
    assert proc.returncode == 0, proc.stderr
    assert "query={'stop_mode': stop_mode}" in (out / "resources.py").read_text()


def test_the_generator_fails_and_writes_nothing_when_its_output_does_not_compile(tmp_path):
    proc, out = _generate(tmp_path, ("stop_mode", False), ("stopMode", False))
    assert proc.returncode != 0
    assert "does not compile" in proc.stderr
    assert not out.exists()
