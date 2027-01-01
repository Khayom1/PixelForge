"""Offline tests of the read-only tool-loop completion boundary."""

import json
import socket
import subprocess
import sys

import pytest

from pixelforge.cli import main
from pixelforge.config import Settings
from pixelforge.provider import ModelReply
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import ToolRegistry, build_review_registry
from pixelforge.workspace import Workspace


def list_call(identifier):
    return {"id": identifier, "type": "function", "function": {
        "name": "list_project_files", "arguments": "{}",
    }}


def read_turn():
    return ModelReply("", [list_call("first")], "tool_calls")


class ScriptedProvider:
    def __init__(self, replies):
        self.replies = replies
        self.calls = 0
        self.schemas = []

    def complete(self, messages, tools):
        assert self.calls < len(self.replies), "Unexpected additional model request"
        self.schemas.append(tools)
        if self.calls:
            assert messages[-1]["role"] == "tool"
            assert messages[-1]["tool_call_id"] == "first"
            assert json.loads(messages[-1]["content"])["ok"] is True
        reply = self.replies[self.calls]
        self.calls += 1
        return reply


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline review attempted non-fixture I/O.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(Workspace, "write_text", forbidden)
    monkeypatch.setattr(AgentRuntime, "_open_trace_file", forbidden)
    fixture = tmp_path / "note.txt"
    fixture.write_text("Only an ordinary fixture.", encoding="utf-8")

    yield Workspace(tmp_path, create=False)

    assert list(tmp_path.iterdir()) == [fixture]
    assert fixture.read_text(encoding="utf-8") == "Only an ordinary fixture."


def expected_evidence(*, previous_read=False, completed=False):
    evidence = ReviewEvidence()
    if previous_read:
        evidence.record("list_project_files", success=True, omitted=False)
    if completed:
        evidence.mark_final_reply()
    return evidence.as_dict()


def replies_with_missing_tool_calls(previous_read):
    # An explicit tool turn is not a completed final answer when its list
    # of requested calls is missing. Text can accompany real tool calls.
    contradictory = ModelReply("Proposed review text.", [], "tool_calls")
    return [read_turn(), contradictory] if previous_read else [contradictory]


@pytest.mark.parametrize("previous_read", [False, True])
def test_missing_declared_calls_cannot_be_final_reply(workspace, previous_read):
    provider = ScriptedProvider(replies_with_missing_tool_calls(previous_read))
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_review_registry(workspace), review_evidence=evidence)
    with pytest.raises(RuntimeError, match="reported tool calls but returned none"):
        runtime.run("Review the fixture.")
    assert provider.calls == (2 if previous_read else 1)
    assert all(schemas for schemas in provider.schemas)
    assert evidence.as_dict() == expected_evidence(previous_read=previous_read)


@pytest.mark.parametrize("bad_id", ["duplicate", "", None, "malformed\ud800"])
def test_invalid_current_batch_keeps_only_earlier_review_counts(workspace, bad_id):
    provider = ScriptedProvider([
        read_turn(),
        ModelReply("", [list_call("duplicate"), list_call(bad_id)], "tool_calls"),
    ])
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_review_registry(workspace), review_evidence=evidence)
    with pytest.raises((ValueError, TypeError)):
        runtime.run("Review the fixture.")
    assert provider.calls == 2
    assert evidence.as_dict() == expected_evidence(previous_read=True)


@pytest.mark.parametrize("reason", ["stop", None])
def test_valid_tool_turn_then_final_reply_is_unchanged(workspace, reason):
    provider = ScriptedProvider([read_turn(), ModelReply("Finished review.", [], reason)])
    evidence = ReviewEvidence()
    runtime = AgentRuntime(provider, build_review_registry(workspace), review_evidence=evidence)
    assert runtime.run("Review the fixture.") == "Finished review."
    assert provider.calls == 2
    assert evidence.as_dict() == expected_evidence(previous_read=True, completed=True)


def test_tool_free_provider_compatibility_is_retained(workspace):
    # Keep the existing compatibility path for tool-free completions.
    provider = ScriptedProvider([ModelReply("Plain answer.", [], "tool_calls")])
    runtime = AgentRuntime(provider, ToolRegistry())
    assert runtime.run("Describe the fixture.") == "Plain answer."
    assert provider.schemas == [[]]


@pytest.mark.parametrize("previous_read", [False, True])
def test_read_only_cli_never_displays_contradictory_tool_turn(
    workspace, monkeypatch, capsys, previous_read,
):
    provider = ScriptedProvider(replies_with_missing_tool_calls(previous_read))
    monkeypatch.setattr(
        "pixelforge.cli.Settings.from_env",
        lambda: Settings(base_url="http://127.0.0.1:55443/v1", model="fixture", max_agent_steps=2),
    )
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", lambda *a, **kw: provider)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--read-only", "--review-evidence",
        "--workspace", str(workspace.root), "--prompt", "Review the fixture.",
    ])

    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 1
    assert captured.out == ""
    assert "Proposed review text." not in captured.err
    report, diagnostic = captured.err.splitlines()
    assert json.loads(report) == {
        "review_evidence": expected_evidence(previous_read=previous_read),
    }
    assert "reported tool calls but returned none" in diagnostic
    assert provider.calls == (2 if previous_read else 1)
