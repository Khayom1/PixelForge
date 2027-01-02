"""Fixed, in-memory result counts for the restricted read-only review."""

from __future__ import annotations

from threading import Lock

_CATEGORIES = ("list_project_files", "read_text_file", "other_requests")
_STATUSES = ("success", "error", "omitted")


class AgentAttemptInProgress(RuntimeError):
    """A runtime or its evidence is already owned by another active attempt."""

    def __init__(self) -> None:
        super().__init__("An agent attempt is already active. Start a new attempt after it finishes.")


class ReviewEvidence:
    """Summarize prepared review tool results without retaining private content.

    The read-only registry only lists files and reads text. Its successful
    results are not evidence of a static verification, build or gameplay test.
    One active attempt owns the counters; readers may still inspect a snapshot.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._owner: object | None = None
        self._reset_locked()

    def _reset_locked(self) -> None:
        self._counts = {category: dict.fromkeys(_STATUSES, 0) for category in _CATEGORIES}
        self._final_reply = False

    def _require_unowned_locked(self) -> None:
        if self._owner is not None:
            raise AgentAttemptInProgress

    def _begin_attempt(self, owner: object) -> None:
        with self._lock:
            self._require_unowned_locked()
            self._reset_locked()
            self._owner = owner

    def _end_attempt(self, owner: object) -> None:
        with self._lock:
            if self._owner is owner:
                self._owner = None

    def _record_locked(self, name: str, *, success: bool, omitted: bool) -> None:
        category = name if name in _CATEGORIES[:2] else "other_requests"
        status = "omitted" if omitted else "success" if success else "error"
        self._counts[category][status] += 1

    def _record_attempt(self, owner: object, name: str, *, success: bool, omitted: bool) -> None:
        with self._lock:
            if self._owner is not owner:
                raise AgentAttemptInProgress
            self._record_locked(name, success=success, omitted=omitted)

    def _mark_final_attempt(self, owner: object) -> None:
        with self._lock:
            if self._owner is not owner:
                raise AgentAttemptInProgress
            self._final_reply = True

    def reset(self) -> None:
        with self._lock:
            self._require_unowned_locked()
            self._reset_locked()

    def record(self, name: str, *, success: bool, omitted: bool) -> None:
        with self._lock:
            self._require_unowned_locked()
            self._record_locked(name, success=success, omitted=omitted)

    def mark_final_reply(self) -> None:
        with self._lock:
            self._require_unowned_locked()
            self._final_reply = True

    def as_dict(self) -> dict[str, object]:
        with self._lock:
            return {
                "reply_status": "final_reply_received" if self._final_reply else "no_final_reply",
                "tool_results": {category: counts.copy() for category, counts in self._counts.items()},
                "checks": {
                    "static_verification": "not_run",
                    "build": "not_run",
                    "gameplay": "not_run",
                    "device_tests": "not_run",
                },
            }
