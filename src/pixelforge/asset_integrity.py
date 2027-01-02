"""Optional explicit local pixel-asset evidence; no generation or rendering.

This verifier checks a declared manifest and a narrow, bounded PNG profile.
It does not discover assets, run a game, fetch files, invoke a model, verify
licenses, or certify a full PNG/image engine implementation.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import stat
import struct
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

from pixelforge.verify import (
    _check_manifest_unicode,
    _DuplicateManifestName,
    _manifest_integer,
    _manifest_shape,
    _ManifestLimit,
    _reject_non_json_number,
    _unique_manifest_object,
)
from pixelforge.workspace import Workspace, WorkspaceError

MANIFEST_NAME = "pixelforge-assets.json"
MANIFEST_SCHEMA = "pixelforge.local-assets.v1"
RESULT_SCHEMA = "pixelforge.asset-integrity.v1"
PROFILE = "png_rgb_rgba8_noninterlaced"
MAX_ASSETS = 64
MAX_MANIFEST_BYTES = 128_000
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_RAW_BYTES = 16 * 1024 * 1024
MAX_DIMENSION = 2048
MAX_DECODED_BYTES = 16 * 1024 * 1024 + MAX_DIMENSION
MAX_TOTAL_DECODED_BYTES = 64 * 1024 * 1024
MAX_PNG_CHUNKS = 4096
MAX_FRAME_CELLS = 4096
READ_CHUNK = 64 * 1024
OUTPUT_CHUNK = 64 * 1024
MAX_PATH_CHARS = 240
MAX_PATH_PARTS = 8
_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}", re.ASCII)
_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", re.ASCII)
_DIGEST = re.compile(r"[a-f0-9]{64}", re.ASCII)
_PNG_TYPE = re.compile(rb"[A-Za-z]{4}", re.ASCII)
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_BASE_KEYS = {"id", "path", "sha256", "kind", "width", "height"}
_FRAME_KEYS = {"frame_width", "frame_height"}

CAVEATS = (
    "explicit_manifest_only",
    "supported_png_profile_only",
    "scanline_integrity_not_visual_rendering",
    "asset_permission_not_verified",
    "no_runtime_animation_or_gameplay_claim",
    "observed_files_not_atomic_snapshot",
)

# Fixed failure taxonomy. Neither a path nor an underlying exception is
# reflected in the result. "unverified" deliberately differs from malformed.
_ERROR_STATUS = {
    "manifest_missing": "invalid",
    "manifest_invalid": "invalid",
    "manifest_duplicate_name": "invalid",
    "manifest_count_invalid": "invalid",
    "manifest_size_limit": "resource_limited",
    "manifest_complexity_limit": "resource_limited",
    "manifest_not_regular": "invalid",
    "manifest_changed": "unverified",
    "manifest_read_failed": "unverified",
    "asset_schema_invalid": "invalid",
    "duplicate_asset_id": "invalid",
    "duplicate_asset_path": "invalid",
    "asset_path_invalid": "invalid",
    "asset_missing": "invalid",
    "asset_not_regular": "invalid",
    "asset_changed": "unverified",
    "asset_read_failed": "unverified",
    "asset_size_limit": "resource_limited",
    "asset_total_raw_limit": "resource_limited",
    "asset_dimension_limit": "resource_limited",
    "asset_digest_mismatch": "invalid",
    "png_signature_invalid": "invalid",
    "png_chunk_invalid": "invalid",
    "png_crc_mismatch": "invalid",
    "png_chunk_limit": "resource_limited",
    "png_unsupported_encoding": "unverified",
    "png_unsupported_feature": "unverified",
    "png_dimension_mismatch": "invalid",
    "png_decode_invalid": "invalid",
    "asset_decoded_limit": "resource_limited",
    "asset_total_decoded_limit": "resource_limited",
    "frame_geometry_invalid": "invalid",
    "resource_limit": "resource_limited",
    "descriptor_paths_unavailable": "unverified",
    "workspace_unavailable": "unverified",
}
ISSUE_CODES = tuple(_ERROR_STATUS)
RESULT_STATES = ("verified_profile", "invalid", "unverified", "resource_limited")


class AssetIntegrityError(ValueError):
    """Fixed error with optional one-based asset ordinal, never raw data."""

    def __init__(self, code: str, position: int | None = None) -> None:
        if type(code) is not str or code not in _ERROR_STATUS or (
            position is not None
            and (type(position) is not int or not 1 <= position <= MAX_ASSETS)
        ):
            raise ValueError("Invalid asset integrity error.")
        self.code = code
        self.position = position
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class AssetSpec:
    asset_id: str
    relative_path: str
    digest: str
    kind: str
    width: int
    height: int
    frame_width: int | None = None
    frame_height: int | None = None


def _fail(code: str, position: int | None = None) -> NoReturn:
    raise AssetIntegrityError(code, position)


def _path_valid(value: Any) -> bool:
    if type(value) is not str or not 0 < len(value) <= MAX_PATH_CHARS:
        return False
    parts = value.split("/")
    return (
        2 <= len(parts) <= MAX_PATH_PARTS
        and parts[0] == "assets"
        and parts[-1].lower().endswith(".png")
        and all(_PART.fullmatch(part) is not None for part in parts)
        and all(part not in (".", "..") for part in parts)
    )


def _asset_spec(item: Any, position: int) -> AssetSpec:
    if type(item) is not dict:
        _fail("asset_schema_invalid", position)
    kind = item.get("kind")
    if type(kind) is not str or kind not in ("image", "sprite_sheet"):
        _fail("asset_schema_invalid", position)
    if set(item) != (_BASE_KEYS | _FRAME_KEYS if kind == "sprite_sheet" else _BASE_KEYS):
        _fail("asset_schema_invalid", position)
    asset_id = item["id"]
    if type(asset_id) is not str or _ID.fullmatch(asset_id) is None:
        _fail("asset_schema_invalid", position)
    path = item["path"]
    if not _path_valid(path):
        _fail("asset_path_invalid", position)
    digest = item["sha256"]
    if type(digest) is not str or _DIGEST.fullmatch(digest) is None:
        _fail("asset_schema_invalid", position)
    width, height = item["width"], item["height"]
    if any(type(n) is not int or n < 1 for n in (width, height)):
        _fail("asset_schema_invalid", position)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        _fail("asset_dimension_limit", position)
    fw = fh = None
    if kind == "sprite_sheet":
        fw, fh = item["frame_width"], item["frame_height"]
        if (
            any(type(n) is not int or n < 1 for n in (fw, fh))
            or fw > width or fh > height or width % fw or height % fh
            or (width // fw) * (height // fh) > MAX_FRAME_CELLS
        ):
            _fail("frame_geometry_invalid", position)
    return AssetSpec(asset_id, path, digest, kind, width, height, fw, fh)


def _reject_float(_token: str) -> NoReturn:
    # This manifest profile uses exact integer geometry only.
    _fail("manifest_invalid")


def parse_asset_manifest(raw: bytes) -> tuple[AssetSpec, ...]:
    """Read explicit original UTF-8 JSON bytes, with the core strict decoder guards."""
    if type(raw) is not bytes:
        _fail("manifest_invalid")
    if len(raw) > MAX_MANIFEST_BYTES:
        _fail("manifest_size_limit")
    try:
        text = raw.decode("utf-8-sig", errors="strict")
        _manifest_shape(text)
        value = json.loads(
            text,
            parse_constant=_reject_non_json_number,
            parse_int=_manifest_integer,
            parse_float=_reject_float,
            object_pairs_hook=_unique_manifest_object,
        )
        _check_manifest_unicode(value)
    except MemoryError:
        _fail("resource_limit")
    except _DuplicateManifestName:
        _fail("manifest_duplicate_name")
    except (_ManifestLimit, RecursionError, OverflowError):
        _fail("manifest_complexity_limit")
    except (UnicodeError, ValueError, TypeError):
        _fail("manifest_invalid")
    if (
        type(value) is not dict or set(value) != {"schema", "assets"}
        or type(value["schema"]) is not str or value["schema"] != MANIFEST_SCHEMA
        or type(value["assets"]) is not list
    ):
        _fail("manifest_invalid")
    if not 1 <= len(value["assets"]) <= MAX_ASSETS:
        _fail("manifest_count_invalid")
    ids: set[str] = set()
    paths: set[str] = set()
    specs: list[AssetSpec] = []
    for position, item in enumerate(value["assets"], 1):
        spec = _asset_spec(item, position)
        identifier = spec.asset_id.casefold()
        file_key = spec.relative_path.casefold()
        # Portable identity collisions are ambiguous even on a case-sensitive
        # host. Byte-identical art in separately named files is not disallowed.
        if identifier in ids:
            _fail("duplicate_asset_id", position)
        if file_key in paths:
            _fail("duplicate_asset_path", position)
        ids.add(identifier)
        paths.add(file_key)
        specs.append(spec)
    return tuple(specs)


def _supports_reader() -> bool:
    directory = getattr(os, "supports_dir_fd", None)
    follow = getattr(os, "supports_follow_symlinks", None)
    return (
        all(hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK"))
        and type(directory) in (set, frozenset, tuple, list)
        and type(follow) in (set, frozenset, tuple, list)
        and all(fn in directory for fn in (os.open, os.stat))
        and os.stat in follow
    )


@contextmanager
def _owned_fd(fd: int) -> Iterator[int]:
    try:
        yield fd
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise
    else:
        os.close(fd)


def _open_directory_path(root: Path, parts: tuple[str, ...]) -> int:
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.open(root.anchor, flags)
    try:
        for part in (*root.parts[1:], *parts):
            child = os.open(part, flags, dir_fd=fd)
            old, fd = fd, child
            os.close(old)
        return fd
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise


def _open_project_parent(root: Path, parts: tuple[str, ...]) -> int:
    return _open_directory_path(root, parts)


@contextmanager
def _pin_operation_root(workspace: Workspace) -> Iterator[int]:
    """Keep the initially selected directory inode alive for the operation."""
    with _owned_fd(_open_directory_path(workspace.root, ())) as root_fd:
        yield root_fd


def _check_operation_root(workspace: Workspace, root_fd: int, prefix: str) -> None:
    try:
        with _owned_fd(_open_directory_path(workspace.root, ())) as named_root:
            if not os.path.samestat(os.fstat(root_fd), os.fstat(named_root)):
                _fail(f"{prefix}_changed")
    except OSError as error:
        if isinstance(error, (FileNotFoundError, NotADirectoryError)) or error.errno == errno.ELOOP:
            _fail(f"{prefix}_changed")
        _fail(f"{prefix}_read_failed")


def _open_bound_parent(root_fd: int, parts: tuple[str, ...]) -> int:
    """Walk only below the pinned root; no replacement-root payload opens."""
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.dup(root_fd)
    try:
        for part in parts:
            child = os.open(part, flags, dir_fd=fd)
            old, fd = fd, child
            os.close(old)
        return fd
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise


def _check_bound_parent(root_fd: int, parts: tuple[str, ...], parent: int, prefix: str) -> None:
    try:
        with _owned_fd(_open_bound_parent(root_fd, parts)) as bound_parent:
            if not os.path.samestat(os.fstat(parent), os.fstat(bound_parent)):
                _fail(f"{prefix}_changed")
    except OSError as error:
        if isinstance(error, (FileNotFoundError, NotADirectoryError)) or error.errno == errno.ELOOP:
            _fail(f"{prefix}_changed")
        _fail(f"{prefix}_read_failed")


def _same_file(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        stat.S_ISREG(after.st_mode) and after.st_nlink == 1
        and os.path.samestat(before, after)
        and before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
    )


def _recheck_selected_binding(
    root: Path, parts: tuple[str, ...], admitted_parent: int,
    observed_file: os.stat_result, prefix: str,
) -> None:
    """Check the observed path still reaches the admitted parent and file.

    A stable descriptor can outlive a renamed/replaced ancestor. Rewalk the
    original selected name using the same no-follow directory chain, then
    compare identities without opening any replacement payload. This detects
    observed drift; it cannot make the filesystem an atomic snapshot.
    """
    try:
        with _owned_fd(_open_project_parent(root, parts[:-1])) as named_parent:
            if not os.path.samestat(os.fstat(admitted_parent), os.fstat(named_parent)):
                _fail(f"{prefix}_changed")
            named = os.stat(parts[-1], dir_fd=named_parent, follow_symlinks=False)
            if not _same_file(observed_file, named):
                _fail(f"{prefix}_changed")
    except OSError as error:
        # This is a previously admitted path: disappearance or a non-directory
        # / symlink substitution during its observation is drift, not a new
        # ordinary missing-input verdict. Other native I/O faults remain
        # unverified read failures in the caller's existing taxonomy.
        if isinstance(error, (FileNotFoundError, NotADirectoryError)) or error.errno == errno.ELOOP:
            _fail(f"{prefix}_changed")
        raise


def _read_selected(
    workspace: Workspace,
    relative: str,
    *,
    manifest: bool,
    file_cap: int,
    aggregate_remaining: int,
    root_fd: int | None = None,
) -> bytes:
    """Read only a fixed/declared selected file through pinned local directories."""
    prefix = "manifest" if manifest else "asset"
    if root_fd is not None:
        _check_operation_root(workspace, root_fd, prefix)
    try:
        # Reuse workspace protected-path / symlink policy. This performs
        # no content read. The descriptor chain below independently prevents
        # opening a changed final symlink or special file.
        workspace.resolve(relative)
    except (WorkspaceError, RuntimeError, ValueError, OSError):
        _fail("manifest_read_failed" if manifest else "asset_path_invalid")
    parts = tuple(relative.split("/"))
    try:
        with _owned_fd(_open_project_parent(workspace.root, parts[:-1])) as parent:
            if root_fd is not None:
                _check_bound_parent(root_fd, parts[:-1], parent, prefix)
                _check_operation_root(workspace, root_fd, prefix)
            before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                _fail(f"{prefix}_not_regular")
            if before.st_size > file_cap:
                _fail("manifest_size_limit" if manifest else "asset_size_limit")
            if before.st_size > aggregate_remaining:
                _fail("manifest_size_limit" if manifest else "asset_total_raw_limit")
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_BINARY", 0)
            with _owned_fd(os.open(parts[-1], flags, dir_fd=parent)) as fd:
                current = os.fstat(fd)
                if not _same_file(before, current):
                    _fail(f"{prefix}_changed")
                # Use the admitted file's size plus one sentinel, not a
                # newly grown size. Never hold multiple selected payloads.
                remaining = before.st_size + 1
                raw = bytearray()
                while remaining:
                    block = os.read(fd, min(READ_CHUNK, remaining))
                    if not block:
                        break
                    if len(block) > remaining:
                        _fail(f"{prefix}_changed")
                    raw.extend(block)
                    remaining -= len(block)
                after = os.fstat(fd)
                try:
                    named = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
                except (FileNotFoundError, NotADirectoryError):
                    _fail(f"{prefix}_changed")
                if (
                    len(raw) != before.st_size
                    or not _same_file(current, after)
                    or not _same_file(after, named)
                ):
                    _fail(f"{prefix}_changed")
                _recheck_selected_binding(workspace.root, parts, parent, after, prefix)
                if root_fd is not None:
                    _check_operation_root(workspace, root_fd, prefix)
                return bytes(raw)
    except AssetIntegrityError:
        raise
    except (FileNotFoundError, NotADirectoryError):
        _fail(f"{prefix}_missing")
    except OSError:
        _fail(f"{prefix}_read_failed")


class _ScanlineDecoder:
    """Stream bounded zlib output without retaining reconstructed pixels."""

    def __init__(self, stride: int, height: int) -> None:
        self.expected = stride * height
        self.stride = stride
        self.produced = 0
        self.decoder = zlib.decompressobj()

    def feed(self, data: memoryview) -> None:
        for offset in range(0, len(data), READ_CHUNK):
            pending = data[offset:offset + READ_CHUNK]
            while pending:
                if self.decoder.eof:
                    _fail("png_decode_invalid")
                previous = len(pending)
                room = min(OUTPUT_CHUNK, self.expected - self.produced + 1)
                try:
                    block = self.decoder.decompress(pending, room)
                except zlib.error:
                    _fail("png_decode_invalid")
                if self.decoder.unused_data or self.produced + len(block) > self.expected:
                    _fail("png_decode_invalid")
                # PNG scanline filters are precisely the first byte of each
                # decompressed row; check their allowed 0..4 values across
                # arbitrary input/output chunk boundaries.
                first = (-self.produced) % self.stride
                if any(block[i] > 4 for i in range(first, len(block), self.stride)):
                    _fail("png_decode_invalid")
                self.produced += len(block)
                pending = self.decoder.unconsumed_tail
                if pending and len(pending) >= previous and not block:
                    _fail("png_decode_invalid")

    def finish(self) -> None:
        if (
            not self.decoder.eof or self.decoder.unused_data
            or self.decoder.unconsumed_tail or self.produced != self.expected
        ):
            _fail("png_decode_invalid")


def _bounded_metadata(chunk: bytes, data: memoryview, channels: int) -> None:
    """Admit only a small declared metadata profile; never decompress metadata."""
    size = len(data)
    if chunk == b"PLTE":
        if not 3 <= size <= 768 or size % 3:
            _fail("png_chunk_invalid")
    elif chunk == b"sRGB":
        if size != 1 or data[0] > 3:
            _fail("png_chunk_invalid")
    elif chunk == b"gAMA":
        if size != 4 or struct.unpack(">I", data)[0] == 0:
            _fail("png_chunk_invalid")
    elif chunk == b"cHRM":
        if size != 32:
            _fail("png_chunk_invalid")
        points = struct.unpack(">8I", data)
        if any(points[i] + points[i + 1] > 100_000 for i in range(0, 8, 2)):
            _fail("png_chunk_invalid")
    elif chunk == b"pHYs":
        if size != 9 or data[8] > 1:
            _fail("png_chunk_invalid")
    elif chunk == b"sBIT":
        if size != channels or any(not 1 <= value <= 8 for value in data):
            _fail("png_chunk_invalid")
    elif chunk in (b"bKGD", b"tRNS"):
        if size != 6 or (chunk == b"tRNS" and channels != 3):
            _fail("png_chunk_invalid")
        if any(value > 255 for value in struct.unpack(">3H", data)):
            _fail("png_chunk_invalid")
    else:
        # No APNG, embedded compressed metadata, alternate color profile,
        # or unknown critical feature is silently treated as verified.
        _fail("png_unsupported_feature")


def _verify_png_profile(raw: bytes, spec: AssetSpec, aggregate_decoded_remaining: int) -> int:
    """Validate one narrow PNG profile and return its bounded scanline byte count.

    Actual bytes and integrity are checked; no image engine or rendered pixel
    quality is certified. The manifest's expected digest is checked first.
    """
    if type(raw) is not bytes or len(raw) > MAX_FILE_BYTES:
        _fail("asset_size_limit")
    if hashlib.sha256(raw).hexdigest() != spec.digest:
        _fail("asset_digest_mismatch")
    if not raw.startswith(_SIGNATURE):
        _fail("png_signature_invalid")
    view = memoryview(raw)
    offset = len(_SIGNATURE)
    count = 0
    decoder: _ScanlineDecoder | None = None
    metadata: set[bytes] = set()
    saw_idat = False
    channels = 0
    while offset < len(raw):
        count += 1
        if count > MAX_PNG_CHUNKS:
            _fail("png_chunk_limit")
        if len(raw) - offset < 12:
            _fail("png_chunk_invalid")
        length = struct.unpack_from(">I", view, offset)[0]
        kind = bytes(view[offset + 4:offset + 8])
        start = offset + 8
        end = start + length
        if (
            end + 4 > len(raw) or _PNG_TYPE.fullmatch(kind) is None
            or not 65 <= kind[2] <= 90
        ):
            _fail("png_chunk_invalid")
        data = view[start:end]
        crc = struct.unpack_from(">I", view, end)[0]
        if zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF != crc:
            _fail("png_crc_mismatch")
        offset = end + 4
        if count == 1:
            if kind != b"IHDR" or length != 13:
                _fail("png_chunk_invalid")
            width, height, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", data
            )
            if width == 0 or height == 0:
                _fail("png_chunk_invalid")
            if width > MAX_DIMENSION or height > MAX_DIMENSION:
                _fail("asset_dimension_limit")
            if (width, height) != (spec.width, spec.height):
                _fail("png_dimension_mismatch")
            valid_depths = {0: (1, 2, 4, 8, 16), 2: (8, 16),
                            3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
            if (depth not in valid_depths.get(color, ()) or interlace not in (0, 1)
                    or compression != 0 or filtering != 0):
                _fail("png_chunk_invalid")
            if depth != 8 or color not in (2, 6) or interlace != 0:
                _fail("png_unsupported_encoding")
            channels = 3 if color == 2 else 4
            stride = 1 + width * channels
            decoded = stride * height
            if decoded > MAX_DECODED_BYTES:
                _fail("asset_decoded_limit")
            if decoded > aggregate_decoded_remaining:
                _fail("asset_total_decoded_limit")
            decoder = _ScanlineDecoder(stride, height)
            continue
        if decoder is None or kind == b"IHDR":
            _fail("png_chunk_invalid")
        if kind == b"IDAT":
            saw_idat = True
            decoder.feed(data)
        elif kind == b"IEND":
            if length or not saw_idat or offset != len(raw):
                _fail("png_chunk_invalid")
            decoder.finish()
            return decoder.produced
        else:
            # This narrow profile admits known single metadata chunks before
            # the contiguous IDAT stream. No metadata is interpreted as a
            # rendering/color-fidelity claim.
            if saw_idat:
                _fail("png_unsupported_feature")
            if kind in metadata:
                _fail("png_chunk_invalid")
            if (
                kind == b"PLTE" and metadata.intersection({b"tRNS", b"bKGD"})
            ) or (kind in {b"sRGB", b"gAMA", b"cHRM", b"sBIT"} and b"PLTE" in metadata):
                _fail("png_chunk_invalid")
            _bounded_metadata(kind, data, channels)
            metadata.add(kind)
    _fail("png_chunk_invalid")


def _result(selected: int | None, verified: int, error: AssetIntegrityError | None = None) -> dict[str, Any]:
    result = {
        "schema": RESULT_SCHEMA,
        "profile": PROFILE,
        "ok": error is None,
        "status": "verified_profile" if error is None else _ERROR_STATUS[error.code],
        "selected_count": selected,
        "verified_count": verified,
        "failed_position": None if error is None else error.position,
        "issue_code": "none" if error is None else error.code,
        "caveats": list(CAVEATS),
    }
    validate_asset_result(result)
    return result


def validate_asset_result(result: Any) -> None:
    """Strict fixed projection validator; does not prove supplied provenance."""
    keys = {
        "schema", "profile", "ok", "status", "selected_count", "verified_count",
        "failed_position", "issue_code", "caveats",
    }
    if (
        type(result) is not dict or set(result) != keys
        or type(result["schema"]) is not str or result["schema"] != RESULT_SCHEMA
        or type(result["profile"]) is not str or result["profile"] != PROFILE
        or type(result["ok"]) is not bool
        or type(result["status"]) is not str or result["status"] not in RESULT_STATES
        or type(result["issue_code"]) is not str
        or result["issue_code"] not in ("none", *ISSUE_CODES)
        or type(result["caveats"]) is not list
        or any(type(code) is not str for code in result["caveats"])
        or result["caveats"] != list(CAVEATS)
    ):
        raise ValueError("Invalid asset integrity result.")
    count, verified, position = result["selected_count"], result["verified_count"], result["failed_position"]
    if (
        (count is not None and (type(count) is not int or not 1 <= count <= MAX_ASSETS))
        or type(verified) is not int or verified < 0
        or (count is None and verified != 0)
        or (count is not None and verified > count)
        or (position is not None and (type(position) is not int or not 1 <= position <= MAX_ASSETS))
        or (count is not None and position is not None and position > count)
    ):
        raise ValueError("Invalid asset integrity result.")
    if result["ok"]:
        if (
            result["status"] != "verified_profile" or result["issue_code"] != "none"
            or count is None or verified != count or position is not None
        ):
            raise ValueError("Invalid asset integrity result.")
    elif (
        result["issue_code"] == "none"
        or result["status"] != _ERROR_STATUS[result["issue_code"]]
        or (count is not None and (position is None or verified >= count or position != verified + 1))
    ):
        raise ValueError("Invalid asset integrity result.")


def verify_local_assets(root: str | Path) -> dict[str, Any]:
    """Explicitly verify the declared local PNG assets in one chosen project.

    No discovery or provider calls; no reads outside selected manifest paths.
    Failure stops at the first issue, retaining only verified count/ordinal,
    never returning a successful partial asset result.
    """
    if not _supports_reader():
        return _result(None, 0, AssetIntegrityError("descriptor_paths_unavailable"))
    if not isinstance(root, (str, Path)) or (isinstance(root, str) and not root.strip()):
        return _result(None, 0, AssetIntegrityError("workspace_unavailable"))
    try:
        workspace = Workspace(root, create=False)
    except (WorkspaceError, OSError, RuntimeError, ValueError):
        return _result(None, 0, AssetIntegrityError("workspace_unavailable"))
    except MemoryError:
        return _result(None, 0, AssetIntegrityError("resource_limit"))
    try:
        with _pin_operation_root(workspace) as root_fd:
            return _verify_bound_assets(workspace, root_fd)
    except OSError:
        return _result(None, 0, AssetIntegrityError("workspace_unavailable"))
    except MemoryError:
        return _result(None, 0, AssetIntegrityError("resource_limit"))


def _verify_bound_assets(workspace: Workspace, root_fd: int) -> dict[str, Any]:
    try:
        manifest = _read_selected(
            workspace, MANIFEST_NAME, manifest=True,
            file_cap=MAX_MANIFEST_BYTES, aggregate_remaining=MAX_MANIFEST_BYTES,
            root_fd=root_fd,
        )
        specs = parse_asset_manifest(manifest)
        del manifest
        _check_operation_root(workspace, root_fd, "manifest")
    except AssetIntegrityError as error:
        return _result(None, 0, error)
    except MemoryError:
        return _result(None, 0, AssetIntegrityError("resource_limit"))
    raw_remaining = MAX_TOTAL_RAW_BYTES
    decoded_remaining = MAX_TOTAL_DECODED_BYTES
    verified = 0
    for position, spec in enumerate(specs, 1):
        try:
            raw = _read_selected(
                workspace, spec.relative_path, manifest=False,
                file_cap=MAX_FILE_BYTES, aggregate_remaining=raw_remaining, root_fd=root_fd,
            )
            raw_remaining -= len(raw)
            decoded_remaining -= _verify_png_profile(raw, spec, decoded_remaining)
            del raw
            _check_operation_root(workspace, root_fd, "asset")
            verified += 1
        except AssetIntegrityError as error:
            return _result(len(specs), verified, AssetIntegrityError(error.code, position))
        except MemoryError:
            return _result(len(specs), verified, AssetIntegrityError("resource_limit", position))
    return _result(len(specs), verified)
