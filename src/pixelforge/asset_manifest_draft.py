"""Explicit offline drafting of a private local PNG manifest from chosen files.

This is not asset discovery or generation. Only original selected PNG bytes
are observed through the existing bounded no-follow local reader. A successful
private draft is returned only to the explicit draft API/CLI; the separate
status projection contains no source names, paths, digests or dimensions.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, NoReturn, TextIO

from pixelforge import asset_integrity as local
from pixelforge.workspace import Workspace, WorkspaceError

SELECTION_SCHEMA = "pixelforge.asset-selection.v1"
RESULT_SCHEMA = "pixelforge.asset-manifest-draft.v1"
MAX_SELECTION_BYTES = local.MAX_MANIFEST_BYTES
CAVEATS = (
    "explicit_selected_paths_only",
    "actual_bounded_png_profile_only",
    "private_draft_not_saved",
    "observed_files_not_atomic_snapshot",
    "permission_not_verified",
    "no_rendering_animation_runtime_or_gameplay_claim",
)
_ERROR_STATES = {
    "selection_invalid": "invalid",
    "selection_size_limit": "resource_limited",
    "selection_complexity_limit": "resource_limited",
    "selection_duplicate_name": "invalid",
    "selection_count_invalid": "invalid",
    "selection_asset_invalid": "invalid",
    "selection_path_invalid": "invalid",
    "selection_duplicate_id": "invalid",
    "selection_duplicate_path": "invalid",
    "selection_grid_invalid": "invalid",
    "descriptor_paths_unavailable": "unverified",
    "workspace_unavailable": "unverified",
    "draft_resource_limit": "resource_limited",
    "draft_validation_failed": "unverified",
}
_FILE_ISSUES = {
    code for code in local.ISSUE_CODES if code.startswith("png_")
} | {
    "asset_path_invalid", "asset_missing", "asset_not_regular", "asset_changed",
    "asset_read_failed", "asset_size_limit", "asset_total_raw_limit",
    "asset_dimension_limit", "asset_digest_mismatch", "asset_decoded_limit",
    "asset_total_decoded_limit", "frame_geometry_invalid", "resource_limit",
}
_ORDINAL_SELECTION_ISSUES = {
    "selection_asset_invalid", "selection_path_invalid", "selection_duplicate_id",
    "selection_duplicate_path", "selection_grid_invalid",
}
ISSUE_CODES = (*_ERROR_STATES, "asset_integrity_failed")
_STATES = ("verified_selection", "invalid", "unverified", "resource_limited")
_SELECTION_KEYS = {"id", "path", "kind"}
_GRID_KEYS = {"frame_width", "frame_height"}


class SelectionInputError(ValueError):
    """Fixed selection-input error; never includes the selected private data."""

    def __init__(self, code: str, position: int | None = None) -> None:
        if type(code) is not str or code not in _ERROR_STATES or (
            position is not None
            and (type(position) is not int or not 1 <= position <= local.MAX_ASSETS)
        ):
            raise ValueError("Invalid asset selection error.")
        self.code = code
        self.position = position
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class SelectionSpec:
    asset_id: str
    relative_path: str
    kind: str
    frame_width: int | None = None
    frame_height: int | None = None


@dataclass(frozen=True, slots=True)
class AssetManifestDraft:
    """The report is a fixed projection; private_manifest is explicit local data."""

    report: dict[str, Any]
    private_manifest: dict[str, Any] | None


def _fail(code: str, position: int | None = None) -> NoReturn:
    raise SelectionInputError(code, position)


def _reject_float(_token: str) -> NoReturn:
    _fail("selection_invalid")


def parse_asset_selection(raw: bytes) -> tuple[SelectionSpec, ...]:
    """Strict bounded original JSON selection; no file I/O or arbitrary paths."""
    if type(raw) is not bytes:
        _fail("selection_invalid")
    if len(raw) > MAX_SELECTION_BYTES:
        _fail("selection_size_limit")
    try:
        text = raw.decode("utf-8-sig", errors="strict")
        local._manifest_shape(text)
        root = json.loads(
            text, parse_constant=local._reject_non_json_number,
            parse_int=local._manifest_integer, parse_float=_reject_float,
            object_pairs_hook=local._unique_manifest_object,
        )
        local._check_manifest_unicode(root)
    except MemoryError:
        _fail("draft_resource_limit")
    except local._DuplicateManifestName:
        _fail("selection_duplicate_name")
    except (local._ManifestLimit, RecursionError, OverflowError):
        _fail("selection_complexity_limit")
    except (ValueError, TypeError, UnicodeError):
        _fail("selection_invalid")
    if (
        type(root) is not dict or set(root) != {"schema", "assets"}
        or type(root["schema"]) is not str or root["schema"] != SELECTION_SCHEMA
        or type(root["assets"]) is not list
    ):
        _fail("selection_invalid")
    if not 1 <= len(root["assets"]) <= local.MAX_ASSETS:
        _fail("selection_count_invalid")
    ids: set[str] = set()
    paths: set[str] = set()
    result: list[SelectionSpec] = []
    for position, entry in enumerate(root["assets"], 1):
        if type(entry) is not dict:
            _fail("selection_asset_invalid", position)
        kind = entry.get("kind")
        if type(kind) is not str or kind not in ("image", "sprite_sheet"):
            _fail("selection_asset_invalid", position)
        if set(entry) != (_SELECTION_KEYS | _GRID_KEYS if kind == "sprite_sheet" else _SELECTION_KEYS):
            _fail("selection_asset_invalid", position)
        identifier, path = entry["id"], entry["path"]
        if type(identifier) is not str or local._ID.fullmatch(identifier) is None:
            _fail("selection_asset_invalid", position)
        if not local._path_valid(path):
            _fail("selection_path_invalid", position)
        fw = fh = None
        if kind == "sprite_sheet":
            fw, fh = entry["frame_width"], entry["frame_height"]
            if any(type(n) is not int or not 1 <= n <= local.MAX_DIMENSION for n in (fw, fh)):
                _fail("selection_grid_invalid", position)
        key, path_key = identifier.casefold(), path.casefold()
        if key in ids:
            _fail("selection_duplicate_id", position)
        if path_key in paths:
            _fail("selection_duplicate_path", position)
        ids.add(key)
        paths.add(path_key)
        result.append(SelectionSpec(identifier, path, kind, fw, fh))
    return tuple(result)


def _observed_header(raw: bytes) -> tuple[int, int]:
    """Extract dimensions from a bounded CRC-checked first IHDR.

    This is only the preliminary observation needed to build the expected
    spec: the existing full PNG profile check is still required before any
    draft record is accepted.
    """
    if not raw.startswith(local._SIGNATURE):
        raise local.AssetIntegrityError("png_signature_invalid")
    if len(raw) < 33 or struct.unpack_from(">I", raw, 8)[0] != 13 or raw[12:16] != b"IHDR":
        raise local.AssetIntegrityError("png_chunk_invalid")
    data = memoryview(raw)[16:29]
    if zlib.crc32(data, zlib.crc32(b"IHDR")) & 0xFFFFFFFF != struct.unpack_from(">I", raw, 29)[0]:
        raise local.AssetIntegrityError("png_crc_mismatch")
    width, height = struct.unpack_from(">II", data)
    if not width or not height:
        raise local.AssetIntegrityError("png_chunk_invalid")
    if width > local.MAX_DIMENSION or height > local.MAX_DIMENSION:
        raise local.AssetIntegrityError("asset_dimension_limit")
    return width, height


def _inspect(
    raw: bytes, item: SelectionSpec, decoded_remaining: int, position: int,
) -> tuple[dict[str, Any], int]:
    width, height = _observed_header(raw)
    record = {"id": item.asset_id, "path": item.relative_path,
              "sha256": hashlib.sha256(raw).hexdigest(), "kind": item.kind,
              "width": width, "height": height}
    if item.kind == "sprite_sheet":
        record.update(frame_width=item.frame_width, frame_height=item.frame_height)
    # Exact existing manifest grammar and geometry checks; the generated SHA
    # and dimensions are derived from these original bytes, not user claims.
    spec = local._asset_spec(record, position)
    decoded = local._verify_png_profile(raw, spec, decoded_remaining)
    return record, decoded


def _report(
    selected: int | None, verified: int,
    issue: str = "none", position: int | None = None,
    integrity_issue: str | None = None,
) -> dict[str, Any]:
    if issue == "none":
        state = "verified_selection"
    elif issue == "asset_integrity_failed":
        state = local._ERROR_STATUS[integrity_issue]
    else:
        state = _ERROR_STATES[issue]
    result = {
        "schema": RESULT_SCHEMA, "status": state,
        "eligible_for_manifest": issue == "none",
        "selected_count": selected, "verified_count": verified, "failed_position": position,
        "issue_code": issue, "integrity_issue_code": integrity_issue,
        "caveats": list(CAVEATS),
    }
    validate_asset_draft_report(result)
    return result


def validate_asset_draft_report(result: Any) -> None:
    """Validate fixed report shape; never certify supplied report provenance."""
    keys = {
        "schema", "status", "eligible_for_manifest", "selected_count",
        "verified_count", "failed_position", "issue_code", "integrity_issue_code", "caveats",
    }

    def invalid() -> NoReturn:
        raise ValueError("Invalid asset manifest draft report.")

    if type(result) is not dict or set(result) != keys:
        invalid()
    schema, status = result["schema"], result["status"]
    count, verified, position = result["selected_count"], result["verified_count"], result["failed_position"]
    issue, detail = result["issue_code"], result["integrity_issue_code"]
    if (
        type(schema) is not str or schema != RESULT_SCHEMA
        or type(status) is not str or status not in _STATES
        or type(result["eligible_for_manifest"]) is not bool
        or (count is not None and (type(count) is not int or not 1 <= count <= local.MAX_ASSETS))
        or type(verified) is not int or not 0 <= verified <= local.MAX_ASSETS
        or (position is not None and (type(position) is not int or not 1 <= position <= local.MAX_ASSETS))
        or type(issue) is not str or issue not in ("none", *ISSUE_CODES)
        or (detail is not None and (type(detail) is not str or detail not in _FILE_ISSUES))
        or type(result["caveats"]) is not list
        or any(type(item) is not str for item in result["caveats"])
        or result["caveats"] != list(CAVEATS)
        or (count is None and verified != 0)
        or (count is not None and (verified > count or (position is not None and position > count)))
    ):
        invalid()
    if result["eligible_for_manifest"]:
        if (
            status != "verified_selection" or issue != "none" or detail is not None
            or count is None or verified != count or position is not None
        ):
            invalid()
        return
    if status == "verified_selection" or issue == "none":
        invalid()
    if issue == "asset_integrity_failed":
        if (
            detail is None or status != local._ERROR_STATUS[detail] or count is None
            or verified >= count or position != verified + 1
        ):
            invalid()
    else:
        if detail is not None or status != _ERROR_STATES[issue]:
            invalid()
        if issue in _ORDINAL_SELECTION_ISSUES:
            if count is not None or verified or position is None:
                invalid()
        elif position is not None:
            invalid()
        if issue.startswith("selection_") and (count is not None or verified):
            invalid()
        if issue in ("workspace_unavailable", "descriptor_paths_unavailable") and (
            count is None or verified
        ):
            invalid()
        if issue not in ("draft_resource_limit", "draft_validation_failed") and verified:
            invalid()
        if issue == "draft_validation_failed" and (count is None or verified != count):
            invalid()
        if issue == "draft_resource_limit" and verified not in (0, count):
            invalid()


def _review(
    root: str | Path, selection_bytes: bytes, *, include_private: bool,
) -> AssetManifestDraft:
    try:
        items = parse_asset_selection(selection_bytes)
    except SelectionInputError as error:
        return AssetManifestDraft(_report(None, 0, error.code, error.position), None)
    except MemoryError:
        return AssetManifestDraft(_report(None, 0, "draft_resource_limit"), None)
    count = len(items)
    if not local._supports_reader():
        return AssetManifestDraft(_report(count, 0, "descriptor_paths_unavailable"), None)
    if not isinstance(root, (str, Path)) or (isinstance(root, str) and not root.strip()):
        return AssetManifestDraft(_report(count, 0, "workspace_unavailable"), None)
    try:
        workspace = Workspace(root, create=False)
    except (WorkspaceError, OSError, RuntimeError, ValueError):
        return AssetManifestDraft(_report(count, 0, "workspace_unavailable"), None)
    except MemoryError:
        return AssetManifestDraft(_report(count, 0, "draft_resource_limit"), None)
    try:
        with local._pin_operation_root(workspace) as root_fd:
            return _review_bound(workspace, root_fd, items, include_private=include_private)
    except OSError:
        return AssetManifestDraft(_report(count, 0, "workspace_unavailable"), None)
    except MemoryError:
        return AssetManifestDraft(_report(count, 0, "draft_resource_limit"), None)


def _review_bound(
    workspace: Workspace, root_fd: int, items: tuple[SelectionSpec, ...], *, include_private: bool,
) -> AssetManifestDraft:
    count = len(items)
    raw_remaining = local.MAX_TOTAL_RAW_BYTES
    decoded_remaining = local.MAX_TOTAL_DECODED_BYTES
    records: list[dict[str, Any]] = []
    for position, item in enumerate(items, 1):
        try:
            raw = local._read_selected(
                workspace, item.relative_path, manifest=False,
                file_cap=local.MAX_FILE_BYTES, aggregate_remaining=raw_remaining, root_fd=root_fd,
            )
            raw_remaining -= len(raw)
            record, decoded = _inspect(raw, item, decoded_remaining, position)
            del raw
            decoded_remaining -= decoded
            local._check_operation_root(workspace, root_fd, "asset")
            records.append(record)
        except local.AssetIntegrityError as error:
            return AssetManifestDraft(
                _report(count, len(records), "asset_integrity_failed", position, error.code), None,
            )
        except MemoryError:
            return AssetManifestDraft(
                _report(count, len(records), "asset_integrity_failed", position, "resource_limit"), None,
            )
    try:
        manifest = {"schema": local.MANIFEST_SCHEMA, "assets": records}
        # Re-admit through the exact existing manifest contract; no output
        # file is created. This also enforces the complete serialized budget.
        encoded = json.dumps(manifest, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        local.parse_asset_manifest(encoded)
        local._check_operation_root(workspace, root_fd, "asset")
        return AssetManifestDraft(_report(count, count), manifest if include_private else None)
    except local.AssetIntegrityError as error:
        # Do not misclassify a generated schema inconsistency as exhausted
        # resources. Either outcome prevents private draft return.
        issue = ("draft_resource_limit" if local._ERROR_STATUS[error.code] == "resource_limited"
                 else "draft_validation_failed")
        return AssetManifestDraft(_report(count, count, issue), None)
    except MemoryError:
        return AssetManifestDraft(_report(count, count, "draft_resource_limit"), None)


def review_asset_selection(root: str | Path, selection_bytes: bytes) -> dict[str, Any]:
    """Verify the explicit selection but return only the fixed safe status report."""
    return _review(root, selection_bytes, include_private=False).report


def draft_asset_manifest(root: str | Path, selection_bytes: bytes) -> AssetManifestDraft:
    """Explicitly request a private manifest draft; nothing is saved automatically."""
    return _review(root, selection_bytes, include_private=True)


_HELP = (
    "Usage: python -m pixelforge.asset_manifest_draft --workspace PATH (--status|--manifest)\n"
    "Provide one explicit selection JSON document on stdin. --manifest emits private metadata.\n"
)
_BAD_ARGS = "Specify --workspace PATH followed by --status or --manifest.\n"
_BAD_INPUT = "Could not read the explicit asset selection from stdin.\n"
_OUTPUT_FAILED = "Could not write the complete asset draft result.\n"


def _read_cli_selection(stream: BinaryIO) -> bytes:
    raw = bytearray()
    while len(raw) <= MAX_SELECTION_BYTES:
        remaining = MAX_SELECTION_BYTES + 1 - len(raw)
        requested = min(8192, remaining)
        block = stream.read(requested)
        if type(block) is not bytes or len(block) > requested:
            raise ValueError("Invalid input stream.")
        if not block:
            break
        raw.extend(block)
    return bytes(raw)


def _emit(stream: TextIO, value: str) -> bool:
    try:
        if stream.write(value) != len(value):
            return False
        stream.flush()
    except (ValueError, OSError, UnicodeError, MemoryError):
        return False
    return True


def run(argv: list[str], *, stdin: BinaryIO, stdout: TextIO, stderr: TextIO) -> int:
    """Review-only CLI facade; no default private output or main tool registration."""
    if argv == ["--help"]:
        return 0 if _emit(stdout, _HELP) else 2
    if (
        len(argv) != 3 or argv[0] != "--workspace"
        or not argv[1].strip() or argv[2] not in ("--status", "--manifest")
    ):
        _emit(stderr, _BAD_ARGS)
        return 2
    try:
        data = _read_cli_selection(stdin)
    except (OSError, ValueError, TypeError, MemoryError):
        _emit(stderr, _BAD_INPUT)
        return 2
    private = argv[2] == "--manifest"
    result = _review(argv[1], data, include_private=private)
    success = result.report["eligible_for_manifest"]
    output_stream = stderr if private and not success else stdout
    projection = result.private_manifest if private and success else result.report
    try:
        rendered = json.dumps(projection, ensure_ascii=True, sort_keys=True) + "\n"
    except (ValueError, TypeError, MemoryError):
        _emit(stderr, _OUTPUT_FAILED)
        return 2
    if not _emit(output_stream, rendered):
        _emit(stderr, _OUTPUT_FAILED)
        return 2
    return 0 if success else 1


def main() -> int:
    return run(sys.argv[1:], stdin=sys.stdin.buffer, stdout=sys.stdout, stderr=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
