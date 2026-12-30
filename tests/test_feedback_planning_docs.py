"""Verify documented feedback-planning examples without a model or project."""

import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_feedback_examples_are_literal_offline_and_unchecked(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/FEEDBACK_PLANNING.md").read_text(encoding="utf-8")
    workflow = (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
    assert "(FEEDBACK_PLANNING.md)" in workflow
    assert guide.count("- [ ]") == 52 and "- [x]" not in guide
    commands = [shlex.split(line) for line in guide.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 34

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline planning must not inspect projects or contact providers")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    assert "Rebind an action without leaving it held" in guide
    assert "does not certify controller support" in guide
    assert "Keep gameplay understandable when sound is muted" in guide
    assert "creates no\naudio or music" in guide
    assert "Resize the viewport without resetting a game" in guide
    assert "viewport offset and scale" in guide
    assert "Resizing during play preserves the current round and progress" in guide
    assert "not measured rendering, device-compatibility or accessibility results" in guide
    for (locale, controls), brief, preview in zip(
        (
            ("en", "both"), ("tg", "both"), ("en", "keyboard"), ("tg", "keyboard"),
            ("en", "both"), ("tg", "both"), ("en", "touch"), ("tg", "touch"),
        ),
        commands[:16:2], commands[1:16:2],
    ):
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == "fix"
        assert brief[brief.index("--controls") + 1] == controls
        assert brief[brief.index("--profile") + 1] == "input-accessibility"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == locale
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        output = capsys.readouterr()
        assert brief[-1] in output.out and "- [ ]" in output.out and "- [x]" not in output.out
        assert not output.err
        assert preview[1:3] == ["plan", "--preview"]
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        output = capsys.readouterr()
        assert json.loads(output.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in output.err
        assert not list(tmp_path.iterdir())

    assert "Plan two players on one device" in guide
    assert "a completion event advances one level only" in guide
    assert "does not certify a controller" in guide
    assert "Change an optional assistance setting at a round boundary" in guide
    assert "current round unchanged" in guide
    assert "not a balance test" in guide
    assert "switching\n  back restores the default" in guide
    assert "timer duration and persistence remain open" in guide
    assert "only at the next round boundary" in commands[18][-1]
    assert "танҳо дар оғози даври нав" in commands[19][-1]
    assert "Plan a turn without spending it on invalid input" in guide
    assert "Selecting an\naction is different from committing it" in guide
    assert "additional turn" in guide
    assert "occupied tile or a cancelled choice" in commands[20][-1]
    assert "Ҳуҷайраи банд ё интихоби бекоршуда" in commands[21][-1]
    assert "Plan undo and redo of committed puzzle moves" in guide
    assert "blocked or cancelled input never enters history" in guide
    assert "clears the abandoned redo branch" in guide
    assert "empty history leaves game state unchanged" in guide
    assert "Other levels' scores and saved progress stay unchanged" in guide
    assert "The offline preview neither implements undo/redo nor contacts a model" in guide
    assert "Record committed moves, not blocked or cancelled attempts" in commands[22][-1]
    assert "Танҳо ҳаракатҳои тасдиқшударо сабт кун" in commands[23][-1]
    assert "Plan grid movement independently of sprite interpolation" in guide
    assert "discrete logical coordinates" in guide
    assert "an extra move" in guide
    assert "one cell per valid tap in four directions only" in commands[24][-1]
    assert "Do not add diagonal movement" in commands[24][-1]
    assert "Ҳар ламси дуруст танҳо ба як ҳуҷайра" in commands[25][-1]
    assert "Ҳаракати диагоналӣ илова накун" in commands[25][-1]
    assert "Rapid input during animation follows the agreed input policy" in guide
    assert "not measured game behavior" in guide
    assert "Plan a level editor without changing the authored map during preview" in guide
    assert "separate temporary" in guide
    assert "temporary play state does not become authored data or saved progress" in guide
    assert "storage format and overwrite policy remain undecided" in guide
    assert "only the selected cell and layer once" in commands[26][-1]
    assert "Leaving preview restores the authored map with its edits" in commands[26][-1]
    assert "ҳуҷайра ва қабати интихобшударо як бор тағйир диҳад" in commands[27][-1]
    assert "харитаи таҳриршуда нигоҳ дошта шавад" in commands[27][-1]
    assert "no editor, project files or model calls" in guide
    assert "Plan drag-and-drop without committing a preview" in guide
    assert "A preview following a finger is not a move." in guide
    assert "the release event repeats" in guide
    assert "not executed tests" in guide
    assert "An invalid release or cancelled touch restores the original tile and move count." in commands[28][-1]
    assert "Гузоштани нодуруст ё бекор шудани ламс" in commands[29][-1]
    assert "Plan tile matches before accepting another move" in guide
    assert "Visual removal or falling tiles do not by themselves commit a second" in guide
    assert "without awarding the same score twice" in guide
    assert "dead-board recovery remain open" in guide
    assert "A swap without a match restores the original board and move count." in commands[30][-1]
    assert "Ҷойивазкунии нодуруст майдон ва шумораи ҳаракатҳоро барқарор кунад." in commands[31][-1]
    assert "Plan visual effects without changing puzzle state" in guide
    assert "not another move" in guide
    assert "effect does not change collision, input mapping or the game clock" in guide
    assert "not a rendered effect" in guide
    assert "Keep the existing reduced-motion option" in commands[32][-1]
    assert "Танзими мавҷудаи кам кардани ҳаракатро ҳифз кун" in commands[33][-1]
    for preview in commands[16:]:
        assert preview[1:4] == ["plan", "--preview", "--prompt"]
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        output = capsys.readouterr()
        messages = json.loads(output.out)
        assert len(messages) == 2
        assert messages[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in output.err
        assert not list(tmp_path.iterdir())
