"""Explicit scene lifecycle planning inspired by Phaser's scene-based workflow.

Reference: https://www.phaser.io/oss/docs/phaser-editor/scene-editor/intro
The profile is an offline checklist, not scene or state generation.
"""

import json
import sys

import pytest

from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_scene_flow_profile_is_explicit_localized_and_additive(
    tmp_path, monkeypatch, capsys, language
):
    request = "  Саҳнаи «Боғ» — preserve current scene flow; state ownership TBD.\n"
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

    for kind in ("new-game", "feature", "fix"):
        flags = (
            "--kind", kind, "--controls", "both", "--layout", "portrait",
            "--genre", "puzzle", "--tile-size", "16", "--canvas-size", "192x320",
            "--palette-size", "16",
        )
        baseline = json.loads(run(*flags))
        assert "profile" not in baseline
        assert all(step["section"] != "scene-lifecycle" for step in baseline["design_steps"])
        d = json.loads(run(*flags, "--profile", "scene-flow"))
        assert d["profile"] == "scene-flow" and d["request"] == baseline["request"] == request
        assert d["design_steps"][:-1] == baseline["design_steps"]
        assert d["acceptance_checks"][:-2] == baseline["acceptance_checks"]
        assert {k: v for k, v in d.items() if k not in {
            "profile", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        sections = [step["section"] for step in d["design_steps"]]
        assert len(set(sections)) == len(sections)
        assert ("scene-flow" in sections) == (kind == "new-game")
        decision = brief_text(language, "profile.scene-flow.decide")
        if kind != "new-game":
            decision += " " + brief_text(language, "profile.scene-flow.existing")
        assert d["design_steps"][-1] == {"section": "scene-lifecycle", "decide": decision}
        assert d["acceptance_checks"][-2:] == [
            brief_text(language, "profile.scene-flow.transition_check"),
            brief_text(language, "profile.scene-flow.state_check"),
        ]
        md = run(*flags, "--profile", "scene-flow", "--format", "markdown")
        assert (
            f"- **{brief_text(language, 'md.profile')}:** "
            f"{brief_text(language, 'profile.scene-flow.label')}"
        ) in md
        assert f"- **{brief_text(language, 'section.scene-lifecycle')}:** {decision}" in md
        assert request in md
        assert all(f"- [ ] {check}" in md for check in d["acceptance_checks"])
        if language != "en":
            assert brief_text(language, "profile.scene-flow.decide") != brief_text(
                "en", "profile.scene-flow.decide",
            )
            assert all(a != b for a, b in zip(
                d["acceptance_checks"][-2:],
                (brief_text("en", "profile.scene-flow.transition_check"),
                 brief_text("en", "profile.scene-flow.state_check")),
                strict=True,
            ))
    assert not list(tmp_path.iterdir())


def test_scene_flow_profile_requires_choices_not_invented_scenes(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "Review scene lifecycle; states undecided.",
        "--profile", "scene-flow",
    ])
    main()
    captured = capsys.readouterr()
    d = json.loads(captured.out)
    decision = d["design_steps"][-1]["decide"]
    for concept in (
        "scene roles and keys", "menu, play, pause or result only if in scope",
        "entry and exit triggers", "state ownership", "input handlers",
        "round state resets", "session state persists", "pause and resume only if supported",
        "undecided scenes", "Confirm existing scene keys", "preserve unrelated",
    ):
        assert concept in decision
    for key in ("scene_keys", "initial_scene", "pause_scene", "state_ownership", "persistent_state"):
        assert key not in d
    assert "entry and exit" in d["acceptance_checks"][-2]
    assert "duplicate" in d["acceptance_checks"][-2]
    assert "restart" in d["acceptance_checks"][-1]
    assert "persists" in d["acceptance_checks"][-1]
    assert captured.err == "" and not list(tmp_path.iterdir())
