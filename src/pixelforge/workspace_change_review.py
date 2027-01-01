"""Optional, explicit, bounded local text-change observations for review hosts."""

from __future__ import annotations

import hashlib
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pixelforge.tools import Tool
from pixelforge.workspace import Workspace, WorkspaceError

MAX_SELECTED_PATHS = 16
MAX_SELECTED_TEXT_BYTES = 128 * 1024
MAX_SELECTED_PATH_BYTES = 4096
MAX_SELECTED_PATH_COMPONENTS = 64

_SCHEMA = "pixelforge.selected_workspace_change_review.v1"
_STATES = ("observed", "missing", "read_limit", "not_utf8_text", "unavailable")
_CHANGES = ("unchanged", "changed", "created", "removed", "absent", "unverified")
_READ_ERROR_STATES = {
    "File does not exist.": "missing",
    "File exceeds the read limit.": "read_limit",
    "Only UTF-8 text files are supported.": "not_utf8_text",
}
_SELECTION_ERROR = "Selected review paths must be permitted relative UTF-8 file paths."
_SELECTED_ACTION_ERROR = "Choose the selected review action: capture or compare."


@dataclass(frozen=True, slots=True)
class _Observation:
    state: str
    digest: bytes | None = None


def _normalize_selection(
    workspace: Workspace, selected_paths: list[str] | tuple[str, ...],
) -> tuple[str, ...]:
    if type(selected_paths) not in (list, tuple) or not 1 <= len(selected_paths) <= MAX_SELECTED_PATHS:
        raise WorkspaceError("Select between 1 and 16 workspace-relative text paths.")

    normalized: list[str] = []
    seen: set[str] = set()
    for path in selected_paths:
        if type(path) is not str or not path or len(path) > MAX_SELECTED_PATH_BYTES:
            raise WorkspaceError(_SELECTION_ERROR)
        try:
            if len(path.encode("utf-8")) > MAX_SELECTED_PATH_BYTES:
                raise WorkspaceError(_SELECTION_ERROR)
        except UnicodeEncodeError:
            raise WorkspaceError(_SELECTION_ERROR) from None
        candidate = Path(path)
        if (
            candidate.drive or not candidate.parts
            or len(candidate.parts) > MAX_SELECTED_PATH_COMPONENTS
        ):
            raise WorkspaceError(_SELECTION_ERROR)
        try:
            workspace.resolve(path)
        except (WorkspaceError, OSError, ValueError, RuntimeError):
            # The selected filename and native path are never part of a result
            # or a fixed selection error.
            raise WorkspaceError(_SELECTION_ERROR) from None
        # Lock the lexical path the host selected, not a resolved target.
        # The guarded reader checks the path again on each explicit action.
        relative = candidate.as_posix()
        if relative == ".":
            raise WorkspaceError(_SELECTION_ERROR)
        key = os.path.normcase(relative)
        if key in seen:
            raise WorkspaceError("Selected review paths must not contain duplicate entries.")
        seen.add(key)
        normalized.append(relative)

    return tuple(normalized)


def _read_observation(workspace: Workspace, path: str) -> _Observation:
    try:
        text = workspace.read_text(path, max_bytes=MAX_SELECTED_TEXT_BYTES)
    except WorkspaceError as exc:
        # Use only the existing bounded reader's known, fixed outcomes. Never
        # pass the text of any unexpected native or path error to the model.
        message = exc.args[0] if (
            len(exc.args) == 1 and type(exc.args[0]) is str and len(exc.args[0]) <= 128
        ) else None
        return _Observation(_READ_ERROR_STATES.get(message, "unavailable"))
    except (OSError, UnicodeError):
        return _Observation("unavailable")

    if type(text) is not str:
        return _Observation("unavailable")
    if len(text) > MAX_SELECTED_TEXT_BYTES:
        return _Observation("read_limit")
    try:
        encoded = text.encode("utf-8")
    except UnicodeEncodeError:
        return _Observation("not_utf8_text")
    if len(encoded) > MAX_SELECTED_TEXT_BYTES:
        return _Observation("read_limit")
    # Only the internal fixed-size digest survives this observation, never
    # the source text or its byte length.
    return _Observation("observed", hashlib.sha256(encoded).digest())


def _change(before: _Observation, after: _Observation) -> str:
    if before.state == after.state == "observed":
        return "unchanged" if before.digest == after.digest else "changed"
    if before.state == "missing" and after.state == "observed":
        return "created"
    if before.state == "observed" and after.state == "missing":
        return "removed"
    if before.state == after.state == "missing":
        return "absent"
    return "unverified"


def _envelope(
    phase: str, entries: list[dict[str, Any]], counts: dict[str, int],
) -> dict[str, Any]:
    return {
        "schema": _SCHEMA,
        "phase": phase,
        "scope": "host_selected_text_paths_only",
        "entries": entries,
        "counts": counts,
        "checks": {
            "static_verification": "not_run",
            "build": "not_run",
            "gameplay": "not_run",
            "device_tests": "not_run",
        },
        "caveats": [
            "sequential_observations_not_atomic",
            "observed_content_bytes_only",
            "unselected_content_not_examined",
        ],
    }


class SelectedWorkspaceChangeReview:
    """An in-memory baseline over a fixed, explicitly supplied host selection.

    No registration, constructor or rejected state transition reads file
    contents. Every accepted action makes one bounded read attempt per selected
    path. Only ordinal states and counts leave the session.
    """

    def __init__(
        self, workspace: Workspace, selected_paths: list[str] | tuple[str, ...],
    ) -> None:
        self._workspace = workspace
        self._paths = _normalize_selection(workspace, selected_paths)
        self._baseline: tuple[_Observation, ...] | None = None
        self._action_lock = threading.Lock()

    def _observations(self) -> tuple[_Observation, ...]:
        return tuple(_read_observation(self._workspace, path) for path in self._paths)

    def capture(self) -> dict[str, Any]:
        if not self._action_lock.acquire(blocking=False):
            raise WorkspaceError("A selected workspace review action is already in progress.")
        try:
            if self._baseline is not None:
                raise WorkspaceError("A baseline is already captured for this selected review.")
            captured = self._observations()
            counts = dict.fromkeys(_STATES, 0)
            entries = []
            for position, observation in enumerate(captured, 1):
                counts[observation.state] += 1
                entries.append({"position": position, "state": observation.state})
            result = _envelope("baseline", entries, counts)
            # Commit the baseline only when every selected path has an
            # observation and the output projection is complete.
            self._baseline = captured
            return result
        finally:
            self._action_lock.release()

    def compare(self) -> dict[str, Any]:
        if not self._action_lock.acquire(blocking=False):
            raise WorkspaceError("A selected workspace review action is already in progress.")
        try:
            if self._baseline is None:
                raise WorkspaceError("Capture a baseline before comparing selected workspace files.")
            current = self._observations()
            counts = dict.fromkeys(_CHANGES, 0)
            entries = []
            for position, (before, after) in enumerate(zip(self._baseline, current, strict=True), 1):
                change = _change(before, after)
                counts[change] += 1
                entries.append({
                    "position": position,
                    "baseline_state": before.state,
                    "current_state": after.state,
                    "change": change,
                })
            return _envelope("comparison", entries, counts)
        finally:
            self._action_lock.release()

    def handle(self, args: dict[str, Any]) -> dict[str, Any]:
        if type(args) is not dict or set(args) != {"action"}:
            raise WorkspaceError(_SELECTED_ACTION_ERROR)
        action = args["action"]
        if type(action) is not str:
            raise WorkspaceError(_SELECTED_ACTION_ERROR)
        if action == "capture":
            return self.capture()
        if action == "compare":
            return self.compare()
        raise WorkspaceError(_SELECTED_ACTION_ERROR)


def create_selected_workspace_review_tool(
    workspace: Workspace, selected_paths: list[str] | tuple[str, ...],
) -> Tool:
    """Construct an optional tool for a reviewed host selection; register explicitly."""
    review = SelectedWorkspaceChangeReview(workspace, selected_paths)
    return Tool(
        name="review_selected_workspace_changes",
        description=(
            "Capture one baseline or compare it with the current observations of "
            "host-selected local text paths. Returns ordinal states and counts only. "
            "No file changes or build/gameplay checks are performed."
        ),
        parameters={
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["capture", "compare"]}},
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=review.handle,
    )
