"""Opt-in camera framing/scaling design: no implementation or device claims."""

import io
import json
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge.brief import build_game_brief
from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main

PROMPT = "  Plan clear pixel-art framing for a garden puzzle. Боғ\nLeave zoom undecided.\n"


@pytest.fixture
def offline_cli(monkeypatch, capsys, tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Planning cannot access or execute a project or contact a model")

    monkeypatch.chdir(tmp_path)
    for name in (
        "pixelforge.cli.Workspace", "pixelforge.cli.Settings.from_env",
        "pixelforge.cli.OpenAICompatibleProvider", "pixelforge.cli.build_registry",
    ):
        monkeypatch.setattr(name, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def run(*args, prompt=PROMPT, via_stdin=False):
        if via_stdin:
            monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(
                io.BytesIO(b"\xef\xbb\xbf" + prompt.encode("utf-8")), encoding="ascii",
            ))
            source = ["--stdin"]
        else:
            source = ["--prompt", prompt]
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", *args, *source])
        main()
        result = capsys.readouterr()
        assert not result.err and not list(tmp_path.iterdir())
        return result.out

    return run


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_camera_profile_preserves_all_existing_explicit_choices(language, offline_cli):
    for kind in ("new-game", "feature", "fix", "undecided"):
        flags = [
            "--lang", language, "--kind", kind, "--controls", "undecided",
            "--layout", "portrait", "--canvas-size", "320x180", "--tile-size", "16",
            "--palette-size", "12", "--asset-source", "undecided", "--genre", "puzzle",
        ]
        baseline = json.loads(offline_cli(*flags))
        assert "profile" not in baseline
        raw = offline_cli(*flags, "--profile", "camera-scaling")
        assert raw == offline_cli(*flags, "--profile", "camera-scaling", via_stdin=True)
        draft = json.loads(raw)
        assert draft["profile"] == "camera-scaling" and draft["request"] == PROMPT
        assert {k: v for k, v in draft.items() if k not in {
            "profile", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        decision = brief_text(language, "profile.camera-scaling.decide")
        if kind == "undecided":
            decision += " " + brief_text(language, "scope.existing_only")
        if kind != "new-game":
            decision += " " + brief_text(language, "profile.camera-scaling.existing")
        expected_checks = [
            brief_text(language, "profile.camera-scaling.scale_check"),
            brief_text(language, "profile.camera-scaling.motion_check"),
        ]
        assert draft["design_steps"] == [
            *baseline["design_steps"], {"section": "camera-scaling", "decide": decision},
        ]
        assert draft["acceptance_checks"] == [*baseline["acceptance_checks"], *expected_checks]
        assert draft["defaults"] == []
        assert len(draft["acceptance_checks"]) == 11
        md = offline_cli(*flags, "--profile", "camera-scaling", "--format", "markdown",
                         via_stdin=True)
        label = brief_text(language, "profile.camera-scaling.label")
        assert f"- **{brief_text(language, 'md.profile')}:** {label}" in md
        assert PROMPT in md and md.count("- [ ] ") == 11 and "- [x]" not in md
        assert all(f"- [ ] {check}" in md for check in draft["acceptance_checks"])
        if language != "en":
            assert decision != brief_text("en", "profile.camera-scaling.decide")
            assert expected_checks != [
                brief_text("en", "profile.camera-scaling.scale_check"),
                brief_text("en", "profile.camera-scaling.motion_check"),
            ]


def test_camera_profile_leaves_dimensions_motion_and_zoom_open(offline_cli):
    draft = json.loads(offline_cli("--kind", "undecided", "--profile", "camera-scaling",
                                   "--controls", "undecided"))
    assert set(draft) == {
        "draft", "request", "kind", "controls", "design_steps",
        "acceptance_checks", "defaults", "note", "profile",
    }
    decision = draft["design_steps"][-1]["decide"]
    assert all(term in decision for term in (
        "logical viewport", "nearest-neighbor", "integer", "only if", "static",
        "zoom", "undecided", "If this is an existing game:",
    ))
    assert "pixel" in draft["acceptance_checks"][-2]
    assert "HUD" in draft["acceptance_checks"][-1]
    assert len(draft["acceptance_checks"]) == 5


def test_unknown_profile_still_rejected():
    with pytest.raises(ValueError, match="Unknown design profile"):
        build_game_brief("A small puzzle", profile="unrecognized-camera")


@pytest.mark.parametrize(("locale", "prompt", "file"), [
    ("en", "Plan crisp pixel-art camera framing and keep existing controls unchanged.", "README.md"),
    ("tg", "Намоиши равшани пикселӣ ва чорчӯбаи камераро ба нақша гир; идоракунии мавҷударо нигоҳ дор.",
     "docs/AGENT_WORKFLOW.md"),
])
def test_camera_profile_documented_example_is_offline(locale, prompt, file, offline_cli):
    text = (Path(__file__).resolve().parents[1] / file).read_text(encoding="utf-8")
    command = "pixelforge brief" if locale == "en" else "pixelforge brief --lang tg"
    assert (command + ' --kind feature --controls both --profile camera-scaling '
            + f'--format markdown --prompt "{prompt}"') in text
    if locale == "en":
        assert text.isascii()
    flags = ["--lang", locale, "--kind", "feature", "--controls", "both",
             "--profile", "camera-scaling"]
    out = offline_cli(*flags, "--format", "markdown", prompt=prompt)
    assert prompt in out and out.count("- [ ] ") == 5 and "- [x]" not in out
