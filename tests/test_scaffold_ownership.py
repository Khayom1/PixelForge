"""Actual synthetic ownership controls for create-only starter publication."""

import errno
import hashlib
import json
import os
import shutil
import socket
import subprocess
import urllib.request
from types import SimpleNamespace

import pytest

from pixelforge import scaffold_publish as publication
from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_registry
from pixelforge.workspace import Workspace

SLUG = "fixture-game"
TITLE = "Ownership Fixture"
ARGS = json.dumps({"name": TITLE, "directory": SLUG})
FILES = ["package.json", "index.html", "src/main.js", "src/style.css", "README.md"]
EXPECTED_HASHES = {
    "README.md": "271c7a67b727a8e4bc1e797e5141de8dadccd3d6190f8b84d17d9b9ac8b8de89",
    "index.html": "7f8550c11b51fccaac27014aabf53bc4e80c4ba9496d288fdecb4bfebf90504d",
    "package.json": "c47ee70dc5a90eb69b84955fa123f75db9e9d4370cd944849aa439dc11b4d872",
    "src/main.js": "5efa2f67737b81b542413700528b548a0fc07afa59c065a72abb20ddad785f8c",
    "src/style.css": "797c80e516e7997f9710989e9db3fe0e2546c7d26f7487c4bfb42cb576b86107",
}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*_args, **_kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)


@pytest.fixture
def workspace(tmp_path):
    workspace = Workspace(tmp_path / "project")
    try:
        publication._load_noreplace(workspace)
    except publication._ScaffoldFailure:
        pytest.skip("Actual Linux descriptor no-replace primitive unavailable")
    return workspace


def _invoke(workspace):
    return build_registry(workspace).execute("create_phaser_game", ARGS)


def _target(workspace):
    return workspace.root / SLUG


def _stages(root):
    return sorted(root.glob(publication._STAGE_PREFIX + "*"))


def _hashes(target):
    return {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(target.rglob("*")) if p.is_file()}


def _failure(response, text):
    assert response == {"ok": False, "error": text}
    assert "private-canary" not in response["error"]


def _success(response, target):
    assert response == {"ok": True, "result": {
        "project": SLUG, "files": [f"{SLUG}/{path}" for path in FILES], "engine": "Phaser 3",
    }}
    assert _hashes(target) == EXPECTED_HASHES


def _wrap_rename(monkeypatch, workspace, action):
    native = publication._load_noreplace(workspace)

    def load(_workspace):
        def wrapped(root, stage, destination):
            return action(native, root, stage, destination)
        return wrapped

    monkeypatch.setattr(publication, "_load_noreplace", load)


def test_actual_success_preserves_exact_five_saved_source_outputs(workspace):
    _success(_invoke(workspace), _target(workspace))
    assert _stages(workspace.root) == []
    assert {p.name for p in workspace.root.iterdir()} == {SLUG}


@pytest.mark.parametrize("kind", ["directory", "file", "symlink", "dangling"])
def test_preexisting_target_never_reused_or_overwritten(workspace, tmp_path, kind):
    target = _target(workspace)
    sibling = tmp_path / "user-owned.txt"
    sibling.write_bytes(b"fixture-keep")
    if kind == "directory":
        target.mkdir()
        (target / "user-owned.txt").write_bytes(b"fixture-keep")
    elif kind == "file":
        target.write_bytes(b"fixture-keep")
    else:
        try:
            target.symlink_to(sibling if kind == "symlink" else tmp_path / "missing")
        except (OSError, NotImplementedError):
            pytest.skip("Symbolic links unavailable")
    _failure(_invoke(workspace), publication._EXISTS)
    assert _stages(workspace.root) == []
    if kind == "directory":
        assert (target / "user-owned.txt").read_bytes() == b"fixture-keep"
    elif kind == "file":
        assert target.read_bytes() == b"fixture-keep"
    else:
        assert target.is_symlink()
    assert sibling.read_bytes() == b"fixture-keep"


def test_actual_red_scenario_concurrent_target_appearance_then_write_failure_preserved(workspace, monkeypatch):
    target = _target(workspace)
    actual = publication._write_stage_file
    calls = []

    def failure(parent, name, content):
        calls.append(name)
        if len(calls) == 2:
            assert not target.exists()  # no incomplete published scaffold
            target.mkdir()
            (target / "user-owned.txt").write_bytes(b"fixture-keep")
            raise OSError("synthetic private-canary write failure")
        return actual(parent, name, content)

    monkeypatch.setattr(publication, "_write_stage_file", failure)
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    assert calls == ["package.json", "index.html"]
    assert (target / "user-owned.txt").read_bytes() == b"fixture-keep"
    assert sorted(p.name for p in target.iterdir()) == ["user-owned.txt"]
    assert len(_stages(workspace.root)) == 1


@pytest.mark.parametrize("failure", [True, False])
def test_actual_red_parent_rebinding_does_not_touch_sibling_target(workspace, tmp_path, monkeypatch, failure):
    moved = tmp_path / "moved-root"
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    sibling_target = sibling / SLUG
    sibling_target.mkdir()
    sentinel = sibling_target / "user-owned.txt"
    sentinel.write_bytes(b"fixture-keep")
    actual = publication._write_stage_file
    calls = []

    def rebind(parent, name, content):
        calls.append(name)
        if len(calls) == 2:
            workspace.root.rename(moved)
            workspace.root.symlink_to(sibling, target_is_directory=True)
            if failure:
                raise OSError("synthetic private-canary after rebinding")
        return actual(parent, name, content)

    monkeypatch.setattr(publication, "_write_stage_file", rebind)
    response = _invoke(workspace)
    assert response["ok"] is False and "No project was published" in response["error"]
    assert sentinel.read_bytes() == b"fixture-keep"
    assert sorted(p.name for p in sibling_target.iterdir()) == ["user-owned.txt"]
    assert not (moved / SLUG).exists()
    assert len(_stages(moved)) == 1
    assert len(calls) == (2 if failure else 5)


def test_actual_red_keyboardinterrupt_before_publication_leaves_no_partial_target(workspace, monkeypatch):
    actual = publication._write_stage_file
    calls = []

    def interrupted(parent, name, content):
        calls.append(name)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return actual(parent, name, content)

    monkeypatch.setattr(publication, "_write_stage_file", interrupted)
    with pytest.raises(KeyboardInterrupt) as caught:
        _invoke(workspace)
    assert publication._FAILED_STAGED in caught.value.__notes__
    assert not _target(workspace).exists()
    stages = _stages(workspace.root)
    assert len(stages) == 1
    assert (stages[0] / "package.json").is_file()
    assert not (stages[0] / "index.html").exists()


@pytest.mark.parametrize("kind", ["empty", "nonempty", "file", "symlink"])
def test_atomic_noreplace_refuses_actual_concurrent_target_at_commit(workspace, tmp_path, monkeypatch, kind):
    target = _target(workspace)
    sibling = tmp_path / "user-owned.txt"
    sibling.write_bytes(b"fixture-keep")

    def appear(native, root, stage, destination):
        assert destination == SLUG and not target.exists()
        if kind in ("empty", "nonempty"):
            target.mkdir()
            if kind == "nonempty":
                (target / "user-owned.txt").write_bytes(b"fixture-keep")
        elif kind == "file":
            target.write_bytes(b"fixture-keep")
        else:
            target.symlink_to(sibling)
        native(root, stage, destination)  # actual Linux renameat2, not mock refusal

    _wrap_rename(monkeypatch, workspace, appear)
    _failure(_invoke(workspace), publication._EXISTS_STAGED)
    if kind == "empty":
        assert list(target.iterdir()) == []
    elif kind == "nonempty":
        assert (target / "user-owned.txt").read_bytes() == b"fixture-keep"
        assert len(list(target.iterdir())) == 1
    elif kind == "file":
        assert target.read_bytes() == b"fixture-keep"
    else:
        assert target.is_symlink()
    assert sibling.read_bytes() == b"fixture-keep"
    stages = _stages(workspace.root)
    assert len(stages) == 1 and _hashes(stages[0]) == EXPECTED_HASHES


def test_unsupported_descriptors_refuse_before_stage_or_target(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
    _failure(_invoke(workspace), publication._UNSUPPORTED)
    assert list(tmp_path.iterdir()) == []


def test_unsupported_platform_refuses_before_stage_or_target(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    monkeypatch.setattr(publication.sys, "platform", "win32")
    _failure(_invoke(workspace), publication._UNSUPPORTED)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("number", [errno.ENOSYS, errno.EINVAL, errno.EXDEV, errno.EOPNOTSUPP])
def test_native_unsupported_filesystem_fixed_failure_no_portable_fallback(workspace, monkeypatch, number):
    def unsupported(_native, _root, _stage, _destination):
        raise OSError(number, "synthetic private-canary")

    _wrap_rename(monkeypatch, workspace, unsupported)
    _failure(_invoke(workspace), publication._UNSUPPORTED_STAGED)
    assert not _target(workspace).exists()
    stages = _stages(workspace.root)
    assert len(stages) == 1 and _hashes(stages[0]) == EXPECTED_HASHES


def test_native_precommit_io_failure_not_reported_success(workspace, monkeypatch):
    def failed(_native, _root, _stage, _destination):
        raise OSError(errno.EIO, "synthetic private-canary")

    _wrap_rename(monkeypatch, workspace, failed)
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    assert not _target(workspace).exists()
    assert len(_stages(workspace.root)) == 1


def test_native_result_lost_after_actual_commit_reports_uncertain_not_rollback(workspace, monkeypatch):
    def committed_error(native, root, stage, destination):
        native(root, stage, destination)
        raise OSError(errno.EIO, "synthetic private-canary after commit")

    _wrap_rename(monkeypatch, workspace, committed_error)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert _hashes(_target(workspace)) == EXPECTED_HASHES
    assert _stages(workspace.root) == []


def test_interrupt_after_actual_commit_preserves_complete_target(workspace, monkeypatch):
    def committed_interrupt(native, root, stage, destination):
        native(root, stage, destination)
        raise KeyboardInterrupt

    _wrap_rename(monkeypatch, workspace, committed_interrupt)
    with pytest.raises(KeyboardInterrupt) as caught:
        _invoke(workspace)
    assert publication._UNCERTAIN in caught.value.__notes__
    assert _hashes(_target(workspace)) == EXPECTED_HASHES
    assert _stages(workspace.root) == []


@pytest.mark.parametrize("replacement", ["directory", "symlink"])
def test_postcommit_target_replacement_uncertain_never_deletes_user_owned_entry(workspace, tmp_path, monkeypatch, replacement):
    target = _target(workspace)
    moved = workspace.root / "moved-generated"
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    (sibling / "user-owned.txt").write_bytes(b"fixture-keep")

    def replace(native, root, stage, destination):
        native(root, stage, destination)
        target.rename(moved)
        if replacement == "directory":
            target.mkdir()
            (target / "user-owned.txt").write_bytes(b"fixture-keep")
        else:
            target.symlink_to(sibling, target_is_directory=True)

    _wrap_rename(monkeypatch, workspace, replace)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert _hashes(moved) == EXPECTED_HASHES
    assert (target / "user-owned.txt").read_bytes() == b"fixture-keep"
    assert (sibling / "user-owned.txt").read_bytes() == b"fixture-keep"


def test_postcommit_root_rebinding_uncertain_never_rolls_back_other_root(workspace, tmp_path, monkeypatch):
    moved = tmp_path / "moved-root"
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    other_target = sibling / SLUG
    other_target.mkdir()
    sentinel = other_target / "user-owned.txt"
    sentinel.write_bytes(b"fixture-keep")

    def rebind(native, root, stage, destination):
        native(root, stage, destination)
        workspace.root.rename(moved)
        workspace.root.symlink_to(sibling, target_is_directory=True)

    _wrap_rename(monkeypatch, workspace, rebind)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert _hashes(moved / SLUG) == EXPECTED_HASHES
    assert sentinel.read_bytes() == b"fixture-keep"


def test_postcommit_verification_failure_explicit_uncertain(workspace, monkeypatch):
    original = publication._verify_contents
    calls = []

    def fault(*args):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("synthetic private-canary")
        return original(*args)

    monkeypatch.setattr(publication, "_verify_contents", fault)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert len(calls) == 2
    assert _hashes(_target(workspace)) == EXPECTED_HASHES


def test_observed_stage_name_replacement_before_commit_preserves_both_directories(workspace, monkeypatch):
    original = publication._verify_contents
    moved = workspace.root / "moved-stage"
    calls = []

    def replace(*args):
        original(*args)
        calls.append(1)
        if len(calls) == 1:
            stage = _stages(workspace.root)[0]
            stage.rename(moved)
            stage.mkdir()
            (stage / "user-owned.txt").write_bytes(b"fixture-keep")

    monkeypatch.setattr(publication, "_verify_contents", replace)
    _failure(_invoke(workspace), publication._CHANGED)
    assert not _target(workspace).exists()
    assert _hashes(moved) == EXPECTED_HASHES
    assert (_stages(workspace.root)[0] / "user-owned.txt").read_bytes() == b"fixture-keep"


def test_extra_stage_entry_is_never_deleted_or_published(workspace, monkeypatch):
    original = publication._write_stage_file
    calls = []

    def add(parent, name, content):
        result = original(parent, name, content)
        calls.append(name)
        if len(calls) == 1:
            (_stages(workspace.root)[0] / "user-owned.txt").write_bytes(b"fixture-keep")
        return result

    monkeypatch.setattr(publication, "_write_stage_file", add)
    _failure(_invoke(workspace), publication._CHANGED)
    assert not _target(workspace).exists()
    assert (_stages(workspace.root)[0] / "user-owned.txt").read_bytes() == b"fixture-keep"


def test_observed_same_size_stage_file_mutation_refuses_publication(workspace, monkeypatch):
    original = publication._verify_contents

    def mutate(*args):
        path = _stages(workspace.root)[0] / "package.json"
        raw = path.read_bytes()
        os.utime(path, ns=(1_000_000_000, 1_000_000_000))
        path.write_bytes(b"X" + raw[1:])
        return original(*args)

    monkeypatch.setattr(publication, "_verify_contents", mutate)
    _failure(_invoke(workspace), publication._CHANGED)
    assert not _target(workspace).exists()
    assert (_stages(workspace.root)[0] / "package.json").read_bytes().startswith(b"X")


@pytest.mark.parametrize("kind", ["file", "symlink", "hardlink"])
def test_replaced_stage_file_refused_without_reading_user_replacement(workspace, tmp_path, monkeypatch, kind):
    original = publication._verify_contents
    sentinel = tmp_path / "user-owned.txt"
    sentinel.write_bytes(b"private-canary fixture-keep")
    target_data = []
    actual_read = os.read

    def observe(fd, size):
        if (os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (sentinel.stat().st_dev, sentinel.stat().st_ino):
            target_data.append("read user sentinel")
        return actual_read(fd, size)

    def replace(*args):
        path = _stages(workspace.root)[0] / "package.json"
        path.rename(path.with_name("saved-package.json"))
        if kind == "file":
            path.write_bytes(b"fixture replacement")
        elif kind == "symlink":
            path.symlink_to(sentinel)
        else:
            os.link(sentinel, path)
        return original(*args)

    monkeypatch.setattr(os, "read", observe)
    monkeypatch.setattr(publication, "_verify_contents", replace)
    _failure(_invoke(workspace), publication._CHANGED)
    assert not _target(workspace).exists()
    assert target_data == []
    assert sentinel.read_bytes() == b"private-canary fixture-keep"


def test_exclusive_stage_collision_is_not_reused_or_deleted(workspace, monkeypatch):
    stage = workspace.root / (publication._STAGE_PREFIX + "collision")
    stage.mkdir()
    sentinel = stage / "user-owned.txt"
    sentinel.write_bytes(b"fixture-keep")
    monkeypatch.setattr(publication.uuid, "uuid4", lambda: SimpleNamespace(hex="collision"))
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    assert sentinel.read_bytes() == b"fixture-keep"
    assert sorted(p.name for p in stage.iterdir()) == ["user-owned.txt"]
    assert not _target(workspace).exists()


def test_exclusive_stage_file_refuses_concurrent_file_appearance(workspace, monkeypatch):
    original = publication._write_stage_file

    def appear(parent, name, content):
        if name == "index.html":
            (_stages(workspace.root)[0] / name).write_bytes(b"fixture-keep")
        return original(parent, name, content)

    monkeypatch.setattr(publication, "_write_stage_file", appear)
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    assert (_stages(workspace.root)[0] / "index.html").read_bytes() == b"fixture-keep"
    assert not _target(workspace).exists()


def test_real_short_native_writes_are_completed_before_publication(workspace, monkeypatch):
    original = os.write
    counts = []

    def short(fd, content):
        accepted = original(fd, content[:17])
        counts.append(accepted)
        return accepted

    monkeypatch.setattr(os, "write", short)
    _success(_invoke(workspace), _target(workspace))
    assert len(counts) > 5 and max(counts) <= 17


def test_zero_native_write_refuses_partial_publication(workspace, monkeypatch):
    monkeypatch.setattr(os, "write", lambda _fd, _content: 0)
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    assert not _target(workspace).exists()


def test_postcommit_descriptor_close_failure_never_claims_success_or_rolls_back(workspace, monkeypatch):
    native = publication._load_noreplace(workspace)
    close = os.close
    failed = []
    root_fd = []

    def rename(root, stage, destination):
        native(root, stage, destination)
        root_fd.append(root)

    def close_fault(fd):
        close(fd)
        if root_fd and fd == root_fd[0]:
            failed.append(fd)
            raise OSError("synthetic private-canary close failure")

    monkeypatch.setattr(publication, "_load_noreplace", lambda _workspace: rename)
    monkeypatch.setattr(os, "close", close_fault)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert len(failed) == 1 and _hashes(_target(workspace)) == EXPECTED_HASHES


def test_failure_has_no_recursive_or_name_based_cleanup_and_stage_hidden_from_model(workspace, monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Unsafe delete during scaffold publication")

    def failure(*_args):
        raise OSError("synthetic private-canary")

    monkeypatch.setattr(publication, "_write_stage_file", failure)
    monkeypatch.setattr(shutil, "rmtree", forbidden)
    # Do not monkeypatch os.unlink before _supports_descriptor_paths because
    # that predicate verifies actual OS function support. The implementation
    # itself has no unlink/rmdir operation; the rmtree control catches old path.
    _failure(_invoke(workspace), publication._FAILED_STAGED)
    stages = _stages(workspace.root)
    assert len(stages) == 1
    registry = build_registry(workspace)
    assert registry.execute("list_project_files", "{}") == {"ok": True, "result": {"files": []}}
    name = stages[0].name + "/user-owned.txt"
    assert not registry.execute("read_text_file", json.dumps({"path": name}))["ok"]
    assert not registry.execute("write_text_file", json.dumps({"path": name, "content": "x"}))["ok"]
    assert not (stages[0] / "user-owned.txt").exists()


def test_actual_mock_model_tool_receives_success_only_after_complete_publish(workspace):
    registry = build_registry(workspace)

    class ScriptedProvider:
        calls = 0

        def complete(self, messages, schemas):
            self.calls += 1
            if self.calls == 1:
                assert not _target(workspace).exists()
                return ModelReply(content="", tool_calls=[{
                    "id": "fixture", "type": "function", "function": {
                        "name": "create_phaser_game", "arguments": ARGS,
                    },
                }])
            _success(json.loads(messages[-1]["content"]), _target(workspace))
            return ModelReply(content="Starter created.", tool_calls=[])

    provider = ScriptedProvider()
    assert AgentRuntime(provider, registry).run("Create a synthetic starter.") == "Starter created."
    assert provider.calls == 2


def test_protected_destination_policy_preserved_before_staging(workspace):
    registry = build_registry(workspace)
    response = registry.execute("create_phaser_game", json.dumps({
        "name": "Protected Fixture", "directory": "credentials",
    }))
    assert response == {
        "ok": False, "error": "Access to protected configuration, credential, and metadata paths is denied.",
    }
    assert list(workspace.root.iterdir()) == []


def test_last_moment_same_user_source_name_race_is_uncertain_not_destructive_rollback(workspace, monkeypatch):
    # The native flag protects the destination name, not an atomic compare of
    # the source inode. Deliberately inject a same-user replacement at the
    # final call boundary to document that limitation without claiming CAS.
    moved = workspace.root / "moved-generated-stage"

    def replace_source(native, root, stage, destination):
        original_stage = workspace.root / stage
        original_stage.rename(moved)
        original_stage.mkdir()
        (original_stage / "user-owned.txt").write_bytes(b"fixture-keep")
        native(root, stage, destination)

    _wrap_rename(monkeypatch, workspace, replace_source)
    _failure(_invoke(workspace), publication._UNCERTAIN)
    assert _hashes(moved) == EXPECTED_HASHES
    assert (_target(workspace) / "user-owned.txt").read_bytes() == b"fixture-keep"
    assert sorted(p.name for p in _target(workspace).iterdir()) == ["user-owned.txt"]
