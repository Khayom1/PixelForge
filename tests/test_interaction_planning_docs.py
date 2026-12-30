"""Verify documented interaction planning examples without a model or project."""

import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_interaction_examples_are_literal_offline_and_unchecked(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/INTERACTION_PLANNING.md").read_text(encoding="utf-8")
    workflow = (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
    assert "(INTERACTION_PLANNING.md)" in workflow
    assert "(docs/INTERACTION_PLANNING.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert guide.count("- [ ]") == 25 and "- [x]" not in guide
    commands = [shlex.split(line) for line in guide.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 24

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
    assert "Plan a benign character route" in guide
    assert "instead of retrying\nindefinitely" in guide
    assert "not a running pathfinding implementation" in guide
    assert "A read-only marker does not move the" in guide
    assert "Undiscovered areas remain hidden" in guide
    assert "not a generated minimap or verified" in guide
    assert "One of two occupants leaving keeps it open" in guide
    assert "held action or duplicate event" in guide
    assert "not a generated mechanism or actual gameplay" in guide
    assert "invalid arrival leaves the current scene and progress intact" in guide
    assert "not an implemented scene transition or runtime" in guide
    assert "blocked crate destination preserves both cells and objective progress" in guide
    assert "not an implemented crate puzzle" in guide
    for (locale,kind), brief, preview in zip(
        (("en","fix"), ("tg","fix"), ("en","feature"), ("tg","feature"),
         ("en","feature"), ("tg","feature"), ("en","feature"), ("tg","feature"),
         ("en","feature"), ("tg","feature"), ("en","feature"), ("tg","feature")),
        commands[::2], commands[1::2],
    ):
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == kind
        assert brief[brief.index("--controls") + 1] == "both"
        assert brief[brief.index("--profile") + 1] == "scene-flow"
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
