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
