import json
import os
import shlex
import sys

import pytest

from pixelforge import cli
from pixelforge.command_guide import render_command_guide

_OFFLINE = "Start offline (no model requests):"
_PROJECT = "Local project examples (init writes files; inspect and verify read the project):"
_MODEL = "Model-assisted examples (contact the configured provider; charges may apply):"
_SETTINGS = {"PIXELFORGE_MODEL", "PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS"}


def _examples():
    """Find copyable command lines in the three explicit help groups."""
    help_text = cli.build_parser().format_help()
    groups = {_OFFLINE: [], _PROJECT: [], _MODEL: []}
    active = None
    for line in help_text.splitlines():
        if line in groups:
            active = line
        elif line.startswith("  pixelforge "):
            assert active is not None, "each example needs an explicit effect category"
            groups[active].append(shlex.split(line))
    return help_text, groups


def test_root_help_distinguishes_local_learning_and_explicit_model_use(capsys):
    help_text, groups = _examples()
    assert help_text.index(_OFFLINE) < help_text.index(_PROJECT) < help_text.index(_MODEL)
    assert "compatibility depends on the endpoint and model" in help_text
    assert "any OpenAI-compatible API" not in help_text
    assert "guide --help lists language codes and names" in help_text
    assert "check-config reads local settings, not credentials" in help_text
    assert "ask may modify project files and save a trace" in help_text
    assert "--read-only" in help_text
    assert [row[1] for row in groups[_OFFLINE]] == ["guide", "guide", "brief", "plan", "check-config"]
    assert [row[1] for row in groups[_PROJECT]] == ["init", "inspect", "verify"]
    assert [row[1] for row in groups[_MODEL]] == ["plan", "ask", "diagnose"]
    parser = cli.build_parser()
    with pytest.raises(SystemExit) as help_exit:
        parser.parse_args(groups[_OFFLINE][0][1:])
    assert help_exit.value.code == 0
    names = " ".join(capsys.readouterr().out.split())
    assert "tg Tajik" in names and "ja Japanese" in names
    offline = [parser.parse_args(row[1:]) for row in groups[_OFFLINE][1:]]
    assert offline[0].language == "tg"
    assert offline[1].format == "markdown"
    assert offline[2].preview and offline[2].prompt
    assert offline[3].command == "check-config"
    # Parse only: no project writes/reads, agent or provider operations.
    local = [parser.parse_args(row[1:]) for row in groups[_PROJECT]]
    assert local[0].output == local[1].workspace == local[2].workspace
    model = [parser.parse_args(row[1:]) for row in groups[_MODEL]]
    assert not model[0].preview and model[1].workspace == local[0].output
    assert not model[1].read_only


@pytest.mark.parametrize("index", range(5))
def test_actual_offline_start_examples_need_no_model_or_project(index, monkeypatch, tmp_path, capsys):
    _, groups = _examples()
    argv = groups[_OFFLINE][index]
    monkeypatch.chdir(tmp_path)
    for key in _SETTINGS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-never-read")
    reads = []
    getenv = os.getenv

    def read_settings(key, default=None):
        if key.startswith("PIXELFORGE_"):
            assert argv[1] == "check-config" and key in _SETTINGS
            reads.append(key)
        return getenv(key, default)

    def forbidden(*args, **kwargs):
        raise AssertionError("offline help examples must not construct a model or project")

    monkeypatch.setattr(os, "getenv", read_settings)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    for name in ("Workspace", "OpenAICompatibleProvider", "AgentRuntime", "build_registry",
                 "build_review_registry", "generate_game_plan", "verify_project"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(sys, "argv", argv)
    if index == 0:
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 0
    else:
        cli.main()
    output = capsys.readouterr()
    assert output.out
    if index == 0:
        names = " ".join(output.out.split())
        assert "tg Tajik" in names and "ja Japanese" in names
    elif index == 1:
        assert output.out == render_command_guide("tg") + "\n"
    elif index == 2:
        assert "Plan a small pixel-art puzzle" in output.out
    elif index == 3:
        messages = json.loads(output.out)
        assert [message["role"] for message in messages] == ["system", "user"]
        assert messages[1]["content"] == "Plan a small pixel-art puzzle"
        assert "no provider contacted" in output.err
    else:
        assert json.loads(output.out)["ok"] is True
    if argv[1] == "check-config":
        assert len(reads) == 4 and set(reads) == _SETTINGS
    else:
        assert not reads
    assert "synthetic-never-read" not in output.out + output.err
    assert not list(tmp_path.iterdir())
