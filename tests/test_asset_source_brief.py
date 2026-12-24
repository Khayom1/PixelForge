"""Opt-in provenance planning is not asset acquisition or a permission grant."""

import io
import json
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge.brief import build_game_brief
from pixelforge.brief_i18n import _CATALOGS, BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main

REQUEST = "  Plan pixel art for a garden puzzle. Боғ\nAsset choices are open.\n"
SOURCES = ("original", "authorized", "undecided")


@pytest.fixture
def offline_cli(monkeypatch, capsys, tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Asset-source planning must not access projects, models or execute anything.")

    monkeypatch.chdir(tmp_path)
    for name in (
        "pixelforge.cli.Workspace", "pixelforge.cli.Settings.from_env",
        "pixelforge.cli.OpenAICompatibleProvider", "pixelforge.cli.build_registry",
    ):
        monkeypatch.setattr(name, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def run(*args, via_stdin=False, prompt=REQUEST):
        if via_stdin:
            monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(
                io.BytesIO(b"\xef\xbb\xbf" + prompt.encode()), encoding="ascii",
            ))
            source = ["--stdin"]
        else:
            source = ["--prompt", prompt]
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", *args, *source])
        main()
        result = capsys.readouterr()
        assert not result.err and not list(tmp_path.iterdir())
        return result.out

    return run


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
@pytest.mark.parametrize("source", SOURCES)
def test_asset_source_is_explicit_localized_and_adds_one_unchecked_item(
    language, source, offline_cli,
):
    for kind in ("new-game", "feature", "fix", "undecided"):
        flags = ["--lang", language, "--kind", kind, "--controls", "undecided",
                 "--palette-size", "16", "--tile-size", "16", "--profile", "tilemap"]
        baseline = json.loads(offline_cli(*flags))
        assert "asset_source" not in baseline
        raw = offline_cli(*flags, "--asset-source", source)
        assert raw == offline_cli(*flags, "--asset-source", source, via_stdin=True)
        draft = json.loads(raw)
        assert draft["asset_source"] == source and draft["request"] == REQUEST
        assert {k: v for k, v in draft.items() if k not in {
            "asset_source", "design_steps", "acceptance_checks",
        }} == {k: v for k, v in baseline.items() if k not in {
            "design_steps", "acceptance_checks",
        }}
        added = [s for s in draft["design_steps"] if s["section"] == "asset-source"]
        decide = brief_text(language, f"asset.{source}.decide")
        if kind == "undecided":
            decide += " " + brief_text(language, "scope.existing_only")
        if kind != "new-game":
            decide += " " + brief_text(language, "asset.existing")
        assert added == [{"section": "asset-source", "decide": decide}]
        assert [s for s in draft["design_steps"] if s["section"] != "asset-source"] == (
            baseline["design_steps"]
        )
        check = brief_text(language, f"asset.{source}.check")
        checks = draft["acceptance_checks"].copy()
        checks.remove(check)
        assert checks == baseline["acceptance_checks"]
        assert len(draft["acceptance_checks"]) == len(baseline["acceptance_checks"]) + 1

        md = offline_cli(*flags, "--asset-source", source, "--format", "markdown",
                         via_stdin=True)
        label = brief_text(language, f"asset.{source}.label")
        assert f"**{brief_text(language, 'md.asset_source')}:** {label}" in md
        assert REQUEST in md and f"- [ ] {check}" in md
        assert "- [x]" not in md and md.count("- [ ] ") == len(draft["acceptance_checks"])
        assert all(f"- [ ] {item}" in md for item in baseline["acceptance_checks"])
        if language != "en":
            assert added[0]["decide"] != brief_text("en", f"asset.{source}.decide")
            assert check != brief_text("en", f"asset.{source}.check")


def test_omitted_source_does_not_infer_provenance_or_add_defaults(offline_cli):
    raw = offline_cli("--kind", "new-game", "--controls", "touch")
    draft = json.loads(raw)
    assert "asset_source" not in draft and "asset-source" not in {
        s["section"] for s in draft["design_steps"]
    }
    assert draft["defaults"] == [] and len(draft["acceptance_checks"]) == 3


def test_asset_source_rejects_unknown_values_before_draft(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "brief", "--asset-source", "download", "--prompt", "A garden puzzle",
    ])
    with pytest.raises(SystemExit) as error:
        main()
    result = capsys.readouterr()
    assert error.value.code == 2 and not result.out and "invalid choice" in result.err
    with pytest.raises(ValueError, match="Unknown asset source"):
        build_game_brief("A garden puzzle", asset_source="download")


def test_authorized_is_not_permission_or_license_certification():
    source = _CATALOGS["en"]
    assert "not proof" in source["asset.authorized.decide"]
    assert "permission" in source["asset.authorized.check"]
    assert "credits" in source["asset.authorized.check"]
    assert "unresolved" in source["asset.undecided.decide"]
    assert "provenance" in source["asset.original.check"]


@pytest.mark.parametrize(("locale", "prompt", "file"), [
    ("en", "Plan garden sprites using existing artwork only after checking its license.", "README.md"),
    ("tg", "Барои бозии боғ тасвирҳои мавҷударо танҳо баъди санҷиши иҷозатнома ба нақша гир.",
     "docs/AGENT_WORKFLOW.md"),
])
def test_documented_asset_source_example_is_offline(locale, prompt, file, offline_cli):
    text = (Path(__file__).resolve().parents[1] / file).read_text(encoding="utf-8")
    if locale == "en":
        command = "pixelforge brief --kind feature --controls both"
        assert text.isascii()
    else:
        command = "pixelforge brief --lang tg --kind feature --controls both"
    assert command + f' --asset-source authorized --format markdown --prompt "{prompt}"' in text
    flags = ["--lang", locale, "--kind", "feature", "--controls", "both",
             "--asset-source", "authorized"]
    out = offline_cli(*flags, "--format", "markdown", prompt=prompt)
    assert prompt in out and out.count("- [ ] ") == 4
    assert "- [x]" not in out and brief_text(locale, "asset.authorized.check") in out
    draft = json.loads(offline_cli(*flags, prompt=prompt))
    assert draft["asset_source"] == "authorized" and draft["request"] == prompt
    assert draft["defaults"] == []
