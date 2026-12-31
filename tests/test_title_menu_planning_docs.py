"""Run documented title-menu planning recipes without project or provider access."""
import json
import os
import shlex
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


def test_title_menu_recipe_preserves_save_rules_offline(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/SAVE_PLANNING.md").read_text(encoding="utf-8")
    recipe = guide.split("## Plan Continue and New Game separately", 1)[1]
    assert recipe.count("- [ ]") == 4 and "- [x]" not in recipe
    assert "not a working menu or a passed save test" in recipe
    assert "older previews may contain only general save/load advice" in recipe
    assert "require explicit confirmation" in recipe
    commands = [shlex.split(line) for line in recipe.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4

    def forbidden(*_args, **_kwargs):
        pytest.fail("Offline title-menu planning must not contact a provider or inspect a project")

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
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == locale
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        output = capsys.readouterr()
        assert brief[-1] in output.out and "- [ ]" in output.out and "- [x]" not in output.out
        assert not output.err
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        output = capsys.readouterr()
        messages = json.loads(output.out)
        assert messages[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in output.err
        support = "When title-menu Continue, New Game or save-slot selection is requested" in messages[0]["content"]
        if "PIXELFORGE_TITLE_MENU_DOCS_EXPECT" in os.environ:
            assert support == (os.environ["PIXELFORGE_TITLE_MENU_DOCS_EXPECT"] == "1")
        assert not list(tmp_path.iterdir())
