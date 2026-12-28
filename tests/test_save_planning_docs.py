"""The save-planning workflow uses real offline command entry points only."""

import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_save_planning_examples_preserve_the_request_without_provider(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/SAVE_PLANNING.md").read_text(encoding="utf-8")
    workflow = (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
    assert "(SAVE_PLANNING.md)" in workflow
    commands = [shlex.split(line) for line in guide.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 2
    assert commands[0][1:3] == ["brief", "--kind"]
    assert commands[1][1:3] == ["plan", "--preview"]
    prompt = commands[0][-1]
    assert prompt == commands[1][-1] and "Preserve the existing save format" in prompt
    assert guide.count("- [ ]") == 4 and "- [x]" not in guide

    def forbidden(*_args, **_kwargs):
        raise AssertionError("The save planning examples must remain offline and workspace-free")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(sys, "argv", commands[0])
    cli.main()
    out = capsys.readouterr()
    assert prompt in out.out and "- [x]" not in out.out and not out.err
    monkeypatch.setattr(sys, "argv", commands[1])
    cli.main()
    preview = capsys.readouterr()
    messages = json.loads(preview.out)
    assert messages[1] == {"role": "user", "content": prompt}
    assert "no provider contacted" in preview.err
    assert list(tmp_path.iterdir()) == []
