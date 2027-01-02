"""Optional observed sprite geometry alignment; never generate or render assets.

Two explicit manifests must identify the same selected asset set. One actual
local manifest read supplies the exact specs used to validate PNG bytes, so a
separate caller-provided "verified" status cannot establish file evidence.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any, BinaryIO, TextIO

from pixelforge import animation_handoff as planning
from pixelforge import asset_integrity as local
from pixelforge.workspace import Workspace, WorkspaceError

RESULT_SCHEMA = "pixelforge.sprite-alignment.v1"
CAVEATS = (
    "explicit_exact_asset_id_mapping",
    "actual_bounded_png_profile_only",
    "uniform_grid_checked_only_when_declared",
    "metadata_planning_status_separate",
    "no_pixel_content_or_visual_quality_claim",
    "no_permission_animation_runtime_or_gameplay_claim",
    "observed_files_not_atomic_snapshot",
)

_STATES = ("aligned_geometry", "invalid", "unverified", "resource_limited")
_PLAN_STATES = ("consistent", "needs_decisions", "inconsistent")
_ERROR_STATES = {
    "plan_invalid": "invalid",
    "plan_resource_limit": "resource_limited",
    "plan_duplicate_asset": "invalid",
    "plan_duplicate_frame": "invalid",
    "asset_selection_mismatch": "invalid",
    "sheet_undecided": "unverified",
    "sheet_dimension_mismatch": "invalid",
    "frames_undecided": "unverified",
    "frame_rect_undecided": "unverified",
    "frame_outside_selected_sheet": "invalid",
    "frame_not_declared_grid_cell": "invalid",
    "workspace_unavailable": "unverified",
    "descriptor_paths_unavailable": "unverified",
    "resource_limit": "resource_limited",
}
ISSUE_CODES = (*_ERROR_STATES, "asset_manifest_failed", "asset_file_failed")
_GEOMETRY_ISSUES = {
    "plan_duplicate_asset", "plan_duplicate_frame", "asset_selection_mismatch",
    "sheet_undecided", "sheet_dimension_mismatch", "frames_undecided",
    "frame_rect_undecided", "frame_outside_selected_sheet", "frame_not_declared_grid_cell",
}
_MANIFEST_INTEGRITY_ISSUES = {
    code for code in local.ISSUE_CODES if code.startswith("manifest_")
} | {
    "asset_schema_invalid", "duplicate_asset_id", "duplicate_asset_path",
    "asset_path_invalid", "asset_dimension_limit", "frame_geometry_invalid", "resource_limit",
}
_FILE_INTEGRITY_ISSUES = {
    code for code in local.ISSUE_CODES if code.startswith("png_")
} | {
    "asset_path_invalid", "asset_missing", "asset_not_regular", "asset_changed",
    "asset_read_failed", "asset_size_limit", "asset_total_raw_limit",
    "asset_dimension_limit", "asset_digest_mismatch", "asset_decoded_limit",
    "asset_total_decoded_limit", "resource_limit",
}
_FRAME_ISSUES = {
    "plan_duplicate_frame", "frame_rect_undecided", "frame_outside_selected_sheet",
    "frame_not_declared_grid_cell",
}


def _fixed_result(
    *, plan_status: str | None = None,
    plan_count: int | None = None, frame_count: int | None = None,
    selected_count: int | None = None,
    verified_assets: int = 0, verified_frames: int = 0, verified_grid_frames: int = 0,
    issue: str = "none", integrity_issue: str | None = None,
    asset_position: int | None = None, frame_position: int | None = None,
) -> dict[str, Any]:
    if issue == "none":
        state = "aligned_geometry"
    elif issue in ("asset_manifest_failed", "asset_file_failed"):
        state = local._ERROR_STATUS[integrity_issue]
    else:
        state = _ERROR_STATES[issue]
    result = {
        "schema": RESULT_SCHEMA,
        "status": state,
        "geometry_aligned": issue == "none",
        "planning_status": plan_status,
        "planned_asset_count": plan_count,
        "planned_frame_count": frame_count,
        "selected_asset_count": selected_count,
        "verified_asset_count": verified_assets,
        "verified_frame_count": verified_frames,
        "verified_grid_frame_count": verified_grid_frames,
        "failed_asset_position": asset_position,
        "failed_frame_position": frame_position,
        "issue_code": issue,
        "integrity_issue_code": integrity_issue,
        "caveats": list(CAVEATS),
    }
    validate_sprite_alignment_result(result)
    return result


def _count(value: Any, lower: int, upper: int, *, nullable: bool = False) -> bool:
    return (nullable and value is None) or (type(value) is int and lower <= value <= upper)


def validate_sprite_alignment_result(value: Any) -> None:
    """Validate a fixed result projection, not the provenance of a supplied result."""
    fields = {
        "schema", "status", "geometry_aligned", "planning_status", "planned_asset_count",
        "planned_frame_count", "selected_asset_count", "verified_asset_count",
        "verified_frame_count", "verified_grid_frame_count", "failed_asset_position",
        "failed_frame_position", "issue_code", "integrity_issue_code", "caveats",
    }

    def invalid() -> None:
        raise ValueError("Invalid sprite alignment result.")

    if type(value) is not dict or set(value) != fields:
        invalid()
    schema = value["schema"]
    status = value["status"]
    issue = value["issue_code"]
    integrity = value["integrity_issue_code"]
    plan_state = value["planning_status"]
    pc, fc, sc = (value["planned_asset_count"], value["planned_frame_count"],
                  value["selected_asset_count"])
    va, vf, vg = (value["verified_asset_count"], value["verified_frame_count"],
                  value["verified_grid_frame_count"])
    ap, fp = value["failed_asset_position"], value["failed_frame_position"]
    if (
        type(schema) is not str or schema != RESULT_SCHEMA
        or type(status) is not str or status not in _STATES
        or type(value["geometry_aligned"]) is not bool
        or (plan_state is not None and (type(plan_state) is not str or plan_state not in _PLAN_STATES))
        or type(issue) is not str or issue not in ("none", *ISSUE_CODES)
        or (integrity is not None and (type(integrity) is not str or integrity not in local.ISSUE_CODES))
        or type(value["caveats"]) is not list
        or any(type(c) is not str for c in value["caveats"])
        or value["caveats"] != list(CAVEATS)
        or not _count(pc, 1, planning.MAX_ASSETS, nullable=True)
        or not _count(fc, 0, planning.MAX_FRAMES, nullable=True)
        or not _count(sc, 1, local.MAX_ASSETS, nullable=True)
        or not _count(va, 0, planning.MAX_ASSETS)
        or not _count(vf, 0, planning.MAX_FRAMES)
        or not _count(vg, 0, planning.MAX_FRAMES)
        or not _count(ap, 1, planning.MAX_ASSETS, nullable=True)
        or not _count(fp, 1, planning.MAX_FRAMES, nullable=True)
    ):
        invalid()
    if (
        (pc is None) != (fc is None) or (pc is None) != (plan_state is None)
        or (pc is None and (sc is not None or ap is not None or va or vf or vg))
        or (pc is not None and (va > pc or (ap is not None and ap > pc)))
        or (sc is None and va) or (sc is not None and va > sc)
        or (fc is None and (vf or vg or fp is not None))
        or (fc is not None and (vf > fc or (fp is not None and fp > fc)))
        or vg > vf or (va == 0 and vf) or vf < va
        # All frames of one verified asset are either grid frames or non-grid.
        or (va == 1 and 0 < vg < vf)
        or (fp is not None and ap is None)
    ):
        invalid()
    if value["geometry_aligned"]:
        if (
            issue != "none" or status != "aligned_geometry" or integrity is not None
            or pc is None or sc != pc or va != pc or vf != fc or not vf
            or ap is not None or fp is not None
        ):
            invalid()
        return
    if issue == "none" or status == "aligned_geometry":
        invalid()
    if issue in ("asset_manifest_failed", "asset_file_failed"):
        if (
            integrity is None or status != local._ERROR_STATUS[integrity] or pc is None
            or fp is not None
        ):
            invalid()
        if issue == "asset_manifest_failed":
            if (integrity not in _MANIFEST_INTEGRITY_ISSUES
                    or sc is not None or va or vf or ap is not None):
                invalid()
        elif (
            integrity not in _FILE_INTEGRITY_ISSUES or sc != pc or va >= pc
            or ap != va + 1 or vf > fc - (pc - va)
        ):
            invalid()
    else:
        if integrity is not None or status != _ERROR_STATES[issue] or va or vf or vg:
            invalid()
        if issue in _GEOMETRY_ISSUES:
            if pc is None or sc is None:
                invalid()
            if issue == "asset_selection_mismatch":
                if ap is not None or fp is not None:
                    invalid()
            elif (
                ap is None or (issue in _FRAME_ISSUES) != (fp is not None)
                or (issue != "plan_duplicate_asset" and sc != pc)
            ):
                invalid()
        elif ap is not None or fp is not None:
            invalid()
        if issue in ("plan_invalid", "plan_resource_limit") and pc is not None:
            invalid()


def _plan_review(raw: bytes) -> dict[str, Any]:
    parsed = planning.read_manifest(io.BytesIO(raw))
    return planning.review_handoff(parsed)


def _geometry_failure(
    plans: list[dict[str, Any]], specs: tuple[local.AssetSpec, ...],
) -> tuple[str, int | None, int | None] | None:
    """Validate only correspondence/declared geometry; artist semantics remain separate."""
    ids: set[str] = set()
    for position, plan in enumerate(plans, 1):
        folded = plan["id"].casefold()
        if folded in ids:
            return "plan_duplicate_asset", position, None
        ids.add(folded)
    by_id = {spec.asset_id: spec for spec in specs}
    if set(by_id) != {plan["id"] for plan in plans}:
        return "asset_selection_mismatch", None, None
    for position, plan in enumerate(plans, 1):
        spec = by_id[plan["id"]]
        if plan["sheet"] is None:
            return "sheet_undecided", position, None
        sheet = plan["sheet"]
        if (sheet["width"], sheet["height"]) != (spec.width, spec.height):
            return "sheet_dimension_mismatch", position, None
        if not plan["frames"]:
            return "frames_undecided", position, None
        frame_ids: set[str] = set()
        for index, frame in enumerate(plan["frames"], 1):
            if frame["id"] in frame_ids:
                return "plan_duplicate_frame", position, index
            frame_ids.add(frame["id"])
            rect = frame["rect"]
            if rect is None:
                return "frame_rect_undecided", position, index
            x, y, width, height = (rect["x"], rect["y"], rect["width"], rect["height"])
            if x + width > spec.width or y + height > spec.height:
                return "frame_outside_selected_sheet", position, index
            if spec.kind == "sprite_sheet" and (
                (width, height) != (spec.frame_width, spec.frame_height)
                or x % spec.frame_width or y % spec.frame_height
            ):
                return "frame_not_declared_grid_cell", position, index
    return None


def verify_sprite_alignment(root: str | Path, plan_bytes: bytes) -> dict[str, Any]:
    """Cross-check explicit plan metadata and one observed actual PNG manifest.

    The caller supplies original animation-handoff JSON bytes, not a reported
    'successful' review object. No local asset payload is read until all IDs
    and declared geometry have been checked against one selected manifest.
    Timing, permission and runtime interpretation stay in their own domains.
    """
    if type(plan_bytes) is not bytes:
        return _fixed_result(issue="plan_invalid")
    if len(plan_bytes) > planning.MAX_INPUT_BYTES:
        return _fixed_result(issue="plan_resource_limit")
    try:
        review = _plan_review(plan_bytes)
        plans = review["assets"]
        context = {
            "plan_status": review["status"],
            "plan_count": review["summary"]["asset_count"],
            "frame_count": review["summary"]["frame_count"],
        }
        del review
    except planning.HandoffInputError as error:
        issue = ("plan_resource_limit" if error.code in ("input_too_large", "structure_limit", "limit")
                 else "plan_invalid")
        return _fixed_result(issue=issue)
    except MemoryError:
        return _fixed_result(issue="resource_limit")
    if not local._supports_reader():
        return _fixed_result(**context, issue="descriptor_paths_unavailable")
    if not isinstance(root, (str, Path)) or (isinstance(root, str) and not root.strip()):
        return _fixed_result(**context, issue="workspace_unavailable")
    try:
        workspace = Workspace(root, create=False)
    except (WorkspaceError, OSError, RuntimeError, ValueError):
        return _fixed_result(**context, issue="workspace_unavailable")
    except MemoryError:
        return _fixed_result(**context, issue="resource_limit")
    try:
        with local._pin_operation_root(workspace) as root_fd:
            return _verify_bound_alignment(workspace, root_fd, plans, dict(context))
    except OSError:
        return _fixed_result(**context, issue="workspace_unavailable")
    except MemoryError:
        return _fixed_result(**context, issue="resource_limit")


def _verify_bound_alignment(
    workspace: Workspace, root_fd: int, plans: list[dict[str, Any]], context: dict[str, Any],
) -> dict[str, Any]:
    try:
        original = local._read_selected(
            workspace, local.MANIFEST_NAME, manifest=True,
            file_cap=local.MAX_MANIFEST_BYTES, aggregate_remaining=local.MAX_MANIFEST_BYTES,
            root_fd=root_fd,
        )
        specs = local.parse_asset_manifest(original)
        del original
        local._check_operation_root(workspace, root_fd, "manifest")
    except local.AssetIntegrityError as error:
        return _fixed_result(**context, issue="asset_manifest_failed", integrity_issue=error.code)
    except MemoryError:
        return _fixed_result(**context, issue="resource_limit")
    context["selected_count"] = len(specs)
    try:
        failure = _geometry_failure(plans, specs)
        if failure is not None:
            issue, ap, fp = failure
            return _fixed_result(**context, issue=issue, asset_position=ap, frame_position=fp)
        by_id = {spec.asset_id: spec for spec in specs}
    except MemoryError:
        return _fixed_result(**context, issue="resource_limit")
    raw_remaining, decoded_remaining = local.MAX_TOTAL_RAW_BYTES, local.MAX_TOTAL_DECODED_BYTES
    va = vf = vg = 0
    # Use artist plan order; the manifest is an unordered exact ID mapping.
    # The same specs observed above establish the integrity checks below.
    for position, plan in enumerate(plans, 1):
        spec = by_id[plan["id"]]
        try:
            payload = local._read_selected(
                workspace, spec.relative_path, manifest=False,
                file_cap=local.MAX_FILE_BYTES, aggregate_remaining=raw_remaining, root_fd=root_fd,
            )
            raw_remaining -= len(payload)
            decoded_remaining -= local._verify_png_profile(payload, spec, decoded_remaining)
            del payload
            local._check_operation_root(workspace, root_fd, "asset")
            va += 1
            vf += len(plan["frames"])
            if spec.kind == "sprite_sheet":
                vg += len(plan["frames"])
        except local.AssetIntegrityError as error:
            return _fixed_result(
                **context, verified_assets=va, verified_frames=vf, verified_grid_frames=vg,
                issue="asset_file_failed", integrity_issue=error.code, asset_position=position,
            )
        except MemoryError:
            return _fixed_result(
                **context, verified_assets=va, verified_frames=vf, verified_grid_frames=vg,
                issue="asset_file_failed", integrity_issue="resource_limit", asset_position=position,
            )
    return _fixed_result(
        **context, verified_assets=va, verified_frames=vf, verified_grid_frames=vg,
    )


_HELP = (
    "Usage: python -m pixelforge.sprite_alignment --workspace PATH < animation-handoff.json\n"
    "Review explicit selected local PNG geometry; no provider, rendering or game runtime.\n"
)
_BAD_ARGUMENTS = "Specify --workspace PATH and one explicit animation JSON document on stdin.\n"
_BAD_INPUT = "Could not read the explicit animation manifest from stdin.\n"
_OUTPUT_FAILED = "Could not write the complete sprite alignment result.\n"


def _read_cli_plan(stream: BinaryIO) -> bytes:
    data = bytearray()
    while len(data) <= planning.MAX_INPUT_BYTES:
        remaining = planning.MAX_INPUT_BYTES + 1 - len(data)
        block = stream.read(min(8192, remaining))
        if type(block) is not bytes or len(block) > min(8192, remaining):
            raise ValueError("Invalid input stream.")
        if not block:
            break
        data.extend(block)
    return bytes(data)


def _emit(stream: TextIO, value: str) -> bool:
    try:
        if stream.write(value) != len(value):
            return False
        stream.flush()
    except (OSError, UnicodeError, ValueError, MemoryError):
        return False
    return True


def run(
    argv: list[str], *, stdin: BinaryIO, stdout: TextIO, stderr: TextIO,
) -> int:
    """Review-only standalone CLI facade; no main agent command registration."""
    if argv == ["--help"]:
        return 0 if _emit(stdout, _HELP) else 2
    if len(argv) != 2 or argv[0] != "--workspace" or not argv[1].strip():
        _emit(stderr, _BAD_ARGUMENTS)
        return 2
    try:
        data = _read_cli_plan(stdin)
    except (OSError, ValueError, TypeError, MemoryError):
        _emit(stderr, _BAD_INPUT)
        return 2
    result = verify_sprite_alignment(argv[1], data)
    try:
        rendered = json.dumps(result, ensure_ascii=True, sort_keys=True) + "\n"
    except (ValueError, TypeError, MemoryError):
        _emit(stderr, _OUTPUT_FAILED)
        return 2
    if not _emit(stdout, rendered):
        _emit(stderr, _OUTPUT_FAILED)
        return 2
    return 0 if result["geometry_aligned"] else 1


def main() -> int:
    return run(sys.argv[1:], stdin=sys.stdin.buffer, stdout=sys.stdout, stderr=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
