"""URL authority admission must agree with the built-in HTTP request adapter."""
from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

from pixelforge.config import Settings, check_model_setup, model_endpoint_error
from pixelforge.provider import OpenAICompatibleProvider, ProviderError

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = "synthetic-private-authority"
KEY = "synthetic-credential-marker"
MESSAGES = [{"role": "user", "content": "A pixel garden."}]
MODELS = b'{"data":[{"id":"fixture"}]}'
REPLY = b'{"choices":[{"message":{"content":"Mock offline reply"}}]}'
INVALID = (
    f"https://{PRIVATE}%0ainvalid/v1",
    f"https://{PRIVATE}%0Dinvalid/v1",
    f"https://{PRIVATE}%09invalid/v1",
    f"https://{PRIVATE}%00invalid/v1",
    f"https://{PRIVATE}%20invalid/v1",
    f"https://{PRIVATE}%2finvalid/v1",
    f"https://{PRIVATE}%5cinvalid/v1",
    f"https://{PRIVATE}%40invalid/v1",
    f"https://{PRIVATE}%3A443/v1",
    f"https://{PRIVATE}%2einvalid/v1",
    "https://%/v1",
    f"https://{PRIVATE}%2/v1",
    f"https://{PRIVATE}%GG/v1",
    f"https://{PRIVATE}.invalid:/v1",
    f"https://{PRIVATE}.invalid:0/v1",
    f"https://{PRIVATE}.invalid:65536/v1",
    f"https://{PRIVATE}.invalid:abc/v1",
    f"https://{PRIVATE}.invalid:+443/v1",
    f"https://{PRIVATE}.invalid:443:444/v1",
    f"https://{PRIVATE}.invalid:１２３/v1",
    f"https://{PRIVATE}.invalid\\separator/v1",
    f"https://{PRIVATE}.invalid;alias/v1",
    f"https://{PRIVATE}.invalid,alias/v1",
    f"https://{PRIVATE}.invalid=alias/v1",
    f"https://{PRIVATE}.invalid..example/v1",
    f"https://.{PRIVATE}.invalid/v1",
    f"https://{PRIVATE}.invalid../v1",
    f"https://{PRIVATE}\u200binvalid/v1",
    f"https://{PRIVATE}\u202einvalid/v1",
    f"https://{PRIVATE}\u200dinvalid/v1",
    "https://./v1",
    "https://" + "s" * 64 + ".invalid/v1",
    "https://" + ".".join(["a" * 63] * 5) + "/v1",
    f"https://user:{PRIVATE}@fixture.invalid/v1",
    "https://[::1]suffix.invalid/v1",
    "https://[::1]:/v1",
    "https://[::1]:65536/v1",
    "https://[::1%25]/v1",
    "http://[::1%25]/v1",
    "http://[::1%lo]/v1",
    "http://localhost%2E/v1",
    "http://localhost%0A/v1",
    "http://localhost:/v1",
    "http://[::1]suffix.invalid/v1",
    "https://[::1%lo]/v1",
    "https://[fe80::1%25eth0%2Fother]/v1",
    "https://[fe80::1%25eth0;other]/v1",
    "https://[v1.example]/v1",
    "https://[192.0.2.1]/v1",
    "https://::1/v1",
    "https:////fixture.invalid/v1",
)
VALID = (
    "https://fixture.invalid/v1",
    "https://fixture.invalid.:443/v1",
    "https://_model-gateway.local/v1",
    "https://LOCALHOST.:00080/v1",
    "https://127.0.0.1:11434/v1",
    "https://bücher.fixture.invalid/v1",
    "https://xn--bcher-kva.fixture.invalid/v1",
    "https://例え.テスト/v1",
    "https://δοκιμή.δοκιμή/v1",
    "https://[::1]:65535/v1",
    "https://[2001:db8::1]/v1",
    "https://[::ffff:192.0.2.1]/v1",
    "https://[fe80::1%25eth0]:443/v1",
    "https://[::1%25zone_1]/v1",
    "https://fixture.invalid/a%20b/%D0%B1/%0A/%25/%2f",
    "https://bücher.fixture.invalid/%e5%ba%ad/v1",
    "http://localhost.:11434/v1",
    "http://[::1%25lo]:11434/v1",
)


@pytest.fixture
def blocked_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Real network access is forbidden in authority tests")
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    return forbidden


@pytest.mark.parametrize("endpoint", INVALID)
def test_invalid_authority_is_shared_fixed_local_refusal(endpoint, monkeypatch, blocked_network):
    monkeypatch.setattr(urllib.request, "urlopen", blocked_network)
    expected = model_endpoint_error(endpoint)
    assert expected and "PIXELFORGE_BASE_URL" in expected and PRIVATE not in expected
    monkeypatch.setenv("PIXELFORGE_BASE_URL", endpoint)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_API_KEY", KEY)
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    setup = check_model_setup()
    assert not setup["ok"]
    checks = {row["setting"]: row for row in setup["checks"]}
    assert checks["PIXELFORGE_BASE_URL"] == {
        "setting": "PIXELFORGE_BASE_URL", "ok": False, "detail": expected,
    }
    assert PRIVATE not in repr(setup) and KEY not in repr(setup)
    for validate in ("validate_for_model_use", "validate_for_capability_discovery"):
        settings = Settings(base_url=endpoint, model="fixture", api_key=KEY)
        with pytest.raises(ValueError) as err:
            getattr(settings, validate)()
        assert str(err.value) == expected
    # Credential and anonymous direct callers reject before a request. The
    # former preserves constructor admission; the latter validates each use.
    with pytest.raises(ValueError) as err:
        OpenAICompatibleProvider(endpoint, "fixture", KEY)
    assert str(err.value) == expected
    direct = OpenAICompatibleProvider(endpoint, "fixture")
    for operation in (lambda: direct.complete(MESSAGES, []), direct.discover_capabilities):
        with pytest.raises(ProviderError) as err:
            operation()
        assert str(err.value) == expected
    # A mutable provider cannot introduce a changed invalid authority later.
    direct = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture", KEY)
    direct.base_url = endpoint
    with pytest.raises(ProviderError) as err:
        direct.complete(MESSAGES, [])
    assert str(err.value) == expected


@pytest.mark.parametrize("endpoint", VALID)
def test_valid_literal_authority_and_encoded_path_retained_without_rewrite(
    endpoint, monkeypatch, blocked_network,
):
    assert model_endpoint_error(endpoint) is None
    monkeypatch.setenv("PIXELFORGE_BASE_URL", endpoint)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.setenv("PIXELFORGE_API_KEY", KEY)
    assert check_model_setup()["ok"] is True
    settings = Settings.from_env()
    settings.validate_for_model_use()
    assert settings.base_url == endpoint
    observed = []
    def mock(request, timeout):
        observed.append((request.full_url, request.host, request.selector, request.get_method(),
                         dict(request.header_items()).get("Authorization"), timeout))
        assert request.host == unquote(urlsplit(endpoint).netloc)
        assert request.selector.isascii()
        assert "\r" not in request.selector and "\n" not in request.selector
        return io.BytesIO(MODELS if request.full_url.endswith("/models") else REPLY)
    class FakeDirectOpener:
        open = staticmethod(mock)

    monkeypatch.setattr(urllib.request, "urlopen", mock)
    monkeypatch.setattr(urllib.request, "build_opener", lambda _proxy: FakeDirectOpener())
    provider = OpenAICompatibleProvider(endpoint, "fixture", KEY, 10)
    assert provider.complete(MESSAGES, []).content == "Mock offline reply"
    result = provider.discover_capabilities()
    assert result.endpoint == endpoint and result.models and result.chat_completions
    assert [row[0] for row in observed] == [
        endpoint + "/chat/completions", endpoint + "/models", endpoint + "/chat/completions",
    ]
    assert [row[3] for row in observed] == ["POST", "GET", "POST"]
    assert all(row[4] == "Bearer " + KEY and row[5] == 10 for row in observed)


@pytest.mark.parametrize("endpoint",[
    "http://127.0.0.1.:11434/v1", "http://localhost.fixture.invalid/v1",
    "http://[2001:db8::1%25eth0]:11434/v1",
    "http://ｌｏｃａｌｈｏｓｔ:11434/v1",
])
def test_authority_validity_does_not_expand_lexical_credential_loopback_policy(endpoint):
    assert model_endpoint_error(endpoint) is None
    # An IDNA transformation or a DNS-looking alias does not authorize
    # plaintext credentials, regardless of what it might resolve to.
    with pytest.raises(ValueError, match="API keys require HTTPS"):
        Settings(base_url=endpoint, model="fixture", api_key=KEY).validate_for_model_use()
    with pytest.raises(ValueError, match="API keys require HTTPS"):
        OpenAICompatibleProvider(endpoint, "fixture", KEY)
    # Explicit anonymous remote HTTP remains supported by the established policy.
    Settings(base_url=endpoint, model="fixture").validate_for_model_use()


GUARD = r'''
import io,json,os,sys,urllib.request
events=os.environ["PF_AUTHORITY_EVENTS"]
def record(event):
    with open(events,"a",encoding="ascii") as out:
        out.write(json.dumps(event,ensure_ascii=True)+"\n")
def audit(event,args):
    if event.startswith(("socket.","subprocess.")) or event in (
        "os.exec","os.fork","os.forkpty","os.posix_spawn","os.system"):
        record(["FORBIDDEN"])
        raise AssertionError("real network/native process forbidden")
sys.addaudithook(audit)
def mock(request,timeout):
    record(["mock",request.host,request.selector,request.get_method(),
            request.has_header("Authorization") or "Authorization" in dict(request.header_items())])
    payload=(b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
             else b'{"choices":[{"message":{"content":"Synthetic reply"}}]}')
    return io.BytesIO(payload)
class FakeDirectOpener:
    open=staticmethod(mock)
urllib.request.urlopen=mock
urllib.request.build_opener=lambda _proxy: FakeDirectOpener()
record(["guard"])
'''

@pytest.fixture
def module_call(tmp_path):
    guard = tmp_path / "guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(GUARD, encoding="ascii")
    events = tmp_path / "events"
    def run(endpoint, *args, code=0):
        events.unlink(missing_ok=True)
        env = {
            "PYTHONPATH": os.pathsep.join((str(guard), str(ROOT / "src"))),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "ascii", "PYTHONUTF8": "1",
            "PIXELFORGE_BASE_URL": endpoint, "PIXELFORGE_MODEL": "fixture",
            "PIXELFORGE_API_KEY": KEY, "PIXELFORGE_TIMEOUT": "10", "PIXELFORGE_MAX_STEPS": "8",
            "PF_AUTHORITY_EVENTS": str(events),
        }
        if os.name == "nt":
            for name in ("SYSTEMROOT", "WINDIR"):
                if name in os.environ:
                    env[name] = os.environ[name]
        result = subprocess.run(
            [sys.executable, "-B", "-m", "pixelforge.cli", *map(str, args)],
            cwd=tmp_path, env=env, timeout=20, capture_output=True, check=False,
        )
        trace = [json.loads(line) for line in events.read_text().splitlines()]
        assert trace[0] == ["guard"] and ["FORBIDDEN"] not in trace
        assert result.returncode == code, (args, code, result.returncode, result.stdout, result.stderr)
        assert KEY.encode() not in result.stdout + result.stderr
        assert b"Traceback" not in result.stdout + result.stderr
        return result, trace
    return run


@pytest.mark.parametrize("endpoint", [
    f"https://{PRIVATE}%0ainvalid/v1", f"https://{PRIVATE}%2finvalid/v1",
    f"https://{PRIVATE}%40invalid/v1", f"https://{PRIVATE}.invalid:/v1",
    "https://[::1%25]/v1", "https://[v1.example]/v1",
])
def test_actual_module_invalid_authority_no_provider_or_workspace(endpoint, module_call, tmp_path):
    workspace = tmp_path / "never-created"
    result, trace = module_call(endpoint, "check-config", code=2)
    assert trace == [["guard"]]
    report = json.loads(result.stdout)
    assert not report["ok"]
    assert PRIVATE.encode() not in result.stdout + result.stderr
    for command in ("plan", "ask", "diagnose"):
        args = [command]
        if command != "diagnose":
            args.extend(("--prompt", "Make a tiny pixel garden."))
        if command == "ask":
            args.extend(("--workspace", workspace))
        result, trace = module_call(endpoint, *args, code=1)
        assert trace == [["guard"]] and result.stdout == b""
        assert b"PIXELFORGE_BASE_URL" in result.stderr
        assert PRIVATE.encode() not in result.stdout + result.stderr
        assert not workspace.exists()
    result, trace = module_call(endpoint, "plan", "--preview", "--prompt", "A pixel garden.")
    assert trace == [["guard"]] and result.stdout


@pytest.mark.parametrize("endpoint", [
    "https://bücher.fixture.invalid/%D0%B1/v1",
    "https://[fe80::1%25eth0]:443/a%0A/v1",
    "http://[::1%25lo]:11434/v1",
])
def test_actual_module_valid_idn_scoped_ipv6_and_encoded_path_mock(endpoint, module_call):
    result, trace = module_call(endpoint, "diagnose")
    data = json.loads(result.stdout)
    assert data["endpoint"] == endpoint and data["models"] and data["chat_completions"]
    requests = trace[1:]
    assert [item[3] for item in requests] == ["GET", "POST"]
    assert all(item[1] == unquote(urlsplit(endpoint).netloc) for item in requests)
    assert all(item[2].isascii() and "\n" not in item[2] and "\r" not in item[2] for item in requests)
    assert all(item[4] is True for item in requests)
