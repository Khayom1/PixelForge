"""Offline evidence checks for callers reusing a review runtime."""

import socket
import subprocess

import pytest

from pixelforge.provider import ModelReply
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_review_registry
from pixelforge.workspace import Workspace


class ScriptedProvider:
    def __init__(self):
        self.calls = 0

    def complete(self, messages, tools):
        self.calls += 1
        if self.calls == 1:
            return ModelReply("", [{
                "id": "list-1",
                "type": "function",
                "function": {"name": "list_project_files", "arguments": "{}"},
            }])
        if self.calls == 2:
            return ModelReply("First review completed.", [])
        if self.calls == 3:
            return ModelReply("Second review completed.", [])
        pytest.fail("Unexpected model request.")


@pytest.fixture
def make_runtime(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A local read-only review must not write or contact a real service.")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(Workspace, "write_text", forbidden)
    monkeypatch.setattr(AgentRuntime, "_open_trace_file", forbidden)
    fixture = tmp_path / "example.txt"
    fixture.write_text("Only a local fixture.", encoding="utf-8")

    def create(evidence):
        runtime = AgentRuntime(
            ScriptedProvider(),
            build_review_registry(Workspace(tmp_path, create=False)),
            max_steps=2,
            review_evidence=evidence,
        )
        assert runtime.review_evidence is evidence
        return runtime

    yield create
    assert list(tmp_path.iterdir()) == [fixture]
    assert fixture.read_text(encoding="utf-8") == "Only a local fixture."


def complete_first_review(runtime, evidence):
    assert runtime.run("Inspect local files.") == "First review completed."
    assert runtime.provider.calls == 2
    expected = ReviewEvidence()
    expected.record("list_project_files", success=True, omitted=False)
    expected.mark_final_reply()
    assert evidence.as_dict() == expected.as_dict()


@pytest.mark.parametrize("steps", [0, 33, True, 1.5])
def test_rejected_review_reuse_discards_previous_evidence(make_runtime, steps):
    evidence = ReviewEvidence()
    runtime = make_runtime(evidence)
    complete_first_review(runtime, evidence)

    runtime.max_steps = steps
    with pytest.raises(ValueError, match="max_steps"):
        runtime.run("Inspect again.")

    assert runtime.provider.calls == 2
    assert evidence.as_dict() == ReviewEvidence().as_dict()


def test_first_rejected_review_remains_empty_then_can_recover(make_runtime):
    evidence = ReviewEvidence()
    runtime = make_runtime(evidence)
    runtime.max_steps = 0
    with pytest.raises(ValueError, match="max_steps"):
        runtime.run("Inspect local files.")
    assert runtime.provider.calls == 0
    assert evidence.as_dict() == ReviewEvidence().as_dict()
    runtime.max_steps = 2
    complete_first_review(runtime, evidence)


def test_reused_review_with_invalid_prompt_also_discards_evidence(make_runtime):
    evidence = ReviewEvidence()
    runtime = make_runtime(evidence)
    complete_first_review(runtime, evidence)
    with pytest.raises(ValueError):
        runtime.run(" ")
    assert runtime.provider.calls == 2
    assert evidence.as_dict() == ReviewEvidence().as_dict()


def test_successful_reuse_keeps_only_current_review_evidence(make_runtime):
    evidence = ReviewEvidence()
    runtime = make_runtime(evidence)
    complete_first_review(runtime, evidence)
    runtime.max_steps = 1
    assert runtime.run("Inspect again.") == "Second review completed."
    assert runtime.provider.calls == 3
    expected = ReviewEvidence()
    expected.mark_final_reply()
    assert evidence.as_dict() == expected.as_dict()


def test_runtime_without_evidence_retains_normal_validation_and_reuse(make_runtime):
    runtime = make_runtime(None)
    assert runtime.run("Inspect local files.") == "First review completed."
    assert runtime.provider.calls == 2
    runtime.max_steps = 0
    with pytest.raises(ValueError, match="max_steps"):
        runtime.run("Invalid step count.")
    runtime.max_steps = 2
    with pytest.raises(ValueError):
        runtime.run(" ")
    assert runtime.provider.calls == 2
    runtime.max_steps = 1
    assert runtime.run("Inspect again.") == "Second review completed."
    assert runtime.provider.calls == 3
    assert runtime.review_evidence is None
