"""Exercise explicitly supplied prompt text through the real CLI and mock model wire."""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge.cli import main
from pixelforge.runtime import MAX_PROMPT_BYTES


def _forbid_network(monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("No connection should leave a scripted CLI fixture")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)


class BoundedBytes(io.BytesIO):
    def read(self, size=-1):
        assert size == MAX_PROMPT_BYTES + 1 - self.tell()
        return super().read(size)


class UnavailableInput:
    """Neither implicit inline input nor rejected arguments may inspect stdin."""

    def isatty(self):
        pytest.fail("This invocation must not inspect stdin")

    @property
    def buffer(self):
        pytest.fail("This invocation must not read stdin")


@pytest.mark.parametrize("review", [False, True], ids=["edit", "review"])
@pytest.mark.parametrize("bom", [False, True], ids=["utf8", "utf8-bom"])
def test_ask_stdin_matches_inline_wire_at_byte_limit(
    tmp_path, monkeypatch, capsys, review, bom
):
    _forbid_network(monkeypatch)
    workspace = tmp_path / "game"
    workspace.mkdir()
    notes = workspace / "notes.txt"
    notes.write_text("Existing puzzle notes.\n", encoding="utf-8")
    prefix = "  Саҳна: «Оғоз»\r\nA tiny railway puzzle.\n Keep grid \ufeff marker.\n".encode()
    marker = b"\xef\xbb\xbf" if bom else b""
    raw = marker + prefix
    raw = raw.ljust(MAX_PROMPT_BYTES - 2, b"x") + b" \n"
    assert len(raw) == MAX_PROMPT_BYTES
    expected = raw[len(marker):].decode("utf-8")

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://stdin-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-stdin-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    args = ["pixelforge", "ask", "--workspace", str(workspace)]
    if review:
        args.append("--read-only")
    payloads = []

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://stdin-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload["messages"][1] == {"role": "user", "content": expected}
        assert payload["model"] == "scripted-stdin-model"
        payloads.append(request.data)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Reviewed plan."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)

    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(BoundedBytes(raw), encoding="ascii"))
    monkeypatch.setattr(sys, "argv", [*args, "--stdin"])
    main()
    piped = capsys.readouterr()
    monkeypatch.setattr(sys, "stdin", UnavailableInput())
    monkeypatch.setattr(sys, "argv", [*args, "--prompt", expected])
    main()
    inline = capsys.readouterr()

    assert len(payloads) == 2 and payloads[0] == payloads[1]
    assert piped.out == inline.out == "Reviewed plan.\n"
    assert piped.err == inline.err == ""
    assert notes.read_text(encoding="utf-8") == "Existing puzzle notes.\n"
    trace = workspace / ".pixelforge" / "traces.jsonl"
    assert trace.exists() == (not review)


@pytest.mark.parametrize("review", [False, True], ids=["edit", "review"])
@pytest.mark.parametrize(
    ("raw", "diagnostic"),
    [
        (b"", "Prompt cannot be empty."),
        (b" \t\r\n", "Prompt cannot be empty."),
        (b"\xef\xbb\xbf", "Prompt cannot be empty."),
        (b"\xff\xfe\x00A", "UTF-8 text"),
        (b"x\x00y", "NUL characters"),
        (b"x" * (MAX_PROMPT_BYTES + 1), "64 KiB limit"),
        (b"\xef\xbb\xbf" + b"x" * (MAX_PROMPT_BYTES - 2), "64 KiB limit"),
    ],
    ids=["empty", "blank", "bom-only", "encoding", "nul", "oversize", "oversize-bom"],
)
def test_bad_ask_stdin_never_initializes_model_or_workspace(
    tmp_path, monkeypatch, capsys, review, raw, diagnostic
):
    _forbid_network(monkeypatch)

    def forbidden(*_args, **_kwargs):
        pytest.fail("Invalid text must not lead to model or workspace setup")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(BoundedBytes(raw), encoding="ascii"))
    args = [
        "pixelforge", "ask", "--workspace", str(tmp_path / "missing" / "game"), "--stdin",
    ]
    if review:
        args.append("--read-only")
    monkeypatch.setattr(sys, "argv", args)

    with pytest.raises(SystemExit) as stopped:
        main()
    output = capsys.readouterr()
    assert stopped.value.code == 1
    assert output.out == "" and diagnostic in output.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("extra", "status", "diagnostic"),
    [
        (["--stdin", "--prompt", "Existing plan"], 2, "not allowed"),
        ([], 2, "required"),
    ],
    ids=["conflicting-inputs", "missing-input"],
)
def test_ask_requires_one_explicit_input_before_reading(
    tmp_path, monkeypatch, capsys, extra, status, diagnostic
):
    monkeypatch.setattr(sys, "stdin", UnavailableInput())
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(tmp_path / "missing"), *extra,
    ])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == status
    assert not captured.out and diagnostic in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("kind", ["terminal", "unavailable", "read-error"])
def test_ask_stdin_rejects_unavailable_stream_before_setup(
    tmp_path, monkeypatch, capsys, kind
):
    class Terminal:
        def isatty(self):
            return True

        @property
        def buffer(self):
            pytest.fail("Terminal stream must not be read")

    class BrokenBytes(io.BytesIO):
        def read(self, size=-1):
            assert size == MAX_PROMPT_BYTES + 1
            raise OSError("Unavailable stream")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Invalid stream must not cause model or workspace setup")

    _forbid_network(monkeypatch)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    stream = {
        "terminal": Terminal(),
        "unavailable": None,
        "read-error": io.TextIOWrapper(BrokenBytes(), encoding="ascii"),
    }[kind]
    monkeypatch.setattr(sys, "stdin", stream)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(tmp_path / "missing"), "--stdin",
    ])

    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 1
    assert not captured.out
    assert ("Could not read prompt input" if kind == "read-error" else "terminal") in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("command", ["brief", "plan", "preview", "ask"])
def test_text_only_stdin_is_rejected_before_setup(command, tmp_path, monkeypatch, capsys):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Text-only stdin must not initialize a provider or workspace")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "stdin", io.StringIO("synthetic-private-prompt"))
    flags = {
        "brief": ["brief"], "plan": ["plan"], "preview": ["plan", "--preview"],
        "ask": ["ask", "--workspace", str(tmp_path / "missing")],
    }[command]
    monkeypatch.setattr(sys, "argv", ["pixelforge", *flags, "--stdin"])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code != 0
    assert "Use an open UTF-8 binary stdin stream, or use --prompt." in captured.err
    assert "synthetic-private-prompt" not in captured.err and not captured.out
    assert not list(tmp_path.iterdir())
