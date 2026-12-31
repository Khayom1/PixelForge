"""Explicit animation planning based on Phaser's frame/timing model.

Reference: https://docs.phaser.io/phaser/concepts/animations
This is a no-model planning profile, not an animation generator or game test.
"""

import json
import sys

import pytest

from pixelforge.brief import build_game_brief
from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_sprite_animation_profile_is_explicit_localized_and_additive(
    tmp_path, monkeypatch, capsys, language
):
    request = "  Спрайти «Оғоз» — plan frame timing; animation state TBD.\n"
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("The offline profile must not read a project, create a workspace or run a model")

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

    for kind in ("new-game", "feature", "fix"):
        flags = (
            "--kind", kind, "--controls", "touch", "--layout", "portrait",
            "--genre", "puzzle", "--tile-size", "16", "--canvas-size", "192x320",
            "--palette-size", "16",
        )
        baseline = json.loads(run(*flags))
        assert "profile" not in baseline
        assert all(step["section"] != "sprite-animation" for step in baseline["design_steps"])
        draft = json.loads(run(*flags, "--profile", "sprite-animation"))
        assert draft["profile"] == "sprite-animation"
        assert draft["request"] == baseline["request"] == request
        assert draft["design_steps"][:-1] == baseline["design_steps"]
        assert draft["acceptance_checks"][:-2] == baseline["acceptance_checks"]
        assert {k: v for k, v in draft.items() if k not in {
            "profile", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        decision = brief_text(language, "profile.sprite-animation.decide")
        if kind != "new-game":
            decision += " " + brief_text(language, "profile.sprite-animation.existing")
        assert draft["design_steps"][-1] == {
            "section": "sprite-animation", "decide": decision,
        }
        assert draft["acceptance_checks"][-2:] == [
            brief_text(language, "profile.sprite-animation.frames_check"),
            brief_text(language, "profile.sprite-animation.timing_check"),
        ]
        md = run(*flags, "--profile", "sprite-animation", "--format", "markdown")
        assert (
            f"- **{brief_text(language, 'md.profile')}:** "
            f"{brief_text(language, 'profile.sprite-animation.label')}"
        ) in md
        assert f"- **{brief_text(language, 'section.sprite-animation')}:** {decision}" in md
        assert request in md
        assert all(f"- [ ] {check}" in md for check in draft["acceptance_checks"])
        if language != "en":
            assert decision != brief_text("en", "profile.sprite-animation.decide")
            assert all(a != b for a, b in zip(
                draft["acceptance_checks"][-2:],
                (brief_text("en", "profile.sprite-animation.frames_check"),
                 brief_text("en", "profile.sprite-animation.timing_check")),
                strict=True,
            ))
    assert not list(tmp_path.iterdir())


def test_sprite_animation_profile_requires_decisions_not_invented_defaults(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "Plan animation, values undecided.",
        "--profile", "sprite-animation",
    ])
    main()
    output = capsys.readouterr()
    draft = json.loads(output.out)
    decision = draft["design_steps"][-1]["decide"]
    for concept in (
        "frame width and height", "logical pixels", "tile and display",
        "sprite sheet or atlas", "frame identifiers", "animation FPS",
        "per-frame duration", "loop versus one-shot", "state transitions",
        "elapsed game time", "undecided",
    ):
        assert concept in decision
    for key in ("frame_width", "frame_height", "animation_fps", "loop"):
        assert key not in draft
    assert "frame order" in draft["acceptance_checks"][-2]
    assert "render rates" in draft["acceptance_checks"][-1]
    assert "one-shot" in draft["acceptance_checks"][-1]
    assert "sprite anchor and collision bounds stable across poses" in draft["acceptance_checks"][-2]
    assert "held input does not restart playback each update" in draft["acceptance_checks"][-1]
    assert "interrupted one-shots do not trigger completion effects" in draft["acceptance_checks"][-1]
    assert output.err == "" and not list(tmp_path.iterdir())


def test_unknown_design_profile_is_rejected_before_any_draft(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "Animation", "--profile", "unknown",
    ])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 2 and captured.out == ""
    assert "--profile" in captured.err
    assert not list(tmp_path.iterdir())


def test_unknown_programmatic_profile_is_rejected():
    with pytest.raises(ValueError, match="Unknown design profile"):
        build_game_brief("Animation", profile="unknown")
