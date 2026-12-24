"""Test the user-facing multilingual examples, without making model requests."""

import io
import json
import os
import re
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge.cli import main
from pixelforge.command_guide import render_command_guide

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "FIRST_STEPS.md"
LANGUAGES = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az", "zh", "hi", "ja")
CORPUS = json.loads(
    (ROOT / "tests" / "fixtures" / "prompt-acceptance-corpus.json").read_text(encoding="utf-8")
)
# Each independent installed surface has a strict fifteen-language
# expectation. An older revision, or an isolated sibling update, must
# explicitly select its known twelve-language registry.
EXPECTED_LANGUAGES = {}
for command in ("brief", "guide"):
    expected = os.environ.get(f"PIXELFORGE_FIRST_STEPS_EXPECT_{command.upper()}_LOCALES", "15")
    if expected not in {"12", "15"}:
        raise ValueError(f"Expected {command} locale count must be 12 (older baseline) or 15")
    EXPECTED_LANGUAGES[command] = LANGUAGES[:int(expected)]

PUZZLE = next(case for case in CORPUS["scenarios"] if case["id"] == "seed-route")
EXPECT_PREVIEW = os.environ.get("PIXELFORGE_FIRST_STEPS_EXPECT_PREVIEW", "1")
if EXPECT_PREVIEW not in {"0", "1"}:
    raise ValueError("Expected preview capability must be 0 (older baseline) or 1")
EXPECT_NEUTRAL = os.environ.get("PIXELFORGE_FIRST_STEPS_EXPECT_NEUTRAL", "1")
if EXPECT_NEUTRAL not in {"0", "1"}:
    raise ValueError("Expected neutral capability must be 0 (older baseline) or 1")


def localized_examples():
    doc = DOC.read_text(encoding="utf-8")
    language_part = doc.split("## Optional model steps", maxsplit=1)[0]
    sections = re.split(r"^## ([a-z]{2})\n", language_part, flags=re.MULTILINE)
    assert tuple(sections[1::2]) == LANGUAGES
    return doc, dict(zip(sections[1::2], sections[2::2]))


def brief_args(language):
    # Explicit human choices from the seed-route scenario, never a shell
    # command parsed or dispatched from Markdown.
    return [
        "brief", "--lang", language, "--stdin", "--kind", "new-game",
        "--controls", "touch", "--layout", "portrait", "--tile-size", "16",
        "--genre", "puzzle", "--canvas-size", "192x320", "--palette-size",
        "12", "--format", "markdown",
    ]


def neutral_args(language, *, markdown=True):
    flags = [
        "brief", "--lang", language, "--stdin", "--kind", "undecided",
        "--controls", "undecided",
    ]
    return [*flags, "--format", "markdown"] if markdown else flags


def require_expected_neutral_help(text):
    # Exact option lists, not an incidental occurrence of the word undecided
    # elsewhere in a description. An older baseline must be explicit.
    choices = text.replace(" ", "").replace("\n", "")
    suffix = ",undecided" if EXPECT_NEUTRAL == "1" else ""
    assert "{new-game,feature,fix" + suffix + "}" in choices
    assert "{keyboard,touch,both" + suffix + "}" in choices


def test_walkthrough_links_and_commands_match_the_existing_corpus():
    doc, sections = localized_examples()
    for language, section in sections.items():
        assert f"](#{language})" in doc.split("## Check installed features")[0]
        assert re.findall(r"```text\n([\s\S]*?)\n```", section) == [PUZZLE["prompts"][language]]
        commands = re.findall(r"```sh\n([\s\S]*?)\n```", section)
        assert len(commands) == 2
        assert commands[0] == "pixelforge " + " ".join(neutral_args(language)) + " < idea.txt"
        assert commands[1].splitlines() == [
            f"pixelforge guide --lang {language}",
            "pixelforge " + " ".join(brief_args(language)) + " < idea.txt",
        ]
        for marker in (
            "`plan --help`", "`--preview`", "`approved-review.txt`",
            "[A · B · C](#optional-model-steps)", "`idea.txt`",
            "`brief --help`", "`undecided`", "`feature`", "`both`",
        ):
            assert marker in section
    optional = doc.split("## Optional model steps", maxsplit=1)[1]
    assert re.findall(r"```sh\n([\s\S]*?)\n```", optional) == [
        "pixelforge plan --preview --stdin < idea.txt",
        "pixelforge plan --stdin < idea.txt",
        "pixelforge ask --read-only --workspace ./your-game --stdin < approved-review.txt",
    ]
    assert f"](docs/{DOC.name})" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"]({DOC.name})" in (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")

    for target in re.findall(r"\]\(([^)]+)\)", doc):
        path, _, fragment = target.partition("#")
        resolved = (DOC.parent / path).resolve() if path else DOC
        assert resolved.is_file(), target
        if fragment and resolved.suffix == ".md":
            headings = re.findall(
                r"^#+\s+(.+)$", resolved.read_text(encoding="utf-8"), re.MULTILINE
            )
            slugs = {
                re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                for heading in headings
            }
            assert fragment in slugs, target


@pytest.fixture
def offline_cli(monkeypatch, capsys, tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("The onboarding smoke must not contact a model or access a workspace")

    monkeypatch.chdir(tmp_path)
    for attribute in (
        "pixelforge.cli.Workspace", "pixelforge.cli.Settings.from_env",
        "pixelforge.cli.OpenAICompatibleProvider", "pixelforge.cli.build_registry",
    ):
        monkeypatch.setattr(attribute, forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def run(args, text=None, help_command=False, expect_rejection=False):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *args])
        if text is not None:
            monkeypatch.setattr(
                sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="ascii")
            )
        if help_command:
            with pytest.raises(SystemExit) as result:
                main()
            assert result.value.code == 0
        elif expect_rejection:
            with pytest.raises(SystemExit) as result:
                main()
            assert result.value.code == 2
        else:
            main()
        output = capsys.readouterr()
        assert not list(tmp_path.iterdir())
        return output

    return run


def test_documented_command_help_matches_explicit_preview_expectation(offline_cli):
    top = offline_cli(["--help"], help_command=True)
    assert top.err == ""
    for command in ("guide", "brief", "plan", "ask"):
        assert command in top.out
    for command in ("guide", "brief"):
        result = offline_cli([command, "--help"], help_command=True)
        assert result.err == ""
        choices = "{" + ",".join(EXPECTED_LANGUAGES[command]) + "}"
        assert choices in result.out.replace(" ", "").replace("\n", "")
    brief = offline_cli(["brief", "--help"], help_command=True)
    require_expected_neutral_help(brief.out)
    for flag in brief_args("en")[1:]:
        if flag.startswith("--"):
            assert flag in brief.out
    plan = offline_cli(["plan", "--help"], help_command=True)
    assert plan.err == "" and "--stdin" in plan.out
    # Older baselines must be explicitly marked; no silent feature detection.
    assert ("--preview" in plan.out) == (EXPECT_PREVIEW == "1")
    ask = offline_cli(["ask", "--help"], help_command=True)
    assert ask.err == ""
    assert all(flag in ask.out for flag in ("--read-only", "--workspace", "--stdin"))


@pytest.mark.parametrize("language", LANGUAGES)
def test_documented_offline_first_step_example(language, offline_cli):
    _, sections = localized_examples()
    prompt = re.search(r"```text\n([\s\S]*?)\n```", sections[language]).group(1)
    assert prompt == PUZZLE["prompts"][language]
    for command, flags in (
        ("guide", ["guide", "--lang", language]),
        ("brief", brief_args(language)),
    ):
        unsupported = language not in EXPECTED_LANGUAGES[command]
        result = offline_cli(
            flags, text=prompt if command == "brief" else None,
            expect_rejection=unsupported,
        )
        if unsupported:
            assert result.out == "" and "invalid choice" in result.err
        elif command == "guide":
            assert result.err == "" and result.out == render_command_guide(language) + "\n"
        else:
            assert result.err == ""
            assert f"```text\n{prompt}\n```" in result.out
            assert result.out.count("- [ ] ") == PUZZLE["check_count"] == 8
            assert "- [x]" not in result.out

    # The optional example is invoked only after actual installed help proves
    # the flag exists. The explicit expectation is what makes this a gate,
    # not a capability-dependent silent pass on a new revision.
    plan_help = offline_cli(["plan", "--help"], help_command=True)
    assert ("--preview" in plan_help.out) == (EXPECT_PREVIEW == "1")
    if EXPECT_PREVIEW == "1":
        preview = offline_cli(["plan", "--preview", "--stdin"], text=prompt)
        messages = json.loads(preview.out)
        assert [message["role"] for message in messages] == ["system", "user"]
        assert messages[1]["content"] == prompt
        assert "no provider contacted" in preview.err
        assert "not an AI-generated plan" in preview.err


@pytest.mark.parametrize("language", LANGUAGES)
def test_documented_optional_neutral_example_keeps_human_choices_open(language, offline_cli):
    _, sections = localized_examples()
    prompt = re.search(r"```text\n([\s\S]*?)\n```", sections[language]).group(1)
    assert prompt == PUZZLE["prompts"][language]
    help_result = offline_cli(["brief", "--help"], help_command=True)
    assert help_result.err == ""
    require_expected_neutral_help(help_result.out)
    # The guide instructs older installations not to invoke unknown options.
    # This explicit compatibility mode proves absence, not neutral support.
    if EXPECT_NEUTRAL == "0":
        return

    if language not in EXPECTED_LANGUAGES["brief"]:
        # Even an older registry must reject rather than silently fallback.
        rejected = offline_cli(neutral_args(language), text=prompt, expect_rejection=True)
        assert rejected.out == "" and "invalid choice" in rejected.err
        return
    markdown = offline_cli(neutral_args(language), text=prompt)
    assert markdown.err == ""
    assert f"```text\n{prompt}\n```" in markdown.out
    assert markdown.out.count("- [ ] ") == 3
    assert "- [x]" not in markdown.out

    # Omit the presentation format to check the same documented request's
    # canonical choices. Words about touch/grid/portrait in the ordinary
    # prompt do not cause offline inference of any optional fields.
    machine = offline_cli(neutral_args(language, markdown=False), text=prompt)
    assert machine.err == ""
    data = json.loads(machine.out)
    assert data["draft"] is True and data["request"] == prompt
    assert data["kind"] == data["controls"] == "undecided"
    assert data["defaults"] == []
    assert set(data) == {
        "draft", "request", "kind", "controls", "design_steps",
        "acceptance_checks", "defaults", "note",
    }
    assert [step["section"] for step in data["design_steps"]] == [
        "work-scope", "player-goal", "constraints", "input-choice",
    ]
    assert all(step["decide"].strip() for step in data["design_steps"])
    assert len(data["acceptance_checks"]) == 3
    assert all(f"- [ ] {check}" in markdown.out for check in data["acceptance_checks"])
