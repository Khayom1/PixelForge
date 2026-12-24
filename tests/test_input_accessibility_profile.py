"""Opt-in input and accessibility design planning, not implemented device support."""

import json
import sys

import pytest

from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_input_accessibility_profile_is_explicit_localized_and_additive(
    tmp_path, monkeypatch, capsys, language
):
    request = "  Тугмаи «Бозӣ» — preserve current controls; target size TBD.\n"
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("The offline profile must not inspect a project or run a model")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)

    def run(*flags):
        monkeypatch.setattr(sys, "argv", [
            "pixelforge", "brief", "--prompt", request, "--language", language, *flags,
        ])
        main()
        captured = capsys.readouterr()
        assert captured.err == ""
        return captured.out

    for kind, controls in zip(
        ("new-game", "feature", "fix"), ("keyboard", "touch", "both"), strict=True,
    ):
        flags = (
            "--kind", kind, "--controls", controls, "--layout", "portrait",
            "--genre", "puzzle", "--tile-size", "16", "--canvas-size", "192x320",
            "--palette-size", "16",
        )
        baseline = json.loads(run(*flags))
        assert "profile" not in baseline
        assert all(step["section"] != "input-accessibility" for step in baseline["design_steps"])
        d = json.loads(run(*flags, "--profile", "input-accessibility"))
        assert d["profile"] == "input-accessibility" and d["request"] == baseline["request"] == request
        assert d["design_steps"][:-1] == baseline["design_steps"]
        assert d["acceptance_checks"][:-2] == baseline["acceptance_checks"]
        assert {k: v for k, v in d.items() if k not in {
            "profile", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        sections = [step["section"] for step in d["design_steps"]]
        assert len(set(sections)) == len(sections)
        assert sections.count("input-accessibility") == 1
        assert d["controls"] == controls
        decision = brief_text(language, "profile.input-accessibility.decide")
        if kind != "new-game":
            decision += " " + brief_text(language, "profile.input-accessibility.existing")
        assert d["design_steps"][-1] == {"section": "input-accessibility", "decide": decision}
        assert d["acceptance_checks"][-2:] == [
            brief_text(language, "profile.input-accessibility.binding_check"),
            brief_text(language, "profile.input-accessibility.usability_check"),
        ]
        md = run(*flags, "--profile", "input-accessibility", "--format", "markdown")
        assert (
            f"- **{brief_text(language, 'md.profile')}:** "
            f"{brief_text(language, 'profile.input-accessibility.label')}"
        ) in md
        assert f"- **{brief_text(language, 'section.input-accessibility')}:** {decision}" in md
        assert request in md
        assert all(f"- [ ] {check}" in md for check in d["acceptance_checks"])
        if language != "en":
            assert brief_text(language, "profile.input-accessibility.decide") != brief_text(
                "en", "profile.input-accessibility.decide",
            )
            assert all(a != b for a, b in zip(
                d["acceptance_checks"][-2:],
                (brief_text("en", "profile.input-accessibility.binding_check"),
                 brief_text("en", "profile.input-accessibility.usability_check")),
                strict=True,
            ))
    assert not list(tmp_path.iterdir())


def test_input_profile_requires_explicit_scope_not_invented_device_support(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "A focused button input fix; bindings undecided.",
        "--controls", "keyboard", "--profile", "input-accessibility",
    ])
    main()
    captured = capsys.readouterr()
    d = json.loads(captured.out)
    decision = d["design_steps"][-1]["decide"]
    for concept in (
        "selected input modes", "gamepad only if explicitly requested",
        "action bindings", "binding conflicts", "one-shot presses", "held actions",
        "simultaneous actions", "release", "cancellation", "focus loss", "resume",
        "touch target sizes", "spacing if touch is in scope", "readable labels", "visible focus",
        "not color alone", "Leave undecided values open", "Confirm existing bindings",
        "preserve unrelated",
    ):
        assert concept in decision
    for key in ("input_bindings", "touch_target_size", "gamepad", "device_support"):
        assert key not in d
    assert d["controls"] == "keyboard"
    assert "duplicate" in d["acceptance_checks"][-2]
    assert "stuck" in d["acceptance_checks"][-2]
    assert "smallest intended viewport" in d["acceptance_checks"][-1]
    assert "clipped" in d["acceptance_checks"][-1]
    assert captured.err == "" and not list(tmp_path.iterdir())


def test_profile_does_not_add_gamepad_as_a_control_mode(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "Plan an approved gamepad input.",
        "--profile", "input-accessibility", "--controls", "gamepad",
    ])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "invalid choice" in captured.err
    assert not list(tmp_path.iterdir())
