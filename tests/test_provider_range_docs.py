"""Offline version-aware full-response Content-Range documentation."""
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


def test_guide_distinguishes_unsolicited_range_from_ordinary_full_response():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "rejects unsolicited Content-Range metadata on an otherwise successful full JSON response, even HTTP 200",
        "including an empty or repeated field",
        "before reading the body",
        "ordinary complete response without Content-Range remains supported",
        "Earlier revisions may accept parseable JSON behind such metadata",
        "no new range request, automatic retry or raw header output is introduced",
    ):
        assert phrase in guide


@pytest.mark.parametrize("ranges", [[], ["bytes 0-10/200"], [""], ["synthetic-private-range"],
                                     ["bytes 0-10/200", "bytes 0-10/200"]])
def test_version_aware_native_range_metadata(ranges, monkeypatch):
    helper = getattr(provider_module, "_declared_response_length", None)
    supported = helper is not None and '"Content-Range"' in inspect.getsource(helper)
    if "PIXELFORGE_RANGE_DOCS_EXPECT" in os.environ:
        assert supported == (os.environ["PIXELFORGE_RANGE_DOCS_EXPECT"] == "1")
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    wire = f"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {len(body)}\r\n".encode()
    for value in ranges:
        wire += f"Content-Range: {value}\r\n".encode()

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire + b"\r\n" + body)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    response.read = Mock(wraps=response.read)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if supported and ranges:
        with pytest.raises(ProviderError) as exc:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(exc.value) == "Provider returned an incomplete or malformed HTTP response."
        response.read.assert_not_called()
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    assert response.isclosed()
    fetch.assert_called_once()
