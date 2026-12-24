"""Keep the English README accurate while preserving localized examples in the guide."""

import io
import json
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.planning import PLAN_SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
WORKFLOW = ROOT / "docs" / "AGENT_WORKFLOW.md"
PLAN = (
    "Plan a small Android pixel-art puzzle: tap tiles to guide a seed to its pot. "
    "Leave the number of levels and colors undecided."
)
NEUTRAL = "Make a small pixel-art puzzle about guiding a seed to its pot."
EXPLICIT = (
    "Plan a small portrait pixel-art puzzle in which the player taps tiles to guide a seed to its pot."
)
LOCALIZED = (
    ("tg", "Бозии хурди ҷамъ кардани ситораҳо.",
     ["--kind", "new-game", "--controls", "touch"], 3),
    ("ja", "小さな庭のピクセルパズルを作る。",
     ["--kind", "undecided", "--controls", "undecided"], 3),
    ("it", "Pianifica un piccolo rompicapo in pixel art: porta il seme al vaso.",
     ["--kind", "new-game", "--controls", "touch", "--layout", "portrait",
      "--tile-size", "16", "--genre", "puzzle", "--canvas-size", "192x320",
      "--palette-size", "12"], 8),
)


def test_root_readme_has_english_examples_and_links_to_localized_docs():
    readme = README.read_text(encoding="utf-8")
    assert readme.isascii()
    assert "specialized in 2D pixel-art game development" in readme
    assert "docs/FIRST_STEPS.md" in readme and "docs/AGENT_WORKFLOW.md" in readme
    assert "### 2. Connect a model when you need AI assistance" in readme
    assert f'pixelforge plan --preview --prompt "{PLAN}"' in readme
    assert f'pixelforge plan --prompt "{PLAN}"' in readme
    assert "Provider\ncharges may apply" in readme
    assert "not an operating-system sandbox" in readme
    assert "15 localized output languages" in readme


@pytest.fixture
def guarded_cli(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)

    def forbidden(*_args, **_kwargs):
        pytest.fail("README documentation fixtures must not use project tools or a real model")

    for name in ("Workspace", "AgentRuntime", "build_registry", "build_review_registry",
                 "verify_project"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *args])
        cli.main()
        output = capsys.readouterr()
        assert not list(tmp_path.iterdir())
        return output

    return run, forbidden


def test_readme_offline_briefs_and_preview_are_valid_and_unchecked(guarded_cli, monkeypatch):
    run, forbidden = guarded_cli
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    readme = README.read_text(encoding="utf-8")
    examples = [
        (["--kind", "undecided", "--controls", "undecided"], NEUTRAL, 3),
        (["--kind", "new-game", "--controls", "touch", "--genre", "puzzle",
          "--layout", "portrait", "--tile-size", "16", "--canvas-size", "192x320",
          "--palette-size", "12"], EXPLICIT, 8),
    ]
    for flags, prompt, count in examples:
        command = "pixelforge brief " + " ".join(flags) + f' --format markdown --prompt "{prompt}"'
        assert command in readme
        out = run("brief", *flags, "--format", "markdown", "--prompt", prompt)
        assert not out.err and prompt in out.out
        assert out.out.count("- [ ] ") == count and "- [x]" not in out.out
    preview = run("plan", "--preview", "--prompt", PLAN)
    assert "no provider contacted" in preview.err
    assert json.loads(preview.out) == [
        {"role": "system", "content": PLAN_SYSTEM_PROMPT}, {"role": "user", "content": PLAN},
    ]


@pytest.mark.parametrize(("language", "prompt", "flags", "count"), LOCALIZED)
def test_moved_localized_examples_remain_documented_and_work(
    language, prompt, flags, count, guarded_cli, monkeypatch,
):
    run, forbidden = guarded_cli
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    docs = WORKFLOW.read_text(encoding="utf-8")
    command = f"pixelforge brief --lang {language} " + " ".join(flags)
    command += f' --format markdown --prompt "{prompt}"'
    assert command in docs
    markdown = run("brief", "--lang", language, *flags, "--format", "markdown", "--prompt", prompt)
    assert not markdown.err and prompt in markdown.out
    assert markdown.out.count("- [ ] ") == count and "- [x]" not in markdown.out
    draft = json.loads(run("brief", "--lang", language, *flags, "--prompt", prompt).out)
    assert draft["request"] == prompt and draft["draft"] is True
    assert draft["kind"] == flags[1] and draft["controls"] == flags[3]
    assert not draft["defaults"] and len(draft["acceptance_checks"]) == count


def test_readme_english_plan_matches_preview_using_only_scripted_transport(
    guarded_cli, monkeypatch,
):
    run, forbidden = guarded_cli
    with monkeypatch.context() as guard:
        guard.setattr(cli.Settings, "from_env", forbidden)
        guard.setattr(cli, "OpenAICompatibleProvider", forbidden)
        preview = run("plan", "--preview", "--prompt", PLAN)
        messages = json.loads(preview.out)
        assert "no provider contacted" in preview.err
    wire = []
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://readme-plan-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-readme-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    def scripted(request, *, timeout):
        assert request.full_url == "https://readme-plan-fixture.invalid/v1/chat/completions"
        assert timeout == 5 and not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload == {"model": "scripted-readme-model", "messages": messages}
        wire.append(payload)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted draft only."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    out = run("plan", "--prompt", PLAN)
    assert out.err == "" and "Scripted draft only." in out.out
    assert "no project inspected or changed, no checks run" in out.out
    assert len(wire) == 1
