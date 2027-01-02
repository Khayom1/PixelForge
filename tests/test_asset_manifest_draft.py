"""Actual explicit PNG manifest drafting, synthetic files only."""
from __future__ import annotations

import hashlib
import io
import json
import os
import socket
import struct
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

import pytest

from pixelforge import asset_integrity as asset
from pixelforge import asset_manifest_draft as draft

ROOT = Path(__file__).resolve().parents[1]
MARK = "private-selected-fixture-b516"


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF))


def png(width=48, height=16, *, depth=8, color=6, packed=None):
    channels = 3 if color == 2 else 4
    if packed is None:
        row = b"\0" + bytes([7, 61, 92, 255][:channels]) * width
        packed = zlib.compress(row * height)
    return (asset._SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth,
                                                       color, 0, 0, 0))
            + chunk(b"IDAT", packed) + chunk(b"IEND", b""))


def chosen(root, filename=None, identifier="Selected", *, image=False, content=None,
           fw=16, fh=16):
    path = root / "assets" / (filename or MARK + ".png")
    data = png() if content is None else content
    path.write_bytes(data)
    spec = {"id": identifier, "path": "assets/" + path.name,
            "kind": "image" if image else "sprite_sheet"}
    if not image:
        spec.update(frame_width=fw, frame_height=fh)
    return spec, path, data


def selection(*items):
    return json.dumps({"schema": draft.SELECTION_SCHEMA, "assets": list(items)}).encode("utf-8")


@pytest.fixture
def project(tmp_path):
    if not asset._supports_reader():
        pytest.skip("native descriptor paths unavailable")
    root = tmp_path / "project"
    root.mkdir()
    (root / "assets").mkdir()
    return root


@pytest.fixture
def guarded(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected external I/O")
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)


def safe(result):
    draft.validate_asset_draft_report(result)
    text = json.dumps(result)
    assert MARK not in text and "assets/" not in text and "sha256" not in text
    return result


def test_actual_existing_verifier_missing_manifest_then_explicit_draft_roundtrip(project, guarded):
    item, path, content = chosen(project)
    assert asset.verify_local_assets(project)["issue_code"] == "manifest_missing"
    report = safe(draft.review_asset_selection(project, selection(item)))
    result = draft.draft_asset_manifest(project, selection(item))
    assert result.report == report
    assert report["eligible_for_manifest"] and report["verified_count"] == 1
    manifest = result.private_manifest
    assert manifest == {"schema": asset.MANIFEST_SCHEMA, "assets": [
        dict(item, sha256=hashlib.sha256(content).hexdigest(), width=48, height=16),
    ]}
    assert not (project / asset.MANIFEST_NAME).exists()
    assert path.read_bytes() == content
    # This is an explicit caller action in a synthetic fixture only.
    (project / asset.MANIFEST_NAME).write_text(json.dumps(manifest), encoding="utf-8")
    assert asset.verify_local_assets(project)["ok"]


def test_existing_manifest_and_unselected_assets_never_read_or_written(project, guarded, monkeypatch):
    item, path, content = chosen(project)
    unselected = project / "assets/unselected.png"
    unselected.write_bytes(b"do not read")
    existing = project / asset.MANIFEST_NAME
    existing.write_bytes(b"existing manifest untouched")
    before = [(p.stat().st_ino, p.read_bytes()) for p in (path, unselected, existing)]
    observed = []
    real_read = asset._read_selected
    def read(workspace, relative, **kwargs):
        observed.append(relative)
        assert not kwargs["manifest"] and relative == item["path"]
        return real_read(workspace, relative, **kwargs)
    monkeypatch.setattr(asset, "_read_selected", read)
    result = draft.draft_asset_manifest(project, selection(item))
    assert result.private_manifest is not None and safe(result.report)["eligible_for_manifest"]
    assert observed == [item["path"]]
    assert [(p.stat().st_ino, p.read_bytes()) for p in (path, unselected, existing)] == before
    assert path.read_bytes() == content


@pytest.mark.parametrize("color", [2, 6])
def test_original_rgb_or_rgba_actual_dimension_not_caller_claim(project, guarded, color):
    item, _, content = chosen(project, image=True, content=png(37, 19, color=color))
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["eligible_for_manifest"]
    record = result.private_manifest["assets"][0]
    assert (record["width"], record["height"], record["sha256"]) == (
        37, 19, hashlib.sha256(content).hexdigest(),
    )
    assert set(record) == {"id", "path", "kind", "width", "height", "sha256"}


@pytest.mark.parametrize("value,code", [
    (b"\xff", "selection_invalid"),
    (b"[]", "selection_invalid"),
    (b'{"schema":"pixelforge.asset-selection.v1","assets":[],"\\u0061ssets":[]}',
     "selection_duplicate_name"),
    (b" " * (draft.MAX_SELECTION_BYTES + 1), "selection_size_limit"),
    (b"[" * 1500 + b"0" + b"]" * 1500, "selection_complexity_limit"),
    (selection(), "selection_count_invalid"),
    (b'{"schema":"pixelforge.asset-selection.v1","assets":[{"id":"\\ud800"}]}',
     "selection_invalid"),
    (b'{"schema":"pixelforge.asset-selection.v1","assets":[{"id":1.5}]}', "selection_invalid"),
])
def test_bad_selection_original_bytes_before_any_workspace_read(guarded, monkeypatch, value, code):
    monkeypatch.setattr(draft, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = draft.draft_asset_manifest(MARK, value)
    assert safe(result.report)["issue_code"] == code
    assert result.private_manifest is None


@pytest.mark.parametrize("changes,code", [
    ({"path": "../outside.png"}, "selection_path_invalid"),
    ({"path": "assets/.hidden.png"}, "selection_path_invalid"),
    ({"path": "assets/sub/..//image.png"}, "selection_path_invalid"),
    ({"id": "bad/id"}, "selection_asset_invalid"),
    ({"sha256": "pretend"}, "selection_asset_invalid"),
    ({"width": 48}, "selection_asset_invalid"),
    ({"frame_width": True}, "selection_grid_invalid"),
    ({"frame_height": 4096}, "selection_grid_invalid"),
    ({"kind": "image"}, "selection_asset_invalid"),
])
def test_preflight_disallows_claimed_dimensions_hash_and_unsafe_selection(
    project, guarded, monkeypatch, changes, code,
):
    item, _, _ = chosen(project)
    item.update(changes)
    monkeypatch.setattr(draft, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["issue_code"] == code
    assert result.report["failed_position"] == 1 and result.private_manifest is None


@pytest.mark.parametrize("case,code", [
    ("id", "selection_duplicate_id"),
    ("path", "selection_duplicate_path"),
])
def test_duplicate_casefolded_selection_rejected_before_workspace(project, guarded, monkeypatch, case, code):
    one, _, _ = chosen(project)
    two = dict(one, id="Other", path="assets/other.png")
    if case == "id":
        two["id"] = one["id"].lower()
    else:
        two["path"] = one["path"].upper().replace("ASSETS", "assets")
    monkeypatch.setattr(draft, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = draft.draft_asset_manifest(project, selection(one, two))
    assert safe(result.report)["issue_code"] == code
    assert result.report["failed_position"] == 2 and result.private_manifest is None


@pytest.mark.parametrize("mode,code,status", [
    ("signature", "png_signature_invalid", "invalid"),
    ("crc", "png_crc_mismatch", "invalid"),
    ("short_header", "png_chunk_invalid", "invalid"),
    ("oversize_header", "asset_dimension_limit", "resource_limited"),
    ("unsupported", "png_unsupported_encoding", "unverified"),
    ("grid", "frame_geometry_invalid", "invalid"),
    ("invalid_zlib", "png_decode_invalid", "invalid"),
])
def test_unverified_or_invalid_observed_png_never_yields_private_manifest(
    project, guarded, mode, code, status,
):
    content = png()
    if mode == "signature":
        content = b"not an image"
    elif mode == "crc":
        content = content[:29] + bytes([content[29] ^ 1]) + content[30:]
    elif mode == "short_header":
        content = content[:23]
    elif mode == "oversize_header":
        content = png(2049, 1)
    elif mode == "unsupported":
        content = png(depth=16)
    elif mode == "grid":
        content = png(47, 16)
    else:
        content = png(packed=b"invalid zlib")
    item, _, _ = chosen(project, content=content)
    result = draft.draft_asset_manifest(project, selection(item))
    report = safe(result.report)
    assert report["issue_code"] == "asset_integrity_failed"
    assert (report["status"], report["integrity_issue_code"]) == (status, code)
    assert result.private_manifest is None and not report["eligible_for_manifest"]


def test_later_missing_file_never_returns_partial_manifest(project, guarded):
    first, _, _ = chosen(project)
    second = dict(first, id="Other", path="assets/missing.png")
    result = draft.draft_asset_manifest(project, selection(first, second))
    report = safe(result.report)
    assert report["integrity_issue_code"] == "asset_missing"
    assert report["verified_count"] == 1 and report["failed_position"] == 2
    assert result.private_manifest is None


def test_linked_external_and_hardlinked_selected_assets_denied(project, guarded, monkeypatch):
    data = png()
    outside = project.parent / "synthetic-outside.png"
    outside.write_bytes(data)
    linked = project / "assets" / (MARK + ".png")
    item = {"id": "Selected", "kind": "image", "path": "assets/" + linked.name}
    original = os.read
    metadata = outside.stat()
    def read(fd, size):
        if os.path.samestat(metadata, os.fstat(fd)):
            pytest.fail("read outside selected project")
        return original(fd, size)
    monkeypatch.setattr(os, "read", read)
    try:
        linked.symlink_to(outside)
    except OSError:
        pytest.skip("symlink fixture unavailable")
    assert draft.draft_asset_manifest(project, selection(item)).private_manifest is None
    linked.unlink()
    try:
        os.link(outside, linked)
    except OSError:
        pytest.skip("hardlink fixture unavailable")
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["integrity_issue_code"] == "asset_not_regular"
    assert result.private_manifest is None


def test_raw_aggregate_reaches_second_selected_file_before_read(project, guarded, monkeypatch):
    first, _, payload = chosen(project)
    second, _, _ = chosen(project, "other.png", "Other")
    monkeypatch.setattr(asset, "MAX_TOTAL_RAW_BYTES", len(payload) * 2 - 1)
    result = draft.draft_asset_manifest(project, selection(first, second))
    assert safe(result.report)["integrity_issue_code"] == "asset_total_raw_limit"
    assert result.report["verified_count"] == 1 and result.private_manifest is None


def test_tiny_png_decompression_bomb_does_not_draft(project, guarded):
    content = png(1,1,packed=zlib.compress(b"\0" * (1024 * 1024)))
    item, _, _ = chosen(project, image=True, content=content)
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["integrity_issue_code"] == "png_decode_invalid"
    assert result.private_manifest is None


def test_missing_descriptor_capability_does_not_open_workspace(project, guarded, monkeypatch):
    item, _, _ = chosen(project)
    monkeypatch.setattr(asset, "_supports_reader", lambda: False)
    monkeypatch.setattr(draft, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["issue_code"] == "descriptor_paths_unavailable"
    assert result.private_manifest is None


@pytest.mark.parametrize("fault", [MemoryError, KeyboardInterrupt])
def test_local_draft_failure_and_interrupt_cannot_return_private_manifest(project, guarded, monkeypatch, fault):
    item, _, _ = chosen(project)
    def fail(*args, **kwargs):
        raise fault(MARK)
    monkeypatch.setattr(asset, "_read_selected", fail)
    if fault is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            draft.draft_asset_manifest(project, selection(item))
    else:
        result = draft.draft_asset_manifest(project, selection(item))
        assert safe(result.report)["integrity_issue_code"] == "resource_limit"
        assert result.private_manifest is None


def test_failure_to_readmit_complete_draft_not_reported_as_success(project, guarded, monkeypatch):
    item, _, _ = chosen(project)
    def fail(*args, **kwargs):
        raise asset.AssetIntegrityError("manifest_invalid")
    monkeypatch.setattr(asset, "parse_asset_manifest", fail)
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["issue_code"] == "draft_validation_failed"
    assert result.report["verified_count"] == 1 and not result.report["eligible_for_manifest"]
    assert result.private_manifest is None


def test_maximum_selected_64_actual_small_pngs_roundtrip(project, guarded):
    records = []
    for i in range(asset.MAX_ASSETS):
        item, _, _ = chosen(project, f"image{i}.png", f"Asset{i}", image=True, content=png(1,1))
        records.append(item)
    result = draft.draft_asset_manifest(project, selection(*records))
    assert safe(result.report)["verified_count"] == asset.MAX_ASSETS
    manifest = result.private_manifest
    assert [item["id"] for item in manifest["assets"]] == [item["id"] for item in records]
    raw = json.dumps(manifest).encode()
    assert len(raw) <= asset.MAX_MANIFEST_BYTES
    assert len(asset.parse_asset_manifest(raw)) == asset.MAX_ASSETS
    assert len(json.dumps(result.report)) < 1000


def test_selection_count_over_limit_no_workspace(project, guarded, monkeypatch):
    item, _, _ = chosen(project)
    items = [dict(item, id=f"Item{i}", path=f"assets/{i}.png") for i in range(asset.MAX_ASSETS+1)]
    monkeypatch.setattr(draft, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = draft.draft_asset_manifest(project, selection(*items))
    assert safe(result.report)["issue_code"] == "selection_count_invalid"
    assert result.private_manifest is None


def test_fixed_report_mutations_rejected(project, guarded):
    item, _, _ = chosen(project)
    report = draft.review_asset_selection(project, selection(item))
    for change in ({"private_manifest": MARK}, {"verified_count": 0}, {"status": "invalid"},
                   {"eligible_for_manifest": False}, {"failed_position": True},
                   {"issue_code": "selection_invalid"}, {"integrity_issue_code": "png_decode_invalid"},
                   {"caveats": [MARK]}):
        with pytest.raises(ValueError):
            draft.validate_asset_draft_report(dict(report, **change))


def test_actual_standalone_cli_requires_explicit_private_selection(project):
    item, _, payload = chosen(project)
    command = [sys.executable, "-B", "-m", "pixelforge.asset_manifest_draft",
               "--workspace", str(project)]
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "PIXELFORGE_BASE_URL": "https://not-used.invalid", "PIXELFORGE_API_KEY": MARK}
    for mode in ("--status", "--manifest"):
        process = subprocess.run(command + [mode], input=selection(item), env=env, cwd=project,
                                 capture_output=True, timeout=10, check=False)
        assert process.returncode == 0 and not process.stderr
        if mode == "--status":
            assert safe(json.loads(process.stdout))["eligible_for_manifest"]
        else:
            value = json.loads(process.stdout)
            assert value["assets"][0]["path"] == item["path"]
            assert value["assets"][0]["sha256"] == hashlib.sha256(payload).hexdigest()
    failed = subprocess.run(command + ["--manifest"], input=b"bad", env=env, cwd=project,
                            capture_output=True, timeout=10, check=False)
    assert failed.returncode == 1 and not failed.stdout
    assert safe(json.loads(failed.stderr))["issue_code"] == "selection_invalid"
    assert not (project / asset.MANIFEST_NAME).exists()


def test_explicit_mode_required_and_stream_bounds(project, guarded):
    item, _, _ = chosen(project)
    stdout, stderr = io.StringIO(), io.StringIO()
    assert draft.run(["--workspace", MARK], stdin=io.BytesIO(selection(item)), stdout=stdout,
                     stderr=stderr) == 2
    assert not stdout.getvalue() and MARK not in stderr.getvalue()
    class CountingStream(io.BytesIO):
        count = 0
        def read(self, size=-1):
            value = super().read(size)
            self.count += len(value)
            return value
    stream = CountingStream(b" " * (draft.MAX_SELECTION_BYTES+1000))
    stdout, stderr = io.StringIO(), io.StringIO()
    assert draft.run(["--workspace", str(project), "--status"], stdin=stream,
                     stdout=stdout, stderr=stderr) == 1
    assert stream.count == draft.MAX_SELECTION_BYTES+1
    assert safe(json.loads(stdout.getvalue()))["issue_code"] == "selection_size_limit"
    assert not stderr.getvalue()


def test_nonexistent_workspace_never_created(project, guarded):
    root = project / "not-created"
    item = {"id":"Image","kind":"image","path":"assets/selected.png"}
    result = draft.draft_asset_manifest(root, selection(item))
    assert safe(result.report)["issue_code"] == "workspace_unavailable"
    assert result.private_manifest is None and not root.exists()


def test_protected_workspace_subpath_rejected_without_payload(project, guarded):
    root = project / "assets" / "credentials"
    root.mkdir()
    source = root / "hidden.png"
    source.write_bytes(png())
    item = {"id":"Image","kind":"image","path":"assets/credentials/hidden.png"}
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["integrity_issue_code"] == "asset_path_invalid"
    assert result.private_manifest is None


def test_observed_growth_cannot_draft_inconsistent_digest(project, guarded, monkeypatch):
    item, path, data = chosen(project)
    before = path.stat()
    original = os.read
    count = 0
    changed = False
    def read(fd, size):
        nonlocal count, changed
        if os.path.samestat(before, os.fstat(fd)):
            if not changed:
                with path.open("ab") as stream:
                    stream.write(b"X" * 10000)
                changed = True
            block = original(fd, size)
            count += len(block)
            return block
        return original(fd, size)
    monkeypatch.setattr(os, "read", read)
    result = draft.draft_asset_manifest(project, selection(item))
    assert safe(result.report)["integrity_issue_code"] == "asset_changed"
    assert result.private_manifest is None and changed and count <= len(data)+1


def test_failed_cli_private_output_not_successful_or_retried(project, guarded):
    item, _, _ = chosen(project)
    class ShortWrite:
        def write(self, value):
            return len(value)-1
        def flush(self):
            pytest.fail("flushed incomplete private output")
    stderr = io.StringIO()
    assert draft.run(["--workspace", str(project), "--manifest"],
                     stdin=io.BytesIO(selection(item)), stdout=ShortWrite(), stderr=stderr) == 2
    assert "complete" in stderr.getvalue() and MARK not in stderr.getvalue()
    assert not (project / asset.MANIFEST_NAME).exists()
