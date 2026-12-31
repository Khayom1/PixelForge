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
    guide = guide.split("## Plan a pause overlay without changing unrelated state")[0]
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


def test_pause_overlay_recipe_preserves_scope_and_is_offline(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/TIMING_PLANNING.md").read_text(encoding="utf-8")
    section = guide.split("## Plan a pause overlay without changing unrelated state")[1].split(
        "## Plan rhythm-game timing"
    )[0]
    commands = [shlex.split(line) for line in section.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4
    assert section.count("- [ ]") == 4 and "- [x]" not in section
    assert "without also moving the player" in section and "only this round resets" in section

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline recipe must not use a workspace or provider")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for brief, preview in zip(commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1]
        assert brief[brief.index("--kind") + 1] == "feature"
        assert brief[brief.index("--controls") + 1] == "both"
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        result = capsys.readouterr()
        assert brief[-1] in result.out and "- [ ]" in result.out
        assert "- [x]" not in result.out and not result.err
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        result = capsys.readouterr()
        assert json.loads(result.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in result.err
        assert not list(tmp_path.iterdir())

def test_rhythm_timing_recipe_preserves_explicit_rules_and_is_offline(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/TIMING_PLANNING.md").read_text(encoding="utf-8")
    section = guide.split("## Plan rhythm-game timing")[1].split("## Plan a resident's daily routine")[0]
    commands = [shlex.split(line) for line in section.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4
    assert section.count("- [ ]") == 4 and "- [x]" not in section
    assert "input timestamp" in section and "calibration" in section

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline recipe must not use a workspace, audio file, or provider")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for locale, brief, preview in zip(("en", "tg"), commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1] and "Space" in brief[-1]
        assert brief[brief.index("--kind") + 1] == "fix"
        assert brief[brief.index("--controls") + 1] == "keyboard"
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == "tg"
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        result = capsys.readouterr()
        assert brief[-1] in result.out and "- [ ]" in result.out
        assert "- [x]" not in result.out and not result.err
        assert preview[1:3] == ["plan", "--preview"]
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        result = capsys.readouterr()
        assert json.loads(result.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in result.err
        assert not list(tmp_path.iterdir())


def test_resident_routine_recipe_preserves_time_and_location_offline(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/TIMING_PLANNING.md").read_text(encoding="utf-8")
    section = guide.split("## Plan a resident's daily routine")[1].split("## Plan stable sprite animation transitions")[0]
    commands = [shlex.split(line) for line in section.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4
    assert section.count("- [ ]") == 4 and "- [x]" not in section
    assert "actual\nlocation" in section and "offscreen policy" in section

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline planning must not inspect a workspace or contact a provider")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for locale, brief, preview in zip(("en", "tg"), commands[::2], commands[1::2]):
        assert brief[-1] == preview[-1] and "07:00" in brief[-1]
        assert brief[brief.index("--kind") + 1] == "feature"
        assert brief[brief.index("--controls") + 1] == "undecided"
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == "tg"
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        result = capsys.readouterr()
        assert brief[-1] in result.out and "- [ ]" in result.out
        assert "- [x]" not in result.out and not result.err
        assert preview[1:3] == ["plan", "--preview"]
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        result = capsys.readouterr()
        assert json.loads(result.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in result.err
        assert not list(tmp_path.iterdir())


def test_sprite_transition_recipe_is_offline_and_preserves_scope(monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/TIMING_PLANNING.md").read_text(encoding="utf-8")
    section = guide.split("## Plan stable sprite animation transitions")[1]
    commands = [shlex.split(line) for line in section.splitlines() if line.startswith("pixelforge ")]
    assert len(commands) == 4
    assert section.count("- [ ]") == 4 and "- [x]" not in section
    assert "same foot anchor" in section and "does not mark it" in section
    assert "contact" in section and "verifies an animation" in section

    def forbidden(*_args, **_kwargs):
        raise AssertionError("Offline animation planning must not use a provider or inspect a workspace")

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
        assert brief[brief.index("--profile") + 1] == "scene-flow"
        assert brief[brief.index("--kind") + 1] == "fix"
        if locale == "tg":
            assert brief[brief.index("--lang") + 1] == "tg"
        monkeypatch.setattr(sys, "argv", brief)
        cli.main()
        result = capsys.readouterr()
        assert brief[-1] in result.out and "- [ ]" in result.out and "- [x]" not in result.out
        assert not result.err
        monkeypatch.setattr(sys, "argv", preview)
        cli.main()
        result = capsys.readouterr()
        assert json.loads(result.out)[1] == {"role": "user", "content": preview[-1]}
        assert "no provider contacted" in result.err
        assert not list(tmp_path.iterdir())
