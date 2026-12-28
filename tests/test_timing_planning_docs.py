"""Run the documented timing-planning examples with every provider path forbidden."""

import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_timing_planning_examples_are_offline_and_literal(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/TIMING_PLANNING.md").read_text(encoding="utf-8")
    workflow = (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")
    assert "(TIMING_PLANNING.md)" in workflow
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(docs/TIMING_PLANNING.md)" in readme
    assert "(docs/SAVE_PLANNING.md)" in readme
    commands = [shlex.split(line) for line in guide.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 6
    assert guide.count("- [ ]") == 4 and "- [x]" not in guide

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Timing planning must not contact a provider or inspect a workspace")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for locale, brief, preview in zip(("en", "tg", "ru"), commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1]
        assert "90" in brief[-1] and "120" in brief[-1] and "60" in brief[-1]
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        assert preview[1:3] == ["plan", "--preview"]
        if locale != "en":
            assert brief[brief.index("--lang") + 1] == locale
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        output = capsys.readouterr()
        assert brief[-1] in output.out and "- [ ]" in output.out and "- [x]" not in output.out
        assert not output.err
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        output = capsys.readouterr()
        assert json.loads(output.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in output.err
        assert list(tmp_path.iterdir()) == []
