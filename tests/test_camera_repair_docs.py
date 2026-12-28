"""Run the camera-coordinate repair recipe as workspace-free offline commands."""

import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_camera_repair_recipe_is_literal_and_offline(tmp_path, monkeypatch, capsys):
    workflow = (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
    recipe = workflow.split("#### Repair touch selection after scrolling", 1)[1].split("## 2.", 1)[0]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/AGENT_WORKFLOW.md#repair-touch-selection-after-scrolling" in readme
    assert recipe.count("- [ ]") == 4 and "- [x]" not in recipe
    commands = [shlex.split(line) for line in recipe.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline planning must not contact providers or inspect workspace contents")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for locale, brief, preview in zip(("en", "tg"), commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == "fix"
        assert brief[brief.index("--controls") + 1] == "touch"
        assert brief[brief.index("--profile") + 1] == "camera-scaling"
        if locale != "en":
            assert brief[brief.index("--lang") + 1] == locale
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        output = capsys.readouterr()
        assert brief[-1] in output.out
        assert "- [ ]" in output.out and "- [x]" not in output.out
        assert not output.err
        assert preview[1:3] == ["plan", "--preview"]
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        output = capsys.readouterr()
        assert json.loads(output.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in output.err
        assert not list(tmp_path.iterdir())
