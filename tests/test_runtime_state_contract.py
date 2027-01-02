"""Actual multi-turn runtime state/recovery, entirely synthetic provider/tools."""
import json
import socket
import subprocess
import urllib.request
from copy import deepcopy

import pytest

from pixelforge import runtime as runtime_module
from pixelforge.provider import ModelReply
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_registry, build_review_registry
from pixelforge.workspace import Workspace

PRIVATE = "SYNTHETIC_RUNTIME_SECRET_CANARY"
INVALID = "Tool operation returned an invalid result."
EXECUTION_FAILED = "Tool operation could not be completed safely."
OMITTED = "Tool result omitted because the run output budget was exceeded."
FALLBACK_BYTES = max(
    len(json.dumps({"ok": False, "error": message}).encode("utf-8"))
    for message in (INVALID, EXECUTION_FAILED, OMITTED)
)


def call(identifier, name="list_project_files", arguments="{}", **extras):
    return {"id": identifier, "type": "function",
            "function": {"name": name, "arguments": arguments}, **extras}


def write_call(identifier, filename, content):
    return call(identifier, "write_text_file", json.dumps({"path": filename, "content": content}))


def tool_message(identifier, payload, name="list_project_files"):
    return {"role": "tool", "tool_call_id": identifier, "name": name,
            "content": json.dumps(payload, ensure_ascii=False)}


class Script:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.received = []

    def complete(self, messages, tools):
        self.received.append(deepcopy(messages))
        assert self.replies, "unexpected provider invocation"
        return self.replies.pop(0)


@pytest.fixture(autouse=True)
def no_live_io(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Synthetic runtime test attempted native/network/provider I/O")
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)


def review_registry(tmp_path, monkeypatch, results):
    registry = build_review_registry(Workspace(tmp_path, create=False))
    seen = []
    values = iter(results)
    def execute(name, arguments):
        seen.append((name, arguments))
        outcome = next(values)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome
    monkeypatch.setattr(registry, "execute", execute)
    return registry, seen


def counts(evidence):
    return evidence.as_dict()["tool_results"]["list_project_files"]


def test_cross_turn_duplicate_id_rejects_entire_new_batch_and_reuse_isolated(tmp_path):
    workspace = Workspace(tmp_path / "workspace")
    trace = tmp_path / "trace.jsonl"
    repeated = PRIVATE + "-earlier-call"
    provider = Script(
        ModelReply("", [write_call(repeated, "first.txt", "first action")], "tool_calls"),
        ModelReply("", [write_call("fresh", "must-not-write.txt", "side effect"),
                        write_call(repeated, "duplicate.txt", "side effect")], "tool_calls"),
        ModelReply("", [write_call(repeated, "new-run.txt", "new run")], "tool_calls"),
        ModelReply("Recorded new run.", [], "stop"),
    )
    agent = AgentRuntime(provider, build_registry(workspace), trace_path=trace)
    with pytest.raises(ValueError, match="duplicate tool-call IDs") as failure:
        agent.run("First synthetic run")
    assert PRIVATE not in str(failure.value)
    assert workspace.read_text("first.txt") == "first action"
    assert not (workspace.root / "must-not-write.txt").exists()
    assert not (workspace.root / "duplicate.txt").exists()
    records = [json.loads(line) for line in trace.read_text().splitlines()]
    assert len([event for event in records if event["event"] == "tool_result"]) == 1
    assert PRIVATE not in trace.read_text()
    assert agent.run("New synthetic run") == "Recorded new run."
    assert len(provider.received[2]) == 2  # new run starts with no old history/IDs
    assert workspace.read_text("new-run.txt") == "new run"


def test_forwarded_tool_metadata_is_only_the_validated_protocol_fields(tmp_path, monkeypatch):
    registry, seen = review_registry(tmp_path, monkeypatch, [{"ok": True, "result": {}}])
    raw = call("opaque", extra={"private": PRIVATE, "unrecognized": object()})
    raw["function"]["private_extension"] = PRIVATE * 10000
    provider = Script(ModelReply("", [raw]), ModelReply("Reviewed fixture.", []))
    runtime = AgentRuntime(provider, registry)
    assert runtime.run("Review") == "Reviewed fixture."
    assert seen == [("list_project_files", "{}")]
    assert len(provider.received[1]) == 4
    assistant, response = provider.received[1][-2:]
    assert assistant == {"role": "assistant", "content": None,
                         "tool_calls": [call("opaque")]}
    assert response == tool_message("opaque", {"ok": True, "result": {}})
    assert PRIVATE not in str(provider.received[1])


def test_provider_mutation_of_request_cannot_change_runtime_history(tmp_path, monkeypatch):
    registry, seen = review_registry(tmp_path, monkeypatch, [{"ok": True, "result": {}}])
    class MutatingProvider:
        calls = 0
        def complete(self, messages, _schemas):
            self.calls += 1
            if self.calls == 1:
                messages[1]["content"] = PRIVATE
                messages.append({"role": "tool", "tool_call_id": "forged", "content": PRIVATE})
                return ModelReply("", [call("actual")])
            assert len(messages) == 4
            assert messages[1] == {"role": "user", "content": "Inspect fixture"}
            assert messages[-2]["tool_calls"] == [call("actual")]
            assert messages[-1]["tool_call_id"] == "actual"
            assert PRIVATE not in str(messages)
            return ModelReply("Reviewed fixture.", [])
    provider = MutatingProvider()
    assert AgentRuntime(provider, registry).run("Inspect fixture") == "Reviewed fixture."
    assert provider.calls == 2 and seen == [("list_project_files", "{}")]


@pytest.mark.parametrize("reason,calls", [
    ("stop", [write_call("one", "must-not-write.txt", PRIVATE)]),
    ("function_call", []),
])
def test_explicit_contradictory_finish_reason_cannot_dispatch_or_complete(tmp_path, reason, calls):
    provider = Script(ModelReply("Proposed but not completed " + PRIVATE, calls, reason),
                      ModelReply("unexpected final", []))
    workspace = Workspace(tmp_path / "workspace")
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_registry(workspace), review_evidence=evidence)
    with pytest.raises(RuntimeError, match="Model reported") as failure:
        runtime.run("Review fixture")
    assert PRIVATE not in str(failure.value)
    assert len(provider.received) == 1
    assert not (workspace.root / "must-not-write.txt").exists()
    assert evidence.as_dict()["reply_status"] == "no_final_reply"


@pytest.mark.parametrize("arguments", [{"not": "text"}, "x" * (64 * 1024 + 1)])
def test_validation_error_does_not_echo_model_supplied_tool_name(tmp_path, arguments):
    provider = Script(ModelReply("", [call("id", PRIVATE, arguments)]))
    runtime = AgentRuntime(provider, build_registry(Workspace(tmp_path)))
    with pytest.raises((TypeError, ValueError)) as failure:
        runtime.run("Review fixture")
    assert PRIVATE not in str(failure.value)
    assert len(provider.received) == 1


def invalid_cases():
    cycle = []
    cycle.append(cycle)
    deep = {}
    child = deep
    for _ in range(70):
        child["nested"] = {}
        child = child["nested"]
    return [
        None, [], PRIVATE, {}, {"ok": "true", "result": {"data": PRIVATE}},
        {"ok": True}, {"ok": False}, {"ok": False, "error": {"detail": PRIVATE}},
        {"ok": True, "result": {"secret": PRIVATE}, "error": PRIVATE},
        {"ok": True, "result": [PRIVATE]},
        {"ok": True, "result": {"nan": float("nan"), "secret": PRIVATE}},
        {"ok": True, "result": {"infinity": float("inf")}},
        {"ok": True, "result": {1: PRIVATE, "1": "duplicate"}},
        {"ok": True, "result": {"bad": PRIVATE + "\ud800"}},
        {"ok": True, "result": {"bad": object()}},
        {"ok": True, "result": {"bad": cycle}},
        {"ok": True, "result": deep},
        {"ok": True, "result": {"bad": 1 << 20000}},
    ]


@pytest.mark.parametrize("result", invalid_cases(), ids=[
    "none", "list", "scalar", "empty", "wrong-ok", "missing-result", "missing-error",
    "error-object", "contradictory", "result-list", "nan", "infinity", "nontext-key",
    "surrogate", "object", "cycle", "deep", "huge-integer",
])
def test_malformed_injected_result_becomes_fixed_error_and_loop_recovers(tmp_path, monkeypatch, result):
    registry, seen = review_registry(tmp_path, monkeypatch, [result])
    provider = Script(ModelReply("", [call("one")]), ModelReply("Reviewed fixture.", []))
    evidence = ReviewEvidence()
    agent = AgentRuntime(provider, registry, review_evidence=evidence)
    assert agent.run("Inspect fixture") == "Reviewed fixture."
    assert len(seen) == 1 and len(provider.received) == 2
    assert json.loads(provider.received[1][-1]["content"]) == {"ok": False, "error": INVALID}
    assert PRIVATE not in provider.received[1][-1]["content"]
    assert counts(evidence) == {"success": 0, "error": 1, "omitted": 0}
    assert evidence.as_dict()["reply_status"] == "final_reply_received"


def test_unexpected_tool_exception_is_fixed_failure_and_no_automatic_retry(tmp_path, monkeypatch):
    registry, seen = review_registry(tmp_path, monkeypatch, [RuntimeError(PRIVATE)])
    provider = Script(ModelReply("", [call("one")]), ModelReply("Review after failure.", []))
    evidence = ReviewEvidence()
    assert AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect") == "Review after failure."
    assert len(seen) == 1
    assert json.loads(provider.received[1][-1]["content"]) == {"ok": False, "error": EXECUTION_FAILED}
    assert counts(evidence) == {"success": 0, "error": 1, "omitted": 0}


def test_interrupted_tool_batch_preserves_only_prepared_evidence(tmp_path, monkeypatch):
    registry, seen = review_registry(tmp_path, monkeypatch, [
        {"ok": True, "result": {"files": []}}, KeyboardInterrupt(),
    ])
    provider = Script(ModelReply("", [call("one"), call("two")]))
    evidence = ReviewEvidence()
    with pytest.raises(KeyboardInterrupt):
        AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect")
    assert len(provider.received) == 1 and len(seen) == 2
    assert counts(evidence) == {"success": 1, "error": 0, "omitted": 0}
    assert evidence.as_dict()["reply_status"] == "no_final_reply"


def test_aggregate_budget_reserves_a_result_for_each_tool_call(tmp_path, monkeypatch):
    first = {"ok": True, "result": {"payload": "x" * 190}}
    second = {"ok": True, "result": {"value": 2}}
    # Old runtime accepted the first body then emitted a budget omission
    # whose bytes exceeded the total. Both calls must have room for a reply.
    total_limit = len(json.dumps(first, ensure_ascii=False).encode("utf-8")) + 1
    monkeypatch.setattr(runtime_module, "MAX_TOTAL_RESULT_BYTES", total_limit)
    monkeypatch.setattr(runtime_module, "MAX_TOOL_RESULT_BYTES", 4096)
    registry, seen = review_registry(tmp_path, monkeypatch, [first, second])
    provider = Script(ModelReply("", [call("one"), call("two")]), ModelReply("Reviewed.", []))
    evidence = ReviewEvidence()
    assert AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect") == "Reviewed."
    replies = provider.received[1][-2:]
    assert [item["tool_call_id"] for item in replies] == ["one", "two"]
    assert len(seen) == 2
    assert sum(len(item["content"].encode("utf-8")) for item in replies) <= total_limit
    assert json.loads(replies[0]["content"]) == {"ok": False, "error": OMITTED}
    assert json.loads(replies[1]["content"]) == second
    assert counts(evidence) == {"success": 1, "error": 0, "omitted": 1}


def test_exhausted_result_budget_rejects_later_batch_before_any_new_action(tmp_path, monkeypatch):
    first = {"ok": True, "result": {"payload": "x" * 160}}
    total_limit = len(json.dumps(first, ensure_ascii=False).encode("utf-8")) + 1
    monkeypatch.setattr(runtime_module, "MAX_TOTAL_RESULT_BYTES", total_limit)
    registry, seen = review_registry(tmp_path, monkeypatch, [first, {"ok": True, "result": {}}])
    provider = Script(ModelReply("", [call("one")]), ModelReply("", [call("two")]), ModelReply("unexpected final", []))
    evidence = ReviewEvidence()
    with pytest.raises(RuntimeError, match="output budget"):
        AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect")
    assert len(seen) == 1 and len(provider.received) == 2
    assert counts(evidence) == {"success": 1, "error": 0, "omitted": 0}
    assert evidence.as_dict()["reply_status"] == "no_final_reply"


def test_large_shared_and_multibyte_results_are_omitted_without_raw_content(tmp_path, monkeypatch):
    shared = [PRIVATE]
    for _ in range(13):
        shared = [shared, shared]
    results = [{"ok": True, "result": {"shared": shared}},
               {"ok": True, "result": {"text": "🧪" * 300}}]
    monkeypatch.setattr(runtime_module, "MAX_TOOL_RESULT_BYTES", 512)
    registry, seen = review_registry(tmp_path, monkeypatch, results)
    provider = Script(ModelReply("", [call("one"),call("two")]), ModelReply("Reviewed", []))
    evidence = ReviewEvidence()
    assert AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect") == "Reviewed"
    assert len(seen) == 2
    for reply in provider.received[1][-2:]:
        assert json.loads(reply["content"]) == {"ok": False, "error": OMITTED}
        assert len(reply["content"].encode("utf-8")) <= 512
        assert PRIVATE not in reply["content"]
    assert counts(evidence) == {"success": 0, "error": 0, "omitted": 2}


@pytest.mark.parametrize("payload", [
    {"ok": True, "result": {"text": "Тест 🧪"}},
    {"ok": True, "result": {"values": (None, True, -5, 1.25), "shared": [[], []]}},
    {"ok": False, "error": "A fixture operation was refused."},
])
def test_valid_envelope_retains_exact_json_when_it_fits(tmp_path, monkeypatch, payload):
    expected = json.dumps(payload, ensure_ascii=False)
    exact_bytes = len(expected.encode("utf-8"))
    # The per-result floor covers the fixed safe fallback if the tool
    # returns something other than the expected valid fixture.
    monkeypatch.setattr(runtime_module, "MAX_TOOL_RESULT_BYTES",
                        max(exact_bytes, FALLBACK_BYTES))
    registry, seen = review_registry(tmp_path, monkeypatch, [payload])
    provider = Script(ModelReply("", [call("one")]), ModelReply("Reviewed.", []))
    evidence = ReviewEvidence()
    assert AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect") == "Reviewed."
    assert len(seen) == 1
    assert provider.received[1][-1]["content"] == expected
    assert counts(evidence) == {"success": int(payload["ok"]),
                                "error": int(not payload["ok"]), "omitted": 0}


@pytest.mark.parametrize("character", ["x", "🧪", "\n", '"'])
def test_actual_serialized_utf8_budget_boundary(tmp_path, monkeypatch, character):
    payload = {"ok": True, "result": {"value": character * 150}}
    expected = json.dumps(payload, ensure_ascii=False)
    exact_size = len(expected.encode("utf-8"))
    assert exact_size > FALLBACK_BYTES
    registry, seen = review_registry(tmp_path, monkeypatch, [payload, payload])
    provider = Script(
        ModelReply("", [call("one")]), ModelReply("First reviewed.", []),
        ModelReply("", [call("one")]), ModelReply("Second reviewed.", []),
    )
    evidence = ReviewEvidence()
    agent = AgentRuntime(provider, registry, review_evidence=evidence)
    monkeypatch.setattr(runtime_module, "MAX_TOOL_RESULT_BYTES", exact_size)
    assert agent.run("Exact fit") == "First reviewed."
    assert provider.received[1][-1]["content"] == expected
    assert counts(evidence) == {"success": 1, "error": 0, "omitted": 0}
    monkeypatch.setattr(runtime_module, "MAX_TOOL_RESULT_BYTES", exact_size - 1)
    assert agent.run("One byte too large") == "Second reviewed."
    assert json.loads(provider.received[3][-1]["content"]) == {"ok": False, "error": OMITTED}
    assert len(seen) == 2
    assert counts(evidence) == {"success": 0, "error": 0, "omitted": 1}


def test_batch_budget_admission_is_atomic_before_any_action(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_module, "MAX_TOTAL_RESULT_BYTES",
                        2 * FALLBACK_BYTES - 1)
    provider = Script(ModelReply("", [
        write_call("first", "no-first.txt", "do not execute"),
        write_call("second", "no-second.txt", "do not execute"),
    ]))
    workspace = Workspace(tmp_path / "workspace")
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_registry(workspace), review_evidence=evidence)
    with pytest.raises(RuntimeError, match="output budget"):
        runtime.run("Inspect")
    assert list(workspace.root.iterdir()) == []
    assert evidence.as_dict() == ReviewEvidence().as_dict()
    assert len(provider.received) == 1


def test_trace_failure_after_action_does_not_erase_prepared_result_evidence(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path / "workspace")
    provider = Script(ModelReply("", [
        write_call("first", "recorded.txt", "first"),
        write_call("second", "not-run.txt", "second"),
    ]))
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_registry(workspace), review_evidence=evidence)
    events = []

    def trace(event):
        events.append(event)
        if event["event"] == "tool_result":
            raise RuntimeError("Trace storage unavailable.")

    monkeypatch.setattr(runtime, "_trace", trace)
    with pytest.raises(RuntimeError, match="Trace storage unavailable"):
        runtime.run("Inspect")
    assert workspace.read_text("recorded.txt") == "first"
    assert not (workspace.root / "not-run.txt").exists()
    assert len(provider.received) == 1 and len(events) == 2
    assert evidence.as_dict()["tool_results"]["other_requests"] == {
        "success": 1, "error": 0, "omitted": 0
    }
    assert evidence.as_dict()["reply_status"] == "no_final_reply"


@pytest.mark.parametrize("nesting,success", [(62, True), (63, False)])
def test_payload_nesting_limit_excludes_outer_protocol_envelope(tmp_path, monkeypatch,
                                                              nesting, success):
    nested = None
    for _ in range(nesting):
        nested = [nested]
    # The handler object is depth one, the leaf at depth nesting + two.
    result = {"ok": True, "result": {"nested": nested}}
    registry, seen = review_registry(tmp_path, monkeypatch, [result])
    provider = Script(ModelReply("", [call("one")]), ModelReply("Reviewed.", []))
    evidence = ReviewEvidence()
    assert AgentRuntime(provider, registry, review_evidence=evidence).run("Inspect") == "Reviewed."
    assert len(seen) == 1
    actual = json.loads(provider.received[1][-1]["content"])
    assert actual == (result if success else {"ok": False, "error": INVALID})
    assert counts(evidence) == {"success": int(success), "error": int(not success), "omitted": 0}
