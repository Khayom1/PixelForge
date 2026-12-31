"""Exercise real `ask` orchestration without a model or an HTTP server."""

import io
import json
import socket
import sys
import urllib.request

from pixelforge.cli import main

PITCH = (
    "Make a small pixel-art game about catching falling seeds in a basket. "
    "Read PROJECT_NOTES.md first. Before coding, write a short game brief to "
    "docs/GAME_BRIEF.md with the core loop, controls, visual limits, and acceptance checks. "
    "Plan one point per catch, an end after three misses, and a restart that resets "
    "both counters. Do not edit game code."
)
BUG_REPORT = (
    "On the Results screen after three misses, tapping Play again starts another round "
    "with three misses instead of zero. Inspect the existing restart logic. "
    "Report the smallest likely fix and how to verify it. Do not edit project files. "
    "Keep scoring, keyboard controls, and sprites unchanged."
)
NOTES = "Prototype constraints: keyboard and touch; a 16×16 tile grid.\n"
BRIEF = """# Seed Catcher

## Core loop
Move the basket, catch a seed for one point, and restart after three misses.

## Controls
Left/Right arrows or two touch buttons; provide a visible restart action.

## Visual limits
Original pixel art, 16×16 tile grid, and silhouettes that clearly separate the basket and seeds.

## Acceptance checks
- Catching a seed adds exactly one point and spawns the next seed.
- The third miss ends the round; restart resets both counters.
- Left and right work with both keyboard and touch.
"""


def tool_message(call_id, name, arguments):
    return {"id": call_id, "type": "function", "function": {
        "name": name, "arguments": json.dumps(arguments),
    }}


def tool_result(messages, call):
    assert messages[-2]["role"] == "assistant"
    assert messages[-2]["tool_calls"] == [call]
    result = messages[-1]
    assert result["role"] == "tool" and result["tool_call_id"] == call["id"]
    assert result["name"] == call["function"]["name"]
    return json.loads(result["content"])


def run_scripted_ask(monkeypatch, workspace, prompt, max_steps, respond):
    def no_socket(*_args, **_kwargs):
        raise AssertionError("The agent fixture must not use the network")

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://agent-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload["model"] == "scripted-pixel-model" and payload["tool_choice"] == "auto"
        messages = payload["messages"]
        assert messages[1] == {"role": "user", "content": prompt}
        reply = respond(payload, messages)
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    monkeypatch.setattr(socket.socket, "connect", no_socket)
    monkeypatch.setattr(socket.socket, "connect_ex", no_socket)
    monkeypatch.setattr(socket, "getaddrinfo", no_socket)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://agent-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-pixel-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", str(max_steps))
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(workspace), "--prompt", prompt,
    ])
    main()


def test_ask_replays_pixel_art_brief_creation_offline(tmp_path, monkeypatch, capsys):
    workspace = tmp_path / "seed-catcher"
    source = workspace / "src" / "main.js"
    source.parent.mkdir(parents=True)
    original_source = "// Existing game code must remain unchanged.\n"
    source.write_text(original_source, encoding="utf-8")
    (workspace / "PROJECT_NOTES.md").write_text(NOTES, encoding="utf-8")
    brief_path = "docs/GAME_BRIEF.md"
    inspect = tool_message("read-notes", "read_text_file", {"path": "PROJECT_NOTES.md"})
    write = tool_message("write-brief", "write_text_file", {"path": brief_path, "content": BRIEF})
    readback = tool_message("read-brief", "read_text_file", {"path": brief_path})
    final = f"Wrote {brief_path}. No game code was changed or tested."

    calls = []

    def respond(payload, messages):
        assert {"read_text_file", "write_text_file"} <= {
            tool["function"]["name"] for tool in payload["tools"]
        }
        step = len(calls) + 1
        calls.append(step)
        if step == 1:
            assert not (workspace / brief_path).exists()
            reply = {"tool_calls": [inspect]}
        elif step == 2:
            assert tool_result(messages, inspect) == {
                "ok": True, "result": {"path": "PROJECT_NOTES.md", "content": NOTES},
            }
            reply = {"tool_calls": [write]}
        elif step == 3:
            assert tool_result(messages, write) == {"ok": True, "result": {"written": brief_path}}
            reply = {"tool_calls": [readback]}
        elif step == 4:
            assert tool_result(messages, readback) == {
                "ok": True, "result": {"path": brief_path, "content": BRIEF},
            }
            reply = {"content": final}
        else:
            raise AssertionError("Unexpected model call after the scripted brief was complete")
        return reply

    run_scripted_ask(monkeypatch, workspace, PITCH, 4, respond)

    assert calls == [1, 2, 3, 4]
    output = capsys.readouterr()
    assert output.out.strip() == final and output.err == ""
    assert (workspace / brief_path).read_text(encoding="utf-8") == BRIEF
    assert source.read_text(encoding="utf-8") == original_source
    assert (workspace / "PROJECT_NOTES.md").read_text(encoding="utf-8") == NOTES
    assert sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()) == [
        ".pixelforge/traces.jsonl", "PROJECT_NOTES.md", brief_path, "src/main.js",
    ]
    trace = (workspace / ".pixelforge" / "traces.jsonl").read_text(encoding="utf-8")
    records = [json.loads(line) for line in trace.splitlines()]
    assert [(record["tool"], record["ok"]) for record in records
            if record["event"] == "tool_result"] == [
        ("read_text_file", True), ("write_text_file", True), ("read_text_file", True),
    ]
    assert PITCH not in trace and "Seed Catcher" not in trace


def test_ask_replays_diagnosis_of_a_gameplay_bug_without_edits(tmp_path, monkeypatch, capsys):
    workspace = tmp_path / "seed-catcher"
    source = workspace / "src" / "main.js"
    source.parent.mkdir(parents=True)
    original_source = "let score = 0, misses = 0;\nfunction restartRound() { score = 0; }\n"
    source.write_text(original_source, encoding="utf-8")
    inspect = tool_message("read-restart", "read_text_file", {"path": "src/main.js"})
    final = (
        "Likely fix: reset misses in restartRound without changing scoring. "
        "Then test touch restart after three misses and check keyboard restart still works. "
        "No files were changed and no gameplay test was run."
    )
    calls = []

    def respond(_payload, messages):
        calls.append(len(messages))
        if len(calls) == 1:
            return {"tool_calls": [inspect]}
        assert len(calls) == 2
        assert tool_result(messages, inspect) == {
            "ok": True, "result": {"path": "src/main.js", "content": original_source},
        }
        return {"content": final}

    run_scripted_ask(monkeypatch, workspace, BUG_REPORT, 2, respond)

    assert calls == [2, 4]
    captured = capsys.readouterr()
    assert captured.out.strip() == final and captured.err == ""
    assert source.read_text(encoding="utf-8") == original_source
    assert sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()) == [
        ".pixelforge/traces.jsonl", "src/main.js",
    ]
    trace = (workspace / ".pixelforge" / "traces.jsonl").read_text(encoding="utf-8")
    events = [json.loads(line) for line in trace.splitlines()]
    assert [(event["tool"], event["ok"]) for event in events if event["event"] == "tool_result"] == [
        ("read_text_file", True),
    ]
    assert BUG_REPORT not in trace and "restartRound" not in trace


def test_ask_trace_records_only_registered_tool_names(tmp_path, monkeypatch, capsys):
    workspace = tmp_path / "trace-fixture"
    workspace.mkdir()
    source = workspace / "notes.txt"
    original = "ordinary fixture content, not trace metadata"
    source.write_text(original, encoding="utf-8")
    prompt = "ordinary prompt echo marker 741"
    unknown_name = prompt
    missing = "missing-fixture-path.txt"
    calls = [
        tool_message("read-ok", "read_text_file", {"path": "notes.txt"}),
        tool_message("unknown", unknown_name, {"ignored": "ordinary argument marker"}),
        tool_message("read-failed", "read_text_file", {"path": missing}),
    ]
    exchanges = []

    def respond(payload, messages):
        exchanges.append(len(messages))
        assert unknown_name not in {tool["function"]["name"] for tool in payload["tools"]}
        if len(exchanges) == 1:
            return {"tool_calls": calls}
        assert len(exchanges) == 2
        assert messages[-4]["tool_calls"] == calls
        results = messages[-3:]
        assert [item["tool_call_id"] for item in results] == [call["id"] for call in calls]
        assert [item["name"] for item in results] == [
            call["function"]["name"] for call in calls
        ]
        decoded = [json.loads(item["content"]) for item in results]
        assert decoded[0] == {"ok": True, "result": {"path": "notes.txt", "content": original}}
        assert decoded[1] == {"ok": False, "error": f"Unknown tool: {unknown_name}"}
        assert decoded[2]["ok"] is False
        return {"content": "Fixture complete."}

    run_scripted_ask(monkeypatch, workspace, prompt, 2, respond)

    assert len(exchanges) == 2
    output = capsys.readouterr()
    assert output.out.strip() == "Fixture complete." and output.err == ""
    assert source.read_text(encoding="utf-8") == original
    trace = (workspace / ".pixelforge" / "traces.jsonl").read_text(encoding="utf-8")
    records = [json.loads(line) for line in trace.splitlines()]
    assert len(records) == 5
    assert len({record["run_id"] for record in records}) == 1
    assert [(record["step"], record["event"]) for record in records] == [
        (1, "model_response"), (1, "tool_result"), (1, "tool_result"),
        (1, "tool_result"), (2, "model_response"),
    ]
    assert [record["tool_call_count"] for record in records
            if record["event"] == "model_response"] == [3, 0]
    assert [(record["tool"], record["ok"]) for record in records
            if record["event"] == "tool_result"] == [
        ("read_text_file", True), ("other_requests", False), ("read_text_file", False),
    ]
    for marker in (prompt, original, missing, "ordinary argument marker", "notes.txt"):
        assert marker not in trace
    assert sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*")
                  if p.is_file()) == [".pixelforge/traces.jsonl", "notes.txt"]
