"""Validate the documented HTTP error boundary with zero live provider requests."""
import inspect
import io
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]


def test_guide_reports_only_bounded_status_without_retry():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = " ".join(doc.split("## Distinguish transport failures from unreadable responses")[1]
                       .split("### Distinguish a local request error")[0].split())
    for phrase in (
        "Provider returned an invalid HTTP error status.",
        "not an integer from 100 through 599",
        "closes a raised HTTP response without reading the error body",
        "Cleanup failure does not replace a valid status diagnostic or cause another request.",
        "do not share those raw diagnostics",
        "inspect the local adapter in a mock-only test",
    ):
        assert phrase in section


@pytest.mark.parametrize("code", [401, 429, 503, "synthetic-invalid-code"])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_version_aware_error_cleanup_does_not_retry(monkeypatch, code, cleanup_fails):
    source = inspect.getsource(OpenAICompatibleProvider._request_json)
    newer = "exc.close()" in source
    stream = io.BytesIO(b"synthetic body")
    error = urllib.error.HTTPError("https://fixture.invalid/v1", code, "synthetic reason", {}, stream)
    error.close = (Mock(side_effect=OSError("synthetic cleanup"))
                   if cleanup_fails else Mock(wraps=error.close))
    error.read = Mock()
    fake = Mock(side_effect=error)
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError) as caught:
        provider.complete([{"role": "user", "content": "Make a pixel garden plan"}], [])
    expected = ("Provider returned an invalid HTTP error status."
                if newer and not isinstance(code, int) else f"Provider returned HTTP {code}.")
    if not newer and "{exc.reason}" in source:
        expected = f"Provider returned HTTP {code} (synthetic reason)."
    assert str(caught.value) == expected
    assert error.close.call_count == int(newer)
    error.read.assert_not_called()
    assert fake.call_count == 1
    if newer and not cleanup_fails:
        assert stream.closed
    else:
        assert stream.tell() == 0
        stream.close()
