"""Check the documented capability result against mock-only provider data."""
import io
import json
import re
from pathlib import Path

from pixelforge.provider import OpenAICompatibleProvider

ROOT = Path(__file__).resolve().parents[1]


def test_diagnostic_example_matches_mock_provider_and_no_chat_probe(monkeypatch):
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    example = json.loads(re.search(r"```json\n([\s\S]+?)\n```", doc).group(1))
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, request.get_method()))
        return io.BytesIO(b'{"data":[{"id":"local-example"}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert {
        "endpoint": result.endpoint,
        "models": result.models,
        "chat_completions": result.chat_completions,
        "model_ids": list(result.model_ids),
        "diagnostics": list(result.diagnostics),
    } == example
    assert calls == [("https://fixture.invalid/v1/models", "GET")]


def test_document_preserves_scope_and_separates_offline_from_provider_requests():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/PROVIDER_DIAGNOSTICS.md" in readme
    assert "may incur charges" in doc
    assert "100 recorded IDs" in doc
    assert "Older revisions may accept a list with invalid entries" in doc
    assert "No tool calls are executed" in doc
    assert "`plan --preview`" in doc and "without contacting the provider" in doc
    assert "Neither\nsuccessful check proves" in doc
