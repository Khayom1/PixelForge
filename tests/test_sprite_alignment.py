"""Actual selected synthetic PNG/artist-plan geometry composition, offline only."""
from __future__ import annotations

import copy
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

from pixelforge import animation_handoff as artist
from pixelforge import asset_integrity as assets
from pixelforge import sprite_alignment as align

ROOT = Path(__file__).resolve().parents[1]
MARK = "synthetic-private-fixture-57e2"
EXAMPLE = ROOT / "docs/animation-handoff-example.json"


def png(width=48, height=16):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF))
    row = b"\0" + b"\xff\x33\x66\xff" * width
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(row * height)) + chunk(b"IEND", b""))


def plan():
    return json.loads(EXAMPLE.read_bytes())


def encoded(value):
    return json.dumps(value).encode("utf-8")


def create_asset(root, identifier="player", *, path=None, image=False, payload=None,
                 width=48, height=16):
    filename = path or MARK + ".png"
    data = png(width, height) if payload is None else payload
    (root / "assets" / filename).write_bytes(data)
    record = {"id": identifier, "path": "assets/" + filename,
              "sha256": hashlib.sha256(data).hexdigest(),
              "kind": "image" if image else "sprite_sheet",
              "width": width, "height": height}
    if not image:
        record.update(frame_width=16, frame_height=16)
    return record


def selection(root, entries):
    path = root / assets.MANIFEST_NAME
    path.write_bytes(encoded({"schema": assets.MANIFEST_SCHEMA, "assets": entries}))
    return path


@pytest.fixture
def project(tmp_path):
    if not assets._supports_reader():
        pytest.skip("native descriptor paths unavailable")
    root = tmp_path / "project"
    root.mkdir()
    (root / "assets").mkdir()
    return root


@pytest.fixture
def guarded(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected external I/O")
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)


def checked(root, value):
    result = align.verify_sprite_alignment(root, encoded(value))
    align.validate_sprite_alignment_result(result)
    assert MARK not in json.dumps(result)
    assert "assets/" not in json.dumps(result)
    return result


def no_payload_reads(monkeypatch):
    real = assets._read_selected
    seen = []
    def read(workspace, relative, **kwargs):
        seen.append(relative)
        if not kwargs["manifest"]:
            pytest.fail("read unqualified/unrequested asset payload")
        return real(workspace, relative, **kwargs)
    monkeypatch.setattr(assets, "_read_selected", read)
    return seen


def test_exact_artist_example_and_actual_48x16_grid(project, guarded):
    record = create_asset(project)
    declared = selection(project, [record])
    path = project / record["path"]
    before = [(file.stat().st_ino, file.read_bytes()) for file in (declared, path)]
    result = checked(project, plan())
    assert result == {
        "schema": align.RESULT_SCHEMA, "status": "aligned_geometry", "geometry_aligned": True,
        "planning_status": "consistent",
        "planned_asset_count": 1, "planned_frame_count": 3, "selected_asset_count": 1,
        "verified_asset_count": 1, "verified_frame_count": 3, "verified_grid_frame_count": 3,
        "failed_asset_position": None, "failed_frame_position": None,
        "issue_code": "none", "integrity_issue_code": None, "caveats": list(align.CAVEATS),
    }
    assert before == [(file.stat().st_ino, file.read_bytes()) for file in (declared, path)]


@pytest.mark.parametrize("change,expected", [("timing", "inconsistent"), ("empty_clips", "needs_decisions"),
                                                ("permission", "needs_decisions")])
def test_geometry_alignment_does_not_hide_independent_artist_decisions(project, guarded, change, expected):
    selection(project, [create_asset(project)])
    raw = plan()
    record = raw["assets"][0]
    if change == "timing":
        record["clips"][1]["timing"]["values"].pop()
    elif change == "empty_clips":
        record["clips"] = []
        record["transitions"] = []
    else:
        record["source"] = {"kind": "authorized", "permission_confirmed": None}
    result = checked(project, raw)
    assert result["geometry_aligned"] and result["planning_status"] == expected
    assert result["verified_frame_count"] == 3


@pytest.mark.parametrize("kind", ["image", "sprite_sheet"])
def test_irregular_image_frames_and_exact_grid_aliases_not_disallowed(project, guarded, kind):
    selection(project, [create_asset(project, image=kind == "image")])
    raw = plan()
    frames = raw["assets"][0]["frames"]
    if kind == "image":
        frames[0]["rect"] = {"x": 1, "y": 2, "width": 7, "height": 8}
        frames[1]["rect"] = {"x": 19, "y": 1, "width": 11, "height": 14}
    frames[2]["rect"] = dict(frames[0]["rect"])
    result = checked(project, raw)
    assert result["geometry_aligned"]
    assert result["verified_frame_count"] == 3
    assert result["verified_grid_frame_count"] == (0 if kind == "image" else 3)


@pytest.mark.parametrize("case,code,ap,fp", [
    ("wrong_dimensions", "sheet_dimension_mismatch", 1, None),
    ("no_sheet", "sheet_undecided", 1, None),
    ("no_frames", "frames_undecided", 1, None),
    ("no_rect", "frame_rect_undecided", 1, 2),
    ("outside", "frame_outside_selected_sheet", 1, 2),
    ("off_grid", "frame_not_declared_grid_cell", 1, 2),
    ("partial_cell", "frame_not_declared_grid_cell", 1, 2),
    ("case_only_id", "asset_selection_mismatch", None, None),
    ("duplicate_frame", "plan_duplicate_frame", 1, 2),
    ("duplicate_asset", "plan_duplicate_asset", 2, None),
    ("case_duplicate_asset", "plan_duplicate_asset", 2, None),
])
def test_declared_mismatch_never_reads_png_payload(project, guarded, monkeypatch, case, code, ap, fp):
    selection(project, [create_asset(project)])
    raw = plan()
    record = raw["assets"][0]
    if case == "wrong_dimensions":
        record["sheet"]["width"] = 49
    elif case == "no_sheet":
        record["sheet"] = None
    elif case == "no_frames":
        record["frames"] = []
    elif case == "no_rect":
        record["frames"][1]["rect"] = None
    elif case == "outside":
        record["frames"][1]["rect"]["x"] = 33
    elif case == "off_grid":
        record["frames"][1]["rect"]["x"] = 17
    elif case == "partial_cell":
        record["frames"][1]["rect"]["width"] = 15
    elif case == "case_only_id":
        record["id"] = "Player"
    elif case == "duplicate_frame":
        record["frames"][1]["id"] = record["frames"][0]["id"]
    else:
        other = copy.deepcopy(record)
        if case == "case_duplicate_asset":
            other["id"] = "Player"
        raw["assets"].append(other)
    seen = no_payload_reads(monkeypatch)
    result = checked(project, raw)
    assert result["geometry_aligned"] is False
    assert (result["issue_code"], result["failed_asset_position"],
            result["failed_frame_position"]) == (code, ap, fp)
    assert result["verified_asset_count"] == result["verified_frame_count"] == 0
    assert seen == [assets.MANIFEST_NAME]


def test_manifest_extra_unrequested_asset_is_not_read(project, guarded, monkeypatch):
    selection(project, [create_asset(project), create_asset(project, "Other", path="other.png")])
    seen = no_payload_reads(monkeypatch)
    result = checked(project, plan())
    assert result["issue_code"] == "asset_selection_mismatch"
    assert result["selected_asset_count"] == 2 and result["planned_asset_count"] == 1
    assert seen == [assets.MANIFEST_NAME]


@pytest.mark.parametrize("value,code", [
    (b"\xff", "plan_invalid"),
    (b"[]", "plan_invalid"),
    (b'{"schema":"x","schema":"y"}', "plan_invalid"),
    (b" " * (artist.MAX_INPUT_BYTES + 1), "plan_resource_limit"),
    (b"[" * (artist.MAX_JSON_DEPTH + 1), "plan_resource_limit"),
    ({"schema": "pixelforge.sprite-alignment.v1", "geometry_aligned": True}, "plan_invalid"),
])
def test_invalid_or_claimed_plan_status_before_workspace_access(guarded, monkeypatch, value, code):
    monkeypatch.setattr(align, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = align.verify_sprite_alignment(MARK, value)
    assert result["issue_code"] == code and not result["geometry_aligned"]
    assert result["planned_asset_count"] is None


def test_invalid_artist_large_or_boolean_rectangle_rejected_without_workspace(guarded, monkeypatch):
    raw = plan()
    monkeypatch.setattr(align, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    for value in (True, 10**12):
        raw["assets"][0]["frames"][0]["rect"]["x"] = value
        assert align.verify_sprite_alignment(MARK, encoded(raw))["issue_code"] == "plan_invalid"


@pytest.mark.parametrize("mode,integrity_issue", [("wrong_header", "png_dimension_mismatch"),
                                                   ("digest_changed", "asset_digest_mismatch"),
                                                   ("corrupt", "png_decode_invalid")])
def test_declared_alignment_alone_never_establishes_actual_asset_evidence(
    project, guarded, mode, integrity_issue,
):
    data = png(32, 16) if mode == "wrong_header" else png()
    if mode == "corrupt":
        def chunk(kind, raw):
            return struct.pack(">I", len(raw)) + kind + raw + struct.pack(
                ">I", zlib.crc32(raw, zlib.crc32(kind)) & 0xFFFFFFFF)
        data = (assets._SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB",48,16,8,6,0,0,0))
                + chunk(b"IDAT", b"invalid zlib") + chunk(b"IEND", b""))
    record = create_asset(project, payload=data)
    selection(project, [record])
    if mode == "digest_changed":
        (project / record["path"]).write_bytes(png(48, 32))
    result = checked(project, plan())
    assert result["issue_code"] == "asset_file_failed"
    assert result["integrity_issue_code"] == integrity_issue
    assert not result["geometry_aligned"] and result["verified_frame_count"] == 0


def test_same_manifest_observation_used_once_not_later_reparsed_selection(project, guarded, monkeypatch):
    original = create_asset(project)
    source = selection(project, [original])
    replacement = create_asset(project, "Different", path="replacement.png")
    real = assets._read_selected
    seen = []
    def read(workspace, relative, **kwargs):
        seen.append(relative)
        payload = real(workspace, relative, **kwargs)
        if kwargs["manifest"]:
            selection(project, [replacement])
        return payload
    monkeypatch.setattr(assets, "_read_selected", read)
    result = checked(project, plan())
    assert result["geometry_aligned"]
    assert seen == [source.name, original["path"]]
    assert "observed_files_not_atomic_snapshot" in result["caveats"]


def second_asset_plan():
    raw = plan()
    second = copy.deepcopy(raw["assets"][0])
    second["id"] = "Other"
    raw["assets"].append(second)
    return raw


def test_plan_order_not_manifest_order_and_no_partial_success(project, guarded):
    second = create_asset(project, "Other", path="other.png")
    first = create_asset(project)
    selection(project, [second, first])
    (project / second["path"]).write_bytes(png(48, 32))
    result = checked(project, second_asset_plan())
    assert not result["geometry_aligned"]
    assert (result["verified_asset_count"], result["verified_frame_count"],
            result["verified_grid_frame_count"], result["failed_asset_position"]) == (1, 3, 3, 2)
    assert result["integrity_issue_code"] == "asset_digest_mismatch"


def test_asset_resource_limit_propagates_without_falsely_verifying_frames(project, guarded, monkeypatch):
    first = create_asset(project)
    second = create_asset(project, "Other", path="other.png")
    selection(project, [first, second])
    monkeypatch.setattr(assets, "MAX_TOTAL_RAW_BYTES", 2 * len(png()) - 1)
    result = checked(project, second_asset_plan())
    assert result["status"] == "resource_limited"
    assert result["integrity_issue_code"] == "asset_total_raw_limit"
    assert result["verified_asset_count"] == 1 and result["verified_frame_count"] == 3


def test_no_actual_read_on_missing_descriptor_capability(project, guarded, monkeypatch):
    monkeypatch.setattr(assets, "_supports_reader", lambda: False)
    monkeypatch.setattr(align, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = checked(project, plan())
    assert result["issue_code"] == "descriptor_paths_unavailable"
    assert result["planning_status"] == "consistent"


def test_manifest_error_is_fixed_without_raw_data(project, guarded):
    (project / assets.MANIFEST_NAME).write_bytes(b'{"schema":"bad","assets":[]}')
    result = checked(project, plan())
    assert result["issue_code"] == "asset_manifest_failed"
    assert result["integrity_issue_code"] == "manifest_invalid"
    assert result["selected_asset_count"] is None


@pytest.mark.parametrize("fault", [MemoryError, KeyboardInterrupt])
def test_actual_asset_failure_control_flow_not_conflated_with_success(project, guarded, monkeypatch, fault):
    selection(project, [create_asset(project)])
    real = assets._read_selected
    def read(workspace, relative, **kwargs):
        if not kwargs["manifest"]:
            raise fault(MARK)
        return real(workspace, relative, **kwargs)
    monkeypatch.setattr(assets, "_read_selected", read)
    if fault is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            align.verify_sprite_alignment(project, encoded(plan()))
    else:
        result = checked(project, plan())
        assert result["integrity_issue_code"] == "resource_limit"
        assert result["status"] == "resource_limited"


def test_maximum_artist_selected_asset_and_frame_counts(project, guarded):
    record = plan()["assets"][0]
    raw = {"schema": artist.INPUT_SCHEMA, "assets": []}
    selections = []
    for i in range(artist.MAX_ASSETS):
        other = copy.deepcopy(record)
        other["id"] = f"Asset{i}"
        template = other["frames"][0]
        other["frames"] = [dict(copy.deepcopy(template), id=f"Frame{k}") for k in range(16)]
        other["clips"] = []
        other["transitions"] = []
        raw["assets"].append(other)
        selections.append(create_asset(project, other["id"], path=f"file{i}.png"))
    selection(project, selections)
    assert len(encoded(raw)) <= artist.MAX_INPUT_BYTES
    result = checked(project, raw)
    assert result["geometry_aligned"]
    assert result["verified_asset_count"] == artist.MAX_ASSETS
    assert result["verified_frame_count"] == result["verified_grid_frame_count"] == artist.MAX_FRAMES
    assert len(json.dumps(result)) < 1500


def test_projection_rejects_raw_or_impossible_counts(project, guarded):
    selection(project, [create_asset(project)])
    good = checked(project, plan())
    mutations = [
        {"raw": MARK}, {"verified_frame_count": 2}, {"verified_asset_count": False},
        {"verified_grid_frame_count": 4}, {"geometry_aligned": False},
        {"planning_status": MARK}, {"issue_code": "plan_invalid"},
        {"failed_asset_position": 1}, {"failed_frame_position": True},
        {"integrity_issue_code": "asset_digest_mismatch"}, {"caveats": [MARK]},
    ]
    for mutation in mutations:
        with pytest.raises(ValueError):
            align.validate_sprite_alignment_result(dict(good, **mutation))


def test_review_only_module_entrypoint_actual_local_success_and_failure(project):
    source = selection(project, [create_asset(project)])
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "PIXELFORGE_BASE_URL": "https://should-not-be-used.invalid",
           "PIXELFORGE_API_KEY": MARK, "PIXELFORGE_MODEL": MARK}
    command = [sys.executable, "-B", "-m", "pixelforge.sprite_alignment", "--workspace", str(project)]
    for body, exit_code in [(encoded(plan()), 0), (b"invalid json", 1)]:
        process = subprocess.run(command, input=body, env=env, cwd=project, capture_output=True,
                                 timeout=10, check=False)
        assert process.returncode == exit_code and not process.stderr
        output = json.loads(process.stdout)
        align.validate_sprite_alignment_result(output)
        assert str(project).encode() not in process.stdout and MARK.encode() not in process.stdout
    assert source.exists()


def test_review_only_cli_argument_and_stream_failure_fixed(guarded):
    stdout, stderr = io.StringIO(), io.StringIO()
    assert align.run(["--bad", MARK], stdin=io.BytesIO(), stdout=stdout, stderr=stderr) == 2
    assert not stdout.getvalue() and MARK not in stderr.getvalue()
    class FailingRead:
        def read(self, _size):
            raise OSError(MARK)
    stdout, stderr = io.StringIO(), io.StringIO()
    assert align.run(["--workspace", MARK], stdin=FailingRead(), stdout=stdout, stderr=stderr) == 2
    assert not stdout.getvalue() and MARK not in stderr.getvalue()


def test_review_only_cli_bounded_stream_and_short_output(project, guarded):
    selection(project, [create_asset(project)])
    class CountingStream(io.BytesIO):
        count = 0
        def read(self, size=-1):
            value = super().read(size)
            self.count += len(value)
            return value
    stream = CountingStream(b" " * (artist.MAX_INPUT_BYTES + 100))
    stdout, stderr = io.StringIO(), io.StringIO()
    assert align.run(["--workspace", str(project)], stdin=stream, stdout=stdout, stderr=stderr) == 1
    assert stream.count == artist.MAX_INPUT_BYTES + 1
    assert json.loads(stdout.getvalue())["issue_code"] == "plan_resource_limit"
    assert not stderr.getvalue()
    class ShortWrite:
        def write(self, value):
            return len(value) - 1
        def flush(self):
            pytest.fail("flushed incomplete result")
    stderr = io.StringIO()
    assert align.run(["--workspace", str(project)], stdin=io.BytesIO(encoded(plan())),
                     stdout=ShortWrite(), stderr=stderr) == 2
    assert MARK not in stderr.getvalue() and "complete" in stderr.getvalue()


def test_plan_aggregate_frames_one_above_bound_never_reads_workspace(guarded, monkeypatch):
    raw = plan()
    template = raw["assets"][0]["frames"][0]
    raw["assets"][0]["frames"] = [
        dict(copy.deepcopy(template), id=f"Frame{i}") for i in range(artist.MAX_FRAMES + 1)
    ]
    assert len(encoded(raw)) < artist.MAX_INPUT_BYTES
    monkeypatch.setattr(align, "Workspace", lambda *a, **kw: pytest.fail("opened workspace"))
    result = align.verify_sprite_alignment(MARK, encoded(raw))
    assert result["issue_code"] == "plan_resource_limit"


def test_maximum_dense_overlap_metadata_retains_separate_planning_decision(project, guarded):
    raw = plan()
    metadata = raw["assets"][0]
    metadata["sheet"] = {"width": 256, "height": 256}
    metadata["clips"] = []
    metadata["transitions"] = []
    metadata["frames"] = [
        {"id": f"Frame{i}", "rect": {"x": i % 16, "y": i // 16,
                                   "width": 64, "height": 64},
         "anchor": {"x": 0, "y": 0}, "collision": {"kind": "none"}}
        for i in range(artist.MAX_FRAMES)
    ]
    selection(project, [create_asset(project, image=True, width=256, height=256)])
    result = checked(project, raw)
    assert result["geometry_aligned"] and result["planning_status"] == "needs_decisions"
    assert result["verified_frame_count"] == artist.MAX_FRAMES
    assert result["verified_grid_frame_count"] == 0
    assert len(json.dumps(result)) < 1500


def test_projection_rejects_manifest_file_issue_and_impossible_partial_frames(project, guarded):
    first = create_asset(project)
    second = create_asset(project, "Other", path="other.png")
    selection(project, [first, second])
    (project / second["path"]).write_bytes(png(48,32))
    partial = checked(project, second_asset_plan())
    for mutate in ({"integrity_issue_code": "manifest_invalid"},
                   {"verified_frame_count": partial["planned_frame_count"]},
                   {"failed_frame_position": 2}, {"selected_asset_count": None}):
        with pytest.raises(ValueError):
            align.validate_sprite_alignment_result(dict(partial, **mutate))
    (project / assets.MANIFEST_NAME).write_bytes(b"not valid")
    missing_manifest = checked(project, plan())
    with pytest.raises(ValueError):
        align.validate_sprite_alignment_result(dict(
            missing_manifest, integrity_issue_code="asset_digest_mismatch",
        ))
