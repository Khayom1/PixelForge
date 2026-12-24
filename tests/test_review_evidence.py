"""Offline checks for opt-in evidence about the existing read-only review flow."""

import json
import socket
import subprocess
import sys

import pytest

from pixelforge.cli import main
from pixelforge.config import Settings
from pixelforge.provider import ModelReply

PITCH = "Private fixture request: review the cave controls."
ANSWER = "Proposed review response; no tests were run."
PRIVATE_NAME = "fixture-private-note.txt"
PRIVATE_CONTENT = "fixture-private-note-content"
UNKNOWN = "fixture-private-unknown-tool"


def call(identifier, name, arguments):
    return {"id": identifier, "type": "function", "function": {
        "name": name, "arguments": json.dumps(arguments),
    }}


def configure(monkeypatch, workspace, *, max_steps=2, enabled=True, loop=False):
    def forbidden(*args, **kwargs):
        pytest.fail("Review evidence must not add actions or use a real model/network.")

    for name in ("connect", "connect_ex"):
        monkeypatch.setattr(socket.socket, name, forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr("pixelforge.workspace.Workspace.write_text", forbidden)
    monkeypatch.setattr("pixelforge.tools.create_phaser_game", forbidden)
    monkeypatch.setattr("pixelforge.tools.verify_project", forbidden)
    monkeypatch.setattr("pixelforge.runtime.AgentRuntime._open_trace_file", forbidden)
    monkeypatch.setattr("pixelforge.runtime.MAX_TOOL_RESULT_BYTES", 512)
    monkeypatch.setattr(
        "pixelforge.cli.Settings.from_env",
        lambda: Settings(base_url="http://127.0.0.1:55443/v1", model="fixture", max_agent_steps=max_steps),
    )
    requests = []

    class ScriptedProvider:
        def __init__(self, *args, **kwargs):
            pass

        def complete(self, messages, tools):
            assert {tool["function"]["name"] for tool in tools} == {
                "list_project_files", "read_text_file",
            }
            requests.append(messages)
            if len(requests) == 1:
                return ModelReply("", [
                    call("list", "list_project_files", {}),
                    call("read", "read_text_file", {"path": PRIVATE_NAME}),
                    call("missing", "read_text_file", {"path": "missing.txt"}),
                    call("large", "read_text_file", {"path": "long.txt"}),
                    call("other", UNKNOWN, {}),
                ])
            assert len(requests) == 2
            results = {
                message["tool_call_id"]: json.loads(message["content"])
                for message in messages if message["role"] == "tool"
            }
            assert results["list"]["ok"] and results["read"]["ok"]
            assert not results["missing"]["ok"] and not results["other"]["ok"]
            assert "budget" in results["large"]["error"]
            assert not loop
            return ModelReply(ANSWER, [])

    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", ScriptedProvider)
    argv = ["pixelforge", "ask", "--read-only", "--workspace", str(workspace), "--prompt", PITCH]
    if enabled:
        argv.append("--review-evidence")
    monkeypatch.setattr(sys, "argv", argv)
    return requests


def fixture_files(tmp_path):
    workspace = tmp_path / "local-review"
    workspace.mkdir()
    (workspace / PRIVATE_NAME).write_text(PRIVATE_CONTENT, encoding="utf-8")
    (workspace / "long.txt").write_text("x" * 5000, encoding="utf-8")
    return workspace


def expected_evidence(status):
    return {
        "reply_status": status,
        "tool_results": {
            "list_project_files": {"success": 1, "error": 0, "omitted": 0},
            "read_text_file": {"success": 1, "error": 1, "omitted": 1},
            "other_requests": {"success": 0, "error": 1, "omitted": 0},
        },
        "checks": {
            "static_verification": "not_run",
            "build": "not_run",
            "gameplay": "not_run",
            "device_tests": "not_run",
        },
    }


@pytest.mark.parametrize("enabled", [False, True], ids=["default", "opt-in"])
def test_review_evidence_counts_only_existing_delivered_results(tmp_path, monkeypatch, capsys, enabled):
    workspace = fixture_files(tmp_path)
    before = {path.name: path.read_bytes() for path in workspace.iterdir()}
    requests = configure(monkeypatch, workspace, enabled=enabled)

    main()

    captured = capsys.readouterr()
    assert captured.out == ANSWER + "\n"
    assert len(requests) == 2
    if enabled:
        assert json.loads(captured.err) == {"review_evidence": expected_evidence("final_reply_received")}
        assert not any(value in captured.err for value in (
            PITCH, PRIVATE_NAME, PRIVATE_CONTENT, UNKNOWN, str(workspace),
        ))
    else:
        assert captured.err == ""
    assert {path.name: path.read_bytes() for path in workspace.iterdir()} == before


def test_incomplete_review_reports_partial_evidence_without_claiming_completion(
    tmp_path, monkeypatch, capsys
):
    workspace = fixture_files(tmp_path)
    requests = configure(monkeypatch, workspace, max_steps=1, loop=True)

    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 1
    assert not captured.out and len(requests) == 1
    record, error = captured.err.splitlines()
    assert json.loads(record) == {"review_evidence": expected_evidence("no_final_reply")}
    assert "configured limit" in error


def test_review_evidence_requires_read_only_before_settings_and_workspace(
    tmp_path, monkeypatch, capsys
):
    absent = tmp_path / "do-not-create"

    def forbidden(*args, **kwargs):
        pytest.fail("The incompatible option must fail before any setup.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(absent), "--prompt", PITCH, "--review-evidence",
    ])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 1
    assert not captured.out and "requires --read-only" in captured.err
    assert not absent.exists()
