"""Document complete HTTP JSON framing without contacting a provider."""
import http.client
import inspect
import io
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError


def test_guide_distinguishes_partial_body_from_completed_json():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "advertised Content-Length",
        "HTTP 206 Partial Content",
        "even if the received bytes form valid JSON",
        "5 MiB safety limit",
        "Older revisions may accept a parseable partial response",
        "No range request or automatic retry is added",
    ):
        assert phrase in guide


@pytest.mark.parametrize("framing", ["complete", "truncated", "partial"])
def test_mocked_http_response_matches_documented_version(framing, monkeypatch):
    source = inspect.getsource(OpenAICompatibleProvider._request_json)
    supports_truncation = "response.length > 0" in source
    supports_partial = 'getattr(response, "status", None) == 206' in source
    rejected = ((framing == "truncated" and supports_truncation) or
                (framing == "partial" and supports_partial))
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    size = len(body) + (10 if framing == "truncated" else 0)
    wire = (
        f"HTTP/1.1 {206 if framing == 'partial' else 200} Fixture\r\n"
        f"Connection: close\r\nContent-Length: {size}\r\n"
    )
    if framing == "partial":
        wire += f"Content-Range: bytes 0-{len(body)-1}/{len(body)+10}\r\n"

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire.encode() + b"\r\n" + body)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if rejected:
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider returned an incomplete or malformed HTTP response."
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    fetch.assert_called_once()
    assert response.isclosed()
