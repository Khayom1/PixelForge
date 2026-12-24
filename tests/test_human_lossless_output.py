import json
import os
import sys
from io import BytesIO, StringIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.command_guide import GUIDE_LANGUAGES, render_command_guide
from pixelforge.config import check_model_setup
from pixelforge.config_text import render_config_text
from pixelforge.verify import verify_project
from pixelforge.verify_text import render_verify_text

_CASES = ("guide", "brief", "config-valid", "config-invalid", "verify-healthy", "verify-missing")
_SETTINGS = ("PIXELFORGE_BASE_URL", "PIXELFORGE_MODEL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS")
_PROMPT = "Нақшаи 2D / 中文 / हिंदी / 日本語"
_MESSAGES = {
    "guide": "PixelForge guide: use a UTF-8 terminal for this language.\n",
    "brief": "PixelForge brief: use UTF-8 output or --format json to preserve non-ASCII text.\n",
    "config": "PixelForge check-config: use a UTF-8 terminal or omit --lang for JSON.\n",
    "verify": "PixelForge verify: use a UTF-8 terminal or omit --lang for JSON.\n",
}


def _fixture(case, language, monkeypatch, tmp_path):
    for setting in _SETTINGS:
        monkeypatch.delenv(setting, raising=False)
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-not-read")
    argv = ["pixelforge"]
    code = 0
    if case == "guide":
        argv += ["guide", "--lang", language]
        expected = render_command_guide(language)
    elif case == "brief":
        argv += ["brief", "--lang", language, "--format", "markdown", "--prompt", _PROMPT]
        expected = format_brief_markdown(build_game_brief(_PROMPT, language=language), language=language)
    elif case.startswith("config"):
        if case == "config-valid":
            monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model-marker")
        else:
            monkeypatch.setenv("PIXELFORGE_TIMEOUT", "synthetic-invalid")
            code = 2
        argv += ["check-config", "--lang", language]
        result = check_model_setup()
        assert result["ok"] is (code == 0)
        expected = render_config_text(result, language)
    else:
        root = tmp_path / "synthetic-project"
        if case == "verify-healthy":
            root.mkdir()
            (root / "package.json").write_text(json.dumps({
                "name": "synthetic", "scripts": {"build": "synthetic-not-run"},
                "dependencies": {"phaser": "3.90.0"},
            }), encoding="utf-8")
            (root / "package-lock.json").write_text("{}", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src" / "main.js").write_text("// fixture\n", encoding="utf-8")
            (root / "index.html").write_text('<script type="module" src="./src/main.js"></script>', encoding="utf-8")
        else:
            code = 2
        argv += ["verify", "--workspace", str(root), "--lang", language]
        result = verify_project(root).as_dict()
        assert result["ok"] is (code == 0)
        expected = render_verify_text(result, language)
    return argv, expected + "\n", code


@pytest.mark.parametrize("errors", ["replace", "ignore", "backslashreplace"])
@pytest.mark.parametrize("case", _CASES)
@pytest.mark.parametrize("language", GUIDE_LANGUAGES)
def test_lossy_ascii_stream_refuses_unrepresentable_text_before_writing(
    language, case, errors, monkeypatch, tmp_path, capsys
):
    argv, expected, result_code = _fixture(case, language, monkeypatch, tmp_path)
    snapshot = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors=errors, write_through=True)
    calls = []
    original = os.getenv

    def allowed_setting(key, default=None):
        if key.startswith("PIXELFORGE_"):
            assert case.startswith("config") and key in _SETTINGS, "no new config reads"
            calls.append(key)
        return original(key, default)

    def forbidden(*a, **kw):
        raise AssertionError("human output must not initiate a provider or workspace")

    monkeypatch.setattr(os, "getenv", allowed_setting)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    for name in ("Workspace", "OpenAICompatibleProvider", "AgentRuntime", "build_registry", "build_review_registry"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(sys, "argv", argv)
    code = result_code if expected.isascii() else 2
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stdout)
        if code == 0:
            cli.main()
        else:
            with pytest.raises(SystemExit) as exit_:
                cli.main()
            assert exit_.value.code == code
        assert sys.stdout is stdout and stdout.encoding == "ascii" and stdout.errors == errors
    captured = capsys.readouterr()
    if expected.isascii():
        assert raw.getvalue() == expected.encode("ascii") and not captured.err
    else:
        assert raw.getvalue() == b"", "no partial or corrupted human output"
        assert captured.err == _MESSAGES[case.split("-")[0]]
    assert (len(calls) == 4 and set(calls) == set(_SETTINGS)) if case.startswith("config") else not calls
    assert {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == snapshot


@pytest.mark.parametrize("encoding,text", [
    ("cp1252", "Café € —"), ("utf-8", "Нақша 中文 हिंदी 日本語"), ("ascii", "Ordinary English"),
])
def test_representable_stream_keeps_native_bytes_and_encoding(encoding, text, monkeypatch):
    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding=encoding, errors="replace", write_through=True)
    monkeypatch.setattr(sys, "stdout", stdout)
    cli._print_lossless_human_output(text)
    assert stdout.encoding == encoding and stdout.errors == "replace"
    assert raw.getvalue() == (text + "\n").encode(encoding)


def test_unicode_text_stream_without_byte_encoding_still_works(monkeypatch):
    stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    cli._print_lossless_human_output(_PROMPT)
    assert stdout.getvalue() == _PROMPT + "\n"
