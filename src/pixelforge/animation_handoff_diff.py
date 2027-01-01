"""Compare two explicitly supplied animation handoff metadata contracts.

Uses the strict planning-only reviewer; never compares image bytes or games,
infers renames, contacts providers, or treats declared durations as measured
runtime performance.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from collections import Counter
from typing import Any

from pixelforge.animation_handoff import (
    HandoffInputError,
    read_manifest,
    review_handoff,
)

INPUT_SCHEMA = "pixelforge.animation-handoff-diff-input.v1"
OUTPUT_SCHEMA = "pixelforge.animation-handoff-diff.v1"
_STATES = ("unchanged", "changed", "added", "removed", "ambiguous")
_ASSET_STATES = (*_STATES, "alignment_limited")
_EDGE_STATES = ("unchanged", "count_changed", "added", "removed")
_CAVEATS = [
    "declared_metadata_only",
    "matching_exact_identifiers_not_verified_identity",
    "added_removed_not_inferred_renames",
    "duplicate_identifiers_not_aligned",
    "issue_counts_not_same_problem_identity",
    "declared_cycle_direction_not_runtime_performance",
    "assets_permission_rendering_gameplay_device_not_checked",
]


def _group(items: list[dict[str, Any]]) -> dict[str, list[tuple[int, dict[str, Any]]]]:
    groups: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for number, item in enumerate(items, 1):
        groups.setdefault(item["id"], []).append((number, item))
    return groups


def _union(first: dict[Any, Any], second: dict[Any, Any]) -> list[Any]:
    # The source order is meaningful for review; additions follow after the
    # before order. No lexical resort or fuzzy matching of user identifiers.
    return list(dict.fromkeys([*first, *second]))


def _order(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> str:
    a = [item["id"] for item in before]
    b = [item["id"] for item in after]
    if len(set(a)) != len(a) or len(set(b)) != len(b):
        return "not_comparable"
    shared = set(a) & set(b)
    if len(shared) < 2:
        return "not_applicable"
    return (
        "same_relative_order" if [k for k in a if k in shared] == [k for k in b if k in shared]
        else "changed_relative_order"
    )


def _positions(items: list[tuple[int, dict[str, Any]]]) -> list[int]:
    return [n for n, _ in items]


def _single(items: list[tuple[int, dict[str, Any]]]) -> dict[str, Any] | None:
    return items[0][1] if len(items) == 1 else None


def _state(left: list[Any], right: list[Any], changed: bool = False) -> str:
    if len(left) > 1 or len(right) > 1:
        return "ambiguous"
    if not left:
        return "added"
    if not right:
        return "removed"
    return "changed" if changed else "unchanged"


def _counts(records: list[dict[str, Any]], states: tuple[str, ...]) -> dict[str, int]:
    count = Counter(r["state"] for r in records)
    return {state: count[state] for state in states}


def _usable_duration(clip: dict[str, Any] | None) -> dict[str, int] | None:
    # Declared cycle time is useful only if all entries are resolved.
    if clip is None or not clip["sequence_entries"] or (
        clip["resolved_entries"] != clip["sequence_entries"]
    ):
        return None
    value = clip["declared_cycle_duration"]
    return None if value is None else dict(value)


def _duration_relation(first: dict[str, int] | None, second: dict[str, int] | None) -> str:
    if first is None or second is None:
        return "not_comparable"
    left = first["numerator_ms"] * second["denominator"]
    right = second["numerator_ms"] * first["denominator"]
    return "same" if left == right else "longer" if right > left else "shorter"


def _changed_values(
    old: dict[str, Any] | None, new: dict[str, Any] | None, fields: list[str] | None,
) -> dict[str, Any] | None:
    if fields is None or old is None or new is None:
        return None
    return {
        name: {"before": copy.deepcopy(old[name]), "after": copy.deepcopy(new[name])}
        for name in fields
    }


def _added_removed(
    old: dict[str, Any] | None, new: dict[str, Any] | None, state: str,
) -> dict[str, Any] | None:
    # An unpaired unique ID is not a guessed rename. Preserve its declared
    # metadata for the artist, but no paired-field changes are asserted.
    if state == "removed":
        return {"before": copy.deepcopy(old), "after": None}
    if state == "added":
        return {"before": None, "after": copy.deepcopy(new)}
    return None


def _frames(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> list[dict[str, Any]]:
    a, b = _group(before), _group(after)
    result = []
    for ident in _union(a, b):
        left, right = a.get(ident, []), b.get(ident, [])
        x, y = _single(left), _single(right)
        fields: list[str] | None = None
        if x is not None and y is not None:
            fields = [field for field in ("rect", "anchor", "collision") if x[field] != y[field]]
        state = _state(left, right, bool(fields))
        result.append({
            "id": ident, "before_positions": _positions(left), "after_positions": _positions(right),
            "state": state, "changed_fields": fields, "changed_values": _changed_values(x, y, fields),
            "unpaired_metadata": _added_removed(x, y, state),
        })
    return result


def _clips(
    before: list[dict[str, Any]], after: list[dict[str, Any]],
    before_summary: list[dict[str, Any]], after_summary: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    a, b = _group(before), _group(after)
    sa, sb = _group(before_summary), _group(after_summary)
    result = []
    for ident in _union(a, b):
        left, right = a.get(ident, []), b.get(ident, [])
        x, y = _single(left), _single(right)
        fields: list[str] | None = None
        state = _state(left, right)
        old_duration = new_duration = None
        if state != "ambiguous":
            xs, ys = _single(sa.get(ident, [])), _single(sb.get(ident, []))
            old_duration, new_duration = _usable_duration(xs), _usable_duration(ys)
        if x is not None and y is not None:
            fields = [field for field in (
                "frames", "timing", "playback", "completion", "anchor_policy", "collision_policy",
                "restart", "interruption",
            ) if x[field] != y[field]]
            state = _state(left, right, bool(fields))
        result.append({
            "id": ident, "before_positions": _positions(left), "after_positions": _positions(right),
            "state": state, "changed_fields": fields, "changed_values": _changed_values(x, y, fields),
            "unpaired_metadata": _added_removed(x, y, state),
            "declared_cycle_before": old_duration, "declared_cycle_after": new_duration,
            "declared_cycle_change": _duration_relation(old_duration, new_duration),
        })
    return result


def _edges(
    before: list[dict[str, Any]], after: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    def key(t: dict[str, Any]) -> tuple[str, str, str]:
        return t["from"], t["to"], t["trigger"]

    a = Counter(map(key, before))
    b = Counter(map(key, after))
    result = []
    for edge in _union(dict(a), dict(b)):
        left, right = a[edge], b[edge]
        state = "added" if not left else "removed" if not right else (
            "unchanged" if left == right else "count_changed"
        )
        result.append({
            "from": edge[0], "to": edge[1], "trigger": edge[2],
            "before_count": left, "after_count": right, "state": state,
        })
    return result


def _uncompared(left: list[tuple[int, dict[str, Any]]],
                right: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
    # Duplicate asset IDs do not identify a common entity. Preserve aggregate
    # counts and ordinal ambiguity, but never match nested frames by guess.
    return {
        key: {
            "before": sum(len(a[field]) for _, a in left),
            "after": sum(len(a[field]) for _, a in right),
        }
        for key, field in (("frames", "frames"), ("clips", "clips"), ("transitions", "transitions"))
    }


def _asset_diff(
    before_assets: list[dict[str, Any]], after_assets: list[dict[str, Any]],
    before_summaries: list[dict[str, Any]], after_summaries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    a, b = _group(before_assets), _group(after_assets)
    sa, sb = _group(before_summaries), _group(after_summaries)
    result = []
    for ident in _union(a, b):
        left, right = a.get(ident, []), b.get(ident, [])
        x, y = _single(left), _single(right)
        ambiguous = len(left) > 1 or len(right) > 1
        base = {
            "id": ident, "before_positions": _positions(left), "after_positions": _positions(right),
        }
        if ambiguous:
            result.append({
                **base, "state": "ambiguous", "changed_fields": None, "changed_values": None,
                "unpaired_metadata": None,
                "child_comparison": "unavailable_duplicate_asset_id",
                "uncompared_children": _uncompared(left, right),
                "frame_order": "not_comparable", "clip_order": "not_comparable",
                "frames": [], "clips": [], "transitions": [],
            })
            continue
        old, new = x or {}, y or {}
        frames = _frames(old.get("frames", []), new.get("frames", []))
        xs, ys = _single(sa.get(ident, [])), _single(sb.get(ident, []))
        clips = _clips(
            old.get("clips", []), new.get("clips", []),
            xs["clips"] if xs else [], ys["clips"] if ys else [],
        )
        transitions = _edges(old.get("transitions", []), new.get("transitions", []))
        frame_order = _order(old.get("frames", []), new.get("frames", []))
        clip_order = _order(old.get("clips", []), new.get("clips", []))
        fields: list[str] | None = None
        if x is not None and y is not None:
            fields = [field for field in ("source", "sheet") if x[field] != y[field]]
        child_ambiguous = any(r["state"] == "ambiguous" for r in [*frames, *clips])
        changed = (
            bool(fields) or frame_order == "changed_relative_order" or clip_order == "changed_relative_order"
            or any(r["state"] in ("changed", "added", "removed", "count_changed")
                   for r in [*frames, *clips, *transitions])
        )
        state = _state(left, right, changed)
        if state == "unchanged" and child_ambiguous:
            state = "alignment_limited"
        result.append({
            **base, "state": state, "changed_fields": fields,
            "changed_values": _changed_values(x, y, fields),
            "unpaired_metadata": _added_removed(
                {k: old[k] for k in ("source", "sheet")} if x is not None else None,
                {k: new[k] for k in ("source", "sheet")} if y is not None else None,
                state,
            ),
            "child_comparison": "metadata_alignment_limited" if child_ambiguous else "metadata_aligned",
            "uncompared_children": None,
            "frame_order": frame_order, "clip_order": clip_order,
            "frames": frames, "clips": clips, "transitions": transitions,
        })
    return result


def _issue_delta(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    # Only counts of issue classifications are comparable across arbitrary
    # source revisions. A matching count is not the same defect identity, and
    # a reduced count is not proof that a project was fixed.
    a = Counter((i["code"], i["severity"]) for i in before["issues"])
    b = Counter((i["code"], i["severity"]) for i in after["issues"])
    return [{
        "code": code, "severity": severity, "before": a[(code, severity)],
        "after": b[(code, severity)],
        "count_change": "same" if a[(code, severity)] == b[(code, severity)]
        else "more" if b[(code, severity)] > a[(code, severity)] else "fewer",
    } for code, severity in sorted(set(a) | set(b))]


def compare_handoffs(before: object, after: object) -> dict[str, Any]:
    """Validate both inputs first, then compare only declared unique identities."""
    old_review, new_review = review_handoff(before), review_handoff(after)
    # Shape validators guarantee these are dictionaries of bounded lists.
    old, new = before["assets"], after["assets"]
    assets = _asset_diff(old, new, old_review["assets"], new_review["assets"])
    frames = [r for a in assets for r in a["frames"]]
    clips = [r for a in assets for r in a["clips"]]
    edges = [r for a in assets for r in a["transitions"]]
    limits = any(a["state"] == "ambiguous" for a in assets) or any(
        r["state"] == "ambiguous" for r in [*frames, *clips]
    )
    return {
        "schema": OUTPUT_SCHEMA,
        "comparison_status": "alignment_limited" if limits else "compared",
        "before_status": old_review["status"], "after_status": new_review["status"],
        "before_summary": dict(old_review["summary"]), "after_summary": dict(new_review["summary"]),
        "asset_order": _order(old, new),
        "counts": {
            "assets": _counts(assets, _ASSET_STATES), "frames": _counts(frames, _STATES),
            "clips": _counts(clips, _STATES), "transitions": _counts(edges, _EDGE_STATES),
        },
        "uncompared_children": {
            kind: {side: sum(a["uncompared_children"][kind][side] for a in assets
                            if a["uncompared_children"] is not None)
                   for side in ("before", "after")}
            for kind in ("frames", "clips", "transitions")
        },
        "assets": assets,
        "issue_counts": _issue_delta(old_review, new_review),
        "caveats": list(_CAVEATS),
        "acceptance": {
            "asset_files": "not_read", "permission": "not_verified", "rendering": "not_run",
            "gameplay": "not_run", "device": "not_run",
        },
    }


def _show_value(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _duration_text(value: dict[str, int] | None) -> str:
    if value is None:
        return "unavailable"
    if value["denominator"] == 1:
        return f"{value['numerator_ms']} ms"
    return f"{value['numerator_ms']}/{value['denominator']} ms"


def _value_lines(record: dict[str, Any], indent: str = "  ") -> list[str]:
    lines: list[str] = []
    values = record.get("changed_values")
    if values:
        for name, pair in values.items():
            lines.append(
                f"{indent}- {name}: `{_show_value(pair['before'])}` -> `{_show_value(pair['after'])}`"
            )
    unpaired = record.get("unpaired_metadata")
    if unpaired:
        side = "before" if unpaired["before"] is not None else "after"
        lines.append(f"{indent}- {side} metadata: `{_show_value(unpaired[side])}`")
    return lines


def _render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# PixelForge animation handoff revision", "",
        "Declared metadata comparison only. No asset file, permission, actual animation or game tested.",
        "",
        f"**Comparison:** {result['comparison_status']}",
        f"**Before:** {result['before_status']} | **After:** {result['after_status']}",
        f"**Asset review order:** {result['asset_order']}", "",
        "| Metadata | Added | Removed | Changed | Ambiguous / limited | Unchanged |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for k, counts in result["counts"].items():
        changed = counts.get("changed", counts.get("count_changed", 0))
        lines.append(
            f"| {k} | {counts['added']} | {counts['removed']} | {changed} | "
            f"{counts.get('ambiguous', 0)+counts.get('alignment_limited', 0)} | {counts['unchanged']} |"
        )
    lines.extend(["", "## Identified metadata changes", ""])
    if all(a["state"] == "unchanged" for a in result["assets"]):
        lines.append("No matched asset metadata changes; see relative asset order above.")
    for a in result["assets"]:
        if a["state"] == "unchanged":
            continue
        lines.append(f"### `{a['id']}` - {a['state']}")
        if a["child_comparison"] == "unavailable_duplicate_asset_id":
            lines.append("- Duplicate asset identifier: nested identities were not matched.")
            for name, counts in a["uncompared_children"].items():
                lines.append(f"  - {name}: {counts['before']} before / {counts['after']} after (uncompared)")
        else:
            if a["child_comparison"] == "metadata_alignment_limited":
                lines.append("- Duplicate child identifiers limit alignment; known changes are listed separately.")
            if a["changed_fields"]:
                lines.append("- Asset fields: " + ", ".join(a["changed_fields"]))
            lines.extend(_value_lines(a))
            if a["frame_order"] == "changed_relative_order":
                lines.append("- Shared frame review order changed.")
            if a["clip_order"] == "changed_relative_order":
                lines.append("- Shared animation review order changed.")
            for name in ("frames", "clips"):
                for r in a[name]:
                    if r["state"] == "unchanged":
                        continue
                    detail = ", ".join(r["changed_fields"] or [])
                    note = f" ({detail})" if detail else ""
                    timing = (
                        f"; declared cycle: {r['declared_cycle_change']}" if name == "clips" else ""
                    )
                    lines.append(f"- {name}: `{r['id']}` {r['state']}{note}{timing}")
                    lines.extend(_value_lines(r))
                    if name == "clips":
                        lines.append(
                            f"  - Nominal cycle: {_duration_text(r['declared_cycle_before'])}"
                            f" -> {_duration_text(r['declared_cycle_after'])}"
                        )
            for t in a["transitions"]:
                if t["state"] != "unchanged":
                    lines.append(
                        f"- Edge `{t['from']}` -> `{t['to']}` on {t['trigger']}: "
                        f"{t['state']} ({t['before_count']} -> {t['after_count']})"
                    )
        lines.append("")
    lines.extend(["## Issue-count changes", "",
                  "Counts describe categories only. Fewer findings do not prove the same problem was fixed.", ""])
    if not result["issue_counts"]:
        lines.append("Neither source contract reports open metadata issues.")
    for i in result["issue_counts"]:
        lines.append(
            f"- `{i['code']}` ({i['severity']}): {i['before']} -> {i['after']} ({i['count_change']})"
        )
    lines.extend([
        "", "## Acceptance still not performed", "",
        "- [ ] Inspect actual changed asset files and permission.",
        "- [ ] Render and compare actual sprite visuals, animation and collision.",
        "- [ ] Test transitions, playback and target-device gameplay.",
        "",
    ])
    return "\n".join(lines)


def format_diff_markdown(before: object, after: object) -> str:
    return _render_markdown(compare_handoffs(before, after))


def _run(argv: list[str] | None = None) -> tuple[int, bool]:
    parser = argparse.ArgumentParser(
        prog="python -m pixelforge.animation_handoff_diff",
        description="Compare two explicit offline animation metadata contracts. No assets or model accessed.",
    )
    parser.add_argument("--stdin", action="store_true", required=True,
                        help="Read one pair JSON object from explicit stdin (128 KiB total).")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    try:
        stream = getattr(sys.stdin, "buffer", None)
        if stream is None:
            raise HandoffInputError("input_read_failed")
        raw = read_manifest(stream)
        if (
            type(raw) is not dict or set(raw) != {"schema", "before", "after"}
            or raw["schema"] != INPUT_SCHEMA
        ):
            raise HandoffInputError("schema_mismatch")
        result = compare_handoffs(raw["before"], raw["after"])
        payload = (
            json.dumps(result, indent=2, ensure_ascii=True) + "\n"
            if args.format == "json" else _render_markdown(result)
        )
        try:
            if sys.stdout.write(payload) != len(payload):
                raise HandoffInputError("output_failed")
            sys.stdout.flush()
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
            raise HandoffInputError("output_failed") from None
        return (0 if result["after_status"] == "consistent"
                and result["comparison_status"] == "compared" else 1), False
    except HandoffInputError as err:
        sink_failed = err.code == "output_failed"
        try:
            sys.stderr.write(f"PixelForge animation handoff diff: {err}\n")
            sys.stderr.flush()
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
            sink_failed = True
        return 2, sink_failed


def main(argv: list[str] | None = None) -> int:
    return _run(argv)[0]


def console_main() -> None:
    status, sink_failed = _run()
    if sink_failed:
        os._exit(status)
    raise SystemExit(status)


if __name__ == "__main__":
    console_main()

