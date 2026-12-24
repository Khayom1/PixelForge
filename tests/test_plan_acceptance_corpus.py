"""Exercise only the explicit planning transport with synthetic replies, never a model."""

import builtins
import io
import json
import os
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

# The full test requires the new entry point; older capability baselines
# must explicitly prove rejection, rather than silently skipping cases.
_expectation = os.environ.get("PIXELFORGE_CORPUS_EXPECT_PLAN", "1")
if _expectation not in {"0", "1"}:
    raise ValueError("PIXELFORGE_CORPUS_EXPECT_PLAN must be 0 (older baseline) or 1")
EXPECT_PLAN = _expectation == "1"
CORPUS = json.loads(
    (Path(__file__).parent / "fixtures" / "prompt-acceptance-corpus.json").read_text(
        encoding="utf-8"
    )
)
LANGUAGES = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az", "zh", "hi", "ja")
CASES = [
    pytest.param(scenario["prompts"][locale], id=f"{scenario['id']}-{locale}")
    for scenario in CORPUS["scenarios"]
    for locale in LANGUAGES
]
NOTICE = "Model-generated planning draft; no project inspected or changed, no checks run."
FIXTURE_REPLY = "Scripted fixture reply, not a model answer.\n- [ ] Review the decisions before implementation."
SAMPLE_PROMPT = (
    "Барои Android бозии хурди пикселӣ бисоз: бо ламс тухмро ба гулдон расон. "
    "Шумораи сатҳҳо ва рангҳо ҳанӯз муайян нашудаанд."
)
SAMPLE_REPLY = (
    "Ҷавоби санҷишии сохта — ин натиҷаи модели воқеӣ нест.\n"
    "Талабот: бозии муаммоии пикселӣ барои Android, бо ламс тухмро ба гулдон расондан.\n"
    "Пешниҳод: ламс → ҳаракати тухм → расидан ба гулдон → бозоғозӣ.\n"
    "Қарорҳои боз: шумораи сатҳҳо, палитра, андоза ва муҳаррик.\n"
    "- [ ] Пас аз сохтани бозӣ ламс, расидан ба гулдон ва бозоғозиро санҷед.\n"
    "- [ ] Хондашавии интерфейсро дар дастгоҳи воқеӣ санҷед."
)


@pytest.fixture
def disposable_reader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    markers = {
        "PROJECT_NOTES.md": b"ordinary-private-fixture-not-for-model\n",
        "package.json": b'{"name":"ordinary-private-fixture"}\n',
    }
    for name, content in markers.items():
        (tmp_path / name).write_bytes(content)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://plan-corpus-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-planning-fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    return tmp_path, markers


def fail(*_args, **_kwargs):
    pytest.fail("A text-only fixture may not use project tools, real networking or processes.")


def invoke(
    monkeypatch, capsys, disposable_reader, *, prompt, reply, stdin=False,
    expect_failed_reply=False,
):
    root, markers = disposable_reader
    root_path = str(root)
    payloads = []

    def guarded_request(request, *, timeout):
        assert EXPECT_PLAN, "An unavailable plan command must never initialize transport."
        assert request.full_url == "https://plan-corpus-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert set(payload) == {"model", "messages"}
        assert payload["model"] == "scripted-planning-fixture"
        system, user = payload["messages"]
        assert system["role"] == "system"
        assert user == {"role": "user", "content": prompt}
        assert all(term in system["content"] for term in (
            "No tools", "no project context", "2D pixel-art game development",
            "explicit requirements", "assumptions", "acceptance checks", "unchecked",
            "user's requested language", "Do not claim",
        ))
        assert b"ordinary-private-fixture" not in request.data
        payloads.append(request.data)
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode("utf-8"))

    def prevent_project_access(original):
        def wrapped(file, *args, **kwargs):
            if not isinstance(file, int):
                candidate = os.fsdecode(file) if file is not None else "."
                try:
                    within = os.path.commonpath([root_path, os.path.abspath(candidate)]) == root_path
                except ValueError:
                    within = False
                if within:
                    pytest.fail("The plan route attempted to access a synthetic project path.")
            return original(file, *args, **kwargs)
        return wrapped

    # Guard file access specifically to the synthetic reader directory, so
    # Python/pytest imports and fixture administration outside it still work.
    with monkeypatch.context() as m:
        for attr in (
            "Workspace", "AgentRuntime", "build_registry", "build_review_registry",
            "verify_project", "build_game_brief", "check_model_setup",
        ):
            m.setattr(cli, attr, fail)
        for module, name in (
            (builtins, "open"), (io, "open"), (os, "open"),
            (os, "listdir"), (os, "scandir"),
        ):
            m.setattr(module, name, prevent_project_access(getattr(module, name)))
        m.setattr(subprocess, "Popen", fail)
        m.setattr(socket.socket, "connect", fail)
        m.setattr(socket.socket, "connect_ex", fail)
        m.setattr(socket, "getaddrinfo", fail)
        m.setattr(urllib.request, "urlopen", guarded_request)
        if not EXPECT_PLAN:
            m.setattr(cli.Settings, "from_env", fail)
            m.setattr(cli, "OpenAICompatibleProvider", fail)
        if stdin:
            source = b"\xef\xbb\xbf" + prompt.encode("utf-8")
            m.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(source), encoding="ascii"))
            m.setattr(sys, "argv", ["pixelforge", "plan", "--stdin"])
        else:
            m.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
        if not EXPECT_PLAN or expect_failed_reply:
            with pytest.raises(SystemExit) as error:
                cli.main()
            assert error.value.code == (1 if EXPECT_PLAN else 2)
        else:
            cli.main()

    output = capsys.readouterr()
    assert len(payloads) == (1 if EXPECT_PLAN else 0)
    assert {p.name for p in root.iterdir()} == set(markers)
    for name, original in markers.items():
        assert (root / name).read_bytes() == original
    return output, payloads


def test_plan_presence_is_an_explicit_acceptance_requirement(monkeypatch, capsys):
    assert len(CASES) == 45
    assert all(tuple(case["prompts"]) == LANGUAGES for case in CORPUS["scenarios"])
    monkeypatch.setattr(cli.Settings, "from_env", fail)
    monkeypatch.setattr(urllib.request, "urlopen", fail)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--help"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    output = capsys.readouterr()
    assert error.value.code == (0 if EXPECT_PLAN else 2)
    if EXPECT_PLAN:
        text = " ".join(output.out.split())
        assert all(term in text for term in ("configured model", "provider charges", "no workspace", "no tools", "brief"))
        assert not output.err
    else:
        assert not output.out and "invalid choice" in output.err


@pytest.mark.parametrize("prompt", CASES)
def test_plan_keeps_literal_corpus_prompt_and_never_dispatches_or_applies_response(
    prompt, monkeypatch, capsys, disposable_reader,
):
    wire = []
    for stdin in (False, True):
        output, calls = invoke(
            monkeypatch, capsys, disposable_reader, prompt=prompt,
            reply={"content": FIXTURE_REPLY}, stdin=stdin,
        )
        if EXPECT_PLAN:
            assert output.out == NOTICE + "\n\n" + FIXTURE_REPLY + "\n"
            assert not output.err
            wire.extend(calls)
        else:
            assert not output.out and "invalid choice" in output.err
    if EXPECT_PLAN:
        assert len(wire) == 2 and wire[0] == wire[1]
    else:
        assert not wire


def test_documented_tajik_android_plan_is_an_explicitly_scripted_example(
    monkeypatch, capsys, disposable_reader,
):
    docs = (Path(__file__).resolve().parents[1] / "docs" / "AGENT_WORKFLOW.md").read_text(
        encoding="utf-8"
    )
    assert f'pixelforge plan --prompt "{SAMPLE_PROMPT}"' in docs
    assert NOTICE + "\n\n" + SAMPLE_REPLY in docs
    assert "Scripted example — no real model was contacted" in docs
    for stdin in (False, True):
        output, _ = invoke(
            monkeypatch, capsys, disposable_reader, prompt=SAMPLE_PROMPT,
            reply={"content": SAMPLE_REPLY}, stdin=stdin,
        )
        if EXPECT_PLAN:
            assert output.out == NOTICE + "\n\n" + SAMPLE_REPLY + "\n"
            assert not output.err
        else:
            assert not output.out and "invalid choice" in output.err


@pytest.mark.parametrize(("reply", "reason"), (
    (
        {
            "content": "Synthetic partial response, not for display",
            "tool_calls": [{
                "id": "fixture-unrequested",
                "type": "function",
                "function": {"name": "write_text_file", "arguments": "{}"},
            }],
        },
        "unexpected tool call",
    ),
    ({"content": " \n\t "}, "empty planning reply"),
    ({"content": "\x1b[2Jsynthetic control text"}, "control characters"),
    ({"content": "x" * (128 * 1024 + 1)}, "128 KiB"),
))
def test_plan_rejects_adverse_mock_replies_without_followup_or_draft(
    reply, reason, monkeypatch, capsys, disposable_reader,
):
    output, _ = invoke(
        monkeypatch, capsys, disposable_reader, prompt=SAMPLE_PROMPT,
        reply=reply, expect_failed_reply=True,
    )
    assert not output.out
    assert (reason if EXPECT_PLAN else "invalid choice") in output.err
