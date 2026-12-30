"""Version-aware, mock-only validation of direct completion tool-call metadata."""
import inspect
import io
import json
import urllib.request
from pathlib import Path

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTIC = "Provider reply tool calls contain invalid UTF-8 text."


def test_guide_distinguishes_direct_completion_and_runtime():
    doc = " ".join((ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        DIAGNOSTIC, "including nested keys and extension metadata",
        "invalid second call before returning even a valid first call",
        "request already occurred and no automatic retry is made",
        "could return malformed tool-call metadata",
        "runtime's separate identity and argument guards",
        "not proof of proper argument structure or permission to execute it",
    ):
        assert phrase in doc
    assert DIAGNOSTIC in (ROOT / "docs/UTF8_OUTPUT.md").read_text("utf-8")


@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
@pytest.mark.parametrize("field", ["id", "arguments", "extension_key"])
def test_direct_provider_tool_batch_version_aware(monkeypatch, field, codepoint):
    invalid = "synthetic-private" + chr(codepoint)
    batch = [
        {"id": "first", "type": "function", "function": {"name": "list_project_files", "arguments": "{}"}},
        {"id": "second", "type": "function", "function": {"name": "read_text_file", "arguments": "{}"}},
    ]
    if field == "id":
        batch[1]["id"] = invalid
    elif field == "arguments":
        batch[1]["function"]["arguments"] = invalid
    else:
        batch[1]["metadata"] = {invalid: True}
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "", "tool_calls": batch}}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if DIAGNOSTIC in inspect.getsource(OpenAICompatibleProvider.complete):
        with pytest.raises(ProviderError) as failure:
            provider.complete([], [])
        assert str(failure.value) == DIAGNOSTIC
    else:
        # Older direct providers may return malformed metadata; never execute it.
        assert provider.complete([], []).tool_calls == batch
    assert len(calls) == 1


def test_valid_multilingual_tool_metadata_remains_unchanged(monkeypatch):
    batch = [{"id": "боғ", "type": "function", "function": {
        "name": "read_text_file", "arguments": '{"path":"日本語 🌳.txt"}',
    }, "metadata": {"боғ": ["🌳"]}}]
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "", "tool_calls": batch}}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    assert OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture").complete([], []).tool_calls == batch
    assert len(calls) == 1
