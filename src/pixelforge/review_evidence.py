"""Fixed, in-memory result counts for the restricted read-only review."""

from __future__ import annotations

_CATEGORIES = ("list_project_files", "read_text_file", "other_requests")
_STATUSES = ("success", "error", "omitted")


class ReviewEvidence:
    """Summarize prepared review tool results without retaining private content.

    The read-only registry only lists files and reads text. Its successful
    results are not evidence of a static verification, build or gameplay test.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._final_reply = False
        self._counts = {
            category: dict.fromkeys(_STATUSES, 0) for category in _CATEGORIES
        }

    def record(self, name: str, *, success: bool, omitted: bool) -> None:
        category = name if name in _CATEGORIES[:2] else "other_requests"
        status = "omitted" if omitted else "success" if success else "error"
        self._counts[category][status] += 1

    def mark_final_reply(self) -> None:
        self._final_reply = True

    def as_dict(self) -> dict[str, object]:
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
