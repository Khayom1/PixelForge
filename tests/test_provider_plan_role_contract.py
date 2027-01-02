"""Synthetic actual CLI response-role and text-only finish admission."""
from __future__ import annotations

import io
import json
import socket
import subprocess
import sys
import urllib.request

import pytest

from pixelforge import cli
from pixelforge.provider import OpenAICompatibleProvider

PRIVATE = "SYNTHETIC_NONASSISTANT_RESPONSE_814"
PROMPT = "Нақшаи бозии муаммо"
ENDPOINT = "https://role-fixture.invalid/v1"


class FixtureResponse(io.BytesIO):
    status = 200

    def geturl(self):
        return ENDPOINT + "/chat/completions"


@pytest.fixture
def transport(monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Unexpected real network or process")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", ENDPOINT)
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    def set_reply(message, finish):
        requests = []

        def open_fixture(request, *, timeout):
            assert request.full_url == ENDPOINT + "/chat/completions"
            assert request.get_method() == "POST" and timeout == 5
            assert not request.has_header("Authorization")
            requests.append(json.loads(request.data))
            assert len(requests) == 1
            data = {"choices": [{"message": message, "finish_reason": finish}]}
            return FixtureResponse(json.dumps(data).encode("utf-8"))

        monkeypatch.setattr(urllib.request, "urlopen", open_fixture)
        return requests

    return set_reply


def _plan(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])


def _assert_fixed_cli_error(capsys, error, detail):
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"PixelForge error: {detail}\n"
    assert PRIVATE not in captured.err


@pytest.mark.parametrize("role", ["user", "system", "tool", PRIVATE, "", None, 0, False, [], {}])
def test_plan_rejects_explicit_nonassistant_or_malformed_role(
    role, transport, monkeypatch, capsys
):
    requests = transport({"role": role, "content": PRIVATE}, "stop")
    _plan(monkeypatch)
    with pytest.raises(SystemExit) as error:
        cli.main()
    _assert_fixed_cli_error(capsys, error, "Invalid Chat Completions response.")
    assert len(requests) == 1


@pytest.mark.parametrize("has_role", [False, True])
def test_plan_retains_legacy_missing_role_and_explicit_assistant(
    has_role, transport, monkeypatch, capsys
):
    message = {"content": "Нақшаи санҷишӣ"}
    if has_role:
        message["role"] = "assistant"
    requests = transport(message, "stop")
    _plan(monkeypatch)
    cli.main()
    captured = capsys.readouterr()
    assert "Нақшаи санҷишӣ" in captured.out
    assert captured.err == ""
    assert len(requests) == 1


@pytest.mark.parametrize("finish", ["tool_calls", "function_call"])
def test_text_only_plan_never_certifies_explicit_tool_turn(
    finish, transport, monkeypatch, capsys
):
    requests = transport({"role": "assistant", "content": PRIVATE, "tool_calls": []}, finish)
    _plan(monkeypatch)
    with pytest.raises(SystemExit) as error:
        cli.main()
    _assert_fixed_cli_error(
        capsys, error, "Planning response reported a tool-call finish; no tools were run."
    )
    assert len(requests) == 1


@pytest.mark.parametrize("finish", ["tool_calls", "function_call"])
def test_provider_direct_caller_legacy_tool_turn_compatibility(finish, transport):
    requests = transport({"role": "assistant", "content": "Ready"}, finish)
    provider = OpenAICompatibleProvider(ENDPOINT, "synthetic-model", timeout_seconds=5)
    result = provider.complete([{"role": "user", "content": PROMPT}], [])
    assert result.content == "Ready"
    assert result.tool_calls == []
    assert result.finish_reason == finish
    assert len(requests) == 1


def test_actual_ask_nonassistant_tool_call_cannot_write_project(
    transport, monkeypatch, capsys, tmp_path
):
    root = tmp_path / "workspace"
    root.mkdir()
    existing = root / "notes.txt"
    existing.write_text("Synthetic untouched project", encoding="utf-8")
    tool = {
        "id": "rejected-tool", "type": "function",
        "function": {
            "name": "write_text_file",
            "arguments": json.dumps({"path": "unexpected.txt", "content": PRIVATE}),
        },
    }
    requests = transport({"role": "user", "tool_calls": [tool]}, "tool_calls")
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(root), "--prompt", PROMPT,
    ])
    with pytest.raises(SystemExit) as error:
        cli.main()
    _assert_fixed_cli_error(capsys, error, "Invalid Chat Completions response.")
    assert len(requests) == 1
    assert list(root.iterdir()) == [existing]
    assert existing.read_text(encoding="utf-8") == "Synthetic untouched project"
