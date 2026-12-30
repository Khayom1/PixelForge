"""The workspace-free planner validates custom provider reply shapes."""
import socket
import sys
import urllib.request
from types import SimpleNamespace

import pytest

from pixelforge import cli
from pixelforge.planning import generate_game_plan
from pixelforge.provider import ModelReply, ProviderError

PROMPT = "Plan a tiny pixel-art flower puzzle. Keep the level count open."
VALID = "Synthetic plan — no game created."
INVALID_REPLIES = [
    (None, "invalid planning response object"),
    ({"content": "private fixture"}, "invalid planning response object"),
    (SimpleNamespace(content=VALID, tool_calls=[], finish_reason=None), "invalid planning response object"),
    (ModelReply(None, []), "malformed planning content or tool calls"),
    (ModelReply(42, []), "malformed planning content or tool calls"),
    (ModelReply(b"private fixture", []), "malformed planning content or tool calls"),
    (ModelReply(VALID, None), "malformed planning content or tool calls"),
    (ModelReply(VALID, {}), "malformed planning content or tool calls"),
    (ModelReply(VALID, ()), "malformed planning content or tool calls"),
    (ModelReply(VALID, "private fixture"), "malformed planning content or tool calls"),
    (ModelReply("private fixture\ud800", []), "Planning reply is not valid UTF-8 text"),
    (ModelReply("private fixture low\udfff", []), "Planning reply is not valid UTF-8 text"),
]


class Direct:
    def __init__(self, reply):
        self.reply = reply
        self.calls = 0

    def complete(self, messages, tools):
        self.calls += 1
        assert messages[-1] == {"role": "user", "content": PROMPT}
        assert tools == []
        return self.reply


@pytest.mark.parametrize(("reply", "message"), INVALID_REPLIES)
def test_direct_planner_rejects_invalid_provider_shape_once(reply, message):
    provider = Direct(reply)
    with pytest.raises(ProviderError, match=message) as failure:
        generate_game_plan(provider, PROMPT)
    assert "private fixture" not in str(failure.value)
    assert provider.calls == 1


@pytest.mark.parametrize(("reply", "message"), INVALID_REPLIES)
def test_cli_reports_invalid_custom_provider_shape_without_partial_plan(
    reply, message, monkeypatch, capsys, tmp_path
):
    monkeypatch.chdir(tmp_path)
    provider = Direct(reply)

    def forbidden(*_args, **_kwargs):
        pytest.fail("planning fixture must not use network or workspace tools")

    for operation in ("Workspace", "AgentRuntime", "build_registry", "build_review_registry"):
        monkeypatch.setattr(cli, operation, forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", lambda *_: provider)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://shape-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert message in result.err
    assert "private fixture" not in result.err and "Traceback" not in result.err
    assert provider.calls == 1
    assert list(tmp_path.iterdir()) == []


def test_valid_direct_planning_reply_is_not_changed():
    provider = Direct(ModelReply(VALID, [], "stop"))
    assert generate_game_plan(provider, PROMPT) == VALID
    assert provider.calls == 1
