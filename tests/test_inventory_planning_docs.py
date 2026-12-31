"""Check literal inventory planning examples through the offline CLI."""
import json
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("prompt", [
    ("In an existing pixel-art garden puzzle, collecting a seed with two simultaneous taps sometimes adds it twice. "
     "Plan an exactly-once inventory change. Preserve the existing inventory capacity and retry rules; leave unspecified quantities open."),
    ("Дар муаммои пикселии боғ ду ламси ҳамзамон баъзан як тухмиро ду бор илова мекунад. "
     "Нақшаи ислоҳеро пешниҳод кун ки танҳо як бор тағйир диҳад. Қоидаҳои мавҷудаи ҷой ва бозоғозиро нигоҳ дор."),
])
def test_inventory_preview_keeps_request_literal(prompt, monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/INVENTORY_PLANNING.md").read_text(encoding="utf-8")
    assert f'pixelforge plan --preview --prompt "{prompt}"' in guide
    assert guide.split("## Plan a replenishing resource", 1)[0].count("- [ ]") == 4
    assert "- [x]" not in guide
    assert "(docs/INVENTORY_PLANNING.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(INVENTORY_PLANNING.md)" in (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Preview must not access the model or a project.")

    monkeypatch.chdir(tmp_path)
    for name in ("Workspace", "OpenAICompatibleProvider"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--preview", "--prompt", prompt])
    cli.main()
    output = capsys.readouterr()
    messages = json.loads(output.out)
    assert len(messages) == 2
    assert messages[1] == {"role": "user", "content": prompt}
    assert "no provider contacted" in output.err
    assert not list(tmp_path.iterdir())

def test_replenishing_resource_recipe_is_offline_literal_and_unchecked(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/INVENTORY_PLANNING.md").read_text(encoding="utf-8")
    recipe = guide.split("## Plan a replenishing resource with explicit time and capacity", 1)[1]
    recipe = recipe.split("## Plan an item combination", 1)[0]
    assert recipe.count("- [ ]") == 4 and "- [x]" not in recipe
    assert "not a working\nreplenishment system" in recipe
    assert "committed turn boundary" in recipe
    commands = [shlex.split(line) for line in recipe.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4

    def forbidden(*_args, **_kwargs):
        pytest.fail("Offline resource planning must not contact a model or inspect a project.")

    monkeypatch.chdir(tmp_path)
    for name in ("Workspace", "OpenAICompatibleProvider"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    for locale, brief, preview in zip(("en", "tg"), commands[::2], commands[1::2]):
        assert brief[1] == "brief" and preview[1:3] == ["plan", "--preview"]
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == "feature"
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == "tg"
        for number in ("2", "5", "1", "3"):
            assert number in brief[-1]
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
        assert not list(tmp_path.iterdir())

def test_item_combination_recipe_is_offline_literal_and_unchecked(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/INVENTORY_PLANNING.md").read_text(encoding="utf-8")
    recipe = guide.split("## Plan an item combination", 1)[1].split("## Plan a cosmetic outfit swap", 1)[0]
    assert recipe.count("- [ ]") == 4 and "- [x]" not in recipe
    assert "no partial expenditure" in recipe
    assert "do not implement a recipe system" in recipe
    commands = [shlex.split(line) for line in recipe.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4

    def forbidden(*_args, **_kwargs):
        pytest.fail("Offline item combination planning must not contact a model or inspect a project.")

    monkeypatch.chdir(tmp_path)
    for name in ("Workspace", "OpenAICompatibleProvider"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    for locale, brief, preview in zip(("en", "tg"), commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == "feature"
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == "tg"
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
        assert not list(tmp_path.iterdir())
