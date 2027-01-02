"""Actual CLI/provider/tool/runtime verification across independently replayed changes.

Only synthetic fixture requests are handled in memory by stdlib handlers;
network, process, generated game code, and package builds are forbidden.
"""
from __future__ import annotations

import io
import json
import os
import socket
import sys
import urllib.request
from email.message import Message
from unittest.mock import patch
from urllib.response import addinfourl

import pytest

from pixelforge import verify
from pixelforge.cli import main

ENDPOINT="http://127.0.0.1:55443/v1"
KEY="SYNTHETIC-fixed-recovered-key"
PROMPT="Inspect only the selected fictional project and report observed static status."
PRIVATE="SYNTHETIC-recovered-private-native-marker"
TOOL_URL=ENDPOINT+"/chat/completions"


def json_bytes(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")


def tool(name, identifier, arguments):
    return {"type":"function","id":identifier,
            "function":{"name":name,"arguments":json.dumps(arguments)}}


def reply(message):
    finish="tool_calls" if message.get("tool_calls") else "stop"
    return json_bytes({"choices":[{"message":message,"finish_reason":finish}]})


class Response(addinfourl):
    def __init__(self,url,body,status=200,location=None):
        headers=Message()
        headers["Content-Type"]="application/json"
        headers["Content-Length"]=str(len(body))
        if location:
            headers["Location"]=location
        super().__init__(io.BytesIO(body),headers,url,status)
        self.msg="Synthetic fixture"
        self.reads=self.closes=0

    def read(self,*args):
        self.reads+=1
        return self.fp.read(*args)

    def close(self):
        self.closes+=1
        super().close()


@pytest.fixture
def local_session(tmp_path,monkeypatch):
    project=tmp_path/"project"
    (project/"src").mkdir(parents=True)
    (project/"package.json").write_bytes(json_bytes({
        "name":"local-fictional", "scripts":{"build":"never-execute"},
    }))
    (project/"src/main.js").write_text("export {};\n",encoding="utf-8")
    (project/"package-lock.json").write_text("{}",encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    def forbidden(*_args,**_kwargs):
        pytest.fail("External network, global opener, or process was attempted.")

    for obj,name in ((socket,"getaddrinfo"),(socket,"create_connection"),
                     (socket.socket,"connect"),(socket.socket,"connect_ex"),
                     (urllib.request,"urlopen"),(urllib.request,"install_opener")):
        monkeypatch.setattr(obj,name,forbidden)
    monkeypatch.setattr("subprocess.Popen",forbidden)
    monkeypatch.setattr("subprocess.run",forbidden)
    monkeypatch.setattr(os,"system",forbidden)
    requests=[]
    responses=[]
    factories=[]
    responder=[None]
    real_build=urllib.request.build_opener

    def new_opener(*handlers):
        assert len(handlers)==1 and type(handlers[0]) is urllib.request.ProxyHandler
        assert handlers[0].proxies=={}
        factories.append(True)
        return real_build(*handlers)

    def edge(_handler,request):
        requests.append((request.full_url,request.get_method(),request.get_header("Authorization"),
                         request.host,request.data))
        assert request.host!="proxy.invalid:8080"
        response=responder[0](request,len(requests))
        responses.append(response)
        return response

    monkeypatch.setattr(urllib.request,"build_opener",new_opener)
    monkeypatch.setattr(urllib.request.HTTPHandler,"http_open",edge)
    monkeypatch.setattr(urllib.request.HTTPSHandler,"https_open",edge)
    with patch.dict(os.environ,{
        "PIXELFORGE_BASE_URL":ENDPOINT,"PIXELFORGE_MODEL":"fixture-model",
        "PIXELFORGE_API_KEY":KEY,"PIXELFORGE_TIMEOUT":"5","PIXELFORGE_MAX_STEPS":"6",
        "HTTP_PROXY":"http://proxy.invalid:8080","NO_PROXY":"other.invalid",
    },clear=True):
        yield project,requests,responses,factories,responder


def ask(monkeypatch,project,capsys):
    monkeypatch.setattr(sys,"argv",["pixelforge","ask","--workspace",str(project),"--prompt",PROMPT])
    code=0
    try:
        main()
    except SystemExit as error:
        code=error.code
    output=capsys.readouterr()
    return code,output.out,output.err


def tool_result(payload,identifier):
    return next(json.loads(m["content"]) for m in payload["messages"]
                if m["role"]=="tool" and m["tool_call_id"]==identifier)


def test_actual_direct_provider_static_incomplete_then_explicit_recovery(local_session,monkeypatch,capsys):
    project,requests,responses,factories,responder=local_session
    for i in range(8):
        (project/f"synthetic-{i}").mkdir()
    first_result=[]
    second_result=[]

    def first(request,step):
        assert request.full_url==TOOL_URL and request.get_method()=="POST"
        assert request.get_header("Authorization")=="Bearer "+KEY
        payload=json.loads(request.data)
        if step==1:
            assert payload["messages"][1]["content"]==PROMPT
            return Response(TOOL_URL,reply({"tool_calls":[tool("verify_project","initial",{})]}))
        assert step==2
        value=tool_result(payload,"initial")
        first_result.append(value)
        assert value["ok"] and not value["result"]["ok"]
        assert value["result"]["checks"][0]["detail"]==(
            "Project file enumeration could not be completed within safe verification bounds."
        )
        return Response(TOOL_URL,reply({"content":"Static inspection incomplete."}))

    with monkeypatch.context() as scope:
        scope.setattr(verify,"MAX_SCAN_ENTRIES",8)
        responder[0]=first
        assert ask(scope,project,capsys)==(0,"Static inspection incomplete.\n","")

    def repaired(request,step):
        assert request.get_header("Authorization")=="Bearer "+KEY
        payload=json.loads(request.data)
        if step==3:
            return Response(TOOL_URL,reply({"tool_calls":[tool("verify_project","recovery",{})]}))
        assert step==4
        value=tool_result(payload,"recovery")
        second_result.append(value)
        assert value["ok"] and value["result"]["ok"]
        return Response(TOOL_URL,reply({"content":"Selected static inspection passed."}))

    responder[0]=repaired
    assert ask(monkeypatch,project,capsys)==(0,"Selected static inspection passed.\n","")
    assert len(requests)==len(factories)==4 and len(first_result)==len(second_result)==1
    assert all(r.closes and r.reads for r in responses)
    assert os.environ["HTTP_PROXY"]=="http://proxy.invalid:8080"
    trace=(project/".pixelforge/traces.jsonl").read_text(encoding="utf-8")
    assert KEY not in trace and PROMPT not in trace and PRIVATE not in trace
    rows=[json.loads(line) for line in trace.splitlines()]
    assert len({row["run_id"] for row in rows})==2
    assert sum(row["event"]=="tool_result" for row in rows)==2


def test_actual_redirected_tool_reply_never_dispatches(local_session,monkeypatch,capsys):
    project,requests,responses,factories,responder=local_session
    other="http://"+PRIVATE.lower()+".invalid/foreign"

    def redirected(request,step):
        if step==1:
            assert request.full_url==TOOL_URL
            return Response(TOOL_URL,b"",302,other)
        assert step==2 and request.full_url==other and request.get_method()=="GET"
        return Response(other,reply({"tool_calls":[
            tool("write_text_file","must-not-run",{"path":"forbidden.txt","content":PRIVATE}),
        ]}))

    responder[0]=redirected
    code,out,err=ask(monkeypatch,project,capsys)
    assert code==1 and not out and "URL" in err
    assert other not in err and KEY not in err
    assert len(factories)==1 and len(requests)==2
    assert requests[0][2]=="Bearer "+KEY and requests[1][2] is None
    assert responses[1].reads==0 and responses[1].closes
    assert not (project/"forbidden.txt").exists()
    trace=project/".pixelforge/traces.jsonl"
    assert not trace.exists() or not trace.read_bytes()


def test_direct_provider_trace_failure_keeps_completed_fixture_without_replaying_batch(
    local_session,monkeypatch,capsys,
):
    project,requests,responses,factories,responder=local_session
    trace=project/".pixelforge/traces.jsonl"
    observed=[]
    real_write=os.write

    def one_batch(request,step):
        assert step==1 and request.full_url==TOOL_URL
        assert request.get_header("Authorization")=="Bearer "+KEY
        return Response(TOOL_URL,reply({"tool_calls":[
            tool("write_text_file","first",{"path":"first.txt","content":"completed synthetic"}),
            tool("write_text_file","second",{"path":"second.txt","content":"must not run"}),
        ]}))

    def fail_trace_after_write(fd,data):
        if trace.exists() and os.path.samestat(os.fstat(fd),trace.stat()):
            item=json.loads(data)
            observed.append(item["event"])
            if item["event"]=="tool_result":
                raise OSError(PRIVATE)
        return real_write(fd,data)

    responder[0]=one_batch
    monkeypatch.setattr(os,"write",fail_trace_after_write)
    code,out,err=ask(monkeypatch,project,capsys)
    assert code==1 and not out and "Trace record could not be written completely." in err
    assert PRIVATE not in err and str(project) not in err and KEY not in err
    assert observed==["model_response","tool_result"]
    assert len(requests)==len(factories)==1 and responses[0].closes
    assert (project/"first.txt").read_text()=="completed synthetic"
    assert not (project/"second.txt").exists()
    trace_rows=[json.loads(line) for line in trace.read_text().splitlines()]
    assert [item["event"] for item in trace_rows]==["model_response"]


def test_direct_agent_manifest_write_static_scope_and_current_selected_asset_rebind(
    local_session,monkeypatch,capsys,
):
    import hashlib
    import struct
    import zlib

    from pixelforge import asset_integrity as asset
    from pixelforge import asset_manifest_draft as draft
    from pixelforge.workspace import Workspace

    if not asset._supports_reader():
        pytest.skip("Native selected-asset descriptor support unavailable")
    project,requests,responses,factories,responder=local_session
    selected=project/"assets"/"nested"
    selected.mkdir(parents=True)
    current=selected/"chosen.png"
    replacement=project.parent/"replacement"
    replacement.mkdir()
    detached=project.parent/"detached"

    def chunk(name,data):
        return (struct.pack(">I",len(data))+name+data
                +struct.pack(">I",zlib.crc32(name+data)&0xffffffff))

    def tiny_png(color):
        row=b"\x00"+bytes((color,31,92,255))*2
        return (b"\x89PNG\r\n\x1a\n"
                +chunk(b"IHDR",struct.pack(">IIBBBBB",2,2,8,6,0,0,0))
                +chunk(b"IDAT",zlib.compress(row*2))+chunk(b"IEND",b""))

    original=tiny_png(17)
    changed=tiny_png(199)
    other=replacement/current.name
    current.write_bytes(original)
    other.write_bytes(changed)
    selection=json_bytes({"schema":draft.SELECTION_SCHEMA,"assets":[
        {"id":"synthetic-selected","path":"assets/nested/chosen.png","kind":"image"},
    ]})
    first=draft.draft_asset_manifest(project,selection)
    assert first.report["eligible_for_manifest"] and first.private_manifest is not None
    private=json_bytes(first.private_manifest).decode("utf-8")

    def manifest_then_static(request,step):
        payload=json.loads(request.data)
        if step==1:
            return Response(TOOL_URL,reply({"tool_calls":[
                tool("write_text_file","manifest",{"path":asset.MANIFEST_NAME,"content":private}),
                tool("verify_project","static",{}),
            ]}))
        assert step==2
        assert tool_result(payload,"manifest")["ok"]
        assert tool_result(payload,"static")["result"]["ok"]
        return Response(TOOL_URL,reply({"content":"Static declarations inspected. Asset evidence is separate."}))

    responder[0]=manifest_then_static
    code,out,err=ask(monkeypatch,project,capsys)
    assert code==0 and not err and "Asset evidence is separate." in out
    saved=project/asset.MANIFEST_NAME
    assert saved.read_text()==private

    real_read=os.read
    old_identity=current.stat()
    replacement_identity=other.stat()
    rebound=[]

    def rebind(fd,size):
        observation=os.fstat(fd)
        assert not os.path.samestat(observation,replacement_identity)
        if os.path.samestat(observation,old_identity) and not rebound:
            selected.rename(detached)
            replacement.rename(selected)
            rebound.append(True)
        return real_read(fd,size)

    with monkeypatch.context() as scope:
        scope.setattr(os,"read",rebind)
        result=asset.verify_local_assets(project)
    assert rebound and result["status"]=="unverified" and result["issue_code"]=="asset_changed"
    assert not result["ok"] and result["verified_count"]==0
    status=json.dumps(result)
    for raw in (str(project),"chosen.png","assets/nested","synthetic-selected",
                hashlib.sha256(original).hexdigest(),hashlib.sha256(changed).hexdigest()):
        assert raw not in status
    assert current.read_bytes()==changed and (detached/current.name).read_bytes()==original
    assert saved.read_text()==private
    assert verify.verify_project(project).ok  # static scope cannot certify an asset.
    fresh=draft.draft_asset_manifest(project,selection)
    assert fresh.report["eligible_for_manifest"] and fresh.private_manifest is not None
    assert fresh.private_manifest["assets"][0]["sha256"]==hashlib.sha256(changed).hexdigest()
    # Explicit host save only, not automatic retry, no provider or image-generation claim.
    Workspace(project,create=False).write_text(asset.MANIFEST_NAME,json_bytes(fresh.private_manifest).decode())
    accepted=asset.verify_local_assets(project)
    assert accepted["ok"] and accepted["status"]=="verified_profile"
    assert len(requests)==len(factories)==2 and all(r.closes for r in responses)


def test_direct_agent_scaffold_collision_explicit_retry_and_static_selected_verification(
    local_session,monkeypatch,capsys,
):
    from pixelforge import scaffold_publish as publication
    from pixelforge.workspace import Workspace, WorkspaceError

    project,requests,responses,factories,responder=local_session
    workspace=Workspace(project,create=False)
    try:
        native=publication._load_noreplace(workspace)
    except WorkspaceError:
        pytest.skip("Native Linux guarded no-replace capability unavailable")
    collision=project/"collision"
    recovered=project/"recovered-starter"
    attempts=[]
    staged_before={}

    def inject_at_commit(root_fd,source,destination):
        attempts.append(destination)
        if destination=="collision":
            assert not collision.exists()
            stage=project/source
            staged_before.update({p.relative_to(stage).as_posix():p.read_bytes()
                                  for p in stage.rglob("*") if p.is_file()})
            collision.mkdir()
            (collision/"user-owned.txt").write_text(PRIVATE,encoding="utf-8")
        native(root_fd,source,destination)

    monkeypatch.setattr(publication,"_load_noreplace",lambda _workspace:inject_at_commit)

    def scaffold_retry(request,step):
        assert request.full_url==TOOL_URL and request.get_header("Authorization")=="Bearer "+KEY
        payload=json.loads(request.data)
        if step==1:
            return Response(TOOL_URL,reply({"tool_calls":[tool(
                "create_phaser_game","first-scaffold",{"name":"Synthetic starter","directory":"collision"},
            )]}))
        if step==2:
            denied=tool_result(payload,"first-scaffold")
            assert not denied["ok"] and "refusing to overwrite" in denied["error"]
            assert PRIVATE not in json.dumps(denied)
            assert "Private staging may remain." in denied["error"]
            assert (collision/"user-owned.txt").read_text()==PRIVATE
            assert not recovered.exists()
            return Response(TOOL_URL,reply({"tool_calls":[tool(
                "list_project_files","observe",{},
            )]}))
        if step==3:
            listing=tool_result(payload,"observe")
            assert listing["ok"]
            assert "collision/user-owned.txt" in listing["result"]["files"]
            assert not any(".pixelforge-write-scaffold-" in item for item in listing["result"]["files"])
            return Response(TOOL_URL,reply({"tool_calls":[tool(
                "create_phaser_game","explicit-retry",
                {"name":"Synthetic starter","directory":"recovered-starter"},
            )]}))
        assert step==4
        created=tool_result(payload,"explicit-retry")
        assert created["ok"] and created["result"]["project"]=="recovered-starter"
        assert len(created["result"]["files"])==5
        return Response(TOOL_URL,reply({"content":"A fresh selected starter was created; no game was run."}))

    responder[0]=scaffold_retry
    code,out,err=ask(monkeypatch,project,capsys)
    assert code==0 and not err and "no game was run" in out
    assert attempts==["collision","recovered-starter"]  # no hidden retry
    assert (collision/"user-owned.txt").read_text()==PRIVATE
    assert {p.relative_to(collision).as_posix() for p in collision.rglob("*") if p.is_file()}=={
        "user-owned.txt",
    }
    selected={p.relative_to(recovered).as_posix() for p in recovered.rglob("*") if p.is_file()}
    assert selected=={"package.json","index.html","src/main.js","src/style.css","README.md"}
    static=verify.verify_project(recovered).as_dict()
    assert static["ok"] and static["project_type"]=="phaser"
    assert not next(check for check in static["checks"] if check["name"]=="lockfile")["ok"]
    stages=list(project.glob(".pixelforge-write-scaffold-*"))
    assert len(stages)==1  # failed private staging is retained conservatively, not user data deleted
    assert {p.relative_to(stages[0]).as_posix() for p in stages[0].rglob("*") if p.is_file()}==selected
    assert set(staged_before)==selected
    assert all((stages[0]/p).read_bytes()==staged_before[p] for p in selected)
    assert json.loads(staged_before["package.json"])["name"]=="collision"
    assert json.loads((recovered/"package.json").read_bytes())["name"]=="recovered-starter"
    assert all((recovered/p).read_bytes()==staged_before[p]
               for p in ("index.html","src/main.js","src/style.css"))
    trace=(project/".pixelforge/traces.jsonl").read_text()
    assert PRIVATE not in trace and KEY not in trace and PROMPT not in trace
    assert len(requests)==len(factories)==4 and all(r.closes for r in responses)
