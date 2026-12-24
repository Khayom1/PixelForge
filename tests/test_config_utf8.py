import os
import sys
from io import BytesIO, StringIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.config import check_model_setup
from pixelforge.config_text import CONFIG_TEXT_LANGUAGES, render_config_text

_SETTINGS = ("PIXELFORGE_BASE_URL", "PIXELFORGE_MODEL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS")


def _setup(monkeypatch, valid):
    for setting in _SETTINGS:
        monkeypatch.delenv(setting, raising=False)
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-never-read-marker")
    if valid:
        monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model-marker")
        monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "99")
    else:
        monkeypatch.setenv("PIXELFORGE_MODEL", "")
        monkeypatch.setenv("PIXELFORGE_BASE_URL", "synthetic-invalid-url")
        monkeypatch.setenv("PIXELFORGE_TIMEOUT", "synthetic-invalid-timeout")
        monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "synthetic-invalid-steps")


@pytest.mark.parametrize("valid", [True, False])
@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_utf8_writes_exact_localized_bytes_to_existing_ascii_stdout(
    language, valid, monkeypatch, tmp_path, capsys
):
    _setup(monkeypatch, valid)
    monkeypatch.chdir(tmp_path)
    expected = check_model_setup()
    assert expected["ok"] is valid
    raw = BytesIO()
    terminal = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    reads = []
    original = os.getenv

    def read_known(key, default=None):
        if key.startswith("PIXELFORGE_"):
            assert key in _SETTINGS, "must not read credentials or new settings"
            reads.append(key)
        return original(key, default)

    def forbidden(*a, **kw):
        raise AssertionError("setup summary must not initialize models or workspace")

    monkeypatch.setattr(os, "getenv", read_known)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli, "AgentRuntime", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", language, "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", terminal)
        if valid:
            cli.main()
        else:
            with pytest.raises(SystemExit) as err:
                cli.main()
            assert err.value.code == 2
        # The caller still has precisely its original stream and encoding.
        assert sys.stdout is terminal and terminal.encoding == "ascii"
    assert raw.getvalue().decode("utf-8") == render_config_text(expected, language) + "\n"
    assert len(reads) == 4 and set(reads) == set(_SETTINGS)
    assert "synthetic-" not in raw.getvalue().decode("utf-8")
    assert capsys.readouterr().err == ""
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_old_ascii_localized_behavior_unchanged_without_explicit_flag(language, monkeypatch, capsys):
    _setup(monkeypatch, True)
    expected = render_config_text(check_model_setup(), language) + "\n"
    raw = BytesIO()
    terminal = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", language])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", terminal)
        if expected.isascii():
            cli.main()
        else:
            with pytest.raises(SystemExit) as err:
                cli.main()
            assert err.value.code == 2
    captured = capsys.readouterr()
    if expected.isascii():
        assert raw.getvalue() == expected.encode("ascii") and captured.err == ""
    else:
        assert not raw.getvalue()
        assert captured.err == "PixelForge check-config: use a UTF-8 terminal or omit --lang for JSON.\n"


def test_utf8_without_locale_stops_before_setup(monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("invalid option combination must not read config")

    monkeypatch.setattr(cli, "check_model_setup", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--utf8"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    result = capsys.readouterr()
    assert result.out == "" and result.err == "PixelForge check-config: --utf8 requires --lang.\n"


@pytest.mark.parametrize("closed", [False, True])
def test_utf8_without_open_binary_stream_stops_before_setup(closed, monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("unsupported stream must not read config")

    stream = TextIOWrapper(BytesIO(), encoding="ascii") if closed else StringIO()
    if closed:
        stream.close()
    monkeypatch.setattr(cli, "check_model_setup", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--language", "tg", "--utf8"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    assert capsys.readouterr().err == (
        "PixelForge check-config: --utf8 requires an open binary stdout stream; "
        "omit --utf8 to use the existing text stream.\n"
    )
    if not closed:
        assert not stream.getvalue()


def test_utf8_short_write_cannot_claim_success(monkeypatch, capsys):
    _setup(monkeypatch, True)

    class ShortWriter:
        closed = False

        def write(self, payload):
            assert isinstance(payload, bytes)
            return len(payload) - 1

        def flush(self):
            raise AssertionError("incomplete output must not claim successful publication")

    class Output:
        buffer = ShortWriter()

    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", "en", "--utf8"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", Output())
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
    assert capsys.readouterr().err == "PixelForge error: Could not write the complete UTF-8 setup report.\n"
