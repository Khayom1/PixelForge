"""Offline preview of the exact public product plan request messages."""

import io
import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.planning import PLAN_SYSTEM_PROMPT
from pixelforge.runtime import MAX_PROMPT_BYTES

_CORPUS = json.loads(
    (Path(__file__).parent / "fixtures" / "prompt-acceptance-corpus.json").read_text("utf-8")
)
_CASES = [
    pytest.param(text, id=f"{scenario['id']}-{language}")
    for scenario in _CORPUS["scenarios"] for language, text in scenario["prompts"].items()
]
_NOTICE = "PixelForge plan preview: no provider contacted; request messages, not an AI-generated plan."
_DRAFT_NOTICE = "Model-generated planning draft; no project inspected or changed, no checks run."


@pytest.fixture
def no_project_or_network(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "PROJECT_NOTES.md"
    marker.write_bytes(b"synthetic-private-project-note-not-for-preview\n")

    def forbidden(*args, **kwargs):
        pytest.fail("Preview must not access a workspace, tools, runtime, or a network.")

    for attr in ("Workspace", "AgentRuntime", "build_registry", "build_review_registry",
                 "verify_project", "build_game_brief", "check_model_setup"):
        monkeypatch.setattr(cli, attr, forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def assert_untouched():
        assert list(tmp_path.iterdir()) == [marker]
        assert marker.read_bytes() == b"synthetic-private-project-note-not-for-preview\n"

    return assert_untouched


def _run(monkeypatch, capsys, flags, stdin=None):
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", *flags])
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin), encoding="ascii"))
    cli.main()
    return capsys.readouterr()


@pytest.mark.parametrize("prompt", _CASES)
def test_preview_matches_exact_two_actual_wire_messages_for_every_corpus_prompt(
    prompt, monkeypatch, capsys, no_project_or_network
):
    def forbidden(*args, **kwargs):
        pytest.fail("Preview must stop before settings/provider initialization.")

    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "invalid-number")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "invalid-number")
    monkeypatch.delenv("PIXELFORGE_MODEL", raising=False)
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    with monkeypatch.context() as preview:
        preview.setattr(cli.Settings, "from_env", forbidden)
        preview.setattr(cli, "OpenAICompatibleProvider", forbidden)
        preview.setattr(urllib.request, "urlopen", forbidden)
        # Local preview must be independent of missing/invalid model settings.
        inline = _run(preview, capsys, ["--preview", "--prompt", prompt])
        piped = _run(
            preview, capsys, ["--preview", "--stdin"], b"\xef\xbb\xbf" + prompt.encode("utf-8"),
        )
    assert inline == piped
    assert inline.err == _NOTICE + "\n"
    messages = json.loads(inline.out)
    assert messages == [
        {"role": "system", "content": PLAN_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    assert inline.out == json.dumps(messages, indent=2) + "\n"
    assert "synthetic-private-project-note" not in inline.out
    assert inline.out.isascii()
    no_project_or_network()

    # The real application route is exercised only through scripted transport.
    # It must send the exact messages that preview printed, not a different prompt.
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://preview-wire-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-preview-wire-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    payloads = []

    def scripted(request, *, timeout):
        assert request.full_url == "https://preview-wire-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload == {"model": "synthetic-preview-wire-model", "messages": messages}
        payloads.append(request.data)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted reply only."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    sent_inline = _run(monkeypatch, capsys, ["--prompt", prompt])
    sent_piped = _run(
        monkeypatch, capsys, ["--stdin"], b"\xef\xbb\xbf" + prompt.encode("utf-8"),
    )
    assert sent_inline == sent_piped
    assert sent_inline.out == _DRAFT_NOTICE + "\n\nScripted reply only.\n"
    assert sent_inline.err == ""
    assert len(payloads) == 2 and payloads[0] == payloads[1]
    no_project_or_network()


def test_preview_escapes_terminal_controls_and_keeps_exact_literal_user_text(
    monkeypatch, capsys, no_project_or_network
):
    def forbidden(*args, **kwargs):
        pytest.fail("Preview must not initialize config or provider.")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    prompt = "  «Боғ»\r\n" + "\x1b[2J\x9b\x7f\t\n" + "Literal control-like text."
    out = _run(monkeypatch, capsys, ["--preview", "--prompt", prompt])
    assert out.err == _NOTICE + "\n"
    assert json.loads(out.out)[1] == {"role": "user", "content": prompt}
    assert all(ord(character) in (9, 10) or 32 <= ord(character) <= 126 for character in out.out)
    assert "\\u001b" in out.out and "\\u009b" in out.out and "\\u007f" in out.out
    no_project_or_network()


@pytest.mark.parametrize(("flags", "stdin", "detail"), [
    (["--prompt", ""], None, "Prompt cannot be empty."),
    (["--prompt", " \n"], None, "Prompt cannot be empty."),
    (["--prompt", "a\x00b"], None, "NUL characters"),
    (["--prompt", "x" * (MAX_PROMPT_BYTES + 1)], None, "64 KiB limit"),
    (["--stdin"], b"\xff", "UTF-8 text"),
    (["--stdin"], b"\xef\xbb\xbf" + b"x" * (MAX_PROMPT_BYTES - 2), "64 KiB limit"),
    (["--stdin"], b"a\x00b", "NUL characters"),
])
def test_preview_keeps_plan_input_validation_before_all_setup(
    flags, stdin, detail, monkeypatch, capsys, no_project_or_network
):
    def forbidden(*args, **kwargs):
        pytest.fail("Invalid preview must stop before config/provider setup.")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--preview", *flags])
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin), encoding="ascii"))
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    result = capsys.readouterr()
    assert not result.out and detail in result.err and _NOTICE not in result.err
    no_project_or_network()


def test_preview_accepts_existing_utf8_byte_limit(monkeypatch, capsys, no_project_or_network):
    def forbidden(*args, **kwargs):
        pytest.fail("Even maximum-size preview cannot initialize a provider.")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    prefix = "  Бозӣ\n"
    prompt = prefix + "x" * (MAX_PROMPT_BYTES - len(prefix.encode("utf-8")))
    result = _run(monkeypatch, capsys, ["--preview", "--prompt", prompt])
    assert len(prompt.encode("utf-8")) == MAX_PROMPT_BYTES
    assert result.err == _NOTICE + "\n"
    assert json.loads(result.out)[1]["content"] == prompt
    no_project_or_network()


def test_preview_help_clarifies_offline_json_and_no_model_answer(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--help"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert all(phrase in help_text for phrase in ("--preview", "JSON", "no provider", "not a model answer"))
