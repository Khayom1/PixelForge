"""Malformed nested model fields must fail safely at the actual CLI boundary."""
import io
import json
import socket
import sys

import pytest

from pixelforge.cli import main


@pytest.mark.parametrize("bad", [
    {"id": 3, "type": "function", "function": {"name": "list_project_files", "arguments": "{}"}},
    {"id": "bad", "type": "function", "function": 3},
    {"id": "bad", "type": "function", "function": {"name": 3, "arguments": "{}"}},
    {"id": "bad", "type": "function", "function": {"name": "fixture-private-name", "arguments": {}}},
], ids=["id", "function", "name", "arguments"])
@pytest.mark.parametrize("flags", [[], ["--read-only"], ["--read-only", "--review-evidence"]])
def test_malformed_nested_reply_stops_before_any_tool(tmp_path, monkeypatch, capsys, bad, flags):
    target = tmp_path / "existing-project"
    target.mkdir()
    original = target / "fixture.txt"
    original.write_text("synthetic fixture", encoding="utf-8")
    for name in ("PIXELFORGE_API_KEY", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-fixture")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "ask", *flags, "--workspace", str(target),
                                      "--prompt", "fixture-private-request"])
    good = {"id": "good", "type": "function",
            "function": {"name": "list_project_files", "arguments": "{}"}}
    calls = []

    def mocked_wire(request, **_kwargs):
        calls.append(request)
        assert request.full_url == "https://fixture.invalid/v1/chat/completions"
        return io.BytesIO(json.dumps({"choices": [{"finish_reason": "tool_calls", "message": {
            "tool_calls": [good, bad],
        }}]}).encode("utf-8"))

    def forbidden(*_args, **_kwargs):
        raise AssertionError("invalid batch must not dispatch a tool or use a live network")

    monkeypatch.setattr("urllib.request.urlopen", mocked_wire)
    monkeypatch.setattr("pixelforge.tools.ToolRegistry.execute", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out
    lines = captured.err.splitlines()
    assert lines[-1] == "PixelForge error: Model returned malformed response metadata."
    assert "fixture-private" not in captured.err and "Traceback" not in captured.err
    if "--review-evidence" in flags:
        evidence = json.loads(lines[0])["review_evidence"]
        assert evidence["reply_status"] == "no_final_reply"
        assert all(not any(counts.values()) for counts in evidence["tool_results"].values())
    else:
        assert len(lines) == 1
    assert len(calls) == 1 and original.read_text(encoding="utf-8") == "synthetic fixture"
    if "--read-only" in flags:
        assert list(target.iterdir()) == [original]


@pytest.mark.parametrize("flags", [[], ["--read-only"], ["--read-only", "--review-evidence"]])
@pytest.mark.parametrize("oversized", [True, False], ids=["over-limit", "exact-limit"])
def test_tool_argument_size_boundary_does_not_echo_model_identifier(
    tmp_path, monkeypatch, capsys, flags, oversized
):
    import urllib.request

    from pixelforge.runtime import MAX_TOOL_ARGUMENT_BYTES
    from pixelforge.tools import ToolRegistry

    target = tmp_path / "fixture"
    target.mkdir()
    original = target / "notes.txt"
    source = "ordinary synthetic note"
    original.write_text(source, encoding="utf-8")
    marker = "ordinary private fixture echo"
    for key in ("PIXELFORGE_API_KEY", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-fixture")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "2")
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", *flags, "--workspace", str(target), "--prompt", marker,
    ])

    arguments = "{}" + " " * (MAX_TOOL_ARGUMENT_BYTES - 2 + int(oversized))
    assert len(arguments.encode("utf-8")) == MAX_TOOL_ARGUMENT_BYTES + int(oversized)
    first = {"id": "first", "type": "function",
             "function": {"name": "list_project_files", "arguments": "{}"}}
    second = {"id": "second", "type": "function", "function": {
        "name": marker if oversized else "list_project_files", "arguments": arguments,
    }}
    exchanges = []
    dispatches = []

    def mocked_wire(request, **_kwargs):
        exchanges.append(json.loads(request.data))
        if len(exchanges) == 1:
            reply = {"tool_calls": [first, second]}
        else:
            assert not oversized and len(exchanges) == 2
            results = exchanges[-1]["messages"][-2:]
            assert [item["tool_call_id"] for item in results] == ["first", "second"]
            assert all(json.loads(item["content"])["ok"] for item in results)
            reply = {"content": "Fixture complete."}
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode("utf-8"))

    original_execute = ToolRegistry.execute

    def dispatch(registry, name, raw_arguments):
        assert not oversized, "size preflight must not dispatch any tool in the batch"
        dispatches.append((name, raw_arguments))
        return original_execute(registry, name, raw_arguments)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("the offline fixture cannot use network operations")

    monkeypatch.setattr(urllib.request, "urlopen", mocked_wire)
    monkeypatch.setattr(ToolRegistry, "execute", dispatch)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    if oversized:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 1
    else:
        main()
    captured = capsys.readouterr()
    if oversized:
        assert len(exchanges) == 1 and not dispatches
        assert captured.out == ""
        assert captured.err.splitlines()[-1] == (
            "PixelForge error: Model returned tool arguments exceeding the 64 KiB limit."
        )
    else:
        assert len(exchanges) == 2
        assert dispatches == [("list_project_files", "{}"), ("list_project_files", arguments)]
        assert captured.out.strip() == "Fixture complete."
    assert marker not in captured.err and "Traceback" not in captured.err
    assert original.read_text(encoding="utf-8") == source
    trace = target / ".pixelforge" / "traces.jsonl"
    if "--read-only" in flags:
        assert not trace.exists()
        assert list(target.iterdir()) == [original]
    else:
        assert trace.is_file()
        assert marker not in trace.read_text(encoding="utf-8")
        records = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
        assert sum(item["event"] == "tool_result" for item in records) == (0 if oversized else 2)
    if "--review-evidence" in flags:
        evidence = json.loads(captured.err.splitlines()[0])["review_evidence"]
        assert evidence["reply_status"] == ("no_final_reply" if oversized else "final_reply_received")
        assert evidence["tool_results"]["list_project_files"]["success"] == (0 if oversized else 2)
        assert all(
            count == 0 for category, counters in evidence["tool_results"].items()
            for status, count in counters.items()
            if category != "list_project_files" or status != "success"
        )
        assert set(evidence["checks"].values()) == {"not_run"}
