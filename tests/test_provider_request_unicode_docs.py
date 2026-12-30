"""Version-aware, mock-only outbound completion and recovery contract."""
import inspect
import io
import json
import urllib.request
from pathlib import Path

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTIC = "Provider request payload is not valid UTF-8 text."


def test_guide_distinguishes_outbound_from_inbound():
    guide = " ".join((ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        DIAGNOSTIC,
        "no HTTP request is made and the fixed diagnostic contains no caller text",
        "Older direct providers could serialize an isolated surrogate as an ASCII JSON escape",
        "retain the same decoded JSON values",
        "do not send malformed text to a live endpoint",
        "Provider reply content is not valid UTF-8 text.",
    ):
        assert phrase in guide
    output = (ROOT / "docs/UTF8_OUTPUT.md").read_text("utf-8")
    assert DIAGNOSTIC in output
    assert "before transport; no HTTP request was made" in output


@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
@pytest.mark.parametrize("field", ["message", "nested_key", "tool"])
def test_mock_only_outbound_invalid_unicode(monkeypatch, codepoint, field):
    invalid = "synthetic-private" + chr(codepoint)
    messages = [{"role": "user", "content": "ordinary request"}]
    tools = [{"type": "function", "function": {"name": "fixture", "description": "ordinary"}}]
    if field == "message":
        messages[0]["content"] = invalid
    elif field == "nested_key":
        messages[0]["fixture"] = {invalid: "ordinary"}
    else:
        tools[0]["function"]["description"] = invalid
    calls = []

    def fake(request, timeout):
        calls.append(request.data)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if DIAGNOSTIC in inspect.getsource(OpenAICompatibleProvider):
        with pytest.raises(ProviderError) as failure:
            provider.complete(messages, tools)
        assert str(failure.value) == DIAGNOSTIC
        assert not calls
    else:
        assert provider.complete(messages, tools).content == "Ready"
        assert len(calls) == 1
        assert calls[0].isascii()
        assert json.loads(calls[0]) == {
            "model": "fixture", "messages": messages, "tools": tools, "tool_choice": "auto",
        }


def test_multilingual_payload_preserves_decoded_values(monkeypatch):
    messages = [{"role": "user", "content": "Боғ 日本語 🌳"}]
    tools = [{"type": "function", "function": {"name": "fixture", "description": "Маълумот"}}]
    calls = []

    def fake(request, timeout):
        calls.append(request.data)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete(messages, tools).content == "Ready"
    assert len(calls) == 1
    assert json.loads(calls[0].decode("utf-8")) == {
        "model": "fixture", "messages": messages, "tools": tools, "tool_choice": "auto",
    }
