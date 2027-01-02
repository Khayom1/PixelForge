"""Actual synthetic selected-path rebinding and read-only evidence controls."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import socket
import struct
import subprocess
import urllib.request
import zlib

import pytest

from pixelforge import asset_integrity as asset
from pixelforge import asset_manifest_draft as draft

MARK = "synthetic-private-rebound-asset"


def _chunk(kind, data):
    return (
        struct.pack(">I", len(data)) + kind + data
        + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF)
    )


def _png(value):
    scanline = b"\0" + bytes([value, 55, 90, 255]) * 4
    return (
        asset._SIGNATURE + _chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 6, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(scanline * 4)) + _chunk(b"IEND", b"")
    )


def _entry(relative):
    return {"id": "Selected", "path": relative, "kind": "image"}


def _spec(relative, content):
    return dict(_entry(relative), sha256=hashlib.sha256(content).hexdigest(), width=4, height=4)


def _selection(*items):
    return json.dumps({"schema": draft.SELECTION_SCHEMA, "assets": list(items)}).encode()


def _manifest(*items):
    return json.dumps({"schema": asset.MANIFEST_SCHEMA, "assets": list(items)}).encode()


def _fd_count():
    return len(os.listdir("/proc/self/fd")) if os.path.isdir("/proc/self/fd") else None


def _no_descriptor_growth(before):
    if before is not None:
        assert _fd_count() == before


@pytest.fixture
def project(tmp_path, monkeypatch):
    if not asset._supports_reader():
        pytest.skip("native descriptor path support unavailable")
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected external operation")
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    root = tmp_path / "project"
    (root / "assets" / "nested").mkdir(parents=True)
    return root


def _rebound_fixture(root, *, equal_bytes=False):
    relative = f"assets/nested/{MARK}.png"
    selected_path = root / relative
    old, new = _png(17), _png(17 if equal_bytes else 199)
    selected_path.write_bytes(old)
    standby = root.parent / "replacement"
    standby.mkdir()
    replacement_path = standby / selected_path.name
    replacement_path.write_bytes(new)
    detached = root.parent / "detached"
    return relative, selected_path, replacement_path, detached, old, new


def _hook_inode_read(monkeypatch, target, action, *, forbidden_path=None):
    inode = target.stat()
    forbidden = None if forbidden_path is None else forbidden_path.stat()
    original = os.read
    changed = []
    read_sizes = []
    def read(fd, size):
        current = os.fstat(fd)
        if forbidden is not None and os.path.samestat(forbidden, current):
            pytest.fail("read replacement payload within the original observation")
        if os.path.samestat(inode, current):
            if not changed:
                action()
                changed.append(True)
            block = original(fd, size)
            read_sizes.append(len(block))
            return block
        return original(fd, size)
    monkeypatch.setattr(os, "read", read)
    return changed, read_sizes


def _safe(result, *private_values):
    text = json.dumps(result)
    assert MARK not in text and "assets/" not in text
    for value in private_values:
        assert value not in text


@pytest.mark.parametrize("equal_bytes", [False, True])
def test_draft_selected_ancestor_rebind_during_actual_read_is_unverified(
    project, monkeypatch, equal_bytes,
):
    relative, target, replacement, detached, old, new = _rebound_fixture(project, equal_bytes=equal_bytes)
    before_fds = _fd_count()
    def rebind():
        target.parent.rename(detached)
        replacement.parent.rename(target.parent)
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, rebind, forbidden_path=replacement)
        actual = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    assert changed and sum(sizes) == len(old)
    assert target.read_bytes() == new and (detached / target.name).read_bytes() == old
    _no_descriptor_growth(before_fds)
    draft.validate_asset_draft_report(actual.report)
    _safe(actual.report, hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest())
    # Negative control: the old pinned directory's bytes cannot certify the
    # newly reachable selected path, even if replacement bytes are identical.
    if actual.private_manifest is not None:
        stale_digest = actual.private_manifest["assets"][0]["sha256"] == hashlib.sha256(old).hexdigest()
        pytest.fail(
            "detached selected directory yielded a private manifest draft; "
            f"baseline status={actual.report['status']}; old digest retained={stale_digest}"
        )
    assert not actual.report["eligible_for_manifest"]
    assert actual.report["status"] == "unverified"
    assert actual.report["integrity_issue_code"] == "asset_changed"
    assert actual.report["failed_position"] == 1 and actual.report["verified_count"] == 0
    # A fresh explicit stable invocation observes the new path, not the old
    # path or any hidden retry within the failed invocation.
    fresh = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    assert fresh.report["eligible_for_manifest"]
    assert fresh.private_manifest["assets"][0]["sha256"] == hashlib.sha256(new).hexdigest()


def test_saved_manifest_verifier_rebound_asset_ancestor_not_true_current_profile(project, monkeypatch):
    relative, target, replacement, detached, old, new = _rebound_fixture(project)
    manifest_path = project / asset.MANIFEST_NAME
    manifest_bytes = _manifest(_spec(relative, old))
    manifest_path.write_bytes(manifest_bytes)
    before_fds = _fd_count()
    def rebind():
        target.parent.rename(detached)
        replacement.parent.rename(target.parent)
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, rebind, forbidden_path=replacement)
        result = asset.verify_local_assets(project)
    assert changed and sum(sizes) == len(old)
    assert target.read_bytes() == new and (detached / target.name).read_bytes() == old
    assert manifest_path.read_bytes() == manifest_bytes
    _no_descriptor_growth(before_fds)
    asset.validate_asset_result(result)
    _safe(result, hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest())
    assert (result["ok"], result["issue_code"], result["status"]) == (False, "asset_changed", "unverified")
    assert result["failed_position"] == 1 and result["verified_count"] == 0
    assert asset.verify_local_assets(project)["issue_code"] == "asset_digest_mismatch"


@pytest.mark.parametrize("mode", ["removed", "symlink", "ordinary_file"])
def test_selected_parent_disappears_or_rebinds_to_non_directory_during_read(
    project, monkeypatch, mode,
):
    relative, target, replacement, detached, old, new = _rebound_fixture(project)
    before_fds = _fd_count()
    def rebind():
        parent = target.parent
        parent.rename(detached)
        if mode == "symlink":
            parent.symlink_to(replacement.parent, target_is_directory=True)
        elif mode == "ordinary_file":
            parent.write_bytes(b"synthetic non-directory")
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, rebind, forbidden_path=replacement)
        actual = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    assert changed and sum(sizes) == len(old)
    assert (detached / target.name).read_bytes() == old
    assert replacement.read_bytes() == new
    _no_descriptor_growth(before_fds)
    draft.validate_asset_draft_report(actual.report)
    _safe(actual.report, hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest())
    assert actual.private_manifest is None
    assert actual.report["integrity_issue_code"] == "asset_changed"
    assert actual.report["status"] == "unverified"


def test_fixed_manifest_root_rebound_during_actual_manifest_read_stops_asset_observation(project, monkeypatch):
    relative = f"assets/nested/{MARK}.png"
    content = _png(18)
    (project / relative).write_bytes(content)
    manifest_path = project / asset.MANIFEST_NAME
    original_manifest = _manifest(_spec(relative, content))
    manifest_path.write_bytes(original_manifest)
    new_root = project.parent / "replacement-project"
    (new_root / "assets" / "nested").mkdir(parents=True)
    # New root contains the same asset bytes. Reading old manifest followed
    # by new-root assets could look successful despite its invalid manifest.
    (new_root / relative).write_bytes(content)
    (new_root / asset.MANIFEST_NAME).write_bytes(b"invalid synthetic manifest")
    detached = project.parent / "detached-project"
    before_fds = _fd_count()
    def rebind():
        project.rename(detached)
        new_root.rename(project)
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, manifest_path, rebind)
        original_read = asset._read_selected
        observations = []
        def observe(workspace, path, **kwargs):
            observations.append(kwargs["manifest"])
            return original_read(workspace, path, **kwargs)
        m.setattr(asset, "_read_selected", observe)
        result = asset.verify_local_assets(project)
    assert changed and sum(sizes) == len(original_manifest)
    assert (project / asset.MANIFEST_NAME).read_bytes() == b"invalid synthetic manifest"
    assert (detached / asset.MANIFEST_NAME).read_bytes() == original_manifest
    _no_descriptor_growth(before_fds)
    asset.validate_asset_result(result)
    _safe(result)
    assert (result["ok"], result["issue_code"], result["status"]) == (False, "manifest_changed", "unverified")
    assert result["failed_position"] is None and result["verified_count"] == 0
    assert observations == [True]
    assert asset.verify_local_assets(project)["issue_code"] == "manifest_invalid"


def test_final_selected_name_replaced_after_pinned_name_stat_prevents_draft(project, monkeypatch):
    relative, target, replacement, _, old, new = _rebound_fixture(project)
    original = os.stat
    observations = []
    def observe(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path == target.name and kwargs.get("dir_fd") is not None:
            observations.append(result.st_ino)
            if len(observations) == 2:
                replacement.replace(target)
        return result
    before_fds = _fd_count()
    with monkeypatch.context() as m:
        m.setattr(asset, "_supports_reader", lambda: True)
        m.setattr(os, "stat", observe)
        actual = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    assert len(observations) >= 2 and target.read_bytes() == new
    _no_descriptor_growth(before_fds)
    draft.validate_asset_draft_report(actual.report)
    _safe(actual.report, hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest())
    assert actual.private_manifest is None
    assert actual.report["integrity_issue_code"] == "asset_changed"


def test_rebound_later_asset_never_returns_partial_private_manifest(project, monkeypatch):
    first = project / "assets" / "first.png"
    first_bytes = _png(5)
    first.write_bytes(first_bytes)
    relative, target, replacement, detached, old, new = _rebound_fixture(project)
    first_item = {"id": "First", "path": "assets/first.png", "kind": "image"}
    before_fds = _fd_count()
    def rebind():
        target.parent.rename(detached)
        replacement.parent.rename(target.parent)
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, rebind, forbidden_path=replacement)
        actual = draft.draft_asset_manifest(project, _selection(first_item, _entry(relative)))
    assert changed and sum(sizes) == len(old)
    assert first.read_bytes() == first_bytes and target.read_bytes() == new
    _no_descriptor_growth(before_fds)
    draft.validate_asset_draft_report(actual.report)
    _safe(actual.report)
    assert actual.private_manifest is None
    assert actual.report["integrity_issue_code"] == "asset_changed"
    assert actual.report["verified_count"] == 1 and actual.report["failed_position"] == 2


def test_selected_final_name_removed_during_actual_payload_read_is_observed_drift(project, monkeypatch):
    relative, target, _, _, old, _ = _rebound_fixture(project)
    before_fds = _fd_count()
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, target.unlink)
        actual = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    assert changed and sum(sizes) == len(old) and not target.exists()
    _no_descriptor_growth(before_fds)
    draft.validate_asset_draft_report(actual.report)
    _safe(actual.report)
    assert actual.private_manifest is None
    assert actual.report["status"] == "unverified"
    assert actual.report["integrity_issue_code"] == "asset_changed"
    assert draft.review_asset_selection(project, _selection(_entry(relative)))["integrity_issue_code"] == "asset_missing"


def test_stable_selected_file_one_payload_open_and_bounded_second_name_walk(project, monkeypatch):
    relative, target, replacement, _, old, new = _rebound_fixture(project)
    unselected = target.parent / "unselected.png"
    unselected.write_bytes(b"invalid unselected bytes")
    payload_names = []
    directory_walks = []
    original_open = os.open
    original_walk = asset._open_project_parent
    original_read = os.read
    target_inode = target.stat()
    actual_bytes = 0
    def observe_open(name, flags, *args, **kwargs):
        if name in (target.name, unselected.name) and kwargs.get("dir_fd") is not None:
            payload_names.append(name)
        return original_open(name, flags, *args, **kwargs)
    def walk(root, parts):
        directory_walks.append(parts)
        return original_walk(root, parts)
    def read(fd, size):
        nonlocal actual_bytes
        block = original_read(fd, size)
        if os.path.samestat(target_inode, os.fstat(fd)):
            actual_bytes += len(block)
        return block
    before_fds = _fd_count()
    with monkeypatch.context() as m:
        m.setattr(asset, "_supports_reader", lambda: True)
        m.setattr(os, "open", observe_open)
        m.setattr(os, "read", read)
        m.setattr(asset, "_open_project_parent", walk)
        result = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    _no_descriptor_growth(before_fds)
    assert result.report["eligible_for_manifest"]
    assert result.private_manifest["assets"][0]["sha256"] == hashlib.sha256(old).hexdigest()
    assert actual_bytes == len(old)
    assert payload_names == [target.name]
    assert directory_walks == [("assets", "nested"), ("assets", "nested")]
    assert unselected.read_bytes() == b"invalid unselected bytes" and replacement.read_bytes() == new
    assert not (project / asset.MANIFEST_NAME).exists()


def test_unrelated_directory_entry_change_is_not_selected_path_drift(project, monkeypatch):
    relative, target, _, _, old, _ = _rebound_fixture(project)
    other = target.parent / "unselected.png"
    def unrelated():
        other.write_bytes(b"synthetic unrelated data")
    before_fds = _fd_count()
    with monkeypatch.context() as m:
        changed, sizes = _hook_inode_read(m, target, unrelated)
        result = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    _no_descriptor_growth(before_fds)
    assert changed and sum(sizes) == len(old)
    assert result.report["eligible_for_manifest"]
    assert result.private_manifest["assets"][0]["sha256"] == hashlib.sha256(old).hexdigest()
    assert other.read_bytes() == b"synthetic unrelated data"


@pytest.mark.parametrize("fault,code,status", [
    (FileNotFoundError(MARK), "asset_changed", "unverified"),
    (NotADirectoryError(MARK), "asset_changed", "unverified"),
    (OSError(errno.ELOOP, MARK), "asset_changed", "unverified"),
    (PermissionError(errno.EACCES, MARK), "asset_read_failed", "unverified"),
    (OSError(errno.EIO, MARK), "asset_read_failed", "unverified"),
    (MemoryError(MARK), "resource_limit", "resource_limited"),
    (KeyboardInterrupt(MARK), None, None),
])
def test_name_rewalk_fault_or_interrupt_releases_all_admitted_descriptors(project, monkeypatch, fault, code, status):
    relative, target, _, _, old, _ = _rebound_fixture(project)
    original = asset._open_project_parent
    before_fds = _fd_count()
    calls = []
    first_parent = []
    def walk(root, parts):
        calls.append(parts)
        if len(calls) == 2:
            raise fault
        fd = original(root, parts)
        first_parent.append(fd)
        return fd
    with monkeypatch.context() as m:
        m.setattr(asset, "_open_project_parent", walk)
        if isinstance(fault, KeyboardInterrupt):
            with pytest.raises(KeyboardInterrupt):
                draft.draft_asset_manifest(project, _selection(_entry(relative)))
        else:
            result = draft.draft_asset_manifest(project, _selection(_entry(relative)))
            draft.validate_asset_draft_report(result.report)
            _safe(result.report)
            assert result.private_manifest is None
            assert result.report["integrity_issue_code"] == code
            assert result.report["status"] == status
    assert len(calls) == 2
    for fd in first_parent:
        with pytest.raises(OSError):
            os.fstat(fd)
    _no_descriptor_growth(before_fds)
    assert target.read_bytes() == old


def test_name_rewalk_descriptor_close_failure_not_successful(project, monkeypatch):
    relative, target, _, _, old, _ = _rebound_fixture(project)
    original_walk = asset._open_project_parent
    original_close = os.close
    calls = []
    recheck_descriptors = []
    closed = []
    def walk(root, parts):
        fd = original_walk(root, parts)
        calls.append(parts)
        if len(calls) == 2:
            recheck_descriptors.append(fd)
        return fd
    def close(fd):
        original_close(fd)
        if fd in recheck_descriptors and fd not in closed:
            closed.append(fd)
            raise OSError(errno.EIO, MARK)
    before_fds = _fd_count()
    with monkeypatch.context() as m:
        m.setattr(asset, "_open_project_parent", walk)
        m.setattr(os, "close", close)
        result = draft.draft_asset_manifest(project, _selection(_entry(relative)))
    draft.validate_asset_draft_report(result.report)
    _safe(result.report)
    assert result.private_manifest is None and result.report["integrity_issue_code"] == "asset_read_failed"
    assert len(calls) == 2 and closed == recheck_descriptors
    _no_descriptor_growth(before_fds)
    assert target.read_bytes() == old
