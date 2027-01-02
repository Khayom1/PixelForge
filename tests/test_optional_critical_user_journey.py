"""Independent optional review + critical mock workflow boundary acceptance."""
from __future__ import annotations

import hashlib
import io
import json
import socket
import subprocess
import sys
import urllib.request
from contextlib import redirect_stderr, redirect_stdout

from pixelforge import cli

REQUEST = "Муаммои пикселӣ: се хато даврро тамом кунад."
EDIT = "Тугмаи Бозӣ ҳисоб ва хаторо ба сифр баргардонад."
PROTECTED = "A4_SYNTHETIC_PROTECTED_CANARY_217"
UNSELECTED = "A4_SYNTHETIC_UNSELECTED_CANARY_217"
REJECTED = "A4_SYNTHETIC_REJECTED_CANARY_217"
HANDOFF = "Selected draft reviewed. Implementation and gameplay remain unchecked."
ENDPOINT = "https://combined-fixture.invalid/v1"


class Response(io.BytesIO):
    status = 200

    def geturl(self):
        return ENDPOINT + "/chat/completions"


class ShortSink(io.StringIO):
    def write(self, content):
        # Simulate a sink refusing all bytes after a short reported write.
        return len(content) - 1


def canonical_digest(draft):
    payload = json.dumps(draft, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file()}


def tool(identifier, name, arguments):
    return {"id": identifier, "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)}}


def result(payload, identifier):
    return next(json.loads(m["content"]) for m in payload["messages"]
                if m["role"] == "tool" and m["tool_call_id"] == identifier)


def test_explicit_offline_review_then_separate_mock_agent_workflow(tmp_path, monkeypatch):
    root = tmp_path / "selected-project"
    (root / "src").mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "src/main.js").write_text("export {};\n", encoding="utf-8")
    (root / "package.json").write_text(
        '{"name":"synthetic","scripts":{"build":"never-execute-fixture"}}', encoding="utf-8"
    )
    (root / "docs/unselected.txt").write_text(UNSELECTED, encoding="utf-8")
    (root / ".env").write_text(PROTECTED, encoding="utf-8")
    (root / "package-lock.json").write_text("{}", encoding="utf-8")

    def forbidden(*args, **kwargs):
        raise AssertionError("unexpected provider/configuration/network/process operation")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)

    def invoke(args, sink=None):
        out = io.StringIO() if sink is None else sink
        err = io.StringIO()
        monkeypatch.setattr(sys, "argv", ["pixelforge", *args])
        with redirect_stdout(out), redirect_stderr(err):
            try:
                cli.main()
            except SystemExit as error:
                code = error.code
            else:
                code = 0
        return code, out.getvalue(), err.getvalue()

    review_argv = [
        "brief-review", "--workspace", str(root), "--base", "docs/base.json",
        "--edited", "docs/edited.json", "--lang", "tg",
    ]

    # Offline phase rejects any attempt to initialize settings or provider.
    with monkeypatch.context() as scope:
        scope.setattr(cli.Settings, "from_env", forbidden)
        scope.setattr(cli, "OpenAICompatibleProvider", forbidden)
        code, out, err = invoke([
            "brief", "--prompt", REQUEST, "--kind", "new-game",
            "--controls", "both", "--genre", "puzzle", "--lang", "tg", "--format", "json",
        ])
        assert code == 0 and err == ""
        base = json.loads(out)
        edited = json.loads(out)
        edited["acceptance_checks"].append(EDIT)
        (root / "docs/base.json").write_text(out, encoding="utf-8")
        (root / "docs/edited.json").write_text(
            json.dumps(edited, ensure_ascii=False), encoding="utf-8"
        )
        selected_before = files(root)
        code, out, err = invoke(review_argv)
        assert code == 0 and err == ""
        review = json.loads(out)
        assert review["base_sha256"] == canonical_digest(base)
        assert review["edited_sha256"] == canonical_digest(edited)
        assert review["changes"] == [
            {"path": f"/acceptance_checks/{len(base['acceptance_checks'])}",
             "before": None, "after": EDIT}
        ]
        assert not any(v in out for v in (PROTECTED, UNSELECTED))
        assert files(root) == selected_before

        code, out, err = invoke(review_argv, sink=ShortSink())
        assert code == 2 and out == ""
        assert "could not write the complete JSON report" in err
        assert not any(v in err for v in (PROTECTED, UNSELECTED, EDIT, str(root)))
        assert files(root) == selected_before

    # Explicitly chosen separate model commands only; synthetic responses.
    for key, value in {
        "PIXELFORGE_BASE_URL": ENDPOINT, "PIXELFORGE_MODEL": "fixture",
        "PIXELFORGE_TIMEOUT": "5", "PIXELFORGE_MAX_STEPS": "8",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    explicit_prompt = "Read docs/edited.json and write one new docs/handoff.txt only."
    calls = []
    stages = ["plan", "reject", "read", "write", "final"]
    def mock_transport(request, *, timeout):
        assert request.full_url == ENDPOINT + "/chat/completions" and timeout == 5
        assert not request.has_header("Authorization")
        stage = stages[len(calls)]
        payload = json.loads(request.data)
        calls.append(stage)
        assert not any(v in json.dumps(payload) for v in (PROTECTED, UNSELECTED))
        if stage == "plan":
            assert payload["messages"][1]["content"] == REQUEST
            assert "tools" not in payload
            message, finish = {"role": "assistant", "content": REJECTED}, "tool_calls"
        elif stage == "reject":
            assert payload["messages"][1]["content"] == explicit_prompt
            message = {"role": "user", "tool_calls": [
                tool("bad-write", "write_text_file", {
                    "path": "docs/edited.json", "content": REJECTED,
                }),
            ]}
            finish = "tool_calls"
        elif stage == "read":
            assert payload["messages"][1]["content"] == explicit_prompt
            assert EDIT not in payload["messages"][1]["content"]
            message = {"role": "assistant", "tool_calls": [
                tool("read-edit", "read_text_file", {"path": "docs/edited.json"}),
            ]}
            finish = "tool_calls"
        elif stage == "write":
            readback = result(payload, "read-edit")
            assert readback["ok"]
            assert json.loads(readback["result"]["content"]) == edited
            message = {"role": "assistant", "tool_calls": [
                tool("write-handoff", "write_text_file", {
                    "path": "docs/handoff.txt", "content": HANDOFF,
                }),
            ]}
            finish = "tool_calls"
        else:
            assert result(payload, "write-handoff")["ok"]
            message, finish = {"role": "assistant", "content": HANDOFF}, "stop"
        record = {"choices": [{"message": message, "finish_reason": finish}]}
        return Response(json.dumps(record).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", mock_transport)
    code, out, err = invoke(["plan", "--prompt", REQUEST])
    assert code == 1 and out == "" and "tool-call finish" in err
    assert REJECTED not in err and files(root) == selected_before

    ask_args = ["ask", "--workspace", str(root), "--prompt", explicit_prompt]
    code, out, err = invoke(ask_args)
    assert code == 1 and out == "" and "Invalid Chat Completions response." in err
    assert REJECTED not in err and files(root) == selected_before

    code, out, err = invoke(ask_args)
    assert code == 0 and out.strip() == HANDOFF and err == ""
    assert calls == stages
    after_agent = files(root)
    assert all(after_agent[name] == content for name, content in selected_before.items())
    assert set(after_agent) - set(selected_before) == {
        "docs/handoff.txt", ".pixelforge/traces.jsonl",
    }
    assert after_agent["docs/handoff.txt"].decode("utf-8") == HANDOFF
    trace = after_agent[".pixelforge/traces.jsonl"].decode("utf-8")
    assert not any(v in trace for v in (PROTECTED, UNSELECTED, REJECTED, EDIT, explicit_prompt))

    # No extra provider requests for final static-only verification and review.
    with monkeypatch.context() as scope:
        scope.setattr(cli.Settings, "from_env", forbidden)
        scope.setattr(cli, "OpenAICompatibleProvider", forbidden)
        scope.setattr(urllib.request, "urlopen", forbidden)
        code, out, err = invoke(["verify", "--workspace", str(root)])
        assert code == 0 and err == "" and json.loads(out)["ok"] is True
        code, out, err = invoke(review_argv)
        assert code == 0 and err == "" and json.loads(out) == review
        assert files(root) == after_agent
