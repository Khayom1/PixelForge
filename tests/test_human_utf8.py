import os
import sys
from io import BytesIO, StringIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES
from pixelforge.command_guide import GUIDE_LANGUAGES, render_command_guide

_PROMPT = "Нақшаи бозии 2D / 中文 / हिंदी / 日本語\n```literal```"


@pytest.fixture
def offline(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-never-read-marker")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "synthetic-invalid")
    original = os.getenv

    def no_settings(key, default=None):
        assert not key.startswith("PIXELFORGE_"), "offline text output must not read model settings"
        return original(key, default)

    def forbidden(*a, **kw):
        raise AssertionError("offline text output must not construct model or workspace")

    monkeypatch.setattr(os, "getenv", no_settings)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    for name in ("Workspace", "OpenAICompatibleProvider", "AgentRuntime", "build_registry", "build_review_registry"):
        monkeypatch.setattr(cli, name, forbidden)
    return tmp_path


@pytest.mark.parametrize("language", GUIDE_LANGUAGES)
def test_guide_utf8_writes_exact_existing_human_bytes_on_ascii_stdout(language, monkeypatch, capsys, offline):
    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "guide", "--lang", language, "--utf8"])
    monkeypatch.setattr(sys, "stdin", None)
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stdout)
        cli.main()
        assert sys.stdout is stdout and stdout.encoding == "ascii"
    assert raw.getvalue().decode("utf-8") == render_command_guide(language) + "\n"
    assert capsys.readouterr().err == ""
    assert not list(offline.iterdir())


@pytest.mark.parametrize("input_mode", ["prompt", "stdin"])
@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_brief_utf8_markdown_matches_existing_literal_prompt_body(language, input_mode, monkeypatch, capsys, offline):
    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    args = ["pixelforge", "brief", "--lang", language, "--format", "markdown", "--utf8"]
    if input_mode == "stdin":
        stdin = TextIOWrapper(BytesIO(_PROMPT.encode("utf-8")), encoding="ascii")
        monkeypatch.setattr(sys, "stdin", stdin)
        args += ["--stdin"]
    else:
        monkeypatch.setattr(sys, "stdin", None)
        args += ["--prompt", _PROMPT]
    monkeypatch.setattr(sys, "argv", args)
    expected = format_brief_markdown(build_game_brief(_PROMPT, language=language), language=language) + "\n"
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stdout)
        cli.main()
        assert sys.stdout is stdout and stdout.encoding == "ascii"
    assert raw.getvalue() == expected.encode("utf-8")
    assert _PROMPT in raw.getvalue().decode("utf-8")
    assert capsys.readouterr().err == "" and not list(offline.iterdir())


@pytest.mark.parametrize("command", ["guide", "brief"])
def test_utf8_output_can_use_default_english(command, monkeypatch, capsys, offline):
    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    args = ["pixelforge", command, "--utf8"]
    if command == "brief":
        args += ["--format", "markdown", "--prompt", _PROMPT]
        expected = format_brief_markdown(build_game_brief(_PROMPT))
    else:
        expected = render_command_guide()
    monkeypatch.setattr(sys, "argv", args)
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stdout)
        cli.main()
    assert raw.getvalue().decode("utf-8") == expected + "\n"
    assert not capsys.readouterr().err


class _UnreadableInput:
    def isatty(self):
        raise AssertionError("invalid output options must not examine stdin")


@pytest.mark.parametrize("format_flags", [[], ["--format", "json"]])
@pytest.mark.parametrize("input_flags", [["--stdin"], ["--prompt", "Synthetic idea"]])
def test_brief_utf8_rejects_json_before_input_or_planning(format_flags, input_flags, monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("invalid output option must not read prompt or build a brief")

    monkeypatch.setattr(sys, "stdin", _UnreadableInput())
    monkeypatch.setattr(cli, "read_brief_input", forbidden)
    monkeypatch.setattr(cli, "build_game_brief", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", *format_flags, *input_flags, "--utf8"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    output = capsys.readouterr()
    assert not output.out and output.err == "PixelForge brief: --utf8 requires --format markdown.\n"


@pytest.mark.parametrize("command", ["guide", "brief"])
@pytest.mark.parametrize("closed", [False, True])
def test_utf8_requires_existing_open_binary_stdout_before_rendering(command, closed, monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("unavailable stream must stop before rendering or reading prompt")

    stdout = TextIOWrapper(BytesIO(), encoding="ascii") if closed else StringIO()
    if closed:
        stdout.close()
    monkeypatch.setattr(sys, "stdin", _UnreadableInput())
    monkeypatch.setattr(cli, "render_command_guide", forbidden)
    monkeypatch.setattr(cli, "read_brief_input", forbidden)
    monkeypatch.setattr(cli, "build_game_brief", forbidden)
    args = ["pixelforge", command, "--lang", "tg", "--utf8"]
    if command == "brief":
        args += ["--format", "markdown", "--stdin"]
    monkeypatch.setattr(sys, "argv", args)
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stdout)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    assert capsys.readouterr().err == (
        f"PixelForge {command}: --utf8 requires an open binary stdout stream; "
        "omit --utf8 for the existing text stream.\n"
    )
    if not closed:
        assert not stdout.getvalue()


class _FailedBuffer:
    closed = False

    def __init__(self, mode):
        self.mode = mode

    def write(self, payload):
        assert isinstance(payload, bytes)
        if self.mode == "short":
            return len(payload) - 1
        if self.mode == "write":
            raise OSError("synthetic-private-sink-error")
        return len(payload)

    def flush(self):
        if self.mode == "flush":
            raise OSError("synthetic-private-flush-error")


@pytest.mark.parametrize("command", ["guide", "brief"])
@pytest.mark.parametrize("mode", ["short", "write", "flush"])
def test_failed_utf8_output_is_nonzero_and_redacted(command, mode, monkeypatch, capsys, offline):
    class Output:
        pass

    output = Output()
    output.buffer = _FailedBuffer(mode)
    args = ["pixelforge", command, "--lang", "tg", "--utf8"]
    description = "guide"
    if command == "brief":
        args += ["--format", "markdown", "--prompt", "synthetic-private-prompt"]
        description = "Markdown"
    monkeypatch.setattr(sys, "argv", args)
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", output)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert captured.err == f"PixelForge {command}: could not write the complete UTF-8 {description} to stdout.\n"
    assert "synthetic-private" not in captured.err and not list(offline.iterdir())


@pytest.mark.parametrize("payload", [b"", b"invalid-\xff", b"abc\x00def", b"x" * 65_537])
def test_utf8_does_not_change_existing_brief_stdin_validation(payload, monkeypatch, capsys, offline):
    outputs = []
    for extra in ([], ["--utf8"]):
        raw = BytesIO()
        stdout = TextIOWrapper(raw, encoding="ascii", write_through=True)
        stdin = TextIOWrapper(BytesIO(payload), encoding="ascii")
        monkeypatch.setattr(sys, "stdin", stdin)
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin", "--format", "markdown", "--lang", "tg", *extra])
        with monkeypatch.context() as terminal:
            terminal.setattr(sys, "stdout", stdout)
            with pytest.raises(SystemExit) as err:
                cli.main()
            assert err.value.code == 2
        captured = capsys.readouterr()
        assert not raw.getvalue() and captured.err
        outputs.append(captured.err)
    assert outputs[0] == outputs[1] and not list(offline.iterdir())
