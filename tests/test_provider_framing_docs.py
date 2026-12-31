"""Document complete HTTP JSON framing without contacting a provider."""
import http.client
import inspect
import io
import os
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
    supports_partial = ('getattr(response, "status", None) == 206' in source
                        or "status in (204, 205, 206)" in source)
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


def test_guide_describes_ambiguous_http_length_without_certifying_json():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "Identical repeated decimal Content-Length values are accepted",
        "Conflicting lengths, negative or nondecimal lengths, and simultaneous Transfer-Encoding and Content-Length are rejected",
        "against the bounded body",
        "Earlier revisions may accept otherwise parseable JSON",
        "raw header values are not printed, and there is no automatic retry",
    ):
        assert phrase in guide


@pytest.mark.parametrize("framing", ["equal", "conflicting", "negative", "combined-truncated"])
def test_version_aware_explicit_length_examples(framing, monkeypatch):
    import pixelforge.provider as provider_module

    supported = hasattr(provider_module, "_declared_response_length")
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    size = len(body)
    values = {
        "equal": [str(size), str(size)],
        "conflicting": [str(size), str(size + 1)],
        "negative": ["-1"],
        "combined-truncated": [f"{size+1}, {size+1}"],
    }[framing]
    wire = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
    for value in values:
        wire += b"Content-Length: " + value.encode() + b"\r\n"

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire + b"\r\n" + body)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if supported and framing != "equal":
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider returned an incomplete or malformed HTTP response."
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    fetch.assert_called_once()
    assert response.isclosed()


def test_guide_distinguishes_supported_transfer_coding():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "Transfer-Encoding without a Content-Length",
        "single chunked coding that the native HTTP client actually decodes",
        "Unsupported coding chains, duplicate Transfer-Encoding fields and empty or unrecognized codings",
        "before the body is read",
        "connection-close responses without either framing header remain supported",
        "Earlier revisions may accept parseable JSON despite an unsupported transfer coding",
        "no new provider request is required",
    ):
        assert phrase in guide


@pytest.mark.parametrize("coding", [None, "chunked", "gzip", "chunked, gzip"])
def test_version_aware_transfer_coding_examples(coding, monkeypatch):
    import pixelforge.provider as provider_module

    helper = getattr(provider_module, "_declared_response_length", None)
    supported = helper is not None and "not response.chunked" in inspect.getsource(helper)
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    wire = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
    if coding is not None:
        wire += b"Transfer-Encoding: " + coding.encode() + b"\r\n"
    wire += b"\r\n"
    wire += f"{len(body):x}\r\n".encode() + body + b"\r\n0\r\n\r\n" if coding == "chunked" else body

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    response.read = Mock(wraps=response.read)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if supported and coding not in (None, "chunked"):
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider returned an incomplete or malformed HTTP response."
        response.read.assert_not_called()
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        response.read.assert_called_once()
    fetch.assert_called_once()
    assert response.isclosed()


def test_guide_distinguishes_returned_status_from_an_accepted_reply():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "explicitly returned HTTP status before reading the response body",
        "same fixed HTTP failure diagnostic as a raised HTTP error",
        "Explicit non-integer or out-of-range statuses",
        "complete 2xx response that permits a JSON representation still needs normal framing and JSON validation",
        "explicitly null status is not an omitted attribute",
        "Earlier revisions may accept JSON behind a failed returned status",
        "synthetic response fixture, not another live request",
    ):
        assert phrase in guide


@pytest.mark.parametrize("status", [200, 401, 503, "200", None])
def test_version_aware_returned_status_doc_examples(status, monkeypatch):
    newer = "status is not missing_status" in inspect.getsource(OpenAICompatibleProvider._request_json)
    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'

    class OfflineResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.closed = True

    response = OfflineResponse()
    response.status = status
    response.closed = False
    response.read = Mock(return_value=body)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if newer and status != 200:
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        expected = (f"Provider returned HTTP {status}." if type(status) is int else
                    "Provider returned an incomplete or malformed HTTP response.")
        assert str(caught.value) == expected
        response.read.assert_not_called()
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        response.read.assert_called_once()
    assert response.closed
    fetch.assert_called_once()


def test_guide_describes_nonbyte_adapter_body():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "response reader to return bytes",
        "explicit non-byte body",
        "Provider response was not valid UTF-8 JSON.",
        "Neither model discovery nor the chat capability probe treats this as a successful response",
        "Older revisions may raise a local type exception or accept a mutable bytearray",
        "do not automatically retry an external provider or log the malformed body",
    ):
        assert phrase in guide


@pytest.mark.parametrize("kind", ["bytes", "bytearray", "string", "null"])
def test_version_aware_nonbyte_response_examples(kind, monkeypatch):
    newer = "not isinstance(body, bytes)" in inspect.getsource(OpenAICompatibleProvider._request_json)
    payload = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    value = {"bytes": payload, "bytearray": bytearray(payload), "string": payload.decode(), "null": None}[kind]

    class OfflineResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.closed = True

    response = OfflineResponse()
    response.status = 200
    response.closed = False
    response.read = Mock(return_value=value)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")

    if newer and kind != "bytes":
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider response was not valid UTF-8 JSON."
    elif kind in ("bytes", "bytearray"):
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises((TypeError, AttributeError)):
            provider.complete([{"role": "user", "content": "Garden"}], [])
    response.read.assert_called_once()
    fetch.assert_called_once()
    assert response.closed

def test_guide_includes_no_content_status_boundary():
    guide = " ".join((Path(__file__).resolve().parents[1] /
                      "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8").split())
    for phrase in (
        "HTTP 204 No Content", "HTTP 205 Reset Content",
        "cannot certify the requested complete JSON representation",
        "Earlier revisions may accept a parseable body behind a 204 or 205",
        "Both completion and capability discovery use the same rejection rule",
        "no automatic retry, extra request, or raw body logging is added",
    ):
        assert phrase in guide


@pytest.mark.parametrize("status", [200, 201, 204, 205, 206])
def test_version_aware_no_content_examples(status, monkeypatch):
    source = inspect.getsource(OpenAICompatibleProvider._request_json)
    modern = "status in (204, 205, 206)" in source
    partial = modern or 'getattr(response, "status", None) == 206' in source
    if "PIXELFORGE_NO_CONTENT_EXPECT" in os.environ:
        assert modern == (os.environ["PIXELFORGE_NO_CONTENT_EXPECT"] == "1")
    rejected = (modern and status in (204, 205)) or (partial and status == 206)
    replies = []

    class OfflineResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.closed = True

    def fake(request, timeout):
        response = OfflineResponse()
        response.status = status
        response.closed = False
        body = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
                else b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        response.read = Mock(return_value=body)
        replies.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if rejected:
        with pytest.raises(ProviderError) as exc:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(exc.value) == "Provider returned an incomplete or malformed HTTP response."
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    caps = provider.discover_capabilities()
    assert (caps.models, caps.chat_completions) == (not rejected, not rejected)
    for response in replies:
        assert response.closed
        if rejected:
            response.read.assert_not_called()
        else:
            response.read.assert_called_once()
    assert fetch.call_count == 3
