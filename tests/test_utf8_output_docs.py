"""Actual offline byte-redirection regressions for the documented user workflow."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import pixelforge

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "UTF8_OUTPUT.md"
LANGUAGES = (
    "en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az", "zh", "hi", "ja",
)
CORPUS = json.loads(
    (ROOT / "tests" / "fixtures" / "prompt-acceptance-corpus.json").read_text("utf-8")
)
PROMPTS = next(s["prompts"] for s in CORPUS["scenarios"] if s["id"] == "seed-route")
EXPECT = os.environ.get("PIXELFORGE_UTF8_DOCS_EXPECT")
if EXPECT not in (None, "0", "1"):
    raise ValueError("PIXELFORGE_UTF8_DOCS_EXPECT must be 0 (older) or 1 (explicit flag)")


def brief_args(language, format_name):
    return [
        "brief", "--lang", language, "--kind", "undecided", "--controls", "undecided",
        "--format", format_name,
    ]


def test_documentation_commands_and_navigation_match_fixed_offline_examples():
    doc = DOC.read_text(encoding="utf-8")
    assert re.findall(r"```text\n([\s\S]*?)\n```", doc) == [PROMPTS["tg"]]
    tg = "pixelforge " + " ".join(brief_args("tg", "markdown"))
    assert re.findall(r"```sh\n([\s\S]*?)\n```", doc) == [
        "pixelforge guide --help\npixelforge brief --help",
        "pixelforge guide --lang tg --utf8 > guide-tg.txt\n"
        + tg + " --utf8 --stdin < idea.txt > brief-tg.md",
        "PYTHONIOENCODING=utf-8 pixelforge guide --lang tg > guide-tg-fallback.txt\n"
        + "PYTHONIOENCODING=utf-8 " + tg + " --stdin < idea.txt > brief-tg-fallback.md",
        "pixelforge " + " ".join(brief_args("tg", "json")) + " --stdin < idea.txt > brief-tg.json",
        "python -m pytest tests/test_utf8_output_docs.py",
    ]
    assert "Choose fresh output" in doc
    assert "can truncate an existing file" in doc
    assert "Do not add `--utf8` to JSON" in doc
    assert "Prompt is not valid UTF-8 text." in doc
    assert "Planning reply is not valid UTF-8 text." in doc
    assert "before model configuration or a request" in doc
    assert "the request already occurred" in doc
    assert "does not dispatch tools" in doc
    assert "](UTF8_OUTPUT.md)" in (ROOT / "docs" / "FIRST_STEPS.md").read_text("utf-8")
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
def redirected_cli(tmp_path):
    # Only the caller creates these files. The subprocess receives already
    # open stdin/stdout descriptors, without a shell or any project access.
    work = tmp_path / "untouched project"
    work.mkdir()
    marker = work / "PROJECT_NOTES.md"
    marker.write_bytes(b"Private synthetic marker, not a prompt or project for PixelForge.\n")
    guard = tmp_path / "guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(
        """import os
import sys
root = os.environ["PF_DOCS_GUARD_ROOT"]
def audit(event, args):
    if event.startswith("socket.") or event == "subprocess.Popen":
        raise RuntimeError("External network or process prohibited in docs fixture")
    if event in {"open", "os.listdir", "os.scandir"} and args:
        value = args[0]
        if isinstance(value, (str, bytes, os.PathLike)):
            path = os.path.abspath(os.fsdecode(value))
            if os.path.commonpath([root, path]) == root:
                raise RuntimeError("Project file access prohibited in docs fixture")
sys.addaudithook(audit)
original = os.getenv
def guarded_getenv(key, default=None):
    if key.startswith("PIXELFORGE_"):
        raise RuntimeError("Model settings access prohibited in docs fixture")
    return original(key, default)
os.getenv = guarded_getenv
""",
        encoding="utf-8",
    )
    launcher = os.environ.get("PIXELFORGE_UTF8_DOCS_TEST_BIN")
    if launcher:
        assert Path(launcher).is_absolute() and Path(launcher).is_file()
        prefix = [launcher]
        pythonpath = str(guard)
    else:
        prefix = [sys.executable, "-c", "from pixelforge.cli import main; main()"]
        pythonpath = os.pathsep.join((str(guard), str(Path(pixelforge.__file__).resolve().parents[1])))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PIXELFORGE_")}
    env.update(
        PYTHONPATH=pythonpath,
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONSAFEPATH="1",
        PYTHONCOERCECLOCALE="0",
        PYTHONUTF8="0",
        LC_ALL="C",
        LANG="C",
        PF_DOCS_GUARD_ROOT=str(work.resolve()),
    )
    count = 0

    def run(args, *, encoding="ascii", text=None, code=0):
        nonlocal count
        count += 1
        assert args[0] in {"guide", "brief"}
        destination = tmp_path / f"output-{count}.txt"
        assert not destination.exists()
        child_env = {**env, "PYTHONIOENCODING": encoding + ":strict"}
        # stdout is a local file already chosen by the caller. stdin is a
        # caller-opened UTF-8 file, equivalent to POSIX '<' redirection.
        with destination.open("xb") as output:
            if text is None:
                result = subprocess.run(
                    [*prefix, *args], cwd=work, env=child_env,
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.PIPE,
                    timeout=15, check=False,
                )
            else:
                source = tmp_path / f"idea-{count}.txt"
                source.write_bytes(text)
                with source.open("rb") as incoming:
                    result = subprocess.run(
                        [*prefix, *args], cwd=work, env=child_env,
                        stdin=incoming, stdout=output, stderr=subprocess.PIPE,
                        timeout=15, check=False,
                    )
                assert source.read_bytes() == text
        assert result.returncode == code, result.stderr
        if code == 0:
            assert not result.stderr
        assert list(work.iterdir()) == [marker]
        assert marker.read_bytes() == b"Private synthetic marker, not a prompt or project for PixelForge.\n"
        return destination.read_bytes(), result.stderr

    return run


def help_support(run):
    flags = []
    choices = ("{" + ",".join(LANGUAGES) + "}").encode()
    for command in ("guide", "brief"):
        help_bytes, _ = run([command, "--help"])
        assert choices in help_bytes.replace(b" ", b"").replace(b"\n", b"")
        flags.append(b"--utf8" in help_bytes)
    assert flags[0] == flags[1], "the two documented output surfaces must agree"
    if EXPECT is not None:
        assert all(flag == (EXPECT == "1") for flag in flags), "explicit capability expectation"
    return flags[0]


@pytest.mark.parametrize("language", LANGUAGES)
def test_actual_redirected_guide_brief_and_json_keep_literal_text(language, redirected_cli):
    run = redirected_cli
    supports = help_support(run)
    prompt = PROMPTS[language]
    payload = prompt.encode("utf-8")
    for command, args, text in (
        ("guide", ["guide", "--lang", language], None),
        ("brief", [*brief_args(language, "markdown"), "--stdin"], payload),
    ):
        # This is the documented, caller-local encoding fallback; it works on
        # both old and new versions. The byte comparison must stay exact.
        expected, _ = run(args, encoding="utf-8", text=text)
        decoded = expected.decode("utf-8")
        assert expected.endswith(b"\n")
        if command == "brief":
            assert f"```text\n{prompt}\n```" in decoded
            assert decoded.count("- [ ] ") == 3 and "- [x]" not in decoded
        if expected.isascii():
            ordinary, _ = run(args, text=text)
            assert ordinary == expected
        else:
            ordinary, diagnostic = run(args, text=text, code=2)
            assert not ordinary and b"UTF-8" in diagnostic
        if supports:
            explicit, diagnostic = run([*args, "--utf8"], text=text)
            assert explicit == expected and not diagnostic
        else:
            rejected, diagnostic = run([*args, "--utf8"], text=text, code=2)
            assert not rejected and b"unrecognized arguments" in diagnostic
    machine_args = [*brief_args(language, "json"), "--stdin"]
    ascii_json, _ = run(machine_args, text=payload)
    utf8_json, _ = run(machine_args, encoding="utf-8", text=payload)
    assert ascii_json == utf8_json and ascii_json.isascii()
    draft = json.loads(ascii_json)
    assert draft["request"] == prompt and draft["draft"]
    assert draft["kind"] == draft["controls"] == "undecided"
    assert not draft["defaults"] and len(draft["acceptance_checks"]) == 3


def test_explicit_utf8_rejects_json_before_reading_invalid_input(redirected_cli):
    run = redirected_cli
    supports = help_support(run)
    output, error = run(
        [*brief_args("tg", "json"), "--utf8", "--stdin"], text=b"invalid-\xff", code=2,
    )
    assert not output
    if supports:
        assert error == b"PixelForge brief: --utf8 requires --format markdown.\n"
    else:
        assert b"unrecognized arguments" in error
