"""The explicit tilemap profile is a planning checklist, not a map importer.

Phaser's editor documentation distinguishes tilemaps, sprite sheets and objects:
https://docs.phaser.io/phaser-editor/scene-editor/working-with-spritesheets
No game, assets, arbitrary code, or model is used in these tests.
"""

import json
import sys

import pytest

from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_tilemap_profile_is_explicit_localized_and_additive(
    tmp_path, monkeypatch, capsys, language
):
    request = "  Харитаи «Боғ» — keep current tilemap layout; map size TBD.\n"
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("A planning profile must not read a project, create a workspace or run a model")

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
            "--kind", kind, "--controls", "both", "--layout", "portrait", "--genre", "top-down",
            "--tile-size", "16", "--canvas-size", "192x300", "--palette-size", "16",
        )
        baseline = json.loads(run(*flags))
        assert "profile" not in baseline
        assert all(step["section"] != "tilemap" for step in baseline["design_steps"])
        d = json.loads(run(*flags, "--profile", "tilemap"))
        assert d["profile"] == "tilemap" and d["request"] == baseline["request"] == request
        assert d["tile_size"] == 16 and d["canvas_size"] == {"width": 192, "height": 300}
        assert d["design_steps"][:-1] == baseline["design_steps"]
        assert d["acceptance_checks"][:-2] == baseline["acceptance_checks"]
        assert {k: v for k, v in d.items() if k not in {
            "profile", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        decision = brief_text(language, "profile.tilemap.decide")
        if kind != "new-game":
            decision += " " + brief_text(language, "profile.tilemap.existing")
        assert d["design_steps"][-1] == {"section": "tilemap", "decide": decision}
        assert d["acceptance_checks"][-2:] == [
            brief_text(language, "profile.tilemap.grid_check"),
            brief_text(language, "profile.tilemap.collision_check"),
        ]
        md = run(*flags, "--profile", "tilemap", "--format", "markdown")
        assert (
            f"- **{brief_text(language, 'md.profile')}:** "
            f"{brief_text(language, 'profile.tilemap.label')}"
        ) in md
        assert f"- **{brief_text(language, 'section.tilemap')}:** {decision}" in md
        assert request in md
        assert all(f"- [ ] {check}" in md for check in d["acceptance_checks"])
        if language != "en":
            assert brief_text(language, "profile.tilemap.decide") != brief_text(
                "en", "profile.tilemap.decide",
            )
            assert all(a != b for a, b in zip(
                d["acceptance_checks"][-2:],
                (brief_text("en", "profile.tilemap.grid_check"),
                 brief_text("en", "profile.tilemap.collision_check")),
                strict=True,
            ))
    assert not list(tmp_path.iterdir())


def test_tilemap_profile_leaves_unspecified_grid_and_rules_open(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--prompt", "Plan a tilemap; grid dimensions undecided.",
        "--profile", "tilemap",
    ])
    main()
    captured = capsys.readouterr()
    draft = json.loads(captured.out)
    decision = draft["design_steps"][-1]["decide"]
    for concept in (
        "logical tile width and height", "grid origin", "map bounds",
        "tileset and tile IDs", "layer roles and draw order", "walkable and blocked",
        "If an import is in scope", "undecided values",
        "Confirm the existing map format", "preserve unrelated",
    ):
        assert concept in decision
    for key in ("tile_size", "map_width", "map_height", "grid_origin", "collision_layers"):
        assert key not in draft
    assert "tile edges" in draft["acceptance_checks"][-2]
    assert "import alignment" in draft["acceptance_checks"][-2]
    assert "blocked" in draft["acceptance_checks"][-1]
    assert "boundary" in draft["acceptance_checks"][-1]
    assert captured.err == "" and not list(tmp_path.iterdir())
