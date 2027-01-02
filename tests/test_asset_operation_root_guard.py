"""Operation-wide root identity, with real native reads over temporary fixtures."""
from __future__ import annotations

import json
import os

import pytest
from test_asset_integrity import entry, manifest, png
from test_asset_manifest_draft import chosen, selection
from test_sprite_alignment import create_asset, encoded, plan, second_asset_plan
from test_sprite_alignment import selection as sprite_manifest

from pixelforge import asset_integrity as asset
from pixelforge import asset_manifest_draft as draft
from pixelforge import sprite_alignment as align

MARK = "fixture-private-root-guard"


@pytest.fixture
def project(tmp_path):
    if not asset._supports_reader():
        pytest.skip("native descriptor paths unavailable")
    root = tmp_path / MARK
    (root / "assets").mkdir(parents=True)
    return root


def rebind(project, name, data):
    project.rename(project.parent / "detached")
    (project / "assets").mkdir(parents=True)
    (project / "assets" / name).write_bytes(data)


def fixture(kind, project):
    if kind == "integrity":
        data = png()
        name = "hero.png"
        (project / "assets" / name).write_bytes(data)
        manifest(project, [entry(name, data)])
        return name, data, lambda: asset.verify_local_assets(project)
    if kind == "draft":
        first, _, _ = chosen(project, "first.png", "First")
        second, _, data = chosen(project, "second.png", "Second")
        return "second.png", data, lambda: draft.draft_asset_manifest(project, selection(first, second))
    record = create_asset(project)
    name = record["path"].split("/")[-1]
    data = (project / record["path"]).read_bytes()
    sprite_manifest(project, [record])
    return name, data, lambda: align.verify_sprite_alignment(project, encoded(plan()))


@pytest.mark.parametrize("kind", ["integrity", "draft", "sprite"])
def test_root_rebind_between_selected_reads_refuses_cross_root_evidence(project, monkeypatch, kind):
    name, data, invoke = fixture(kind, project)
    actual = asset._read_selected
    seen = []
    def swap(workspace, relative, **kwargs):
        payload = actual(workspace, relative, **kwargs)
        seen.append(relative)
        if len(seen) == 1:
            rebind(project, name, data)
        return payload

    monkeypatch.setattr(asset, "_read_selected", swap)
    result = invoke()
    assert len(seen) == 1, "must stop before selecting payload from replacement root"
    assert not (project / seen[0]).exists()
    if kind == "integrity":
        assert (result["status"], result["issue_code"], result["verified_count"]) == (
            "unverified", "manifest_changed", 0,
        )
        asset.validate_asset_result(result)
    elif kind == "draft":
        assert result.private_manifest is None
        result = result.report
        assert (result["status"], result["integrity_issue_code"], result["verified_count"]) == (
            "unverified", "asset_changed", 0,
        )
        draft.validate_asset_draft_report(result)
    else:
        assert (result["status"], result["integrity_issue_code"], result["verified_asset_count"]) == (
            "unverified", "manifest_changed", 0,
        )
        align.validate_sprite_alignment_result(result)
    assert MARK not in json.dumps(result)


def test_parent_open_rebound_root_payload_not_read(project, monkeypatch):
    item, original_path, data = chosen(project, "first.png", "First")
    original_walk = asset._open_project_parent
    native_read = os.read
    switched = []

    def walk(root, parts):
        if parts and not switched:
            rebind(project, original_path.name, data)
            switched.append((project / item["path"]).stat())
        return original_walk(root, parts)

    def read(fd, size):
        if switched and os.path.samestat(switched[0], os.fstat(fd)):
            pytest.fail("actual replacement-root payload read")
        return native_read(fd, size)

    monkeypatch.setattr(asset, "_open_project_parent", walk)
    monkeypatch.setattr(os, "read", read)
    result = draft.draft_asset_manifest(project, selection(item))
    assert switched and result.private_manifest is None
    assert result.report["integrity_issue_code"] == "asset_changed"
    assert result.report["verified_count"] == 0
    draft.validate_asset_draft_report(result.report)


def test_last_payload_decode_root_rebind_not_verified(project, monkeypatch):
    data = png()
    (project / "assets/hero.png").write_bytes(data)
    manifest(project, [entry("hero.png", data)])
    real = asset._verify_png_profile
    called = []

    def decode(payload, spec, remaining):
        result = real(payload, spec, remaining)
        called.append(True)
        rebind(project, "hero.png", data)
        return result

    monkeypatch.setattr(asset, "_verify_png_profile", decode)
    result = asset.verify_local_assets(project)
    assert called and result["status"] == "unverified"
    assert (result["issue_code"], result["selected_count"], result["verified_count"],
            result["failed_position"]) == ("asset_changed", 1, 0, 1)
    asset.validate_asset_result(result)


def test_final_draft_validation_root_rebind_no_private_manifest(project, monkeypatch):
    item, target, data = chosen(project, "one.png", "Selected")
    real = asset.parse_asset_manifest
    called = []

    def parse(raw):
        result = real(raw)
        called.append(True)
        rebind(project, target.name, data)
        return result

    monkeypatch.setattr(asset, "parse_asset_manifest", parse)
    result = draft.draft_asset_manifest(project, selection(item))
    assert called and result.private_manifest is None
    assert (result.report["status"], result.report["issue_code"],
            result.report["verified_count"]) == ("unverified", "draft_validation_failed", 1)
    draft.validate_asset_draft_report(result.report)


def test_single_verified_asset_never_has_mixed_grid_frame_counts():
    for vf in range(2, 11):
        for vg in range(1, vf):
            with pytest.raises(ValueError, match="Invalid sprite alignment result"):
                align._fixed_result(
                    plan_status="consistent", plan_count=1, frame_count=vf,
                    selected_count=1, verified_assets=1, verified_frames=vf,
                    verified_grid_frames=vg,
                )
    # The same impossibility applies to a failed later asset projection.
    with pytest.raises(ValueError, match="Invalid sprite alignment result"):
        align._fixed_result(
            plan_status="consistent", plan_count=2, frame_count=6,
            selected_count=2, verified_assets=1, verified_frames=3, verified_grid_frames=1,
            issue="asset_file_failed", integrity_issue="asset_changed", asset_position=2,
        )


def test_actual_two_asset_mixed_grid_counts_remain_valid(project):
    sprite_manifest(project, [create_asset(project),
                              create_asset(project, "Other", path="other.png", image=True)])
    result = align.verify_sprite_alignment(project, encoded(second_asset_plan()))
    assert result["geometry_aligned"]
    assert (result["verified_asset_count"], result["verified_frame_count"],
            result["verified_grid_frame_count"]) == (2, 6, 3)
    align.validate_sprite_alignment_result(result)
