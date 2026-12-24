import shlex
import subprocess
import sys
from io import BytesIO, TextIOWrapper
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.command_guide import GUIDE_LANGUAGES, render_command_guide

_TITLES = {
    "en": "local command guide",
    "tg": "роҳнамои маҳаллии фармонҳо",
    "ru": "локальный справочник команд",
    "uz": "mahalliy buyruqlar qo‘llanmasi",
    "tr": "yerel komut kılavuzu",
    "es": "guía local de comandos",
    "fr": "guide local des commandes",
    "de": "lokaler Befehlsleitfaden",
    "pt": "guia local de comandos",
    "it": "guida locale ai comandi",
    "id": "panduan perintah lokal",
    "az": "yerli əmrlər üzrə bələdçi",
    "zh": "本地命令指南",
    "hi": "स्थानीय कमांड मार्गदर्शिका",
    "ja": "ローカルコマンドガイド",
}


def test_guide_supports_its_explicit_languages():
    assert GUIDE_LANGUAGES == tuple(_TITLES)
    assert render_command_guide() == render_command_guide("en")


@pytest.mark.parametrize("language", GUIDE_LANGUAGES)
def test_guide_commands_stay_valid_and_deterministic(language, capsys):
    text = render_command_guide(language)
    separator = "-" if language == "en" else "—"
    assert text.startswith(f"PixelForge {separator} {_TITLES[language]}\n")
    assert text == render_command_guide(language)
    assert "stderr" in text and "JSON" in text and "--help" in text
    # Parse literal examples without executing any command.
    commands = [shlex.split(line) for line in text.splitlines() if line.startswith("  pixelforge ")]
    assert [args[1] for args in commands] == [
        "brief", "init", "inspect", "verify", "check-config", "ask", "ask", "diagnose", "brief",
    ]
    parser = cli.build_parser()
    parsed = [parser.parse_args(args[1:]) for args in commands[:-1]]
    assert parsed[0].language == (language if language in cli.BRIEF_LANGUAGES else "en")
    assert parsed[0].prompt == "A 2D garden puzzle"
    assert parsed[0].format == "markdown"
    assert parsed[1].output == "./my-game"
    assert parsed[2].workspace == parsed[3].workspace == "./my-game"
    assert parsed[3].language == parsed[4].language == language
    assert parsed[5].read_only and parsed[5].review_evidence
    assert not parsed[6].read_only and not parsed[6].review_evidence
    with pytest.raises(SystemExit) as help_exit:
        parser.parse_args(commands[-1][1:])
    assert help_exit.value.code == 0
    assert "--language" in capsys.readouterr().out


@pytest.mark.parametrize(("language", "fallback"), [
    ("it", "Questa versione di brief non supporta ancora l’italiano; l’esempio usa l’inglese."),
    ("id", "Versi brief ini belum mendukung bahasa Indonesia; contoh memakai bahasa Inggris."),
    ("az", "Bu brief versiyası hələ Azərbaycan dilini dəstəkləmir; nümunə ingiliscədir."),
    ("zh", "此版本的 brief 尚不支持简体中文；示例使用英语。"),
    ("hi", "brief का यह संस्करण अभी हिंदी का समर्थन नहीं करता; उदाहरण अंग्रेज़ी में है।"),
    ("ja", "このバージョンの brief はまだ日本語に対応していないため、例では英語を使用します。"),
])
def test_guide_brief_example_reflects_actual_locale_availability(language, fallback, monkeypatch):
    # The guide surface can be shipped independently of the brief locale catalog.
    # A supported-language list, not a project/model probe, determines the example.
    supported = tuple(code for code in cli.BRIEF_LANGUAGES if code != language)
    monkeypatch.setattr("pixelforge.command_guide.BRIEF_LANGUAGES", supported)
    limited = render_command_guide(language)
    assert 'pixelforge brief --prompt "A 2D garden puzzle" --lang en --format markdown' in limited
    assert fallback in limited
    monkeypatch.setattr("pixelforge.command_guide.BRIEF_LANGUAGES", (*supported, language))
    expanded = render_command_guide(language)
    assert fallback not in expanded
    assert expanded == limited.replace("--lang en --format markdown", f"--lang {language} --format markdown").replace(" " + fallback, "")


@pytest.mark.parametrize("language", GUIDE_LANGUAGES)
def test_guide_does_not_call_settings_workspace_or_model(language, monkeypatch, tmp_path, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("The guide must not run example commands or inspect settings/projects")

    monkeypatch.chdir(tmp_path)
    marker = tmp_path / "notes.txt"
    marker.write_text("local synthetic note", encoding="utf-8")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "not-a-number")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "not-a-number")
    monkeypatch.setenv("PIXELFORGE_MODEL", "")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "dummy-not-a-real-key")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "guide", "--lang", language])
    with monkeypatch.context() as guards:
        guards.setattr(cli.Settings, "from_env", forbidden)
        for name in ("Workspace", "check_model_setup", "OpenAICompatibleProvider", "AgentRuntime",
                     "build_registry", "build_review_registry", "verify_project", "build_game_brief"):
            guards.setattr(cli, name, forbidden)
        guards.setattr(subprocess, "Popen", forbidden)
        guards.setattr(Path, "read_text", forbidden)
        guards.setattr(Path, "write_text", forbidden)
        guards.setattr(Path, "mkdir", forbidden)
        guards.setattr(sys, "stdin", None)
        cli.main()
    result = capsys.readouterr()
    assert result.out == render_command_guide(language) + "\n"
    assert result.err == ""
    assert not any(value in result.out for value in (str(tmp_path), "dummy-not-a-real-key"))
    assert list(tmp_path.iterdir()) == [marker]
    assert marker.read_text("utf-8") == "local synthetic note"


@pytest.mark.parametrize("args", [["guide"], ["guide", "--language", "en"]])
def test_guide_defaults_to_english(args, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["pixelforge", *args])
    cli.main()
    assert capsys.readouterr().out == render_command_guide("en") + "\n"


@pytest.mark.parametrize("args", [["--lang", "invalid"], ["--workspace", "unused"], ["--lang"]])
def test_guide_rejects_invalid_options_before_model_or_workspace(args, monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("invalid guide arguments must not reach settings or workspace")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "guide", *args])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    assert not capsys.readouterr().out


def test_guide_fails_cleanly_on_ascii_terminal(monkeypatch, capsys):
    raw = BytesIO()
    stream = TextIOWrapper(raw, encoding="ascii", write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "guide", "--lang", "tg"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 2
    assert not raw.getvalue()
    assert capsys.readouterr().err == "PixelForge guide: use a UTF-8 terminal for this language.\n"
