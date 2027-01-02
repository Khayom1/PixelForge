"""Read an explicitly selected local JSON draft, without provider or write access."""
from __future__ import annotations

import json
import math
import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath
from typing import Any

from pixelforge.workspace import Workspace, WorkspaceError

MAX_REVIEW_JSON_BYTES = 256 * 1024


class BriefReviewInputError(ValueError):
    """Fixed public errors deliberately exclude paths and document contents."""

    def __init__(self, category: str) -> None:
        self.category = category
        messages = {
            "path": "Could not safely read selected local JSON input.",
            "json": "Selected input must be a bounded UTF-8 JSON object with unique keys.",
        }
        super().__init__(messages[category])


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def _reject_constant(_constant: str) -> Any:
    raise ValueError("non-JSON number")


def _bounded_integer(value: str) -> int:
    # Keep integer conversion bounded independently of interpreter settings.
    if len(value.lstrip("-")) > 4096:
        raise ValueError("JSON integer too large")
    return int(value)


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def _validate_unicode(value: Any) -> None:
    # json.loads accepts escaped unpaired surrogates; these are not valid
    # Unicode scalar text for subsequent UTF-8 export or display.
    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, str):
            current.encode("utf-8")
        elif isinstance(current, dict):
            pending.extend(current.keys())
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)


def _observe_path(path: Path) -> tuple[tuple[os.stat_result, ...], os.stat_result]:
    """Observe the entire current path, not a detached open directory."""
    directories: list[os.stat_result] = []
    for parent in reversed(path.parents):
        observation = parent.lstat()
        if not stat.S_ISDIR(observation.st_mode):
            raise WorkspaceError("Selected parent is not a directory.")
        directories.append(observation)
    target = path.lstat()
    if (not stat.S_ISREG(target.st_mode) or target.st_nlink != 1
            or target.st_size > MAX_REVIEW_JSON_BYTES):
        raise WorkspaceError("Selected file is not an eligible local file.")
    return tuple(directories), target


def _same_file(before: os.stat_result, after: os.stat_result) -> bool:
    return (stat.S_ISREG(after.st_mode) and after.st_nlink == 1
            and os.path.samestat(before, after)
            and before.st_size == after.st_size
            and before.st_mtime_ns == after.st_mtime_ns
            and before.st_ctime_ns == after.st_ctime_ns)


def _require_current(path: Path, before: tuple[tuple[os.stat_result, ...], os.stat_result]) -> None:
    parents, original = before
    current_parents, current = _observe_path(path)
    if (len(parents) != len(current_parents)
            or not all(os.path.samestat(a, b) for a, b in zip(parents, current_parents))
            or not _same_file(original, current)):
        raise WorkspaceError("Selected file changed during read.")


@contextmanager
def _owned_fd(fd: int) -> Iterator[int]:
    """Attempt exactly one close; ordinary cleanup cannot replace a primary failure."""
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


def _read_current_text(
    selected: Workspace, relative_path: str,
) -> tuple[str, Path, tuple[tuple[os.stat_result, ...], os.stat_result]]:
    # Use existing Workspace validation and descriptor-parent traversal,
    # but retain the actual opened identity, which read_text does not expose.
    path = selected.resolve(relative_path)
    if path != selected.root / Path(relative_path):
        raise WorkspaceError("Selected file changed during resolution.")
    before = _observe_path(path)
    parents, original = before
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)

    def read_descriptor(descriptor: int) -> tuple[str, Path, tuple[tuple[os.stat_result, ...], os.stat_result]]:
        if not _same_file(original, os.fstat(descriptor)):
            raise WorkspaceError("Selected file changed during open.")
        content = bytearray()
        while len(content) <= MAX_REVIEW_JSON_BYTES:
            chunk = os.read(descriptor, min(64 * 1024, MAX_REVIEW_JSON_BYTES + 1 - len(content)))
            if not chunk:
                break
            content.extend(chunk)
        if (len(content) > MAX_REVIEW_JSON_BYTES or len(content) != original.st_size
                or not _same_file(original, os.fstat(descriptor))):
            raise WorkspaceError("Selected file changed during read.")
        _require_current(path, before)
        return content.decode("utf-8"), path, before

    if selected._supports_descriptor_paths():
        parent_descriptor, filename = selected._open_parent_directory(relative_path, create=False)
        # The payload remains under its own cleanup before attempting parent
        # close. A failed parent close cannot strand an opened payload fd.
        with _owned_fd(parent_descriptor):
            if not os.path.samestat(parents[-1], os.fstat(parent_descriptor)):
                raise WorkspaceError("Selected parent changed during open.")
            with _owned_fd(os.open(filename, flags, dir_fd=parent_descriptor)) as descriptor:
                return read_descriptor(descriptor)
    with _owned_fd(os.open(path, flags)) as descriptor:
        return read_descriptor(descriptor)


def _read_review_document(
    relative_path: str, *, workspace_root: str | Path,
) -> tuple[dict[str, Any], Path, tuple[tuple[os.stat_result, ...], os.stat_result]]:
    """Read only a relative, guarded workspace file; no implicit file discovery.

    Root is an existing caller-designated directory. The file must be regular,
    single linked and at most 256 KiB. All errors are fixed and content-free.
    No file or directory is created, and neither configuration nor provider
    state is consulted.
    """
    try:
        root = Path(workspace_root).expanduser()
        # Workspace.resolve checks protected *relative* path components. Guard
        # an explicit root as well so selecting .git or another protected
        # directory cannot turn it into an apparently unprotected workspace.
        if (not isinstance(relative_path, str) or PureWindowsPath(relative_path).drive
                or Workspace._is_protected(root.absolute().parts)
                or root.is_symlink()):
            raise WorkspaceError("Invalid selected workspace path.")
        selected = Workspace(root, create=False)
        if (selected.root != Path(os.path.abspath(root))
                or Workspace._is_protected(selected.root.parts)):
            raise WorkspaceError("Invalid selected workspace root.")
        text, path, before = _read_current_text(selected, relative_path)
    except (WorkspaceError, OSError, ValueError, RuntimeError, TypeError, UnicodeError):
        raise BriefReviewInputError("path") from None

    try:
        # Strict UTF-8 JSON: reject initial BOM instead of treating it as a
        # document member or silently removing it. The reader decodes only
        # bounded UTF-8 bytes without a BOM-stripping codec.
        if text.startswith("\ufeff"):
            raise ValueError("JSON BOM")
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_int=_bounded_integer,
            parse_float=_finite_float,
        )
        if not isinstance(document, dict):
            raise TypeError("JSON object required")
        _validate_unicode(document)
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise BriefReviewInputError("json") from None
    # Parsing is bounded but not instantaneous; perform a final current-path
    # observation before reporting this document as the selected revision.
    try:
        _require_current(path, before)
    except (WorkspaceError, OSError, ValueError, RuntimeError, TypeError, UnicodeError):
        raise BriefReviewInputError("path") from None
    return document, path, before


def read_review_json(relative_path: str, *, workspace_root: str | Path = ".") -> dict[str, Any]:
    """Read one explicitly selected, guarded local JSON object."""
    document, _, _ = _read_review_document(relative_path, workspace_root=workspace_root)
    return document


def read_review_pair(
    base_path: str, edited_path: str, *, workspace_root: str | Path = ".",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Observe both selected drafts and recheck both before returning the pair.

    These checks detect selected file/path changes during the paired read;
    they are not an atomic multi-file snapshot or a filesystem lock.
    """
    try:
        root = Path(workspace_root).expanduser().absolute()
    except (OSError, ValueError, RuntimeError, TypeError):
        raise BriefReviewInputError("path") from None
    base, base_selected, base_observation = _read_review_document(
        base_path, workspace_root=root,
    )
    edited, edited_selected, edited_observation = _read_review_document(
        edited_path, workspace_root=root,
    )
    try:
        _require_current(edited_selected, edited_observation)
        _require_current(base_selected, base_observation)
    except (WorkspaceError, OSError, ValueError, RuntimeError, TypeError, UnicodeError):
        raise BriefReviewInputError("path") from None
    return base, edited
