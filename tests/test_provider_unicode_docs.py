"""Offline version-aware direct completion contract and recovery guidance."""
import inspect
import io
import json
import urllib.request
from pathlib import Path

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTIC = "Provider reply content is not valid UTF-8 text."


def test_documentation_separates_completion_and_runtime_guards():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = " ".join(doc.split("## Recover from invalid Unicode", 1)[1].split())
    for phrase in (
        DIAGNOSTIC, "before returning malformed content to its caller",
        "even if the reply contains tool calls",
        "Valid multilingual text and correctly paired surrogate escapes remain unchanged",
        "separate planning or runtime guard", "no project files or tools are involved",
    ):
        assert phrase in section
    output_guide = (ROOT / "docs/UTF8_OUTPUT.md").read_text("utf-8")
    assert DIAGNOSTIC in output_guide
    assert "Planning reply is not valid UTF-8 text." in output_guide
    assert "do not automatically retry" in output_guide


@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
@pytest.mark.parametrize("with_call", [False, True])
def test_direct_provider_older_and_newer_completion_contract(monkeypatch, codepoint, with_call):
    content = "synthetic-private" + chr(codepoint)
    message = {"content": content}
    if with_call:
        message["tool_calls"] = [{"id": "fixture", "type": "function",
                                  "function": {"name": "list_project_files", "arguments": "{}"}}]
    calls = []

    def scripted(request, timeout):
        calls.append(request.full_url)
        return io.BytesIO(json.dumps({"choices": [{"message": message}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    supported = DIAGNOSTIC in inspect.getsource(OpenAICompatibleProvider.complete)
    if supported:
        with pytest.raises(ProviderError, match="not valid UTF-8 text") as failure:
            provider.complete([], [])
        assert str(failure.value) == DIAGNOSTIC
    else:
        # Older direct callers could receive malformed text; never present it.
        assert provider.complete([], []).content == content
    assert calls == ["https://fixture.invalid/v1/chat/completions"]


def test_valid_multilingual_completion_is_preserved(monkeypatch):
    content = "Нақшаи боғ 日本語 🌳"
    calls = []

    def scripted(request, timeout):
        calls.append(request.full_url)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    assert OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture").complete([], []).content == content
    assert len(calls) == 1
