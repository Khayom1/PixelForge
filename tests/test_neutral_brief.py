"""The explicit undecided values never infer choices from the prompt."""

import io
import json
import socket
import subprocess
import sys
import urllib.request

import pytest

from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main

PROMPT = "  Бозии «Боғ»: tap once\nKeep existing art?\n"
BASE_KEYS = {
    "draft", "request", "kind", "controls", "design_steps",
    "acceptance_checks", "defaults", "note",
}
NEUTRAL_SECTIONS = ["work-scope", "player-goal", "constraints", "input-choice"]


@pytest.fixture
def offline_cli(monkeypatch, capsys, tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("A neutral brief must not initialize settings, inspect projects or run code")

    monkeypatch.chdir(tmp_path)
    for attribute in (
        "pixelforge.cli.Workspace", "pixelforge.cli.Settings.from_env",
        "pixelforge.cli.OpenAICompatibleProvider", "pixelforge.cli.build_registry",
    ):
        monkeypatch.setattr(attribute, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def run(*args, prompt=PROMPT, via_stdin=False):
        if via_stdin:
            monkeypatch.setattr(
                sys, "stdin", io.TextIOWrapper(
                    io.BytesIO(b"\xef\xbb\xbf" + prompt.encode("utf-8")), encoding="ascii",
                ),
            )
            source = ["--stdin"]
        else:
            source = ["--prompt", prompt]
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", *args, *source])
        main()
        result = capsys.readouterr()
        assert result.err == "" and not list(tmp_path.iterdir())
        return result.out

    return run


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_both_undecided_preserve_request_and_show_localized_questions(language, offline_cli):
    flags = ["--lang", language, "--kind", "undecided", "--controls", "undecided"]
    raw = offline_cli(*flags)
    brief = json.loads(raw)
    assert set(brief) == BASE_KEYS
    assert brief["draft"] is True and brief["request"] == PROMPT
    assert brief["kind"] == brief["controls"] == "undecided"
    assert brief["defaults"] == []
    assert [step["section"] for step in brief["design_steps"]] == NEUTRAL_SECTIONS
    assert [step["decide"] for step in brief["design_steps"]] == [
        brief_text(language, f"step.undecided.{section}") for section in NEUTRAL_SECTIONS[:3]
    ] + [brief_text(language, "control.undecided.decide")]
    assert brief["acceptance_checks"] == [
        brief_text(language, "check.undecided.first"),
        brief_text(language, "check.undecided.second"),
        brief_text(language, "control.undecided.check"),
    ]
    assert all("?" in step["decide"] or "？" in step["decide"] for step in brief["design_steps"])
    if language != "en":
        assert brief["design_steps"] != json.loads(offline_cli(
            "--kind", "undecided", "--controls", "undecided",
        ))["design_steps"]
    assert offline_cli(*flags, via_stdin=True) == raw
    markdown = offline_cli(*flags, "--format", "markdown", via_stdin=True)
    assert f"```text\n{PROMPT}```" in markdown
    assert markdown.count("- [ ] ") == 3 and "- [x]" not in markdown
    assert brief_text(language, "label.kind.undecided") in markdown
    assert brief_text(language, "label.controls.undecided") in markdown
    assert brief_text(language, "md.defaults") not in markdown
    assert all(f"- [ ] {check}" in markdown for check in brief["acceptance_checks"])


@pytest.mark.parametrize(("flags", "kind", "controls", "defaults"), [
    ((), "feature", "both", ["default.kind", "default.controls"]),
    (("--kind", "undecided"), "undecided", "both", ["default.controls"]),
    (("--controls", "undecided"), "feature", "undecided", ["default.kind"]),
    (("--kind", "fix", "--controls", "undecided"), "fix", "undecided", []),
    (("--kind", "undecided", "--controls", "touch"), "undecided", "touch", []),
])
def test_choices_are_independent_and_omitted_flags_retain_defaults(
    offline_cli, flags, kind, controls, defaults,
):
    draft = json.loads(offline_cli(*flags))
    assert (draft["kind"], draft["controls"]) == (kind, controls)
    assert draft["defaults"] == [brief_text("en", key) for key in defaults]
    assert len(draft["acceptance_checks"]) == 3
    assert ("input-choice" in [step["section"] for step in draft["design_steps"]]) == (
        controls == "undecided"
    )


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
@pytest.mark.parametrize("profile", [
    "sprite-animation", "tilemap", "scene-flow", "input-accessibility", "camera-scaling",
])
def test_neutral_kind_preserves_explicit_options_and_conditions_existing_guidance(
    language, profile, offline_cli,
):
    draft = json.loads(offline_cli(
        "--lang", language, "--kind", "undecided", "--controls", "undecided",
        "--profile", profile, "--layout", "portrait", "--tile-size", "16",
        "--canvas-size", "320x180", "--palette-size", "12", "--genre", "puzzle",
    ))
    assert draft["kind"] == draft["controls"] == "undecided"
    assert draft["profile"] == profile
    assert draft["layout"] == "portrait" and draft["tile_size"] == 16
    assert draft["canvas_size"] == {"width": 320, "height": 180}
    assert draft["palette_size"] == 12 and draft["genre"] == "puzzle"
    assert len(draft["acceptance_checks"]) == 10
    assert draft["defaults"] == []
    steps = {step["section"]: step["decide"] for step in draft["design_steps"]}
    conditional = brief_text(language, "scope.existing_only")
    for section in ("tile-grid", "logical-canvas", "palette-budget",
                    "scene-lifecycle" if profile == "scene-flow" else profile):
        assert conditional in steps[section]
    assert len(steps) == len(draft["design_steps"])


def test_markdown_brief_displays_nonprinting_terminal_controls_without_executing_them(offline_cli):
    prompt = "Бозии пикселӣ\r\n\tFirst\rSecond\x1b[2J\x07\x7f\x9bLast"
    raw = offline_cli("--format", "json", prompt=prompt)
    assert json.loads(raw)["request"] == prompt
    markdown = offline_cli("--format", "markdown", prompt=prompt, via_stdin=True)
    assert "Бозии пикселӣ\n\tFirst\\u000dSecond\\u001b[2J\\u0007\\u007f\\u009bLast" in markdown
    assert not any(
        (ord(char) < 32 and char not in "\n\t") or 127 <= ord(char) <= 159
        for char in markdown
    )


@pytest.mark.parametrize("format_name", ["json", "markdown"])
@pytest.mark.parametrize("codepoint", [0xD800, 0xDCFF])
def test_inline_brief_rejects_invalid_utf8_with_fixed_guidance(
    offline_cli, capsys, format_name, codepoint,
):
    with pytest.raises(SystemExit) as error:
        offline_cli("--format", format_name, prompt="private marker" + chr(codepoint))
    assert error.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "PixelForge brief: Prompt is not valid UTF-8 text.\n"
    assert "private marker" not in output.err

@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_markdown_exposes_directional_formatting_controls_without_altering_request(language, offline_cli):
    # Normal Arabic, Hebrew and Tajik letters remain readable; only the explicit
    # bidi formatting controls are made visible inside the literal text fence.
    normal = "Боғ العربية שָׁלוֹם فارسی\u200cزبان 👩\u200d💻"
    controls = "".join(chr(value) for value in (0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)))
    prompt = normal + " " + controls + " `end`"
    flags = ["--lang", language, "--kind", "undecided", "--controls", "undecided"]
    data = json.loads(offline_cli(*flags, prompt=prompt))
    assert data["request"] == prompt
    markdown = offline_cli(*flags, "--format", "markdown", prompt=prompt)
    assert normal in markdown
    assert all(control not in markdown for control in controls)
    assert "".join(f"\\u{ord(control):04x}" for control in controls) in markdown
    assert "`end`" in markdown and "- [x]" not in markdown


@pytest.mark.parametrize("invalid_language", ["", "synthetic-private-language", None, [], {}, False, 1])
def test_direct_markdown_formatter_rejects_unknown_locale_before_reading_draft(invalid_language):
    from pixelforge.brief import build_game_brief, format_brief_markdown

    with pytest.raises(ValueError, match=r"^Unknown brief language\.$") as build_error:
        build_game_brief("Synthetic game brief", language=invalid_language)
    # A caller may provide a missing draft alongside an invalid locale.
    # The locale diagnostic must be deterministic and must not open it.
    valid_draft = build_game_brief("Synthetic game brief")
    for draft in (valid_draft, {}):
        with pytest.raises(ValueError, match=r"^Unknown brief language\.$") as format_error:
            format_brief_markdown(draft, language=invalid_language)
        assert str(format_error.value) == str(build_error.value)
        assert "synthetic-private" not in str(format_error.value)
