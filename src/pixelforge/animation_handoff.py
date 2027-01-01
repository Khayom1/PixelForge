"""Offline inspection of explicitly supplied sprite/animation handoff metadata.

This validates a proposed contract, not image bytes, permissions, a generated
game or a model reply. All asset geometry and timing are declared values.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections.abc import Mapping
from typing import Any, BinaryIO

INPUT_SCHEMA = "pixelforge.animation-handoff.v1"
OUTPUT_SCHEMA = "pixelforge.animation-handoff-review.v1"
MAX_INPUT_BYTES = 128 * 1024
MAX_JSON_DEPTH = 32
MAX_ASSETS = 16
MAX_FRAMES = 256
MAX_CLIPS = 64
MAX_REFERENCES = 1024
MAX_TRANSITIONS = 128
MAX_LOGICAL_PIXELS = 4096
MAX_FPS = 240
MAX_DURATION_MS = 60_000
_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}\Z")

_INPUT_ERRORS = {
    "input_missing": "Supply an explicit UTF-8 JSON object on stdin.",
    "input_too_large": "Animation handoff input exceeds 128 KiB.",
    "input_read_failed": "Could not read the explicit input stream.",
    "invalid_utf8": "Animation handoff input must be valid UTF-8.",
    "invalid_json": "Animation handoff input must be one strict JSON object.",
    "structure_limit": "Animation handoff exceeds the bounded JSON nesting depth.",
    "duplicate_key": "JSON object contains a duplicate field name.",
    "invalid_number": "Only bounded whole-number metadata is supported.",
    "schema_mismatch": "Unsupported animation handoff schema or root fields.",
    "asset_count": "Choose between 1 and 16 asset records.",
    "asset_shape": "Asset metadata fields are missing, extra, or malformed.",
    "frame_shape": "Frame metadata fields are missing, extra, or malformed.",
    "clip_shape": "Animation metadata fields are missing, extra, or malformed.",
    "transition_shape": "State-transition metadata fields are missing, extra, or malformed.",
    "identifier": "Use an ASCII identifier of 1-48 letters, numbers, underscores or hyphens.",
    "limit": "Animation handoff exceeds its bounded metadata item limits.",
    "output_failed": "Could not write the complete animation handoff result.",
}

_ISSUES: dict[str, tuple[str, str]] = {
    "duplicate_asset": ("conflict", "Asset identifiers must be unique."),
    "source_undecided": ("decision", "Choose original or previously authorized asset sources."),
    "permission_unconfirmed": (
        "decision", "Confirm permission for the declared authorized assets before use."
    ),
    "permission_not_applicable": (
        "conflict", "Permission confirmation applies only to an authorized source."
    ),
    "sheet_undecided": ("decision", "Record the proposed sheet width and height in source pixels."),
    "frames_undecided": ("decision", "List intended sprite frame identifiers and rectangles."),
    "clips_undecided": ("decision", "List intended animation states and frame sequences."),
    "duplicate_frame": ("conflict", "Frame identifiers must be unique within the asset."),
    "duplicate_clip": ("conflict", "Animation identifiers must be unique within the asset."),
    "rect_undecided": ("decision", "Record this frame's proposed source rectangle."),
    "rect_outside_sheet": ("conflict", "This source rectangle exceeds the declared sheet."),
    "overlap_review": (
        "decision", "Review the overlapping source rectangles; intentional atlas reuse is possible."
    ),
    "anchor_undecided": ("decision", "Record an anchor in logical frame pixels."),
    "anchor_outside_frame": ("conflict", "The declared anchor lies outside the frame bounds."),
    "collision_undecided": (
        "decision", "Declare a frame-local collision box or explicitly declare no collision."
    ),
    "collision_outside_frame_review": (
        "decision", "Collision extends beyond the source frame; confirm this is intentional."
    ),
    "sequence_undecided": ("decision", "Choose the ordered frame sequence."),
    "frame_reference_missing": ("conflict", "A sequence references an unknown frame identifier."),
    "frame_reference_ambiguous": ("conflict", "A sequence references a duplicate frame identifier."),
    "timing_undecided": ("decision", "Choose a frame rate or explicit per-frame durations."),
    "duration_count_mismatch": (
        "conflict", "There must be exactly one declared duration for each sequence entry."
    ),
    "playback_undecided": ("decision", "Choose loop or one-shot playback."),
    "completion_undecided": ("decision", "Choose the intended completion behavior."),
    "loop_completion_conflict": ("conflict", "Loop playback must not use one-shot completion."),
    "anchor_policy_undecided": ("decision", "Choose stable or intentionally variable anchors."),
    "anchor_varies": ("conflict", "Stable-anchor policy conflicts with the referenced frames."),
    "collision_policy_undecided": (
        "decision", "Choose stable, variable or no collision for this animation."
    ),
    "collision_varies": ("conflict", "Stable-collision policy conflicts with the referenced frames."),
    "collision_expected_none": (
        "conflict", "The no-collision policy conflicts with a referenced collision box."
    ),
    "restart_undecided": ("decision", "Choose how playback starts or restarts."),
    "interruption_undecided": ("decision", "Choose interruption and completion behavior."),
    "one_shot_interruption_conflict": (
        "conflict", "One-shot playback must state its interruption handling."
    ),
    "transition_reference_missing": (
        "conflict", "A state transition references an unknown animation identifier."
    ),
    "transition_reference_ambiguous": (
        "conflict", "A state transition references a duplicate animation identifier."
    ),
    "duplicate_transition": ("conflict", "The same state transition is declared more than once."),
    "completion_edge_missing": (
        "conflict", "A transition-completion policy requires one completion transition."
    ),
    "completion_edge_ambiguous": (
        "conflict", "A completion transition must have exactly one declared destination."
    ),
    "completion_edge_unexpected": (
        "conflict", "A completion edge conflicts with playback or completion policy."
    ),
    "interrupt_edge_conflict": (
        "conflict", "An interruption edge conflicts with a non-interruptible animation."
    ),
}
_NOT_RUN = {
    "asset_files": "not_read",
    "permission": "not_verified",
    "visual_quality": "not_run",
    "frame_rendering": "not_run",
    "runtime_timing": "not_run",
    "gameplay": "not_run",
    "device": "not_run",
}
_CAVEATS = [
    "declared_metadata_only",
    "no_assets_generated_or_inspected",
    "permission_not_verified",
    "calculated_timing_not_runtime_performance",
    "no_game_or_device_tests_run",
]


class HandoffInputError(ValueError):
    """A fixed input error, never a source field, identifier, or path."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(_INPUT_ERRORS[code])


def _fail(code: str) -> None:
    raise HandoffInputError(code)


def _exact(value: object, keys: tuple[str, ...], code: str) -> dict[str, Any]:
    if type(value) is not dict or set(value) != set(keys):
        _fail(code)
    return value


def _list(value: object, limit: int, code: str) -> list[Any]:
    if type(value) is not list:
        _fail(code)
    if len(value) > limit:
        _fail("limit")
    return value


def _choice(value: object, choices: tuple[str, ...], code: str,
            *, nullable: bool = False) -> None:
    if nullable and value is None:
        return
    if type(value) is not str or value not in choices:
        _fail(code)


def _integer(value: object, lower: int, upper: int, code: str) -> None:
    if type(value) is not int or not lower <= value <= upper:
        _fail(code)


def _identifier(value: object) -> None:
    if type(value) is not str or not _ID.fullmatch(value):
        _fail("identifier")


def _dimensions(value: object, code: str) -> None:
    if value is None:
        return
    d = _exact(value, ("width", "height"), code)
    for key in ("width", "height"):
        _integer(d[key], 1, MAX_LOGICAL_PIXELS, code)


def _rect(value: object, code: str, *, kind: bool = False) -> None:
    if value is None:
        return
    keys = ("x", "y", "width", "height", "kind") if kind else ("x", "y", "width", "height")
    rect = _exact(value, keys, code)
    if kind and rect["kind"] != "box":
        _fail(code)
    for key in ("x", "y"):
        _integer(rect[key], 0, MAX_LOGICAL_PIXELS, code)
    for key in ("width", "height"):
        _integer(rect[key], 1, MAX_LOGICAL_PIXELS, code)


def _anchor(value: object) -> None:
    if value is None:
        return
    anchor = _exact(value, ("x", "y"), "frame_shape")
    for key in ("x", "y"):
        _integer(anchor[key], 0, MAX_LOGICAL_PIXELS, "frame_shape")


def _collision(value: object) -> None:
    if value is None:
        return
    if type(value) is dict and value.get("kind") == "none":
        _exact(value, ("kind",), "frame_shape")
    else:
        _rect(value, "frame_shape", kind=True)


def _timing(value: object) -> None:
    if value is None:
        return
    if type(value) is not dict:
        _fail("clip_shape")
    if value.get("kind") == "fps":
        timing = _exact(value, ("kind", "value"), "clip_shape")
        _integer(timing["value"], 1, MAX_FPS, "clip_shape")
    elif value.get("kind") == "durations_ms":
        timing = _exact(value, ("kind", "values"), "clip_shape")
        for item in _list(timing["values"], MAX_REFERENCES, "clip_shape"):
            _integer(item, 1, MAX_DURATION_MS, "clip_shape")
    else:
        _fail("clip_shape")


def _validate_shape(raw: object) -> list[dict[str, Any]]:
    root = _exact(raw, ("schema", "assets"), "schema_mismatch")
    if root["schema"] != INPUT_SCHEMA:
        _fail("schema_mismatch")
    assets = _list(root["assets"], MAX_ASSETS, "asset_count")
    if not assets:
        _fail("asset_count")
    totals = [0, 0, 0, 0, 0]
    for raw_asset in assets:
        a = _exact(raw_asset, ("id", "source", "sheet", "frames", "clips", "transitions"),
                   "asset_shape")
        _identifier(a["id"])
        source = _exact(a["source"], ("kind", "permission_confirmed"), "asset_shape")
        _choice(source["kind"], ("original", "authorized", "undecided"), "asset_shape")
        if source["permission_confirmed"] is not None and type(source["permission_confirmed"]) is not bool:
            _fail("asset_shape")
        _dimensions(a["sheet"], "asset_shape")
        frames = _list(a["frames"], MAX_FRAMES, "asset_shape")
        clips = _list(a["clips"], MAX_CLIPS, "asset_shape")
        transitions = _list(a["transitions"], MAX_TRANSITIONS, "asset_shape")
        totals[0] += len(frames)
        totals[1] += len(clips)
        totals[3] += len(transitions)
        for f in frames:
            f = _exact(f, ("id", "rect", "anchor", "collision"), "frame_shape")
            _identifier(f["id"])
            _rect(f["rect"], "frame_shape")
            _anchor(f["anchor"])
            _collision(f["collision"])
        for c in clips:
            c = _exact(c, (
                "id", "frames", "timing", "playback", "completion", "anchor_policy",
                "collision_policy", "restart", "interruption",
            ), "clip_shape")
            _identifier(c["id"])
            refs = _list(c["frames"], MAX_REFERENCES, "clip_shape")
            totals[2] += len(refs)
            for ref in refs:
                _identifier(ref)
            _timing(c["timing"])
            if c["timing"] is not None and c["timing"]["kind"] == "durations_ms":
                totals[4] += len(c["timing"]["values"])
            _choice(c["playback"], ("loop", "once"), "clip_shape", nullable=True)
            _choice(c["completion"], ("none", "hold", "transition"), "clip_shape", nullable=True)
            _choice(c["anchor_policy"], ("stable", "variable"), "clip_shape", nullable=True)
            _choice(c["collision_policy"], ("stable", "variable", "none"), "clip_shape", nullable=True)
            _choice(c["restart"], ("on_state_enter", "explicit_only"), "clip_shape", nullable=True)
            _choice(c["interruption"], (
                "cancel_completion", "not_interruptible", "not_applicable",
            ), "clip_shape", nullable=True)
        for t in transitions:
            t = _exact(t, ("from", "to", "trigger"), "transition_shape")
            _identifier(t["from"])
            _identifier(t["to"])
            _choice(t["trigger"], ("input", "completion", "interrupt"), "transition_shape")
        if any(value > cap for value, cap in zip(
            totals, (MAX_FRAMES, MAX_CLIPS, MAX_REFERENCES, MAX_TRANSITIONS, MAX_REFERENCES), strict=True
        )):
            _fail("limit")
    return assets


def _rect_signature(rect: Mapping[str, int]) -> tuple[int, int, int, int]:
    return tuple(rect[k] for k in ("x", "y", "width", "height"))


def _overlaps(a: Mapping[str, int], b: Mapping[str, int]) -> bool:
    return (
        a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"]
        and a["y"] < b["y"] + b["height"] and b["y"] < a["y"] + a["height"]
    )


def _outside(rect: Mapping[str, int], dims: Mapping[str, int]) -> bool:
    return rect["x"] + rect["width"] > dims["width"] or rect["y"] + rect["height"] > dims["height"]


def _unique_items(items: list[dict[str, Any]]) -> tuple[dict[str, Any], set[str]]:
    lookup: dict[str, Any] = {}
    duplicates: set[str] = set()
    for item in items:
        ident = item["id"]
        if ident in lookup:
            duplicates.add(ident)
        lookup[ident] = item
    for key in duplicates:
        lookup.pop(key)
    return lookup, duplicates


def _append_issue(
    issues: list[dict[str, Any]], code: str, asset: int,
    *, frame: int | None = None, clip: int | None = None, transition: int | None = None,
    reference: int | None = None, other_frame: int | None = None,
) -> None:
    severity, _ = _ISSUES[code]
    issue: dict[str, Any] = {"code": code, "severity": severity, "asset": asset}
    for key, val in (
        ("frame", frame), ("clip", clip), ("transition", transition),
        ("reference", reference), ("other_frame", other_frame),
    ):
        if val is not None:
            issue[key] = val
    issues.append(issue)


def _duration(clip: Mapping[str, Any]) -> dict[str, int] | None:
    timing = clip["timing"]
    count = len(clip["frames"])
    if not count or timing is None:
        return None
    if timing["kind"] == "fps":
        numerator, denominator = 1000 * count, timing["value"]
        divisor = math.gcd(numerator, denominator)
        return {"numerator_ms": numerator // divisor, "denominator": denominator // divisor}
    if len(timing["values"]) == count:
        return {"numerator_ms": sum(timing["values"]), "denominator": 1}
    return None


def _frame_review(
    asset: dict[str, Any], ordinal: int, issues: list[dict[str, Any]],
    duplicates: set[str],
) -> None:
    sheet = asset["sheet"]
    # Bound overlap output: one first conflicting prior frame per rectangle.
    previous: list[tuple[int, dict[str, int]]] = []
    for number, frame in enumerate(asset["frames"], 1):
        def issue(code: str, *, other: int | None = None, pos: int = number) -> None:
            _append_issue(issues, code, ordinal, frame=pos, other_frame=other)

        if frame["id"] in duplicates:
            issue("duplicate_frame")
        rect = frame["rect"]
        if rect is None:
            issue("rect_undecided")
        else:
            if sheet is not None and _outside(rect, sheet):
                issue("rect_outside_sheet")
            # Exact rectangle aliases are allowed. Partial overlap is a review
            # decision, not automatically a corrupted atlas claim.
            for prev, earlier in previous:
                if _rect_signature(rect) != _rect_signature(earlier) and _overlaps(rect, earlier):
                    issue("overlap_review", other=prev)
                    break
            previous.append((number, rect))
        anchor = frame["anchor"]
        if anchor is None:
            issue("anchor_undecided")
        elif rect is not None and (anchor["x"] > rect["width"] or anchor["y"] > rect["height"]):
            issue("anchor_outside_frame")
        collision = frame["collision"]
        if collision is None:
            issue("collision_undecided")
        elif rect is not None and collision["kind"] == "box" and _outside(collision, rect):
            issue("collision_outside_frame_review")


def _transition_review(
    transitions: list[dict[str, Any]], ordinal: int, clip_lookup: dict[str, Any],
    duplicates: set[str], issues: list[dict[str, Any]],
) -> tuple[dict[str, list[dict[str, Any]]], set[str]]:
    valid: dict[str, list[dict[str, Any]]] = {}
    seen: set[tuple[str, str, str]] = set()
    invalid_from: set[str] = set()
    for number, t in enumerate(transitions, 1):
        key = (t["from"], t["to"], t["trigger"])
        duplicate = key in seen
        if duplicate:
            _append_issue(issues, "duplicate_transition", ordinal, transition=number)
        seen.add(key)
        if any(ident in duplicates for ident in key[:2]):
            _append_issue(issues, "transition_reference_ambiguous", ordinal, transition=number)
            invalid_from.add(t["from"])
        elif not all(ident in clip_lookup for ident in key[:2]):
            _append_issue(issues, "transition_reference_missing", ordinal, transition=number)
            invalid_from.add(t["from"])
        elif not duplicate:
            valid.setdefault(t["from"], []).append(t)
    return valid, invalid_from


def _clip_review(
    asset: dict[str, Any], ordinal: int, issues: list[dict[str, Any]],
    frames: dict[str, Any], duplicate_frames: set[str], duplicate_clips: set[str],
    outgoing: dict[str, list[dict[str, Any]]], invalid_from: set[str],
) -> list[dict[str, Any]]:
    summaries = []
    for number, c in enumerate(asset["clips"], 1):
        def issue(code: str, *, ref: int | None = None, pos: int = number) -> None:
            _append_issue(issues, code, ordinal, clip=pos, reference=ref)

        if c["id"] in duplicate_clips:
            issue("duplicate_clip")
        refs = c["frames"]
        if not refs:
            issue("sequence_undecided")
        known = []
        for i, ref in enumerate(refs, 1):
            if ref in duplicate_frames:
                issue("frame_reference_ambiguous", ref=i)
            elif ref not in frames:
                issue("frame_reference_missing", ref=i)
            else:
                known.append(frames[ref])
        timing = c["timing"]
        if timing is None:
            issue("timing_undecided")
        elif timing["kind"] == "durations_ms" and len(timing["values"]) != len(refs):
            issue("duration_count_mismatch")
        for key, code in (
            ("playback", "playback_undecided"), ("completion", "completion_undecided"),
            ("anchor_policy", "anchor_policy_undecided"),
            ("collision_policy", "collision_policy_undecided"),
            ("restart", "restart_undecided"), ("interruption", "interruption_undecided"),
        ):
            if c[key] is None:
                issue(code)
        if c["anchor_policy"] == "stable":
            anchors = {(f["anchor"]["x"], f["anchor"]["y"]) for f in known if f["anchor"] is not None}
            if len(anchors) > 1:
                issue("anchor_varies")
        if c["collision_policy"] == "stable":
            # A no-collision frame and a box are different policies.
            collisions = {
                (f["collision"]["kind"], None if f["collision"]["kind"] == "none"
                 else _rect_signature(f["collision"]))
                for f in known if f["collision"] is not None
            }
            if len(collisions) > 1:
                issue("collision_varies")
        elif c["collision_policy"] == "none" and any(
            f["collision"] is not None and f["collision"]["kind"] == "box" for f in known
        ):
            issue("collision_expected_none")
        if c["playback"] == "loop" and c["completion"] in ("hold", "transition"):
            issue("loop_completion_conflict")
        if c["playback"] == "once" and c["interruption"] == "not_applicable":
            issue("one_shot_interruption_conflict")
        if c["id"] not in duplicate_clips:
            transitions = outgoing.get(c["id"], [])
            completions = [t for t in transitions if t["trigger"] == "completion"]
            if completions and (c["playback"] == "loop" or c["completion"] in ("none", "hold")):
                issue("completion_edge_unexpected")
            if c["completion"] == "transition" and c["id"] not in invalid_from:
                if not completions:
                    issue("completion_edge_missing")
                elif len(completions) > 1:
                    issue("completion_edge_ambiguous")
            if c["interruption"] == "not_interruptible" and any(
                t["trigger"] == "interrupt" for t in transitions
            ):
                issue("interrupt_edge_conflict")
        summaries.append({
            "id": c["id"], "sequence_entries": len(refs),
            "resolved_entries": len(known), "declared_cycle_duration": _duration(c),
            "sequence": list(refs),
            "timing": None if timing is None else (
                {"kind": "fps", "value": timing["value"]} if timing["kind"] == "fps"
                else {"kind": "durations_ms", "values": list(timing["values"])}
            ),
            "playback": c["playback"], "completion": c["completion"],
            "anchor_policy": c["anchor_policy"], "collision_policy": c["collision_policy"],
            "restart": c["restart"], "interruption": c["interruption"],
        })
    return summaries


def review_handoff(raw: object) -> dict[str, Any]:
    """Return deterministic metadata evidence; never modify or read a project.

    Input type/shape errors are fixed HandoffInputError codes. Valid structured
    inputs can still have unresolved design decisions and contradictory
    metadata, reported separately. A consistent result is only a handoff
    starting point, not evidence that a sprite sheet, license or game exists.
    """
    assets = _validate_shape(raw)
    _, duplicate_assets = _unique_items(assets)
    issues: list[dict[str, Any]] = []
    summaries = []
    for ordinal, asset in enumerate(assets, 1):
        if asset["id"] in duplicate_assets:
            _append_issue(issues, "duplicate_asset", ordinal)
        source = asset["source"]
        kind, permission = source["kind"], source["permission_confirmed"]
        if kind == "undecided":
            provenance = "undecided"
            _append_issue(issues, "source_undecided", ordinal)
        elif kind == "authorized":
            provenance = "declared_authorized" if permission is True else "permission_unconfirmed"
            if permission is not True:
                _append_issue(issues, "permission_unconfirmed", ordinal)
        else:
            provenance = "declared_original"
        if kind != "authorized" and permission is not None:
            _append_issue(issues, "permission_not_applicable", ordinal)
        if asset["sheet"] is None:
            _append_issue(issues, "sheet_undecided", ordinal)
        if not asset["frames"]:
            _append_issue(issues, "frames_undecided", ordinal)
        if not asset["clips"]:
            _append_issue(issues, "clips_undecided", ordinal)
        frames, duplicate_frames = _unique_items(asset["frames"])
        clips, duplicate_clips = _unique_items(asset["clips"])
        _frame_review(asset, ordinal, issues, duplicate_frames)
        outgoing, invalid_from = _transition_review(
            asset["transitions"], ordinal, clips, duplicate_clips, issues
        )
        clip_summaries = _clip_review(
            asset, ordinal, issues, frames, duplicate_frames,
            duplicate_clips, outgoing, invalid_from,
        )
        sheet = asset["sheet"]
        summaries.append({
            "id": asset["id"], "provenance": provenance,
            "sheet": None if sheet is None else {"width": sheet["width"], "height": sheet["height"]},
            "frame_count": len(asset["frames"]), "clip_count": len(asset["clips"]),
            "transition_count": len(asset["transitions"]),
            "frames": [{
                "id": f["id"], "rect": None if f["rect"] is None else dict(f["rect"]),
                "anchor": None if f["anchor"] is None else dict(f["anchor"]),
                "collision": None if f["collision"] is None else dict(f["collision"]),
            } for f in asset["frames"]],
            "clips": clip_summaries,
            "transitions": [dict(t) for t in asset["transitions"]],
        })
    conflicts = sum(i["severity"] == "conflict" for i in issues)
    decisions = sum(i["severity"] == "decision" for i in issues)
    return {
        "schema": OUTPUT_SCHEMA,
        "status": "inconsistent" if conflicts else "needs_decisions" if decisions else "consistent",
        "summary": {
            "asset_count": len(assets),
            "frame_count": sum(x["frame_count"] for x in summaries),
            "clip_count": sum(x["clip_count"] for x in summaries),
            "transition_count": sum(x["transition_count"] for x in summaries),
            "conflict_count": conflicts, "decision_count": decisions,
        },
        "assets": summaries, "issues": issues,
        "acceptance": {"declared_metadata_checked": True, **_NOT_RUN},
        "caveats": list(_CAVEATS),
    }


def _fixed_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail("duplicate_key")
        result[key] = value
    return result


def _bounded_int(value: str) -> int:
    if len(value) > 12:
        _fail("invalid_number")
    return int(value)


def _not_whole_number(_: str) -> Any:
    _fail("invalid_number")


def _check_depth(source: str) -> None:
    # Bound nesting before the decoder; CPython versions differ in how deeply
    # nested but otherwise valid JSON can be parsed. Brackets in strings do
    # not count, including escaped quotes/backslashes.
    depth = 0
    in_string = False
    escaped = False
    for char in source:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                _fail("structure_limit")
        elif char in "}]":
            depth -= 1
            if depth < 0:
                _fail("invalid_json")


def read_manifest(stream: BinaryIO) -> object:
    """Read one explicit bounded UTF-8 input stream, optional single BOM."""
    pieces = bytearray()
    try:
        while len(pieces) <= MAX_INPUT_BYTES:
            block = stream.read(min(8192, MAX_INPUT_BYTES + 1 - len(pieces)))
            if type(block) is not bytes:
                _fail("input_read_failed")
            if not block:
                break
            pieces.extend(block)
            if len(pieces) > MAX_INPUT_BYTES:
                _fail("input_too_large")
    except HandoffInputError:
        raise
    except (OSError, ValueError, TypeError):
        _fail("input_read_failed")
    if not pieces:
        _fail("input_missing")
    try:
        source = pieces.decode("utf-8-sig")
    except UnicodeDecodeError:
        _fail("invalid_utf8")
    _check_depth(source)
    try:
        return json.loads(
            source, object_pairs_hook=_fixed_object, parse_int=_bounded_int,
            parse_float=_not_whole_number, parse_constant=_not_whole_number,
        )
    except HandoffInputError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError):
        _fail("invalid_json")


def template_handoff() -> dict[str, Any]:
    """Return a minimal editable placeholder contract, not a generated asset."""
    return {
        "schema": INPUT_SCHEMA,
        "assets": [{
            "id": "sprite",
            "source": {"kind": "undecided", "permission_confirmed": None},
            "sheet": None,
            "frames": [],
            "clips": [],
            "transitions": [],
        }],
    }


def _render_review_markdown(review: dict[str, Any]) -> str:
    summary = review["summary"]
    lines = [
        "# PixelForge animation metadata handoff", "",
        "Declared metadata only. No asset file, image, permission, game or device was inspected.",
        "",
        f"**Metadata status:** {review['status']}",
        (
            f"**Assets:** {summary['asset_count']} | **Frames:** {summary['frame_count']} | "
            f"**Animations:** {summary['clip_count']} | **Transitions:** {summary['transition_count']}"
        ),
        f"**Conflicts:** {summary['conflict_count']} | **Open decisions:** {summary['decision_count']}",
        "",
        "## Proposed assets and animation cycles", "",
        "A calculated cycle is the declared sequence length once, not a measured playback result.",
        "",
    ]
    for a in review["assets"]:
        sheet = a["sheet"]
        dims = "undecided" if sheet is None else f"{sheet['width']} x {sheet['height']} px"
        lines.extend([
            f"### `{a['id']}`", "",
            f"- Provenance: {a['provenance']} (declaration, not verification)",
            f"- Proposed sheet: {dims}; {a['frame_count']} frames, {a['transition_count']} transitions",
        ])
        if a["frames"]:
            lines.extend([
                "", "| Frame | Source rectangle (x,y,w,h) | Anchor (x,y) | Collision |",
                "| --- | --- | --- | --- |",
            ])
            for frame in a["frames"]:
                rect, anchor, collision = frame["rect"], frame["anchor"], frame["collision"]
                source = (
                    "undecided" if rect is None else
                    ", ".join(str(v) for v in _rect_signature(rect))
                )
                origin = "undecided" if anchor is None else f"{anchor['x']}, {anchor['y']}"
                hit = (
                    "undecided" if collision is None else "none" if collision["kind"] == "none"
                    else ", ".join(str(v) for v in _rect_signature(collision))
                )
                lines.append(f"| `{frame['id']}` | {source} | {origin} | {hit} |")
            lines.append("")
        for c in a["clips"]:
            duration = c["declared_cycle_duration"]
            if duration is None:
                timing = "undecided or mismatched"
            elif duration["denominator"] == 1:
                timing = f"{duration['numerator_ms']} ms"
            else:
                timing = f"{duration['numerator_ms']}/{duration['denominator']} ms"
            lines.append(
                f"- `{c['id']}`: {c['resolved_entries']}/{c['sequence_entries']} "
                f"sequence entries resolved; {c['playback'] or 'undecided'}; cycle: {timing}"
            )
            seq = " -> ".join(f"`{ref}`" for ref in c["sequence"]) or "undecided"
            lines.append(f"  - Sequence: {seq}")
            declared_timing = c["timing"]
            if declared_timing is None:
                timing_description = "undecided"
            elif declared_timing["kind"] == "fps":
                timing_description = f"{declared_timing['value']} fps"
            else:
                timing_description = ", ".join(str(x) for x in declared_timing["values"]) + " ms"
            lines.append(f"  - Declared timing: {timing_description}")
            lines.append(
                f"  - Completion: {c['completion'] or 'undecided'}; "
                f"restart: {c['restart'] or 'undecided'}; "
                f"interruption: {c['interruption'] or 'undecided'}"
            )
            lines.append(
                f"  - Anchors: {c['anchor_policy'] or 'undecided'}; "
                f"collision: {c['collision_policy'] or 'undecided'}"
            )
        for t in a["transitions"]:
            lines.append(f"- Transition `{t['from']}` -> `{t['to']}` on {t['trigger']}.")
        lines.append("")
    lines.extend(["## Open metadata work", ""])
    if not review["issues"]:
        lines.extend(["No metadata contradictions were reported. Acceptance remains untested.", ""])
    for issue in review["issues"]:
        parts = [f"asset {issue['asset']}"]
        for key, name in (
            ("frame", "frame"), ("clip", "animation"), ("transition", "transition"),
            ("reference", "sequence entry"), ("other_frame", "overlapping prior frame"),
        ):
            if key in issue:
                parts.append(f"{name} {issue[key]}")
        message = _ISSUES[issue["code"]][1]
        lines.append(f"- [ ] {issue['severity'].capitalize()} ({', '.join(parts)}): {message}")
    lines.extend([
        "",
        "## Acceptance not performed", "",
        "- [ ] Inspect source assets, provenance and actual permission.",
        "- [ ] Check atlas pixels, frame boundaries, transparent edges and palette.",
        "- [ ] Render frames and review anchors, collision, transitions and one-shot interrupts.",
        "- [ ] Verify playback at different render rates, held input and completion behavior.",
        "- [ ] Playtest and inspect the target device; record real measurements.",
        "",
    ])
    return "\n".join(lines)


def format_handoff_markdown(raw: object) -> str:
    """Render only validated source metadata through the fixed review model."""
    return _render_review_markdown(review_handoff(raw))


def _run(argv: list[str] | None = None) -> tuple[int, bool]:
    parser = argparse.ArgumentParser(
        prog="python -m pixelforge.animation_handoff",
        description="Review explicitly supplied animation metadata offline. No assets or model accessed.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stdin", action="store_true", help="Read explicit bounded UTF-8 JSON metadata.")
    group.add_argument("--template", action="store_true", help="Print an editable blank JSON contract.")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    if args.template and args.format != "json":
        parser.error("--template supports JSON only.")
    try:
        if args.template:
            payload = json.dumps(template_handoff(), indent=2, ensure_ascii=True) + "\n"
            status = 0
        else:
            stream = getattr(sys.stdin, "buffer", None)
            if stream is None:
                _fail("input_read_failed")
            raw = read_manifest(stream)
            review = review_handoff(raw)
            status = 0 if review["status"] == "consistent" else 1
            payload = (
                json.dumps(review, indent=2, ensure_ascii=True) + "\n"
                if args.format == "json" else _render_review_markdown(review)
            )
        try:
            if sys.stdout.write(payload) != len(payload):
                _fail("output_failed")
            sys.stdout.flush()
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
            _fail("output_failed")
        return status, False
    except HandoffInputError as err:
        sink_failed = err.code == "output_failed"
        try:
            sys.stderr.write(f"PixelForge animation handoff: {err}\n")
            sys.stderr.flush()
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
            sink_failed = True
        return 2, sink_failed


def main(argv: list[str] | None = None) -> int:
    """Callable entry point never terminates the embedding caller."""
    return _run(argv)[0]


def console_main() -> None:
    """Avoid an interpreter-shutdown retry after a failed buffered output write."""
    status, sink_failed = _run()
    if sink_failed:
        os._exit(status)
    raise SystemExit(status)


if __name__ == "__main__":
    console_main()

