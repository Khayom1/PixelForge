"""Direct completion shape and key recovery, without a live provider."""
import inspect
import io
import json
import urllib.request
from pathlib import Path

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]


def test_guide_distinguishes_local_shape_from_provider_rejection():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = " ".join(doc.split("### Distinguish a local request error from a provider response")[1]
                       .split("### Read a failed completion")[0].split())
    for phrase in (
        "Provider messages must be a list of objects.",
        "Provider tools must be a list of objects.",
        "use an empty list when no tools are requested",
        "does not validate the provider-specific semantics of every field",
        "omit a falsey malformed tool container",
        "every outgoing JSON object key",
        'duplicate fields from `1` and `"1"`',
        "Provider request payload is not supported JSON.",
        "never send a deliberately ambiguous request to a live provider",
        "No automatic retry is issued",
    ):
        assert phrase in section


@pytest.mark.parametrize("field,invalid", [("messages", None), ("messages", "synthetic-private"),
                                          ("messages", [None]), ("tools", False),
                                          ("tools", {}), ("tools", ["synthetic-private"])])
def test_version_aware_direct_container_preflight(monkeypatch, field, invalid):
    calls = []

    def fake(request, timeout):
        calls.append(json.loads(request.data))
        return io.BytesIO(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    diagnostic = f"Provider {field} must be a list of objects."
    messages, tools = [{"role": "user", "content": "Боғ"}], []
    if field == "messages":
        messages = invalid
    else:
        tools = invalid
    if diagnostic in inspect.getsource(OpenAICompatibleProvider.complete):
        with pytest.raises(ProviderError) as error:
            provider.complete(messages, tools)
        assert str(error.value) == diagnostic
        assert not calls
    else:
        assert provider.complete(messages, tools).content == "Ready"
        expected = {"model": "fixture", "messages": messages}
        if tools:
            expected.update(tools=tools, tool_choice="auto")
        assert calls == [expected]


def test_version_aware_nontext_key_and_valid_text(monkeypatch):
    calls = []

    def fake(request, timeout):
        calls.append(request.data.decode("utf-8"))
        return io.BytesIO(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    malformed = [{"role": "user", "content": "Боғ", "metadata": {1: "first", "1": "second"}}]
    if "_require_text_json_keys" in inspect.getsource(OpenAICompatibleProvider._request_json):
        with pytest.raises(ProviderError) as error:
            provider.complete(malformed, [])
        assert str(error.value) == "Provider request payload is not supported JSON."
        assert not calls
    else:
        assert provider.complete(malformed, []).content == "Ready"
        assert calls[0].count('"1"') == 2
    messages = [{"role": "user", "content": "Боғ", "metadata": {"1": "桜", "null": "🌱"}}]
    assert provider.complete(messages, []).content == "Ready"
    assert json.loads(calls[-1]) == {"model": "fixture", "messages": messages}
