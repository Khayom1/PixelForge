"""Cross-surface planning documentation checks, without executing a model request."""

import inspect
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import pixelforge
from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.cli import build_parser
from pixelforge.planning import PLAN_PREVIEW_NOTICE, PLAN_SYSTEM_PROMPT, generate_game_plan
from pixelforge.provider import ModelReply, ProviderError

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "PLANNING_OUTPUTS.md"
LANGUAGES = (
    "en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az", "zh", "hi", "ja",
)
IDEA = "A 2D garden puzzle"
PREVIEW_ROW = f'pixelforge plan --preview --prompt "{IDEA}"'
MODEL_ROW = f'pixelforge plan --prompt "{IDEA}"'
EXPECT_ROWS = os.environ.get("PIXELFORGE_PLANNING_DOCS_EXPECT_GUIDE_ROWS", "1")
if EXPECT_ROWS not in {"0", "1"}:
    raise ValueError("Expected guide planning rows must be 0 (older) or 1")


def test_planning_output_guide_links_and_fixed_examples():
    doc = DOC.read_text("utf-8")
    line = f'--prompt "{IDEA}"'
    assert re.findall(r"```sh\n([\s\S]*?)\n```", doc) == [
        "pixelforge guide --lang tg",
        f"pixelforge brief --lang tg --format json {line}",
        (
            f"pixelforge brief --lang tg --format json --kind undecided --controls undecided {line}\n"
            f"pixelforge brief --lang tg --format markdown --kind undecided --controls undecided {line}"
        ),
        PREVIEW_ROW,
        "python -m pytest tests/test_planning_outputs_docs.py",
    ]
    assert "provider charges may apply" in doc
    assert "not the automatic next step" in doc
    assert "accidentally sending a model request" in doc
    assert "](PLANNING_OUTPUTS.md)" in (ROOT / "docs" / "FIRST_STEPS.md").read_text("utf-8")
    for path, _, fragment in (
        target.partition("#") for target in re.findall(r"\]\(([^)]+)\)", doc)
    ):
        target = DOC.parent / path
        assert target.is_file(), target
        if fragment and target.suffix == ".md":
            headings = re.findall(r"^#+\s+(.+)$", target.read_text("utf-8"), re.MULTILINE)
            slugs = {
                re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                for heading in headings
            }
            assert fragment in slugs, fragment


@pytest.fixture
def guarded_cli(tmp_path):
    work = tmp_path / "untouched project"
    work.mkdir()
    marker = work / "PRIVATE.md"
    marker.write_bytes(b"Private synthetic placeholder, not a planning input.\n")
    guard = tmp_path / "guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(
        """import os
import sys
root = os.environ["PF_PLANNING_DOCS_GUARD_ROOT"]
def audit(event, args):
    if event.startswith("socket.") or event == "subprocess.Popen":
        raise RuntimeError("Network or subprocess prohibited in planning docs fixture")
    if event in {"open", "os.listdir", "os.scandir"} and args:
        value = args[0]
        if isinstance(value, (str, bytes, os.PathLike)):
            path = os.path.abspath(os.fsdecode(value))
            if os.path.commonpath([root, path]) == root:
                raise RuntimeError("Private fixture access prohibited in planning docs fixture")
sys.addaudithook(audit)
getenv = os.getenv
def guarded_getenv(key, default=None):
    if key.startswith("PIXELFORGE_"):
        raise RuntimeError("Model settings access prohibited in planning docs fixture")
    return getenv(key, default)
os.getenv = guarded_getenv
""",
        encoding="utf-8",
    )
    launcher = os.environ.get("PIXELFORGE_PLANNING_DOCS_TEST_BIN")
    if launcher:
        assert Path(launcher).is_absolute() and Path(launcher).is_file()
        prefix = [launcher]
        pythonpath = str(guard)
    else:
        prefix = [sys.executable, "-c", "from pixelforge.cli import main; main()"]
        pythonpath = os.pathsep.join((str(guard), str(Path(pixelforge.__file__).resolve().parents[1])))
    env = {key: value for key, value in os.environ.items() if not key.startswith("PIXELFORGE_")}
    env.update(
        PYTHONPATH=pythonpath,
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONSAFEPATH="1",
        PYTHONIOENCODING="utf-8:strict",
        PF_PLANNING_DOCS_GUARD_ROOT=str(work.resolve()),
    )

    def run(args):
        # The only actual plan invocation permitted here is a local preview,
        # or parser help; never the model-assisted command from the guide.
        assert args[0] in {"guide", "brief", "plan"}
        assert args[0] != "plan" or "--preview" in args or args == ["plan", "--help"]
        result = subprocess.run(
            [*prefix, *args], cwd=work, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, timeout=15, check=False,
        )
        assert result.returncode == 0, result.stderr
        assert list(work.iterdir()) == [marker]
        assert marker.read_bytes() == b"Private synthetic placeholder, not a planning input.\n"
        assert marker.name.encode() not in result.stdout
        return result.stdout.decode("utf-8"), result.stderr.decode("utf-8")

    return run


def test_planning_examples_are_available_independently_of_the_guide_rows(guarded_cli):
    run = guarded_cli
    for command in ("guide", "brief", "plan"):
        help_text, stderr = run([command, "--help"])
        assert stderr == ""
        if command == "plan":
            assert "--preview" in help_text and "--prompt" in help_text
        else:
            locales = "{" + ",".join(LANGUAGES) + "}"
            assert locales in re.sub(r"\s+", "", help_text)
            if command == "brief":
                assert "--format" in help_text and "undecided" in help_text

    # Parsing is not dispatch. In particular, never invoke the MODEL_ROW.
    parser = build_parser()
    model = parser.parse_args(["plan", "--prompt", IDEA])
    preview = parser.parse_args(["plan", "--preview", "--prompt", IDEA])
    assert model.command == preview.command == "plan"
    assert not model.preview and preview.preview
    assert model.prompt == preview.prompt == IDEA
    assert not hasattr(model, "workspace") and not hasattr(preview, "workspace")


@pytest.mark.parametrize("language", LANGUAGES)
def test_installed_guide_example_selects_outputs_not_implicit_model_requests(language, guarded_cli):
    run = guarded_cli
    guide, stderr = run(["guide", "--lang", language])
    assert stderr == ""
    commands = [line.strip() for line in guide.splitlines() if line.startswith("  pixelforge ")]
    assert commands[0] == f'pixelforge brief --prompt "{IDEA}" --lang {language} --format markdown'
    rows = [command for command in commands if command.startswith("pixelforge plan ")]
    assert rows == ([PREVIEW_ROW, MODEL_ROW] if EXPECT_ROWS == "1" else [])
    if EXPECT_ROWS == "1":
        # The preview precedes the offline script examples; the model row
        # follows configuration guidance and precedes model-assisted ask.
        assert commands[1] == PREVIEW_ROW
        assert commands[commands.index(f"pixelforge check-config --lang {language}") + 1] == MODEL_ROW
        assert commands[commands.index(MODEL_ROW) + 1].startswith("pixelforge ask ")

    prefix = ["brief", "--lang", language, "--prompt", IDEA]
    default, err = run([*prefix, "--format", "json"])
    assert not err
    first = json.loads(default)
    assert first["draft"] is True and first["request"] == IDEA
    assert first["kind"] == "feature" and first["controls"] == "both"
    assert len(first["defaults"]) == 2
    neutral_flags = ["--kind", "undecided", "--controls", "undecided"]
    neutral, err = run([*prefix, *neutral_flags, "--format", "json"])
    assert not err
    second = json.loads(neutral)
    assert second["draft"] is True and second["request"] == IDEA
    assert second["kind"] == second["controls"] == "undecided"
    assert second["defaults"] == [] and len(second["acceptance_checks"]) == 3
    optional = {"layout", "genre", "canvas_size", "tile_size", "palette_size", "asset_source"}
    assert not optional & second.keys()
    markdown, err = run([*prefix, *neutral_flags, "--format", "markdown"])
    assert not err
    assert f"```text\n{IDEA}\n```" in markdown
    assert markdown.count("- [ ] ") == 3 and "- [x]" not in markdown

    raw, err = run(["plan", "--preview", "--prompt", IDEA])
    messages = json.loads(raw)
    assert messages == [
        {"role": "system", "content": PLAN_SYSTEM_PROMPT},
        {"role": "user", "content": IDEA},
    ]
    assert err == PLAN_PREVIEW_NOTICE + "\n"
    assert isinstance(first, dict) and isinstance(second, dict) and isinstance(messages, list)


def test_planning_documentation_distinguishes_safe_display_from_exact_text():
    workflow = (ROOT / "docs" / "AGENT_WORKFLOW.md").read_text("utf-8")
    utf8 = (ROOT / "docs" / "UTF8_OUTPUT.md").read_text("utf-8")
    assert "JSON preserves the decoded request string, including its original line" in workflow
    assert r"`\u001b` represents an escape character" in workflow
    assert "128 KiB reply limit before normalization" in workflow
    assert "bare carriage\nreturn or other disallowed terminal control still causes rejection" in workflow
    assert "JSON retains the decoded request" in utf8
    assert "changes output encoding, not these display rules" in utf8

def test_plan_display_guidance_distinguishes_formatting_controls_from_rtl_text():
    workflow = (ROOT / "docs" / "AGENT_WORKFLOW.md").read_text("utf-8")
    assert "U+202A–U+202E and U+2066–U+2069" in workflow
    assert "Ordinary right-to-left letters,\ncombining marks and mixed-script text are preserved" in workflow
    assert "has already occurred; the rejected reply is not printed or retried" in workflow
    assert "older planning builds may not reject these controls" in workflow

    class ScriptedProvider:
        def __init__(self, reply):
            self.reply = reply
            self.calls = 0

        def complete(self, messages, tools):
            self.calls += 1
            assert tools == []
            assert messages[-1] == {"role": "user", "content": IDEA}
            return ModelReply(content=self.reply, tool_calls=[])

    ordinary = "خُطَّة اللعبة: 2 levels."
    provider = ScriptedProvider(ordinary)
    assert generate_game_plan(provider, IDEA) == ordinary
    assert provider.calls == 1

    newer = "0x202A" in inspect.getsource(generate_game_plan)
    for control in (chr(0x202E), chr(0x2066)):
        provider = ScriptedProvider("Ordinary note" + control + "marker")
        if newer:
            with pytest.raises(ProviderError, match="unsafe terminal control"):
                generate_game_plan(provider, IDEA)
        else:
            assert generate_game_plan(provider, IDEA) == provider.reply
        assert provider.calls == 1

@pytest.mark.parametrize("language", LANGUAGES)
def test_direct_brief_example_uses_same_locale_for_draft_and_markdown(language):
    doc = DOC.read_text("utf-8")
    assert 'language not in BRIEF_LANGUAGES' in doc
    assert 'format_brief_markdown(draft, language=language)' in doc
    assert "Changing only the formatter locale does not translate the draft" in doc
    assert language in BRIEF_LANGUAGES
    draft = build_game_brief(IDEA, language=language, kind="undecided", controls="undecided")
    rendered = format_brief_markdown(draft, language=language)
    assert rendered.startswith("# " + brief_text(language, "md.title") + "\n")
    assert f"```text\n{IDEA}\n```" in rendered
    assert draft["note"] in rendered
    assert all(f"- [ ] {check}" in rendered for check in draft["acceptance_checks"])
    assert draft["request"] == IDEA and draft["defaults"] == []
    # Relabeling is not translation; already localized draft text remains.
    other = "tg" if language == "en" else "en"
    mixed = format_brief_markdown(draft, language=other)
    assert mixed.startswith("# " + brief_text(other, "md.title") + "\n")
    assert draft["note"] in mixed
    assert all(f"- [ ] {check}" in mixed for check in draft["acceptance_checks"])


def test_documented_newer_locale_error_before_draft_access():
    doc = DOC.read_text("utf-8")
    assert 'ValueError("Unknown brief language.")' in doc
    for function in (build_game_brief, format_brief_markdown):
        argument = IDEA if function is build_game_brief else {}
        if "Unknown brief language." in inspect.getsource(function):
            with pytest.raises(ValueError, match=r"^Unknown brief language\.$"):
                function(argument, language="synthetic-private-locale")
        else:
            # The older API can fail in the catalog or when reading a missing
            # draft. Validate membership before invoking either function.
            assert "synthetic-private-locale" not in BRIEF_LANGUAGES
            with pytest.raises(KeyError):
                function(argument, language="synthetic-private-locale")
