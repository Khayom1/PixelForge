"""Read an explicitly selected local JSON draft, without provider or write access."""
from __future__ import annotations

import json
import math
import os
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


def read_review_json(relative_path: str, *, workspace_root: str | Path = ".") -> dict[str, Any]:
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
        text = selected.read_text(relative_path, max_bytes=MAX_REVIEW_JSON_BYTES)
    except (WorkspaceError, OSError, ValueError, RuntimeError, TypeError, UnicodeError):
        raise BriefReviewInputError("path") from None

    try:
        # Strict UTF-8 JSON: reject initial BOM instead of treating it as a
        # document member or silently removing it. read_text already decodes
        # only bounded UTF-8 bytes without a BOM-stripping codec.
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
            raise ValueError("JSON object required")
        _validate_unicode(document)
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise BriefReviewInputError("json") from None
    return document
