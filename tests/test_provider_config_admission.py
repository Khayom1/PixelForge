"""Credential and selected model-command admission, entirely synthetic/offline."""
from __future__ import annotations

import io
import json
import os
import socket
import subprocess
import sys
import traceback
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.config import MAX_API_KEY_LENGTH, Settings, api_key_error, check_model_setup
from pixelforge.provider import OpenAICompatibleProvider, ProviderError

PRIVATE = "synthetic-credential-canary"
ENDPOINT = "https://provider-fixture.invalid/v1"
CREDENTIAL_TRANSPORT_ERROR = "API keys require HTTPS; plain HTTP is allowed only for loopback providers."
ROOT = Path(__file__).resolve().parents[1]
MESSAGES = [{"role": "user", "content": "A pixel garden."}]
MODELS = b'{"data":[{"id":"fixture-model"}]}'
REPLY = b'{"choices":[{"message":{"content":"Synthetic offline reply."}}]}'


@pytest.fixture
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Real network access forbidden in provider admission test")
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    return forbidden


@pytest.mark.parametrize("key", [
    False, True, 0, 42, [], {}, b"synthetic-bytes",
    " " + PRIVATE, PRIVATE + " ", PRIVATE + " token",
    PRIVATE + "\t", PRIVATE + "\r\n", PRIVATE + "\x00", PRIVATE + "\x7f",
    PRIVATE + " тоҷикӣ", PRIVATE + "\udcff", "a" * (MAX_API_KEY_LENGTH+1),
])
def test_shared_shape_rejects_invalid_opaque_key_without_echo_or_transport(key, monkeypatch, no_network):
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    expected=api_key_error(key)
    assert expected and "PIXELFORGE_API_KEY" in expected
    for validate in ("validate_for_model_use","validate_for_capability_discovery"):
        settings=Settings(base_url=ENDPOINT,model="fixture-model",api_key=key)
        with pytest.raises(ValueError) as err:
            getattr(settings,validate)()
        assert str(err.value)==expected
        assert PRIVATE not in "".join(traceback.format_exception(err.value))
    with pytest.raises(ValueError) as err:
        OpenAICompatibleProvider(ENDPOINT,"fixture-model",key)
    assert str(err.value)==expected
    assert PRIVATE not in "".join(traceback.format_exception(err.value))


@pytest.mark.parametrize("key",[None,"",PRIVATE,PRIVATE+"-._~+/=!:","x"*MAX_API_KEY_LENGTH])
def test_valid_keys_preserve_exact_header_or_anonymous_use(key,monkeypatch,no_network):
    requests=[]
    def mock(request,timeout):
        requests.append((request.full_url,dict(request.header_items()).get("Authorization"),timeout))
        return io.BytesIO(REPLY)
    monkeypatch.setattr(urllib.request,"urlopen",mock)
    settings=Settings(base_url=ENDPOINT,model="fixture-model",api_key=key,timeout_seconds=5)
    settings.validate_for_model_use()
    assert api_key_error(key) is None
    assert PRIVATE not in repr(settings) and ENDPOINT not in repr(settings)
    provider=OpenAICompatibleProvider(settings.base_url,settings.model,settings.api_key,settings.timeout_seconds)
    assert provider.complete(MESSAGES,[]).content=="Synthetic offline reply."
    assert requests==[(ENDPOINT+"/chat/completions",None if not key else "Bearer "+key,5)]


def test_environment_precedence_offline_setup_deliberately_does_not_read_key(monkeypatch):
    monkeypatch.setenv("PIXELFORGE_MODEL","fixture-model")
    monkeypatch.setenv("PIXELFORGE_BASE_URL","http://fixture.invalid/v1/")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT","7.5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS","99")
    monkeypatch.setenv("OPENAI_API_KEY","synthetic-unrelated-other-environment")
    monkeypatch.setenv("PIXELFORGE_API_KEY",PRIVATE+"\n")
    original_getenv=os.getenv
    observed=[]
    def audited_getenv(name,default=None):
        observed.append(name)
        if name in ("PIXELFORGE_API_KEY","OPENAI_API_KEY"):
            pytest.fail("Offline check-config must not read any credential")
        return original_getenv(name,default)
    with monkeypatch.context() as context:
        context.setattr(os,"getenv",audited_getenv)
        setup=check_model_setup()
    assert setup["ok"] is True
    assert all(check["setting"]!="PIXELFORGE_API_KEY" for check in setup["checks"])
    assert "credentials and model availability were not checked" in setup["note"]
    assert PRIVATE not in repr(setup)
    assert "PIXELFORGE_API_KEY" not in observed
    # Explicit PixelForge env is the only source; never adopt a generic key.
    settings=Settings.from_env()
    assert settings.api_key==PRIVATE+"\n"
    assert settings.base_url=="http://fixture.invalid/v1"
    assert settings.timeout_seconds==7.5 and settings.max_agent_steps==32
    with pytest.raises(ValueError,match="PIXELFORGE_API_KEY"):
        settings.validate_for_model_use()
    monkeypatch.setenv("PIXELFORGE_API_KEY","")
    assert Settings.from_env().api_key is None
    monkeypatch.delenv("PIXELFORGE_API_KEY")
    assert Settings.from_env().api_key is None
    # Repr also does not expose an invalid URL's embedded credential.
    malformed=Settings(base_url="https://user:"+PRIVATE+"@fixture.invalid/v1",model="fixture")
    assert PRIVATE not in repr(malformed)


@pytest.mark.parametrize("endpoint",[
    "https://fixture.invalid/v1","http://127.0.0.1:11434/v1","http://127.1.2.3/v1",
    "http://[::1]/v1","http://LOCALHOST./v1",
])
def test_shared_setting_transport_accepts_existing_allowed_endpoints(endpoint):
    for model in ("","fixture-model"):
        settings=Settings(base_url=endpoint,model=model,api_key=PRIVATE)
        settings.validate_for_capability_discovery()
        if model:
            settings.validate_for_model_use()
        assert OpenAICompatibleProvider(endpoint,model,PRIVATE).api_key==PRIVATE


@pytest.mark.parametrize("endpoint",["http://fixture.invalid/v1","http://192.0.2.10/v1",
                                    "http://localhost.fixture.invalid/v1","http://[2001:db8::1]/v1"])
def test_remote_plaintext_credentials_fail_before_workspace_or_provider(endpoint):
    settings=Settings(base_url=endpoint,model="fixture-model",api_key=PRIVATE)
    with pytest.raises(ValueError) as err:
        settings.validate_for_model_use()
    assert str(err.value)==CREDENTIAL_TRANSPORT_ERROR
    with pytest.raises(ValueError) as err:
        Settings(base_url=endpoint,model="",api_key=PRIVATE).validate_for_capability_discovery()
    assert str(err.value)==CREDENTIAL_TRANSPORT_ERROR
    with pytest.raises(ValueError,match="HTTPS"):
        OpenAICompatibleProvider(endpoint,"fixture-model",PRIVATE)
    # Existing uncredentialed remote HTTP capability remains permitted.
    Settings(base_url=endpoint,model="",api_key=None).validate_for_capability_discovery()


@pytest.mark.parametrize(("initial_endpoint","initial_key","field","mutation","expected"), [
    (ENDPOINT,PRIVATE,"base_url","http://fixture.invalid/v1",CREDENTIAL_TRANSPORT_ERROR),
    ("http://fixture.invalid/v1",None,"api_key",PRIVATE,CREDENTIAL_TRANSPORT_ERROR),
    (ENDPOINT,PRIVATE,"api_key",PRIVATE+"\n","PIXELFORGE_API_KEY"),
    (ENDPOINT,None,"api_key",False,"PIXELFORGE_API_KEY"),
    (ENDPOINT,PRIVATE,"timeout_seconds",float("nan"),"PIXELFORGE_TIMEOUT"),
])
def test_mutated_provider_is_revalidated_before_each_operation(
    initial_endpoint,initial_key,field,mutation,expected,monkeypatch,no_network
):
    monkeypatch.setattr(urllib.request,"urlopen",no_network)
    provider=OpenAICompatibleProvider(initial_endpoint,"fixture-model",initial_key)
    setattr(provider,field,mutation)
    for selected in (lambda:provider.complete(MESSAGES,[]),provider.discover_capabilities):
        with pytest.raises(ProviderError) as err:
            selected()
        assert expected in str(err.value)
        assert PRIVATE not in str(err.value)


@pytest.mark.parametrize(("field","mutation"),[
    ("base_url","https://other-fixture.invalid/v1"),
    ("base_url","http://other-fixture.invalid/v1"),
    ("api_key","synthetic-replacement"),
    ("model","different-fixture"),
    ("timeout_seconds",20),
])
def test_mid_discovery_reconfiguration_never_sends_second_request(field,mutation,monkeypatch,no_network):
    provider=OpenAICompatibleProvider(ENDPOINT,"fixture-model",PRIVATE,10)
    requests=[]
    def mock(request,timeout):
        requests.append((request.full_url,dict(request.header_items()).get("Authorization"),timeout))
        assert len(requests)==1, "Unexpected second provider probe after setting change"
        setattr(provider,field,mutation)
        return io.BytesIO(MODELS)
    monkeypatch.setattr(urllib.request,"urlopen",mock)
    result=provider.discover_capabilities()
    assert requests==[(ENDPOINT+"/models","Bearer "+PRIVATE,10)]
    assert result.endpoint==ENDPOINT and result.models and not result.chat_completions
    assert result.model_ids==("fixture-model",)
    assert any("settings changed" in item and "chat probe skipped" in item for item in result.diagnostics)
    assert PRIVATE not in repr(result)


@pytest.mark.parametrize("command",["ask","plan","diagnose"])
@pytest.mark.parametrize(("endpoint","key"),[(ENDPOINT,PRIVATE+"\n"),("http://fixture.invalid/v1",PRIVATE)])
def test_cli_admission_before_provider_workspace_or_output(command,endpoint,key,tmp_path,monkeypatch,capsys,no_network):
    monkeypatch.setattr(cli,"OpenAICompatibleProvider",no_network)
    monkeypatch.setattr(cli,"Workspace",no_network)
    monkeypatch.setenv("PIXELFORGE_BASE_URL",endpoint)
    monkeypatch.setenv("PIXELFORGE_MODEL","fixture-model")
    monkeypatch.setenv("PIXELFORGE_API_KEY",key)
    monkeypatch.setenv("PIXELFORGE_TIMEOUT","10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS","8")
    workspace=tmp_path/"never-create"
    args=["pixelforge",command]
    if command!="diagnose": args+=["--prompt","A tiny pixel garden."]
    if command=="ask": args+=["--workspace",str(workspace)]
    monkeypatch.setattr(sys,"argv",args)
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code==1
    result=capsys.readouterr()
    assert result.out=="" and PRIVATE not in result.err and "fixture.invalid" not in result.err
    assert ("PIXELFORGE_API_KEY" if "\n" in key else "API keys require HTTPS") in result.err
    assert not workspace.exists()


class _FailingSink(io.StringIO):
    def __init__(self,kind):
        super().__init__()
        self.kind=kind
    def write(self,text):
        if self.kind=="write":raise OSError("synthetic-private-output")
        if self.kind=="short":return super().write(text[:3])
        return super().write(text)
    def flush(self):
        if self.kind=="flush":raise OSError("synthetic-private-output")
        return super().flush()


@pytest.mark.parametrize("failure",["write","short","flush"])
def test_diagnose_late_report_output_failure_never_retries(monkeypatch,capsys,no_network,failure):
    monkeypatch.setenv("PIXELFORGE_BASE_URL",ENDPOINT)
    monkeypatch.setenv("PIXELFORGE_MODEL","fixture-model")
    monkeypatch.setenv("PIXELFORGE_API_KEY",PRIVATE)
    monkeypatch.setattr(sys,"argv",["pixelforge","diagnose"])
    requests=[]
    def mock(request,timeout):
        requests.append(request.full_url)
        return io.BytesIO(MODELS if request.full_url.endswith("/models") else REPLY)
    monkeypatch.setattr(urllib.request,"urlopen",mock)
    with monkeypatch.context() as context:
        context.setattr(sys,"stdout",_FailingSink(failure))
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code==2
    assert requests==[ENDPOINT+"/models",ENDPOINT+"/chat/completions"]
    err=capsys.readouterr().err
    assert "could not write the complete reply" in err
    assert "may already have completed" in err
    assert "synthetic-private-output" not in err and PRIVATE not in err


GUARD = r'''
import io, json, os, socket, sys, urllib.request
event_file=os.environ["PF_SYNTH_EVENTS"]
def record(obj):
    with open(event_file,"a",encoding="ascii") as stream:
        stream.write(json.dumps(obj,ensure_ascii=True)+"\n")
def deny(name,args):
    if name.startswith(("socket.","subprocess.")) or name in ("os.exec","os.fork","os.forkpty","os.posix_spawn","os.system"):
        record(["FORBIDDEN"])
        raise AssertionError("network/native execution forbidden")
sys.addaudithook(deny)
read_env=os.getenv
def getenv(name,default=None):
    if name in ("PIXELFORGE_API_KEY","OPENAI_API_KEY"):
        record(["credential-read",name])
    return read_env(name,default)
os.getenv=getenv
def mock(request,timeout):
    auth=dict(request.header_items()).get("Authorization")
    expected=os.environ.get("PIXELFORGE_API_KEY") or None
    record(["mock",request.get_method(),request.full_url.rsplit("/",1)[-1],
            auth is not None,auth == ("Bearer "+expected if expected else None),timeout])
    body=(b'{"data":[{"id":"fixture-model"}]}' if request.full_url.endswith("/models")
          else b'{"choices":[{"message":{"content":"Synthetic offline reply."}}]}')
    return io.BytesIO(body)
urllib.request.urlopen=mock
record(["guard"])
'''

@pytest.fixture
def module_call(tmp_path):
    guard=tmp_path/"guard";guard.mkdir()
    (guard/"sitecustomize.py").write_text(GUARD,encoding="ascii")
    event_file=tmp_path/"events"
    def run(*args,key=PRIVATE,endpoint=ENDPOINT,model="fixture-model",stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,close=None,code=0):
        event_file.unlink(missing_ok=True)
        env={"PYTHONPATH":os.pathsep.join((str(guard),str(ROOT/"src"))),
             "PYTHONDONTWRITEBYTECODE":"1","PYTHONIOENCODING":"ascii","PYTHONUTF8":"1",
             "PIXELFORGE_BASE_URL":endpoint,"PIXELFORGE_MODEL":model,
             "PIXELFORGE_TIMEOUT":"10","PIXELFORGE_MAX_STEPS":"8",
             "OPENAI_API_KEY":"synthetic-unrelated-credential","PF_SYNTH_EVENTS":str(event_file)}
        if os.name=="nt":
            for name in ("SYSTEMROOT","WINDIR"):
                if name in os.environ:env[name]=os.environ[name]
        if key is not None:env["PIXELFORGE_API_KEY"]=key
        kwargs={} if close is None else {"preexec_fn":lambda:os.close(close)}
        r=subprocess.run([sys.executable,"-B","-m","pixelforge.cli",*map(str,args)],
                         check=False,cwd=tmp_path,env=env,stdout=stdout,stderr=stderr,timeout=20,**kwargs)
        events=[json.loads(line) for line in event_file.read_text().splitlines()]
        assert events[0]==["guard"] and ["FORBIDDEN"] not in events
        assert r.returncode==code,(args,r.returncode,r.stdout,r.stderr,events)
        body=(r.stdout or b"")+(r.stderr or b"")
        assert PRIVATE.encode() not in body and b"synthetic-unrelated-credential" not in body
        assert b"Traceback" not in body
        assert not any(e==["credential-read","OPENAI_API_KEY"] for e in events)
        return r,events
    return run


def test_actual_module_entry_offline_commands_do_not_read_keys_or_contact_provider(module_call):
    for args in (("check-config",),("plan","--preview","--prompt","A pixel garden."),("guide","--lang","en")):
        result,events=module_call(*args,key=PRIVATE+"\n")
        assert events==[["guard"]]
        assert result.stdout


@pytest.mark.parametrize("key",[None,"",PRIVATE])
def test_actual_diagnose_preserves_json_and_optional_model_discovery(module_call,key):
    for model in ("","fixture-model"):
        result,events=module_call("diagnose",key=key,model=model)
        data=json.loads(result.stdout)
        assert set(data)=={"endpoint","models","chat_completions","model_ids","diagnostics"}
        assert data["models"] is True and data["chat_completions"] is bool(model)
        calls=[e for e in events if e[0]=="mock"]
        assert [e[1] for e in calls]==(["GET","POST"] if model else ["GET"])
        assert all(e[3] is bool(key) and e[4] is True and e[5]==10 for e in calls)


def test_actual_bad_key_and_insecure_transport_do_not_create_workspace(module_call,tmp_path):
    workspace=tmp_path/"never-created-workspace"
    for endpoint,key in ((ENDPOINT,PRIVATE+"\n"),("http://fixture.invalid/v1",PRIVATE)):
        for command in ("ask","plan","diagnose"):
            args=[command]
            if command!="diagnose":args+=["--prompt","Make a 2D pixel-art garden."]
            if command=="ask":args+=["--workspace",str(workspace)]
            result,events=module_call(*args,key=key,endpoint=endpoint,code=1)
            assert result.stdout==b"" and b"PixelForge error:" in result.stderr
            assert not any(e[0]=="mock" for e in events)
            assert not workspace.exists()


@pytest.mark.skipif(os.name!="posix",reason="native closed descriptors require POSIX preexec")
def test_actual_diagnose_stdout_absent_and_config_error_stderr_absent(module_call):
    result,events=module_call("diagnose",close=1,code=2)
    assert result.stdout==b"" and b"no model request was made" in result.stderr
    assert events==[["guard"]]
    result,events=module_call("diagnose",close=2,key=PRIVATE+"\n",code=1)
    assert result.stdout==b"" and result.stderr==b""
    assert not any(e[0]=="mock" for e in events)


@pytest.mark.skipif(not Path("/dev/full").exists(),reason="requires native failing output destination")
def test_actual_diagnose_failing_stdout_reports_once_after_mock_probes(module_call):
    with open("/dev/full","wb") as bad:
        result,events=module_call("diagnose",stdout=bad,code=2)
    assert b"could not write the complete reply" in result.stderr
    assert b"may already have completed" in result.stderr
    assert len([e for e in events if e[0]=="mock"])==2
