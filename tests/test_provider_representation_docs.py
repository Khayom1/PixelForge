"""Mock-only version-aware HTTP representation and declared-size guidance."""
import http.client
import inspect
import io
import os
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest

import pixelforge.provider as provider_module
from pixelforge.provider import MAX_RESPONSE_BYTES, OpenAICompatibleProvider, ProviderError


def test_guide_distinguishes_content_coding_from_size_and_transfer_framing():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "Content-Encoding or one explicit `identity` coding",
        "combined or repeated Content-Encoding fields are rejected",
        "not the same as supported chunked transfer framing",
        "Content-Length greater than the 5 MiB safety limit before reading the body",
        "an exact 5 MiB complete JSON representation is still eligible",
        "Earlier revisions may attempt the bounded read first",
        "Unknown lengths still require the bounded read",
        "without automatic retry or real provider calls",
    ):
        assert phrase in guide


@pytest.mark.parametrize("coding,length", [(None, "exact"), ("identity", "exact"),
                                            ("gzip", "exact"), (None, "oversized"),
                                            (None, "boundary")])
def test_version_aware_mocked_representation(coding, length, monkeypatch):
    helper = getattr(provider_module, "_declared_response_length", None)
    supports_coding = helper is not None and '"Content-Encoding"' in inspect.getsource(helper)
    source = inspect.getsource(OpenAICompatibleProvider._request_json)
    supports_preflight = "declared_length > MAX_RESPONSE_BYTES" in source
    if "PIXELFORGE_REPRESENTATION_DOCS_EXPECT" in os.environ:
        expected = os.environ["PIXELFORGE_REPRESENTATION_DOCS_EXPECT"] == "1"
        assert supports_coding == expected and supports_preflight == expected
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    if length == "boundary":
        body += b" " * (MAX_RESPONSE_BYTES - len(body))
    declared = MAX_RESPONSE_BYTES + 1 if length == "oversized" else len(body)
    wire = f"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {declared}\r\n".encode()
    if coding is not None:
        wire += f"Content-Encoding: {coding}\r\n".encode()

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire + b"\r\n" + body)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    response.read = Mock(wraps=response.read)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if supports_coding and coding == "gzip":
        with pytest.raises(ProviderError, match="incomplete or malformed HTTP response"):
            provider.complete([{"role": "user", "content": "Garden"}], [])
        response.read.assert_not_called()
    elif supports_preflight and length == "oversized":
        with pytest.raises(ProviderError, match="5 MiB safety limit"):
            provider.complete([{"role": "user", "content": "Garden"}], [])
        response.read.assert_not_called()
    elif length == "oversized" and "response.length > 0" in source:
        with pytest.raises(ProviderError, match="incomplete or malformed HTTP response"):
            provider.complete([{"role": "user", "content": "Garden"}], [])
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    assert response.isclosed()
    fetch.assert_called_once()
