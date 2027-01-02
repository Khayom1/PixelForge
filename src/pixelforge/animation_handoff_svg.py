"""Static artist schematic from validated, explicitly supplied metadata.

The SVG contains no image pixels, external links, scripts or executed game
behavior. It draws proposed rectangles and nominal timing only.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from typing import Any

from pixelforge.animation_handoff import HandoffInputError, read_manifest, review_handoff

_WIDTH = 760
_MARGIN = 24
_CARD = _WIDTH - 2 * _MARGIN
FRAMES_PER_PAGE = 16
CLIPS_PER_PAGE = 4
TRANSITIONS_PER_PAGE = 12
ISSUES_PER_PAGE = 10
MAX_HEIGHT = 3200
MAX_SVG_BYTES = 1024 * 1024

_COLORS = {
    "light": {
        "background": "#F3F6FA", "panel": "#FFFFFF", "text": "#17263A",
        "muted": "#425A70", "line": "#C4D2DE", "grid": "#DCE5EC",
        "board": "#EDF4F7", "accent": "#146B62", "accent_fill": "#B9E8DD",
        "second": "#315F99", "second_fill": "#D7E5F7",
        "conflict": "#9C2935", "conflict_fill": "#F8DFE2",
        "decision": "#815000", "decision_fill": "#FFF1CA",
    },
    "dark": {
        "background": "#0D1828", "panel": "#17293B", "text": "#EDF5FC",
        "muted": "#B1C5D6", "line": "#526A80", "grid": "#365064",
        "board": "#203749", "accent": "#A3F0D9", "accent_fill": "#29584E",
        "second": "#B2D2FF", "second_fill": "#2B4869",
        "conflict": "#FFC2C8", "conflict_fill": "#623640",
        "decision": "#FFE0A0", "decision_fill": "#5A4728",
    },
}
_ERRORS = {
    "asset_required": "Select one asset identifier when the handoff declares multiple assets.",
    "asset_unavailable": "The selected asset identifier is not uniquely available.",
    "page_invalid": "Choose a positive schematic page within the available page count.",
    "theme_invalid": "Choose the light or dark schematic theme.",
    "schematic_limit": "The schematic exceeds the bounded output limits.",
}


class SchematicError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(_ERRORS[code])


@dataclass(frozen=True)
class Schematic:
    svg: str
    asset_id: str
    page: int
    page_count: int
    metadata_status: str


def _num(value: float) -> str:
    if not math.isfinite(value):
        raise SchematicError("schematic_limit")
    if isinstance(value, int):
        return str(value)
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _tag(parent: ET.Element, kind: str, **attrs: object) -> ET.Element:
    values = {k.replace("_", "-"): _num(v) if type(v) in (int, float) else str(v)
              for k, v in attrs.items()}
    return ET.SubElement(parent, kind, values)


def _title(parent: ET.Element, label: str) -> None:
    ET.SubElement(parent, "title").text = label



def _slices(items: list[Any], page: int, size: int) -> tuple[int, list[Any]]:
    start = (page-1)*size
    return start, items[start:start+size]


def _range_label(start: int, rows: list[Any], count: int) -> str:
    return f"{start+1}-{start+len(rows)} of {count}" if rows else f"0 shown of {count}"


def _rect_label(rect: dict[str, int] | None) -> str:
    if rect is None:
        return "undecided"
    return ", ".join(str(rect[k]) for k in ("x", "y", "width", "height"))


def _anchor_label(anchor: dict[str, int] | None) -> str:
    return "undecided" if anchor is None else f"{anchor['x']}, {anchor['y']}"


def _collision_label(collision: dict[str, Any] | None) -> str:
    if collision is None:
        return "undecided"
    return "none" if collision["kind"] == "none" else _rect_label(collision)


def _duration_label(clip: dict[str, Any]) -> str:
    if not clip["sequence_entries"] or clip["resolved_entries"] != clip["sequence_entries"]:
        return "unavailable (unresolved sequence)"
    value = clip["declared_cycle_duration"]
    if value is None:
        return "undecided or mismatched"
    if value["denominator"] == 1:
        return f"{value['numerator_ms']} ms"
    return f"{value['numerator_ms']}/{value['denominator']} ms"


class _Drawing:
    def __init__(self, height: int, theme: str, title: str, description: str) -> None:
        self.c = _COLORS[theme]
        self.root = ET.Element("svg", {
            "xmlns": "http://www.w3.org/2000/svg",
            "viewBox": f"0 0 {_WIDTH} {height}",
            "width": str(_WIDTH), "height": str(height),
            "role": "img", "aria-labelledby": "diagram-title diagram-desc",
        })
        ET.SubElement(self.root, "title", {"id": "diagram-title"}).text = title
        ET.SubElement(self.root, "desc", {"id": "diagram-desc"}).text = description
        self.rect(self.root, 0, 0, _WIDTH, height, self.c["background"])

    def rect(self, parent, x, y, w, h, fill, *, stroke=None, radius=0, **attrs):
        extra = dict(attrs)
        if stroke is not None:
            extra["stroke"] = stroke
        if radius:
            extra["rx"] = radius
        return _tag(parent, "rect", x=x, y=y, width=w, height=h, fill=fill, **extra)

    def line(self, parent, x1, y1, x2, y2, color, width=1, **attrs):
        return _tag(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2,
                    stroke=color, stroke_width=width, **attrs)

    def text(self, parent, x, y, value, size=14, color=None, weight=400, **attrs):
        item = _tag(
            parent, "text", x=x, y=y, fill=color or self.c["text"], font_size=size,
            font_family="system-ui, sans-serif", font_weight=weight, **attrs,
        )
        item.text = str(value)
        return item

    def card(self, y: int, height: int, heading: str, caption: str) -> ET.Element:
        group = _tag(self.root, "g", role="group", aria_label=heading)
        _title(group, heading)
        self.rect(group, _MARGIN, y, _CARD, height, self.c["panel"], stroke=self.c["line"], radius=12)
        self.text(group, _MARGIN+18, y+28, heading, 18, weight=700)
        self.text(group, _MARGIN+18, y+47, caption, 13, self.c["muted"])
        return group

    def empty(self, group: ET.Element, y: int, label: str) -> None:
        self.text(group, _MARGIN+18, y+78, label, 14, self.c["muted"])


def _atlas(
    d: _Drawing, y: int, asset: dict[str, Any],
    frame_start: int, current: list[dict[str, Any]],
) -> None:
    c = d.c
    group = d.card(y, 350, "Declared source sheet", "Schematic guide grid and rectangles only; no source pixels displayed.")
    sheet = asset["sheet"]
    bx, by, bw, bh = 46, y+76, 668, 232
    d.rect(group, bx, by, bw, bh, c["board"], stroke=c["line"], radius=8)
    if sheet is None:
        d.text(group, bx+14, by+44, "Sheet dimensions undecided.", 17, weight=650)
        d.text(group, bx+14, by+67, "No positioned atlas drawing is inferred.", 14, c["muted"])
        return
    width, height = sheet["width"], sheet["height"]
    scale = min((bw-16)/width, (bh-16)/height)
    sw, sh = width*scale, height*scale
    left, top = bx+(bw-sw)/2, by+(bh-sh)/2
    defs = _tag(group, "defs")
    clip = _tag(defs, "clipPath", id="diagram-sheet-clip")
    d.rect(clip, left, top, sw, sh, "white")
    d.rect(group, left, top, sw, sh, c["panel"], stroke=c["line"], data_sheet="declared")
    for i in range(1, 8):
        d.line(group, left+sw*i/8, top, left+sw*i/8, top+sh, c["grid"], .6)
        d.line(group, left, top+sh*i/8, left+sw, top+sh*i/8, c["grid"], .6)
    board = _tag(group, "g", clip_path="url(#diagram-sheet-clip)", data_layer="atlas")
    shown = set(range(frame_start+1, frame_start+len(current)+1))
    for number, frame in enumerate(asset["frames"], 1):
        rect = frame["rect"]
        if rect is None:
            continue
        outside = rect["x"]+rect["width"] > width or rect["y"]+rect["height"] > height
        active = number in shown
        color = c["conflict"] if outside else c["accent"] if active else c["second"]
        tint = c["conflict_fill"] if outside else c["accent_fill"] if active else c["second_fill"]
        g = _tag(board, "g", role="group", data_frame_ordinal=number,
                 data_frame_status="outside_declared_sheet" if outside else "declared")
        _title(g, f"F{number:03} {frame['id']}; declared rect {_rect_label(rect)}; "
                  f"anchor {_anchor_label(frame['anchor'])}; collision {_collision_label(frame['collision'])}."
                  + (" Outline clipped to sheet." if outside else ""))
        # Clip numerically as well as using SVG clipPath: even pathological
        # declared bounds never allocate enormous off-canvas vector shapes.
        visible_w = min(rect["width"], width-rect["x"])
        visible_h = min(rect["height"], height-rect["y"])
        if visible_w <= 0 or visible_h <= 0:
            g.set("data-drawn", "outside_not_visible")
            continue
        x, z = left+rect["x"]*scale, top+rect["y"]*scale
        w, h = visible_w*scale, visible_h*scale
        g.set("data-drawn", "clipped" if outside else "declared")
        a = d.rect(g, x, z, w, h, tint, stroke=color, stroke_width=1 if active else .7,
                   fill_opacity=.52 if active else .15, data_rect="source")
        if outside:
            a.set("stroke-dasharray", "5 3")
        if active and min(w, h) >= 12:
            anchor = frame["anchor"]
            if anchor is not None and anchor["x"] <= visible_w and anchor["y"] <= visible_h:
                _tag(g, "circle", cx=x+anchor["x"]*scale, cy=z+anchor["y"]*scale, r=3.8,
                     fill=c["decision"], stroke=c["panel"], stroke_width=.5, data_marker="anchor")
            collision = frame["collision"]
            if collision is not None and collision["kind"] == "box":
                cx, cy = rect["x"]+collision["x"], rect["y"]+collision["y"]
                cw, ch = min(collision["width"], width-cx), min(collision["height"], height-cy)
                if cw > 0 and ch > 0:
                    d.rect(g, left+cx*scale, top+cy*scale, cw*scale, ch*scale, "none",
                           stroke=c["decision"], stroke_width=.9, stroke_dasharray="3 2",
                           data_marker="collision")
        if active and w >= 38 and h >= 20:
            d.text(g, x+4, z+13, f"F{number:03}", 11, color, 700)
    d.text(group, bx+2, y+329, f"{width} x {height} declared px. All known rectangles shown; current detail page highlighted.", 12, c["muted"])
    d.text(group, bx+2, y+343, "Dot = anchor; dashed box = collision; clipped outline = sheet bound conflict.", 11, c["muted"])


def _frame_rows(d: _Drawing, y: int, height: int, asset: dict[str, Any],
                start: int, rows: list[dict[str, Any]]) -> None:
    c = d.c
    group = d.card(y, height, "Frame metadata", _range_label(start, rows, asset["frame_count"]))
    if not rows:
        d.empty(group, y, "No frame details on this page.")
    for i, frame in enumerate(rows, start+1):
        row = y+64+(i-start-1)*46
        if i % 2:
            d.rect(group, _MARGIN+12, row-3, _CARD-24, 42, c["board"], radius=5)
        g = _tag(group, "g", role="group", data_detail_frame=i)
        _title(g, f"Frame {frame['id']}; {_rect_label(frame['rect'])}.")
        d.text(g, _MARGIN+19, row+11, f"F{i:03}  {frame['id']}", 14, weight=650)
        d.text(g, _MARGIN+19, row+29,
               f"Rect {_rect_label(frame['rect'])} | Anchor {_anchor_label(frame['anchor'])} | "
               f"Collision {_collision_label(frame['collision'])}", 12, c["muted"])


def _timeline(
    d: _Drawing, group: ET.Element, y: int, clip: dict[str, Any],
    ordinal: int, frame_numbers: dict[str, int], duplicates: set[str],
) -> None:
    c = d.c
    g = _tag(group, "g", role="group", data_clip_ordinal=ordinal)
    _title(g, f"Animation {clip['id']}: proposed sequence and declared timing, not playback.")
    d.text(g, _MARGIN+18, y+14, f"C{ordinal:03}  {clip['id']}", 15, weight=700)
    d.text(g, _MARGIN+18, y+33,
           f"{clip['playback'] or 'playback undecided'} | {clip['resolved_entries']}/{clip['sequence_entries']} "
           f"entries resolved | nominal cycle {_duration_label(clip)}", 13, c["muted"])
    seq, timing = clip["sequence"], clip["timing"]
    if not seq:
        d.text(g, _MARGIN+18, y+62, "Sequence undecided.", 14, c["muted"])
        return
    proportion = timing is not None and (
        timing["kind"] == "fps" or len(timing["values"]) == len(seq)
    )
    if proportion and timing["kind"] == "durations_ms":
        weights = timing["values"]
        note = "Declared duration-proportional sequence."
    else:
        weights = [1] * len(seq)
        note = (
            f"Declared {timing['value']} FPS; equal frame-time segments."
            if proportion else "Sequence order only; equal visual blocks do not imply equal time."
        )
    total, cumulative = sum(weights), 0
    px, pw, py = _MARGIN+18, _CARD-36, y+45
    for i, (ref, weight) in enumerate(zip(seq, weights, strict=True), 1):
        x, w = px+pw*cumulative/total, pw*weight/total
        cumulative += weight
        known = ref in frame_numbers and ref not in duplicates
        fill = c["accent_fill"] if known and i % 2 else c["second_fill"] if known else c["conflict_fill"]
        color = c["accent"] if known else c["conflict"]
        rect = d.rect(g, x, py, w, 26, fill, stroke=color if w >= 1 else None,
                      stroke_width=.6, data_entry=i, data_resolution="resolved" if known else "unresolved")
        dur = (
            f"{weight} declared ms" if proportion and timing["kind"] == "durations_ms"
            else f"declared {timing['value']} FPS" if proportion else "timing undecided"
        )
        _title(rect, f"Sequence entry {i}: {ref}; {dur}; {'resolved' if known else 'unresolved'}.")
        if w >= 37:
            label = f"F{frame_numbers[ref]:03}" if known else "?"
            d.text(g, x+w/2, py+17, label, 11, color, 650, text_anchor="middle")
    mode = "duration" if proportion else "order_only"
    g.set("data-timing-mode", mode)
    d.text(g, px, y+86, note, 12, c["muted"])
    shown = [f"F{frame_numbers[r]:03}" if r in frame_numbers and r not in duplicates else "?" for r in seq[:10]]
    suffix = f" ... +{len(seq)-10} entries" if len(seq)>10 else ""
    d.text(g, px, y+103, "Order: " + " > ".join(shown) + suffix, 12, c["muted"])
    d.text(g, px, y+119, "All sequence segments are drawn; tiny time segments may need zoom.", 11, c["muted"])


def _clip_rows(d: _Drawing, y: int, height: int, asset: dict[str, Any],
               start: int, rows: list[dict[str, Any]]) -> None:
    group = d.card(y, height, "Animation timing", _range_label(start, rows, asset["clip_count"]))
    if not rows:
        d.empty(group, y, "No animation details on this page.")
    counts = Counter(f["id"] for f in asset["frames"])
    duplicates = {key for key, n in counts.items() if n > 1}
    frame_numbers = {f["id"]: i for i, f in enumerate(asset["frames"],1) if counts[f["id"]] == 1}
    for i, clip in enumerate(rows, start+1):
        row = y+60+(i-start-1)*132
        _timeline(d, group, row, clip, i, frame_numbers, duplicates)


def _transition_rows(d: _Drawing, y: int, height: int, asset: dict[str, Any],
                     start: int, rows: list[dict[str, Any]]) -> None:
    group = d.card(y, height, "Declared transition edges",
                   _range_label(start, rows, asset["transition_count"]))
    if not rows:
        d.empty(group, y, "No declared transition details on this page.")
    c = d.c
    for i, t in enumerate(rows, start+1):
        row = y+63+(i-start-1)*42
        g = _tag(group, "g", role="group", data_transition=i)
        _title(g, f"Transition {t['from']} to {t['to']} on {t['trigger']}.")
        d.text(g, _MARGIN+18, row+11, f"T{i:03}  From: {t['from']}", 13, weight=600)
        d.text(g, _MARGIN+18, row+28, f"  To: {t['to']} | trigger: {t['trigger']}", 12, c["muted"])


def _issue_rows(d: _Drawing, y: int, height: int, all_issues: list[dict[str, Any]],
                start: int, rows: list[dict[str, Any]]) -> None:
    group = d.card(y, height, "Unresolved metadata items", _range_label(start, rows, len(all_issues)))
    if not rows:
        label = "No open issues recorded for this asset." if not all_issues else "No issue details on this page."
        d.empty(group, y, label)
    c = d.c
    for i, issue in enumerate(rows, start+1):
        row = y+65+(i-start-1)*34
        color = c["conflict"] if issue["severity"] == "conflict" else c["decision"]
        position = ", ".join(f"{k.replace('_',' ')} {issue[k]}" for k in (
            "frame", "clip", "transition", "reference", "other_frame"
        ) if k in issue) or "asset level"
        g = _tag(group, "g", role="group", data_issue=i)
        _title(g, f"{issue['severity']} {issue['code']}; {position}")
        d.text(g, _MARGIN+18, row+9, f"{issue['severity'].upper()}  {issue['code'].replace('_',' ')}", 13, color, 650)
        d.text(g, _MARGIN+18, row+24, position, 12, c["muted"])


def _select(assets: list[dict[str, Any]], asset_id: str | None) -> tuple[int, dict[str, Any]]:
    if asset_id is None:
        if len(assets) != 1:
            raise SchematicError("asset_required")
        return 1, assets[0]
    matches = [(i, a) for i, a in enumerate(assets,1) if a["id"] == asset_id]
    if len(matches) != 1:
        raise SchematicError("asset_unavailable")
    return matches[0]


def build_schematic(
    raw: object, *, asset_id: str | None = None, page: int = 1, theme: str = "light",
) -> Schematic:
    if type(theme) is not str or theme not in _COLORS:
        raise SchematicError("theme_invalid")
    if type(page) is not int or page < 1:
        raise SchematicError("page_invalid")
    review = review_handoff(raw)
    ordinal, asset = _select(review["assets"], asset_id)
    issues = [i for i in review["issues"] if i["asset"] == ordinal]
    limits = (
        (asset["frames"], FRAMES_PER_PAGE), (asset["clips"], CLIPS_PER_PAGE),
        (asset["transitions"], TRANSITIONS_PER_PAGE), (issues, ISSUES_PER_PAGE),
    )
    page_count = max(1, *(math.ceil(len(items)/size) for items,size in limits))
    if page > page_count:
        raise SchematicError("page_invalid")
    (fs, frames), (cs, clips), (ts, transitions), (ins, issue_rows) = [
        _slices(items, page, size) for items,size in limits
    ]
    atlas_h = 350
    frame_h = 58+46*max(1,len(frames))
    clip_h = 58+132*max(1,len(clips))
    edge_h = 58+42*max(1,len(transitions))
    issue_h = 58+34*max(1,len(issue_rows))
    header = 169
    footer = 104
    height = header + atlas_h + frame_h + clip_h + edge_h + issue_h + footer + 5*14
    if height > MAX_HEIGHT:
        raise SchematicError("schematic_limit")
    description = (
        f"PixelForge artist metadata schematic for {asset['id']}, page {page} of {page_count}. "
        "Proposed sheet rectangles, sequence and declared timing, transition and issue details. "
        "No actual image, sprite pixels, game behavior, permission, or device was inspected."
    )
    d = _Drawing(height, theme, "PixelForge animation metadata schematic", description)
    c = d.c
    d.text(d.root, _MARGIN, 32, "PIXELFORGE  /  ARTIST HANDOFF", 13, c["accent"], 750)
    d.text(d.root, _MARGIN, 63, "Animation schematic", 30, weight=730)
    d.text(d.root, _MARGIN, 86, f"Asset: {asset['id']}    |    Page {page} of {page_count}", 16, c["muted"])
    status = review["status"]
    tone = c["conflict"] if status=="inconsistent" else c["decision"] if status=="needs_decisions" else c["accent"]
    fill = c["conflict_fill"] if status=="inconsistent" else c["decision_fill"] if status=="needs_decisions" else c["accent_fill"]
    d.rect(d.root, _MARGIN, 99, _CARD, 43, fill, radius=7)
    d.text(d.root, _MARGIN+12, 116, "METADATA ONLY  |  " + status.upper().replace("_"," "), 14, tone, 700)
    d.text(d.root, _MARGIN+12, 133, "Whole plan status; selected asset issues: "+str(len(issues))+". No sprite pixels inspected.", 12, tone)
    d.text(d.root, _MARGIN, 157,
           f"{asset['frame_count']} frames  |  {asset['clip_count']} clips  |  {asset['transition_count']} edges  |  {asset['provenance']} (declared)",
           13, c["muted"])
    y=header
    _atlas(d,y,asset,fs,frames); y+=atlas_h+14
    _frame_rows(d,y,frame_h,asset,fs,frames); y+=frame_h+14
    _clip_rows(d,y,clip_h,asset,cs,clips); y+=clip_h+14
    _transition_rows(d,y,edge_h,asset,ts,transitions); y+=edge_h+14
    _issue_rows(d,y,issue_h,issues,ins,issue_rows); y+=issue_h+14
    d.text(d.root,_MARGIN,y+19,"Physical assets, permission, pixels, playback and device performance: not checked.",13,c["text"],650)
    d.text(d.root,_MARGIN,y+40,"Read the full local JSON/Markdown handoff for exact metadata and unrun acceptance checks.",12,c["muted"])
    d.text(d.root,_MARGIN,y+59,"No actual sprite image or game scene is represented by these rectangles.",12,c["muted"])
    d.text(d.root,_WIDTH-_MARGIN,y+79,f"Page {page} / {page_count}",12,c["muted"],text_anchor="end")
    svg = '<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(d.root,encoding="unicode")+"\n"
    if len(svg.encode("utf-8")) > MAX_SVG_BYTES:
        raise SchematicError("schematic_limit")
    return Schematic(svg, asset["id"], page, page_count, status)


def render_schematic(raw: object,*,asset_id: str | None=None,page: int=1,theme: str="light") -> str:
    return build_schematic(raw,asset_id=asset_id,page=page,theme=theme).svg


def _page_argument(value: str) -> int:
    if not value.isascii() or not value.isdigit() or len(value)>5 or int(value)<1:
        raise argparse.ArgumentTypeError("Choose a positive schematic page number.")
    return int(value)


def _theme_argument(value: str) -> str:
    if value not in _COLORS:
        raise argparse.ArgumentTypeError("Choose the light or dark schematic theme.")
    return value


def _run(argv: list[str] | None=None) -> tuple[int,bool]:
    parser=argparse.ArgumentParser(
        prog="python -m pixelforge.animation_handoff_svg",
        description="Export a static declared metadata schematic, not a sprite or game preview.",
    )
    parser.add_argument("--stdin",action="store_true",required=True,
                        help="Read one explicit bounded animation handoff JSON contract.")
    parser.add_argument("--asset",help="Exact declared asset ID; required when multiple assets exist.")
    parser.add_argument("--page",type=_page_argument,default=1,help="One schematic page (default 1).")
    parser.add_argument("--theme",type=_theme_argument,default="light",metavar="{light,dark}")
    args=parser.parse_args(argv)
    try:
        stream=getattr(sys.stdin,"buffer",None)
        if stream is None:
            raise HandoffInputError("input_read_failed")
        answer=build_schematic(read_manifest(stream),asset_id=args.asset,page=args.page,theme=args.theme)
        try:
            if sys.stdout.write(answer.svg)!=len(answer.svg):
                raise HandoffInputError("output_failed")
            sys.stdout.flush()
        except (OSError,ValueError,RuntimeError,TypeError,AttributeError):
            raise HandoffInputError("output_failed") from None
        return (0 if answer.metadata_status=="consistent" else 1),False
    except (HandoffInputError,SchematicError) as e:
        sink_failed=e.code=="output_failed"
        try:
            sys.stderr.write(f"PixelForge animation schematic: {e}\n")
            sys.stderr.flush()
        except (OSError,ValueError,RuntimeError,TypeError,AttributeError):
            sink_failed=True
        return 2,sink_failed


def main(argv: list[str] | None=None) -> int:
    return _run(argv)[0]


def console_main() -> None:
    status,sink_failed=_run()
    if sink_failed:
        os._exit(status)
    raise SystemExit(status)


if __name__ == "__main__":
    console_main()

