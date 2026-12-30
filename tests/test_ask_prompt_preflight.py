"""Prompt validation must precede model settings and project side effects."""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge.cli import main
from pixelforge.runtime import MAX_PROMPT_BYTES


def _block_network(monkeypatch):
    def unexpected(*_args, **_kwargs):
        pytest.fail("Local prompt validation must not access a network")

    monkeypatch.setattr(socket.socket, "connect", unexpected)
    monkeypatch.setattr(socket.socket, "connect_ex", unexpected)
    monkeypatch.setattr(socket, "getaddrinfo", unexpected)


@pytest.mark.parametrize("review", [False, True], ids=["edit", "review"])
@pytest.mark.parametrize(
    ("prompt", "diagnostic"),
    [
        ("", "Prompt cannot be empty."),
        (" \t\n", "Prompt cannot be empty."),
        ("x" * (MAX_PROMPT_BYTES + 1), "Prompt exceeds the 64 KiB limit."),
        ("О" * (MAX_PROMPT_BYTES // 2) + "x", "Prompt exceeds the 64 KiB limit."),
        ("synthetic\x00request", "Prompt contains NUL characters. Save the source as UTF-8 plain text."),
        ("synthetic\ud800request", "Prompt is not valid UTF-8 text."),
    ],
    ids=["empty", "blank", "oversized-ascii", "oversized-utf8", "nul", "invalid-utf8"],
)
def test_invalid_ask_prompt_is_rejected_before_any_setup(
    tmp_path, monkeypatch, capsys, review, prompt, diagnostic
):
    _block_network(monkeypatch)

    def unexpected(*_args, **_kwargs):
        pytest.fail("Invalid prompts must not reach model or workspace setup")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", unexpected)
    monkeypatch.setattr("pixelforge.cli.Workspace", unexpected)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", unexpected)
    monkeypatch.setattr(urllib.request, "urlopen", unexpected)
    args = ["pixelforge", "ask", "--workspace", str(tmp_path / "missing" / "game"),
            "--prompt", prompt]
    if review:
        args.append("--read-only")
    monkeypatch.setattr(sys, "argv", args)

    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"PixelForge error: {diagnostic}\n"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("review", [False, True], ids=["edit", "review"])
def test_ask_preserves_unicode_prompt_at_byte_limit_on_actual_model_wire(
    tmp_path, monkeypatch, capsys, review
):
    _block_network(monkeypatch)
    prefix = "  Баҳои бозӣ: «Оғоз»\n"
    prompt = prefix + "x" * (MAX_PROMPT_BYTES - len(prefix.encode("utf-8")) - 2) + " \n"
    assert len(prompt.encode("utf-8")) == MAX_PROMPT_BYTES
    workspace = tmp_path / "game"
    workspace.mkdir()
    source = workspace / "notes.txt"
    source.write_text("Existing game notes.\n", encoding="utf-8")

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://preflight-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-preflight-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    args = ["pixelforge", "ask", "--workspace", str(workspace), "--prompt", prompt]
    if review:
        args.append("--read-only")
    monkeypatch.setattr(sys, "argv", args)

    requests = []

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://preflight-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload["messages"][1] == {"role": "user", "content": prompt}
        assert payload["model"] == "scripted-preflight-model"
        requests.append(payload)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Planning reply."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    main()

    assert len(requests) == 1
    captured = capsys.readouterr()
    assert captured.out == "Planning reply.\n" and captured.err == ""
    assert source.read_text(encoding="utf-8") == "Existing game notes.\n"
    trace = workspace / ".pixelforge" / "traces.jsonl"
    if review:
        assert not trace.parent.exists()
    else:
        assert trace.is_file()
