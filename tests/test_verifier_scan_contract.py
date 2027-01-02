"""Local synthetic static-verification admission and lockfile evidence tests."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from pixelforge import verify
from pixelforge.cli import main
from pixelforge.tools import build_registry
from pixelforge.workspace import Workspace

PRIVATE = "PF_SYNTHETIC_OUTSIDE_NATIVE_DETAIL"
INCOMPLETE = "Project file enumeration could not be completed within safe verification bounds."


@pytest.fixture
def project(tmp_path, monkeypatch):
    # Never execute generated code, build scripts, or contact any provider.
    def fail(*_args, **_kwargs):
        pytest.fail("Unexpected network or process access")
    for name in ("socket.create_connection", "socket.getaddrinfo", "subprocess.Popen", "subprocess.run"):
        monkeypatch.setattr(name, fail)
    root = tmp_path / "chosen"
    (root / "src").mkdir(parents=True)
    (root / "package.json").write_text(
        '{"name":"synthetic","scripts":{"build":"fixture-never-execute"}}', encoding="utf-8"
    )
    (root / "src/main.js").write_text("export {};\n", encoding="utf-8")
    return root


def assert_incomplete(result):
    assert result == {
        "ok": False, "project_type": "unknown",
        "checks": [{"name":"file_count","ok":False,"detail":INCOMPLETE}],
        "diagnostics": ["Verification stopped before deeper inspection."],
    }
    assert PRIVATE not in json.dumps(result)


def check_lock(result):
    return next(check for check in result["checks"] if check["name"] == "lockfile")


@pytest.mark.parametrize("portable", [False, True])
def test_empty_directory_budget_blocks_before_manifest(project, monkeypatch, portable):
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
    # A large actual tree containing only two regular files defeated the old file limit.
    (project / "empty").mkdir()
    for i in range(4100):
        (project / "empty" / str(i)).mkdir()
    opened = []
    real_scan = os.scandir

    def scan(path):
        opened.append(path)
        return real_scan(path)

    # Monkeypatching os.scandir can select the conservative path backend;
    # separately test descriptor behavior using the native backend explicitly.
    monkeypatch.setattr(os, "scandir", scan)
    monkeypatch.setattr(Workspace, "read_text", lambda *_a, **_k: pytest.fail("Manifest read after incomplete scan"))
    result = verify.verify_project(project).as_dict()
    assert_incomplete(result)
    assert len(opened) <= 4097


def test_actual_native_empty_directories_tool_and_cli(project, monkeypatch, capsys):
    for i in range(4100):
        (project / str(i)).mkdir()
    registry = build_registry(Workspace(project, create=False))
    tool = registry.execute("verify_project", "{}")
    assert tool["ok"] is True
    assert_incomplete(tool["result"])
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project)])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    emitted = capsys.readouterr()
    assert not emitted.err
    assert_incomplete(json.loads(emitted.out))


@pytest.mark.parametrize("portable", [False, True])
def test_uninspectable_subtree_never_becomes_complete(project, monkeypatch, portable):
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
    blocked = project / "blocked"
    blocked.mkdir()
    (blocked / "selected.txt").write_text(PRIVATE, encoding="utf-8")
    identity=blocked.stat()
    actual = os.scandir

    def scan(path):
        observed = os.fstat(path) if isinstance(path,int) else Path(path).lstat()
        if os.path.samestat(observed, identity):
            raise PermissionError(PRIVATE)
        return actual(path)

    monkeypatch.setattr(os, "scandir", scan)
    monkeypatch.setattr(Workspace, "read_text", lambda *_a, **_k: pytest.fail("Manifest read after incomplete scan"))
    assert_incomplete(verify.verify_project(project).as_dict())


def test_depth_limit_and_ignored_dependency_subtree(project):
    # node_modules remains excluded even if its internal shape exceeds the scan budget.
    ignored=project / "node_modules"
    ignored.mkdir()
    for i in range(4100):
        (ignored / str(i)).mkdir()
    assert verify.verify_project(project).ok
    deep=project
    for _ in range(66):
        deep=deep / "d"
        deep.mkdir()
    assert_incomplete(verify.verify_project(project).as_dict())


@pytest.mark.parametrize("kind", ["symlink", "hardlink"])
def test_linked_lockfile_is_not_local_lockfile_evidence(project, kind):
    outside=project.parent / "synthetic-outside-lock"
    original=b'{"lockfileVersion":3,"private":"' + PRIVATE.encode() + b'"}'
    outside.write_bytes(original)
    lock=project / "package-lock.json"
    try:
        if kind=="symlink":
            lock.symlink_to(outside)
        else:
            os.link(outside,lock)
    except (OSError,NotImplementedError):
        pytest.skip("Local link fixture unavailable")
    result=build_registry(Workspace(project,create=False)).execute("verify_project","{}")
    assert result["ok"] and result["result"]["ok"]  # advisory remains non-blocking
    assert check_lock(result["result"]) == {
        "name":"lockfile","ok":False,
        "detail":"Dependency lockfiles could not be inspected as regular local files.",
    }
    assert PRIVATE not in json.dumps(result)
    assert outside.read_bytes()==original
    # An independently observed ordinary lockfile still satisfies the check.
    (project/"yarn.lock").write_text("# ordinary synthetic lockfile")
    assert check_lock(verify.verify_project(project).as_dict())["ok"]


def test_ordinary_empty_and_missing_lockfiles_keep_advisories(project):
    result=verify.verify_project(project).as_dict()
    assert result["ok"] and check_lock(result)["detail"]=="No dependency lockfile found."
    lock=project/"package-lock.json"
    lock.touch()
    result=verify.verify_project(project).as_dict()
    assert result["ok"] and check_lock(result)["detail"]=="Dependency lockfiles exist but are empty."
    lock.write_text("{}",encoding="utf-8")
    result=verify.verify_project(project).as_dict()
    assert result["ok"] and check_lock(result)["ok"]


def test_scan_never_uses_link_target_as_directory(project, monkeypatch):
    outside=project.parent/"outside-tree"
    outside.mkdir()
    (outside/"private.txt").write_text(PRIVATE)
    link=project/"shortcut"
    try:
        link.symlink_to(outside,target_is_directory=True)
    except (OSError,NotImplementedError):
        pytest.skip("Local symlink fixture unavailable")
    identity=outside.stat()
    actual_scan=os.scandir
    def scan(path):
        observed=os.fstat(path) if isinstance(path,int) else Path(path).lstat()
        if os.path.samestat(observed,identity):
            pytest.fail("Scanned outside directory")
        return actual_scan(path)
    monkeypatch.setattr(os,"scandir",scan)
    result=verify.verify_project(project).as_dict()
    assert result["ok"] and PRIVATE not in json.dumps(result)
    assert link.is_symlink()


@pytest.mark.parametrize("portable", [False, True])
def test_exact_entry_bound_accepts_then_one_more_refuses(project, monkeypatch, portable):
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
    # Root has one manifest, one src directory, and one file within src.
    monkeypatch.setattr(verify, "MAX_SCAN_ENTRIES", 8)
    for i in range(5):
        (project / f"empty-{i}").mkdir()
    assert verify.verify_project(project).ok
    (project / "one-more").mkdir()
    assert_incomplete(verify.verify_project(project).as_dict())


@pytest.mark.parametrize("portable", [False, True])
def test_exact_depth_bound_accepts_then_one_more_refuses(project, monkeypatch, portable):
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
    monkeypatch.setattr(verify, "MAX_SCAN_DEPTH", 4)
    deep=project
    for i in range(4):
        deep=deep/f"nested-{i}"
        deep.mkdir()
    assert verify.verify_project(project).ok
    (deep/"too-deep").mkdir()
    assert_incomplete(verify.verify_project(project).as_dict())


def test_native_failure_releases_directory_descriptors(project, monkeypatch):
    if not verify._supports_scan_descriptors() or not Path("/proc/self/fd").is_dir():
        pytest.skip("Descriptor backend or process FD inventory unavailable")
    for i in range(4):
        (project/f"extra-{i}").mkdir()
    monkeypatch.setattr(verify,"MAX_SCAN_ENTRIES",4)
    before=len(os.listdir("/proc/self/fd"))
    for _ in range(8):
        assert_incomplete(verify.verify_project(project).as_dict())
    assert len(os.listdir("/proc/self/fd"))==before


def test_native_scan_identity_rebind_refuses_before_manifest(project, monkeypatch):
    if not verify._supports_scan_descriptors():
        pytest.skip("Native directory descriptor traversal unavailable")
    chosen=project/"selected-directory"
    chosen.mkdir()
    (chosen/"old.txt").write_text("old synthetic")
    moved=project.parent/"detached-directory"
    real_open=os.open
    observed=False

    def open_path(path, *args, **kwargs):
        nonlocal observed
        if path==chosen.name and isinstance(kwargs.get("dir_fd"),int) and not observed:
            observed=True
            chosen.rename(moved)
            chosen.mkdir()
            (chosen/"replacement.txt").write_text(PRIVATE)
        return real_open(path,*args,**kwargs)

    monkeypatch.setattr(verify,"_supports_scan_descriptors",lambda:True)
    monkeypatch.setattr(os,"open",open_path)
    monkeypatch.setattr(Workspace,"read_text",lambda *_a,**_k:pytest.fail("Read package after observed directory change"))
    assert_incomplete(verify.verify_project(project).as_dict())
    assert observed and (moved/"old.txt").read_text()=="old synthetic"
    assert (chosen/"replacement.txt").read_text()==PRIVATE


@pytest.mark.parametrize("attribute", ["reparse", "unknown_inode"])
def test_portable_declared_alias_or_unknown_directory_identity_is_incomplete(project, monkeypatch, attribute):
    from types import SimpleNamespace
    chosen=project/"chosen-directory"
    chosen.mkdir()
    actual=Path.lstat

    def observed(path):
        result=actual(path)
        if path!=chosen:
            return result
        fields={name:getattr(result,name) for name in (
            "st_mode","st_dev","st_ino","st_nlink","st_size","st_mtime_ns","st_ctime_ns",
        )}
        if attribute=="reparse":
            fields["st_file_attributes"]=0x400
        else:
            fields["st_ino"]=0
        return SimpleNamespace(**fields)

    monkeypatch.setattr(Workspace,"_supports_descriptor_paths",staticmethod(lambda:False))
    monkeypatch.setattr(Path,"lstat",observed)
    monkeypatch.setattr(Workspace,"read_text",lambda *_a,**_k:pytest.fail("Read package after unsupported identity"))
    assert_incomplete(verify.verify_project(project).as_dict())
