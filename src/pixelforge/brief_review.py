"""Compare an explicitly edited offline brief against its generated baseline.

The review checks document structure and provenance against a regeneration,
not the correctness, feasibility, or implementation of natural-language prose.
Only call this on explicitly selected local drafts. Nothing here reads files,
initializes settings/providers, renders user markup, or edits a workspace.
"""

from __future__ import annotations

import hashlib
import json
from itertools import product
from typing import Any

from pixelforge.brief import (
    _CHOICE_RULES,
    _NUMERIC_CHOICE_ERRORS,
    _validate_canvas_dimensions,
    _validate_choice,
    _validate_edited_brief_structure,
    _validate_numeric_choice,
    build_game_brief,
)
from pixelforge.runtime import validate_user_prompt
from pixelforge.brief_i18n import BRIEF_LANGUAGES

MAX_BRIEF_BYTES = 256 * 1024
MAX_CHECKLIST_ITEMS = 128
_REQUIRED = frozenset(
    {"draft", "request", "kind", "controls", "design_steps", "acceptance_checks", "defaults", "note"}
)
_OPTIONAL = frozenset(
    {"layout", "tile_size", "genre", "canvas_size", "palette_size", "asset_source", "profile"}
)
_PROSE = frozenset({"design_steps", "acceptance_checks", "defaults", "note"})
_LISTS = ("acceptance_checks", "defaults")


def _validate_shape(value: object) -> dict[str, Any]:
    if type(value) is not dict or not _REQUIRED <= value.keys() <= _REQUIRED | _OPTIONAL:
        raise ValueError("Brief fields do not match the draft schema.")
    if type(value["draft"]) is not bool or not value["draft"]:
        raise ValueError("Brief must be a draft object.")
    for name in ("request", "kind", "controls", "note", "layout", "genre", "asset_source", "profile"):
        if name in value and type(value[name]) is not str:
            raise ValueError("Brief text and choice fields must be strings.")
    for name in ("tile_size", "palette_size"):
        if name in value and type(value[name]) is not int:
            raise ValueError("Brief numeric fields must be whole numbers.")
    if "canvas_size" in value:
        canvas = value["canvas_size"]
        if (
            type(canvas) is not dict
            or canvas.keys() != {"width", "height"}
            or any(type(v) is not int for v in canvas.values())
        ):
            raise ValueError("Brief canvas must contain only whole-number width and height.")
    for name in _LISTS:
        items = value[name]
        if (type(items) is not list or len(items) > MAX_CHECKLIST_ITEMS
                or any(type(item) is not str for item in items)):
            raise ValueError("Brief checklist fields must contain at most 128 strings.")
    steps = value["design_steps"]
    if type(steps) is not list or any(
        type(item) is not dict
        or item.keys() != {"section", "decide"}
        or any(type(v) is not str for v in item.values())
        for item in steps
    ):
        raise ValueError("Brief design steps require only string section and decide fields.")
    return value


def _canonical_bytes(value: dict) -> bytes:
    """UTF-8 JSON with lexical key order and no optional whitespace."""
    try:
        payload = json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("Brief cannot be encoded as valid JSON text.") from None
    if len(payload) > MAX_BRIEF_BYTES:
        raise ValueError("Brief exceeds the 256 KiB review limit.")
    return payload


def _validated(value: object, language: str) -> tuple[dict, bytes]:
    draft = _validate_shape(value)
    payload = _canonical_bytes(draft)
    # Reuse the exact validators exercised by brief's Markdown entry point
    # without constructing/rendering Markdown from untrusted edited prose.
    validate_user_prompt(draft["request"])
    for field in _CHOICE_RULES:
        if field in draft:
            _validate_choice(field, draft[field])
    for field in _NUMERIC_CHOICE_ERRORS:
        if field in draft:
            _validate_numeric_choice(field, draft[field])
    if "canvas_size" in draft:
        _validate_canvas_dimensions(draft["canvas_size"])
    _validate_edited_brief_structure(draft)
    return draft, payload


def _require_generated_base(base: dict, language: str) -> None:
    kwargs = {key: base[key] for key in _OPTIONAL if key in base}
    if "canvas_size" in kwargs:
        canvas = kwargs["canvas_size"]
        kwargs["canvas_size"] = f"{canvas['width']}x{canvas['height']}"
    # Existing briefs include localized defaults when kind/controls are omitted.
    # Those two defaultable choices are the only ambiguities in reconstruction.
    kinds = (base["kind"], None) if base["kind"] == "feature" else (base["kind"],)
    controls = (base["controls"], None) if base["controls"] == "both" else (base["controls"],)
    for kind, control in product(kinds, controls):
        generated = build_game_brief(
            base["request"], kind=kind, controls=control, language=language, **kwargs
        )
        if generated == base:
            return
    raise ValueError("Base is not an exact generated brief in the selected language.")


def review_briefs(base: dict, edited: dict, language: str) -> dict:
    """Return exact prose differences; reject all revisions to immutable structure.

    Hashes cover the entire canonical draft JSON; they are neither signatures
    nor assertions about the truth or quality of natural-language requirements.
    Changes contain plain JSON strings, never a rendered Markdown document.
    """
    if type(language) is not str or language not in BRIEF_LANGUAGES:
        raise ValueError("Unknown brief language.")
    base, base_payload = _validated(base, language)
    edited, edited_payload = _validated(edited, language)
    _require_generated_base(base, language)

    if (
        base.keys() != edited.keys()
        or any(base[key] != edited[key] for key in base.keys() - _PROSE)
    ):
        raise ValueError("Immutable brief fields changed; regenerate a new baseline.")
    before_steps = base["design_steps"]
    after_steps = edited["design_steps"]
    if [step["section"] for step in before_steps] != [step["section"] for step in after_steps]:
        raise ValueError("Design step structure changed; regenerate a new baseline.")
    if any(len(base[key]) > len(edited[key]) for key in _LISTS):
        raise ValueError("Checklist entries cannot be removed; regenerate a new baseline.")

    changes = []

    def add(path, before, after):
        if before != after:
            changes.append({"path": path, "before": before, "after": after})

    for index, (before, after) in enumerate(zip(before_steps, after_steps, strict=True)):
        add(f"/design_steps/{index}/decide", before["decide"], after["decide"])
    for key in _LISTS:
        for index, after in enumerate(edited[key]):
            before = base[key][index] if index < len(base[key]) else None
            add(f"/{key}/{index}", before, after)
    add("/note", base["note"], edited["note"])
    return {
        "schema": "pixelforge.brief-review.v1",
        "schema_version": 1,
        "status": "reviewed-draft",
        "language": language,
        "base_sha256": hashlib.sha256(base_payload).hexdigest(),
        "edited_sha256": hashlib.sha256(edited_payload).hexdigest(),
        "changed": bool(changes),
        "changes": changes,
        "scope": "Offline structural comparison only; no implementation or gameplay verified.",
    }
