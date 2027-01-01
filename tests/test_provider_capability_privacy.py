"""Synthetic credential echo must not become a shareable capability field."""
from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import urllib.request
from dataclasses import asdict
from pathlib import Path

import pytest

from pixelforge.provider import OpenAICompatibleProvider

ROOT = Path(__file__).resolve().parents[1]
KEY = "synthetic-capability-echo-canary"
ENDPOINT = "https://capability-fixture.invalid/v1"
OMITTED = "<endpoint omitted>"
ENCODED_KEY = "".join(f"%{ord(char):02X}" for char in KEY)
REPLY = b'{"choices":[{"message":{"content":"Synthetic chat probe."}}]}'


@pytest.fixture
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Actual network access forbidden")
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)


def scripted_list(monkeypatch, model_ids, requests=None, mutate=None):
    if requests is None:
        requests = []
    def mock(request, timeout):
        requests.append((request.full_url, request.get_method(), timeout))
        if request.full_url.endswith("/models"):
            if mutate is not None:
                mutate()
            return io.BytesIO(json.dumps({"data": [{"id":i} for i in model_ids]},
                                         ensure_ascii=True).encode())
        return io.BytesIO(REPLY)
    monkeypatch.setattr(urllib.request, "urlopen", mock)
    return requests


def test_literal_and_percent_encoded_echo_withheld_other_ids_exact(monkeypatch,no_network):
    ids = ["model-A",KEY,"echo-"+KEY,ENCODED_KEY,"модель", "model-A",KEY,"model-B"]
    calls=scripted_list(monkeypatch,ids)
    provider=OpenAICompatibleProvider(ENDPOINT,"fixture",KEY,5)
    result=provider.discover_capabilities()
    assert result.models and result.chat_completions
    assert result.endpoint==ENDPOINT
    assert result.model_ids==("model-A","модель","model-B")
    assert calls==[(ENDPOINT+"/models","GET",5),(ENDPOINT+"/chat/completions","POST",5)]
    assert "/models returned 8 model id(s)." in result.diagnostics
    assert "/models contained 6 distinct model id(s); repeated ids omitted." in result.diagnostics
    assert "Model list display omitted 3 distinct id(s) containing credential-like text." in result.diagnostics
    rendered=json.dumps(asdict(result),ensure_ascii=False)
    assert KEY not in rendered and ENCODED_KEY not in rendered and KEY not in repr(result)


def test_filter_before_cap_preserves_first_hundred_displayable_ids(monkeypatch,no_network):
    hidden=[f"hidden-{KEY}-{n}" for n in range(120)]
    visible=[f"visible-{n}" for n in range(105)]
    scripted_list(monkeypatch,hidden+visible+hidden[:3])
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert result.models and not result.chat_completions
    assert result.model_ids==tuple(visible[:100])
    assert "Model list display omitted 120 distinct id(s) containing credential-like text." in result.diagnostics
    assert "Model list display limited to the first 100 distinct ids." in result.diagnostics
    assert "/models returned 228 model id(s)." in result.diagnostics
    assert KEY not in repr(result)


def test_echo_after_display_cap_is_still_detected_without_hiding_safe_ids(monkeypatch,no_network):
    visible=[f"visible-{n}" for n in range(110)]
    mixed_encoding="%"+f"{ord(KEY[0]):02x}"+KEY[1:]
    scripted_list(monkeypatch,visible+[mixed_encoding,KEY])
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert result.models and result.model_ids==tuple(visible[:100])
    assert "Model list display omitted 2 distinct id(s) containing credential-like text." in result.diagnostics
    assert "Model list display limited to the first 100 distinct ids." in result.diagnostics


def test_json_escaped_echo_and_opaque_percent_bearing_key(monkeypatch,no_network):
    key="opaque%2Ftoken+/="
    encoded="".join(f"%{ord(char):02X}" for char in key)
    # A raw JSON escape is decoded into the same literal credential before
    # the display guard. The credential itself can contain percent signs.
    escaped=r"\u006f"+key[1:]
    body=('{"data":[{"id":"'+escaped+'"},{"id":"prefix-'+encoded+'"},{"id":"safe"}]}').encode()
    monkeypatch.setattr(urllib.request,"urlopen",lambda request,timeout:io.BytesIO(body))
    result=OpenAICompatibleProvider(ENDPOINT,"",key).discover_capabilities()
    assert result.models and result.model_ids==("safe",)
    assert "Model list display omitted 2 distinct id(s) containing credential-like text." in result.diagnostics
    assert key not in repr(result) and encoded not in repr(result)


def test_error_envelope_with_echo_does_not_certify_list_or_emit_raw_error(monkeypatch,no_network):
    body=json.dumps({"error":{"message":KEY},"data":[{"id":KEY},{"id":"safe"}]}).encode()
    monkeypatch.setattr(urllib.request,"urlopen",lambda request,timeout:io.BytesIO(body))
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert not result.models and result.model_ids==()
    assert "/models returned an error envelope." in result.diagnostics
    assert KEY not in repr(result)


@pytest.mark.parametrize("endpoint",[
    f"https://capability-fixture.invalid/{KEY}/v1",
    f"https://capability-fixture.invalid/{ENCODED_KEY}/v1",
])
def test_endpoint_echo_display_omitted_transport_url_unchanged(monkeypatch,no_network,endpoint):
    requests=scripted_list(monkeypatch,["fixture"])
    result=OpenAICompatibleProvider(endpoint,"",KEY,5).discover_capabilities()
    assert result.endpoint==OMITTED
    assert result.models and result.model_ids==("fixture",)
    assert requests==[(endpoint+"/models","GET",5)]
    assert "Configured endpoint display omitted because it contains credential-like text." in result.diagnostics
    assert KEY not in repr(result) and ENCODED_KEY not in repr(result)


def test_short_token_conservative_filter_does_not_rewrite_or_drop_unmatched_ids(monkeypatch,no_network):
    # x occurs in fixture host, xray, and ordinary relax. Withholding them may
    # be a false positive; retaining the remaining exact identifiers is useful.
    scripted_list(monkeypatch,["xray","safe-model","relax","x","other","safe-model"])
    result=OpenAICompatibleProvider(ENDPOINT,"","x").discover_capabilities()
    assert result.endpoint==OMITTED
    assert result.models and result.model_ids==("safe-model","other")
    assert "Model list display omitted 3 distinct id(s) containing credential-like text." in result.diagnostics


def test_all_withheld_ids_still_shape_valid_but_no_selectable_display(monkeypatch,no_network):
    scripted_list(monkeypatch,[KEY,KEY,ENCODED_KEY])
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert result.models and result.model_ids==()
    assert "Model list display omitted 2 distinct id(s) containing credential-like text." in result.diagnostics
    assert KEY not in repr(result) and ENCODED_KEY not in repr(result)


@pytest.mark.parametrize("key",[None,""])
def test_no_credential_preserves_opaque_ids_and_endpoint_without_general_redaction(monkeypatch,no_network,key):
    endpoint=f"https://capability-fixture.invalid/{KEY}/v1"
    ids=[KEY,ENCODED_KEY,"モデル","model.with%20literal"]
    scripted_list(monkeypatch,ids)
    result=OpenAICompatibleProvider(endpoint,"",key).discover_capabilities()
    assert result.models and result.endpoint==endpoint and result.model_ids==tuple(ids)
    assert not any("credential-like text" in item for item in result.diagnostics)


def test_malformed_model_list_still_invalidates_all_without_credential_echo(monkeypatch,no_network):
    scripted_list(monkeypatch,["valid",KEY,False])
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert not result.models and result.model_ids==()
    assert "/models returned a malformed model list." in result.diagnostics
    assert KEY not in repr(result)


def test_discovery_configuration_change_uses_original_credential_and_endpoint_projection(monkeypatch,no_network):
    endpoint=f"https://capability-fixture.invalid/{KEY}/v1"
    provider=OpenAICompatibleProvider(endpoint,"fixture",KEY,7)
    def change():
        provider.base_url="https://other-fixture.invalid/v1"
        provider.api_key="synthetic-replacement-key"
        provider.model="other"
    calls=scripted_list(monkeypatch,[KEY,"valid"],mutate=change)
    result=provider.discover_capabilities()
    assert calls==[(endpoint+"/models","GET",7)]
    assert result.endpoint==OMITTED and result.models and not result.chat_completions
    assert result.model_ids==("valid",)
    assert "Provider settings changed during capability discovery; chat probe skipped." in result.diagnostics
    assert KEY not in repr(result)


def test_literal_comparison_case_sensitive_and_preserves_unrelated_percent_ids(monkeypatch,no_network):
    ids=[KEY.upper(),"opaque%20name","fixture"]
    scripted_list(monkeypatch,ids)
    result=OpenAICompatibleProvider(ENDPOINT,"",KEY).discover_capabilities()
    assert result.model_ids==tuple(ids)
    # A credential may be transformed in arbitrary ways; this is not a
    # promise to detect every encoding or a general anonymization filter.
    assert not any("credential-like text" in item for item in result.diagnostics)


def test_chat_reply_credential_content_is_not_projected_into_capability_report(monkeypatch,no_network):
    def mock(request,timeout):
        if request.full_url.endswith("/models"):
            return io.BytesIO(b'{"data":[{"id":"fixture"}]}')
        return io.BytesIO(json.dumps({"choices":[{"message":{"content":KEY}}]}).encode())
    monkeypatch.setattr(urllib.request,"urlopen",mock)
    result=OpenAICompatibleProvider(ENDPOINT,"fixture",KEY).discover_capabilities()
    assert result.models and result.chat_completions and result.model_ids==("fixture",)
    assert KEY not in repr(result)


GUARD=r'''
import io,json,os,sys,urllib.request
marker=os.environ["PF_ECHO_EVENTS"]
key=os.environ.get("PIXELFORGE_API_KEY") or "synthetic-capability-echo-canary"
encoded="".join(f"%{ord(char):02X}" for char in key)
def event(value):
    with open(marker,"a",encoding="ascii") as out:
        out.write(json.dumps(value)+"\n")
def audit(name,args):
    if name.startswith(("socket.","subprocess.")) or name in (
        "os.exec","os.fork","os.forkpty","os.posix_spawn","os.system"):
        event(["FORBIDDEN"])
        raise AssertionError("real network or native process forbidden")
sys.addaudithook(audit)
def mocked(request,timeout):
    # Count requests/endpoint identity only; never write the header or URL.
    auth=dict(request.header_items()).get("Authorization")
    expected=os.environ.get("PIXELFORGE_API_KEY") or None
    event(["mock",request.get_method(),auth==("Bearer "+expected if expected else None),timeout])
    if request.full_url.endswith("/models"):
        payload={"data":[{"id":"valid-one"},{"id":key},{"id":"echo-"+key},{"id":encoded},{"id":"valid-two"}]}
    else:
        payload={"choices":[{"message":{"content":key}}]}
    return io.BytesIO(json.dumps(payload).encode())
urllib.request.urlopen=mocked
event(["guard"])
'''


@pytest.mark.parametrize("model",["","fixture"])
@pytest.mark.parametrize("endpoint",[f"https://capability-fixture.invalid/{KEY}/v1",
                                    f"https://capability-fixture.invalid/{ENCODED_KEY}/v1"])
def test_actual_diagnose_json_omits_credential_echo_preserves_other_data(tmp_path,model,endpoint):
    guard=tmp_path/"guard";guard.mkdir()
    (guard/"sitecustomize.py").write_text(GUARD,encoding="ascii")
    marker=tmp_path/"events"
    env={"PYTHONPATH":os.pathsep.join((str(guard),str(ROOT/"src"))),
         "PYTHONDONTWRITEBYTECODE":"1","PYTHONIOENCODING":"ascii","PYTHONUTF8":"1",
         "PIXELFORGE_BASE_URL":endpoint,"PIXELFORGE_MODEL":model,"PIXELFORGE_API_KEY":KEY,
         "PIXELFORGE_TIMEOUT":"5","PIXELFORGE_MAX_STEPS":"8","PF_ECHO_EVENTS":str(marker)}
    if os.name=="nt":
        for name in ("SYSTEMROOT","WINDIR"):
            if name in os.environ:env[name]=os.environ[name]
    result=subprocess.run([sys.executable,"-B","-m","pixelforge.cli","diagnose"],
                          cwd=tmp_path,env=env,capture_output=True,timeout=20,check=False)
    assert result.returncode==0 and result.stderr==b""
    trace=[json.loads(line) for line in marker.read_text().splitlines()]
    assert trace==[["guard"],["mock","GET",True,5]]+([["mock","POST",True,5]] if model else [])
    data=json.loads(result.stdout)
    assert set(data)=={"endpoint","models","chat_completions","model_ids","diagnostics"}
    assert data["endpoint"]==OMITTED
    assert data["models"] is True and data["chat_completions"] is bool(model)
    assert data["model_ids"]==["valid-one","valid-two"]
    assert any("omitted 3 distinct id(s)" in item for item in data["diagnostics"])
    assert KEY.encode() not in result.stdout and ENCODED_KEY.encode() not in result.stdout
