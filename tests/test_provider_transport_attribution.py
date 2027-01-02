"""Exercise the real urllib handler chain with only synthetic endpoint responses."""

from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import urllib.request
from email.message import Message
from pathlib import Path
from urllib.response import addinfourl

import pytest

from pixelforge.provider import OpenAICompatibleProvider, ProviderError

KEY = "synthetic-local-token"
PRIVATE = "synthetic-private-url-or-detail"
MODELS = b'{"data":[{"id":"fixture"}]}'
REPLY = b'{"choices":[{"message":{"content":"Fixture reply"}}]}'
DIFFERENT = "Provider response URL differs from the requested endpoint."
MALFORMED = "Provider returned invalid final response URL metadata."
ROOT = Path(__file__).resolve().parents[1]


class TrackedResponse(addinfourl):
    def __init__(self, url, body, status=200, location=None):
        headers = Message()
        if location:
            headers["Location"] = location
        super().__init__(io.BytesIO(body), headers, url, status)
        self.msg = "Fixture"
        self.read_count = 0
        self.close_count = 0

    def read(self, *args):
        self.read_count += 1
        return self.fp.read(*args)

    def close(self):
        self.close_count += 1
        super().close()


@pytest.fixture
def handler_chain(monkeypatch):
    """Patch only network-edge methods, not proxy/redirect protocol behavior."""
    requests = []
    responses = []
    factories = []
    redirect = {}
    proxies = {"http": "http://proxy.invalid:8080", "https": "http://proxy.invalid:8080"}

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network or global opener mutation")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(urllib.request, "install_opener", forbidden)
    monkeypatch.setattr(urllib.request, "proxy_bypass", lambda _host: False)
    monkeypatch.setattr(urllib.request, "getproxies", lambda: dict(proxies))

    def synthetic_open(_handler, request):
        requests.append((request.host, request.selector, request.get_method(),
                         request.get_header("Authorization"), request.full_url))
        if request.full_url in redirect:
            status, location = redirect[request.full_url]
            result = TrackedResponse(request.full_url, b"", status, location)
        else:
            body = MODELS if request.full_url.endswith("/models") else REPLY
            result = TrackedResponse(request.full_url, body)
        responses.append(result)
        return result

    monkeypatch.setattr(urllib.request.HTTPHandler, "http_open", synthetic_open)
    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", synthetic_open)
    real_build = urllib.request.build_opener
    ambient = real_build(urllib.request.ProxyHandler(proxies))
    ambient_calls = []

    def open_ambient(request, timeout):
        ambient_calls.append((request.full_url, timeout))
        return ambient.open(request, timeout=timeout)

    def observe_new_opener(*handlers):
        assert len(handlers) == 1 and type(handlers[0]) is urllib.request.ProxyHandler
        assert handlers[0].proxies == {}
        factories.append(handlers)
        return real_build(*handlers)

    monkeypatch.setattr(urllib.request, "urlopen", open_ambient)
    monkeypatch.setattr(urllib.request, "build_opener", observe_new_opener)
    return requests, responses, factories, ambient_calls, redirect


@pytest.mark.parametrize("endpoint", [
    "http://localhost:11434/v1",
    "http://LOCALHOST.:11434/a%20b/%2F",
    "http://127.0.0.1:11434/v1",
    "http://127.21.2.3:11434/v1",
    "http://[::1]:11434/v1",
    "http://[::1%25lo]:11434/v1",
    "https://127.0.0.1:11434/v1",
    "https://localhost.:11434/v1",
    "https://[::1]:11434/v1",
])
def test_keyed_lexical_loopback_never_uses_ambient_proxy(endpoint, handler_chain, monkeypatch):
    requests, responses, factories, ambient_calls, _ = handler_chain
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:8080")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:8080")
    monkeypatch.setenv("NO_PROXY", "synthetic-not-loopback")
    provider = OpenAICompatibleProvider(endpoint, "fixture", KEY, 7)
    result = provider.discover_capabilities()
    assert result.models and result.chat_completions
    assert provider.complete([], []).content == "Fixture reply"
    assert len(factories) == 3 and not ambient_calls
    assert all(row[0] != "proxy.invalid:8080" and row[1].startswith("/") for row in requests)
    assert [row[2] for row in requests] == ["GET", "POST", "POST"]
    assert all(row[3] == "Bearer " + KEY for row in requests)
    assert all(response.close_count > 0 for response in responses)
    assert os.getenv("HTTP_PROXY") == "http://proxy.invalid:8080"
    assert os.getenv("HTTPS_PROXY") == "http://proxy.invalid:8080"
    assert os.getenv("NO_PROXY") == "synthetic-not-loopback"


@pytest.mark.parametrize(("endpoint", "key"), [
    ("http://127.0.0.1:11434/v1", None),
    ("http://localhost:11434/v1", ""),
    ("https://[::1]:11434/v1", None),
    ("https://cloud.invalid/v1", KEY),
    ("https://localhost.example.invalid/v1", KEY),
    ("http://remote.invalid/v1", None),
])
def test_existing_other_transports_keep_ambient_opener(endpoint, key, handler_chain):
    requests, _, factories, ambient_calls, _ = handler_chain
    provider = OpenAICompatibleProvider(endpoint, "", key, 9)
    assert provider.discover_capabilities().models
    assert not factories and ambient_calls == [(endpoint + "/models", 9)]
    assert requests[0][0] == "proxy.invalid:8080"
    assert requests[0][3] == ("Bearer " + key if key else None)


def test_direct_opener_failure_does_not_fallback_or_report_private_detail(
    handler_chain, monkeypatch,
):
    requests, _, _, ambient_calls, _ = handler_chain

    def failure(*_args):
        raise OSError(PRIVATE)

    monkeypatch.setattr(urllib.request, "build_opener", failure)
    provider = OpenAICompatibleProvider("http://localhost:11434/v1", "fixture", KEY)
    with pytest.raises(ProviderError) as stopped:
        provider.complete([], [])
    assert str(stopped.value) == "Provider request failed: OSError."
    assert PRIVATE not in str(stopped.value) and not requests and not ambient_calls


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
@pytest.mark.parametrize("location", [
    "http://elsewhere.invalid/models",
    "http://127.0.0.1:11434/different/models",
])
def test_native_redirect_cannot_certify_model_list(status, location, handler_chain):
    requests, responses, factories, ambient_calls, redirect = handler_chain
    endpoint = "http://127.0.0.1:11434/v1"
    redirect[endpoint + "/models"] = (status, location)
    report = OpenAICompatibleProvider(endpoint, "", KEY).discover_capabilities()
    assert report.models is False and report.model_ids == ()
    assert report.diagnostics[0] == "/models unavailable: " + DIFFERENT
    assert len(requests) == 2 and len(factories) == 1 and not ambient_calls
    assert requests[0][3] == "Bearer " + KEY and requests[1][3] is None
    assert requests[1][4] == location and report.endpoint == endpoint
    assert responses[-1].read_count == 0 and responses[-1].close_count > 0
    assert location not in repr(report) and KEY not in repr(report)


@pytest.mark.parametrize("status", [301, 302, 303])
def test_redirected_completion_is_not_returned_as_an_answer(status, handler_chain):
    requests, responses, _, _, redirect = handler_chain
    endpoint = "http://127.0.0.1:11434/v1"
    location = f"http://{PRIVATE}.invalid/reply"
    redirect[endpoint + "/chat/completions"] = (status, location)
    provider = OpenAICompatibleProvider(endpoint, "fixture", KEY)
    with pytest.raises(ProviderError) as stopped:
        provider.complete([], [])
    assert str(stopped.value) == DIFFERENT
    assert [row[2] for row in requests] == ["POST", "GET"]
    assert requests[0][3] == "Bearer " + KEY and requests[1][3] is None
    assert responses[-1].read_count == 0 and responses[-1].close_count > 0


@pytest.mark.parametrize("final", [None, "", False, 4, b"https://fixture.invalid/v1/models"])
def test_malformed_explicit_metadata_rejected_before_body(final, monkeypatch):
    class Response(TrackedResponse):
        def geturl(self):
            return final

    response = Response("https://fixture.invalid/v1/models", MODELS)
    monkeypatch.setattr(urllib.request, "urlopen", lambda _request, timeout: response)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "", KEY)
    report = provider.discover_capabilities()
    assert not report.models and report.diagnostics[0] == "/models unavailable: " + MALFORMED
    assert response.read_count == 0 and response.close_count > 0


def test_explicit_geturl_error_is_fixed_and_closed(monkeypatch):
    class Response(TrackedResponse):
        def geturl(self):
            raise OSError(PRIVATE)

    response = Response("https://fixture.invalid/v1/models", MODELS)
    monkeypatch.setattr(urllib.request, "urlopen", lambda _request, timeout: response)
    report = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert not report.models and PRIVATE not in repr(report)
    assert report.diagnostics[0] == "/models unavailable: " + MALFORMED
    assert response.read_count == 0 and response.close_count > 0


@pytest.mark.parametrize("status", [401, 500, 204, 205, 206])
def test_http_status_precedes_response_url_metadata(status, monkeypatch):
    class Response(TrackedResponse):
        def geturl(self):
            pytest.fail("Status must be handled first")

    response = Response("https://fixture.invalid/v1/models", MODELS, status)
    monkeypatch.setattr(urllib.request, "urlopen", lambda _request, timeout: response)
    report = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    expected = (f"Provider returned HTTP {status}." if status >= 400 else
                "Provider returned an incomplete or malformed HTTP response.")
    assert not report.models and report.diagnostics[0] == "/models unavailable: " + expected
    assert response.read_count == 0 and response.close_count > 0


def test_legacy_missing_url_and_direct_native_response_remain_usable(monkeypatch):
    import http.client

    class SyntheticSocket:
        def makefile(self, *_args):
            return io.BytesIO(
                b"HTTP/1.1 200 OK\r\nContent-Length: " + str(len(MODELS)).encode("ascii")
                + b"\r\n\r\n" + MODELS,
            )

    native = http.client.HTTPResponse(SyntheticSocket())
    native.begin()
    for response in (io.BytesIO(MODELS), native):
        monkeypatch.setattr(
            urllib.request, "urlopen", lambda _request, timeout, selected=response: selected,
        )
        report = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
        assert report.models and report.model_ids == ("fixture",)


def test_actual_cli_local_transport_and_attribution_recovery(tmp_path):
    # The child invokes the normal module entry point with a synthetic
    # credential/environment. Audit prevents real network/native launches.
    site = tmp_path / "site"
    site.mkdir()
    (site / "sitecustomize.py").write_text(
        '''import io, os, sys, urllib.request
from email.message import Message
from urllib.response import addinfourl
def forbid(event, args):
    if event.startswith(("socket.", "subprocess.")):
        raise AssertionError("unexpected native operation")
sys.addaudithook(forbid)
urllib.request.proxy_bypass = lambda host: False
def fake(handler, req):
    assert req.host == "127.0.0.1:11434"
    assert req.selector.startswith("/")
    assert req.get_header("Authorization") == "Bearer synthetic-local-token"
    body = (b'{"data":[{"id":"fixture"}]}' if req.full_url.endswith("/models")
            else b'{"choices":[{"message":{"content":"Fixture reply"}}]}')
    final = req.full_url if os.environ["FIXTURE_MODE"] == "clean" else (
        "http://synthetic-private-url-or-detail.invalid/final")
    r = addinfourl(io.BytesIO(body), Message(), final, 200)
    r.msg = "Fixture"
    return r
urllib.request.HTTPHandler.http_open = fake
''',
        encoding="ascii",
    )
    for mode in ("changed", "clean"):
        env = {
            "PYTHONPATH": os.pathsep.join((str(site), str(ROOT / "src"))),
            "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
            "PIXELFORGE_BASE_URL": "http://127.0.0.1:11434/v1",
            "PIXELFORGE_API_KEY": KEY, "PIXELFORGE_MODEL": "fixture",
            "PIXELFORGE_TIMEOUT": "10", "PIXELFORGE_MAX_STEPS": "8",
            "HTTP_PROXY": "http://proxy.invalid:8080",
            "NO_PROXY": "synthetic-not-loopback", "FIXTURE_MODE": mode,
        }
        if os.name == "nt":
            for name in ("SYSTEMROOT", "WINDIR"):
                if name in os.environ:
                    env[name] = os.environ[name]
        result = subprocess.run(
            [sys.executable, "-B", "-m", "pixelforge.cli", "diagnose"],
            cwd=tmp_path, env=env, timeout=20, capture_output=True, check=False,
        )
        assert result.returncode == 0 and not result.stderr
        report = json.loads(result.stdout)
        assert report["models"] is (mode == "clean")
        assert report["chat_completions"] is (mode == "clean")
        if mode == "changed":
            assert DIFFERENT in "\n".join(report["diagnostics"])
            assert report["model_ids"] == []
        else:
            assert report["model_ids"] == ["fixture"]
        assert KEY.encode() not in result.stdout and PRIVATE.encode() not in result.stdout
