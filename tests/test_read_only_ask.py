"""Real CLI and registry tests for a more restrictive opt-in planning mode."""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge.cli import main
from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

PITCH = "Inspect the restart logic and propose a touch-control fix. Keep the art and scoring unchanged."


def configure_offline_ask(monkeypatch, workspace):
    def unexpected(*_args, **_kwargs):
        raise AssertionError("A read-only fixture must not perform this operation")

    monkeypatch.setattr(socket.socket, "connect", unexpected)
    monkeypatch.setattr(socket.socket, "connect_ex", unexpected)
    monkeypatch.setattr(socket, "getaddrinfo", unexpected)
    monkeypatch.setattr("pixelforge.workspace.Workspace.write_text", unexpected)
    monkeypatch.setattr("pixelforge.tools.create_phaser_game", unexpected)
    monkeypatch.setattr("pixelforge.tools.verify_project", unexpected)
    monkeypatch.setattr("pixelforge.runtime.AgentRuntime._open_trace_file", unexpected)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://review-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-review-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "2")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--read-only", "--workspace", str(workspace), "--prompt", PITCH,
    ])
    return unexpected


def call(identifier, name, arguments):
    return {"id": identifier, "type": "function", "function": {
        "name": name, "arguments": json.dumps(arguments),
    }}


@pytest.mark.parametrize("existing_trace", [False, True], ids=["no-trace", "keep-trace"])
def test_review_uses_guarded_read_tools_and_rejects_unavailable_mutations(
    tmp_path, monkeypatch, capsys, existing_trace
):
    workspace = tmp_path / "seed-catcher"
    source = workspace / "src" / "main.js"
    source.parent.mkdir(parents=True)
    original = "let misses = 0;\n// Existing restart logic.\n"
    source.write_text(original, encoding="utf-8")
    trace = workspace / ".pixelforge" / "traces.jsonl"
    if existing_trace:
        trace.parent.mkdir()
        trace.write_bytes(b'{"event":"existing-review-record"}\n')
    original_paths = sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*"))

    configure_offline_ask(monkeypatch, workspace)
    requests = []
    requested_calls = [
        call("list", "list_project_files", {}),
        call("read", "read_text_file", {"path": "src/main.js"}),
        call("write", "write_text_file", {"path": "src/main.js", "content": "unexpected"}),
        call("new-file", "write_text_file", {"path": "review.md", "content": "unexpected"}),
        call("create", "create_phaser_game", {"name": "Unexpected", "directory": "unexpected"}),
        call("verify", "verify_project", {}),
    ]
    final = "Review plan only. Check restart state after a touch action; no gameplay tests were run."

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://review-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload["model"] == "scripted-review-model"
        assert {tool["function"]["name"] for tool in payload["tools"]} == {
            "list_project_files", "read_text_file",
        }
        assert payload["messages"][:2] == [
            {"role": "system", "content": REVIEW_SYSTEM_PROMPT},
            {"role": "user", "content": PITCH},
        ]
        rules = payload["messages"][0]["content"]
        assert "The user selected --read-only" in rules
        assert "Only list_project_files and read_text_file are available" in rules
        assert all(name not in rules for name in (
            "write_text_file", "create_phaser_game", "verify_project",
            "unless they requested a file", "workspace tools to make a focused change",
        ))
        assert "provide proposals in the reply only" in rules
        assert "not changes or tests to perform" in rules
        assert all(guidance in rules for guidance in (
            "Tailor the mechanic checks to the stated genre",
            "defaults as proposals, not approved requirements",
            "nearest-neighbor filtering",
            "Do not rely only on color or sound",
            "When a tutorial or first-play onboarding is requested",
            "from normal progression", "must not grant normal rewards",
            "where normal play resumes", "preserve existing progress and save behavior",
            "blocked input, repeated completion",
            "tutorials, persistence, or new menus in unrelated requests",
            "When moving platforms are requested", "route, speed, endpoints",
            "once per simulation step", "order of platform movement, rider carry and collision resolution",
            "blocked-path, crushing, jump departure and reversal rules open",
            "moving platforms to unrelated requests",
            "When turn-based gameplay is requested",
            "selecting an action from committing it", "must not consume the turn",
            "Resolve an accepted action once", "stated turn order and win conditions",
            "pass, timeout and opponent behavior open",
            "When procedural layouts or randomness are requested",
            "do not add procedural generation to authored levels",
            "When inventory, pickups, or consumable items are requested",
            "inventory exactly once", "full and empty inventory", "duplicate input",
            "Do not add inventory or saving",
            "When input remapping or controller support is requested", "logical actions from physical bindings",
            "Preserve stated default bindings and supported devices", "duplicate or conflicting bindings",
            "cancelled or invalid rebind, preserve the existing binding", "unspecified conflict policy open",
            "device disconnect or focus loss", "input is no longer active without changing game progress",
            "Do not add devices or remapping menus", "invent controller compatibility", "claim device testing was completed",
            "frame anchor", "does not shift its collision shape or position",
            "Start an animation on the intended state transition", "not on every update",
            "process that completion once", "distinguish interruption from completion",
            "unspecified priorities and cancellation", "without adding unrelated animations",
            "or claiming runtime animation tests",
            "When local co-op or shared-device play is requested", "stated player count",
            "supported devices and camera rules", "each player's input ownership",
            "shared and per-player state", "simultaneous interactions resolve", "one completion event twice",
            "player join, leave, retry and disconnect", "both players acting together",
            "preservation of the stated shared progress", "Do not introduce network play",
            "additional controllers or multiplayer to unrelated requests", "or claim device testing",
            "When a pause menu or modal overlay is requested", "separate menu input from gameplay input",
            "which game updates stop or continue", "passing through the overlay into gameplay",
            "release stale held inputs on resume", "Resume preserves the stated game state",
            "apply restart once to the stated scope", "active input on opening", "menu focus",
            "Leave unspecified pause or restart policies open", "or claim the overlay was tested",
            "When undo or redo of puzzle moves is requested", "only committed moves",
            "blocked or cancelled attempts create no entry", "Restore the whole affected state",
            "history boundary", "new committed move after undo", "abandoned redo branch",
            "while a blocked attempt does not", "empty history", "Do not add undo, redo or saving",
            "When checkpoints, respawns, or retry from a checkpoint are requested",
            "activation conditions and the last valid spawn position",
            "blocked spawn must not silently erase valid progress", "retry once",
            "after activation, repeated deaths, and a blocked spawn",
            "introduce checkpoints in unrelated games",
            "intended slot, schema version", "Validate a candidate",
            "preserve active progress", "A failed save must not destroy the previous valid slot",
            "do not report success before completion", "autosave cadence, overwrite",
            "invalid-scene case", "Do not add persistence or cloud storage",
            "When dialogue or branching choices are requested", "available choices",
            "valid next node or ending", "blocked or cancelled choice",
            "re-entering the conversation", "Do not add dialogue or story branches",
        ))
        requests.append(payload)
        if len(requests) == 1:
            reply = {"tool_calls": requested_calls}
        else:
            assert len(requests) == 2
            messages = payload["messages"]
            assert messages[2]["tool_calls"] == requested_calls
            results = {m["tool_call_id"]: json.loads(m["content"]) for m in messages[3:]}
            assert set(results) == {item["id"] for item in requested_calls}
            assert results["list"] == {"ok": True, "result": {"files": ["src/main.js"]}}
            assert results["read"] == {
                "ok": True, "result": {"path": "src/main.js", "content": original},
            }
            for identifier in ("write", "new-file", "create", "verify"):
                assert results[identifier]["ok"] is False
                assert "Unknown tool" in results[identifier]["error"]
            reply = {"content": final}
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    main()

    assert len(requests) == 2
    captured = capsys.readouterr()
    assert captured.out.strip() == final and captured.err == ""
    assert source.read_text(encoding="utf-8") == original
    expected_files = ["src/main.js"]
    if existing_trace:
        assert trace.read_bytes() == b'{"event":"existing-review-record"}\n'
        expected_files.insert(0, ".pixelforge/traces.jsonl")
    else:
        assert not trace.parent.exists()
    assert sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()) == expected_files
    assert sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*")) == original_paths


@pytest.mark.parametrize("empty", [False, True], ids=["missing-directory", "empty-path"])
def test_review_rejects_missing_workspace_before_provider_construction(
    tmp_path, monkeypatch, capsys, empty
):
    monkeypatch.chdir(tmp_path)
    workspace = "" if empty else tmp_path / "missing-parent" / "game"
    unexpected = configure_offline_ask(monkeypatch, workspace)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", unexpected)

    with pytest.raises(SystemExit) as stopped:
        main()

    assert stopped.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out and "existing workspace" in captured.err
    assert not list(tmp_path.iterdir())
