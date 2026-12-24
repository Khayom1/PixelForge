"""Deterministic, offline planning drafts for 2D pixel-art game projects."""

from __future__ import annotations

import re
from typing import BinaryIO, NotRequired, TypedDict

from pixelforge.runtime import MAX_PROMPT_BYTES

_KIND_STEPS = {
    "new-game": {
        "core-loop": "Pick one repeated player action, its goal, and immediate feedback.",
        "scene-flow": "Define how the player starts, wins or loses, and restarts the playable slice.",
        "pixel-art": "Propose a sprite or tile scale, a small palette, and original or local assets.",
    },
    "feature": {
        "mechanic": "Define the input, game-state change, player feedback, and edge cases.",
        "compatibility": "Name the existing scene, core loop, and controls the feature must preserve.",
        "pixel-art": "Keep the existing sprite scale and palette. List any new local assets needed.",
    },
    "fix": {
        "player-observation": "State what the player does, what happens, and what should happen.",
        "smallest-change": "Identify the single in-game rule, scene or feedback channel to correct.",
        "pixel-art": "Preserve existing assets and visual scale unless the reported defect needs a fix.",
    },
}
_KIND_CHECKS = {
    "new-game": (
        "Complete one start-to-outcome loop and see the intended score or game feedback.",
        "Restart from the outcome and verify that the new run starts with its initial state.",
    ),
    "feature": (
        "Trigger the feature and observe its planned state change and feedback.",
        "Repeat the relevant existing play sequence and verify that it still works.",
    ),
    "fix": (
        "Repeat the original in-game scenario and observe the expected game state.",
        "Check a neighboring normal action to confirm that its behavior still works.",
    ),
}
_CONTROL_CHECKS = {
    "keyboard": "Play the relevant sequence using the keyboard and check that input releases cleanly.",
    "touch": "Play the relevant sequence on a short touch viewport; controls must remain reachable.",
    "both": "Play the same sequence with keyboard and touch; each control mode must reach the outcome.",
}

BRIEF_KINDS = tuple(_KIND_STEPS)
BRIEF_CONTROLS = tuple(_CONTROL_CHECKS)

_VIEWPORTS = {
    "portrait": (
        "Portrait",
        "Keep the play area, HUD, and primary controls visible in a narrow portrait viewport.",
        "Complete the relevant play sequence in portrait without clipped game or control elements.",
    ),
    "landscape": (
        "Landscape",
        "Fit the play area and HUD into a short landscape viewport, leaving room for controls.",
        "Complete the relevant play sequence in landscape without clipped game or control elements.",
    ),
    "auto": (
        "Auto (portrait and landscape)",
        "Plan both orientations and keep the current game state if the viewport rotates.",
        "Switch between portrait and landscape mid-play; game state and usable controls must persist.",
    ),
}
BRIEF_LAYOUTS = tuple(_VIEWPORTS)

_GENRE_GUIDANCE = {
    "platformer": (
        "Platformer",
        (
            "Propose traversal and landing rules for the requested slice, if relevant; "
            "do not add jumping unless it belongs to the request."
        ),
        "Check traversal and landing where those mechanics are in scope; preserve unrelated controls.",
    ),
    "top-down": (
        "Top-down",
        (
            "Propose movement axes, map boundaries, and interaction feedback for the requested slice, "
            "if relevant."
        ),
        "For movement or interaction in scope, try an allowed route and check the declared boundaries.",
    ),
    "puzzle": (
        "Puzzle",
        (
            "Propose valid actions, state changes, and solve feedback for the requested rules, "
            "if relevant."
        ),
        (
            "If puzzle rules are in scope, try a valid action and check state and feedback; "
            "test reset only when specified."
        ),
    ),
}
BRIEF_GENRES = tuple(_GENRE_GUIDANCE)


class BriefStep(TypedDict):
    section: str
    decide: str


class CanvasSize(TypedDict):
    width: int
    height: int


class GameBrief(TypedDict):
    draft: bool
    request: str
    kind: str
    controls: str
    layout: NotRequired[str]
    tile_size: NotRequired[int]
    genre: NotRequired[str]
    canvas_size: NotRequired[CanvasSize]
    palette_size: NotRequired[int]
    design_steps: list[BriefStep]
    acceptance_checks: list[str]
    defaults: list[str]
    note: str


def read_brief_input(stream: BinaryIO) -> str:
    """Read only a caller-supplied stream, keeping the prompt byte limit before decoding."""
    try:
        data = stream.read(MAX_PROMPT_BYTES + 1)
    except OSError:
        raise ValueError("Could not read prompt input from stdin.") from None
    if len(data) > MAX_PROMPT_BYTES:
        raise ValueError("Prompt input from stdin exceeds the 64 KiB limit.")
    try:
        # Editors can write a UTF-8 byte order mark. It is a stream encoding
        # marker, not part of the request. Do not strip markers within the text.
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Prompt input from stdin must be UTF-8 text.") from None


def _parse_canvas_size(value: str) -> CanvasSize:
    match = re.fullmatch(r"\s*([0-9]{1,4})\s*[xX×]\s*([0-9]{1,4})\s*", value)
    if match is not None:
        width, height = int(match[1]), int(match[2])
        if 1 <= width <= 4096 and 1 <= height <= 4096:
            return {"width": width, "height": height}
    raise ValueError("Canvas size must be WIDTHxHEIGHT, with 1-4096 logical pixels per axis.")


def build_game_brief(
    prompt: str,
    *,
    kind: str | None = None,
    controls: str | None = None,
    layout: str | None = None,
    tile_size: int | None = None,
    genre: str | None = None,
    canvas_size: str | None = None,
    palette_size: int | None = None,
) -> GameBrief:
    """Make an editable draft; the request is text, not code or inferred requirements."""
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if "\x00" in prompt:
        raise ValueError("Prompt contains NUL characters. Save the source as UTF-8 plain text.")
    if len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise ValueError("Prompt exceeds the 64 KiB limit.")
    if tile_size is not None and not 1 <= tile_size <= 256:
        raise ValueError("Tile size must be a whole number between 1 and 256 pixels.")
    if palette_size is not None and not 1 <= palette_size <= 256:
        raise ValueError("Palette size must be a whole number between 1 and 256 opaque colors.")
    defaults = []
    if kind is None:
        kind = "feature"
        defaults.append("Feature-sized change; choose new-game for a full starter or fix for a bug.")
    if controls is None:
        controls = "both"
        defaults.append("Keyboard and touch; set --controls if only one input mode is in scope.")
    brief: GameBrief = {
        "draft": True,
        "request": prompt,
        "kind": kind,
        "controls": controls,
        "design_steps": [
            {"section": label, "decide": detail} for label, detail in _KIND_STEPS[kind].items()
        ],
        "acceptance_checks": [*_KIND_CHECKS[kind], _CONTROL_CHECKS[controls]],
        "defaults": defaults,
        "note": "Offline draft to edit before asking the agent. No model or project files were used.",
    }
    if layout is not None:
        _, decision, check = _VIEWPORTS[layout]
        brief["layout"] = layout
        brief["design_steps"].append({"section": "viewport", "decide": decision})
        brief["acceptance_checks"].append(check)
    if tile_size is not None:
        grid = f"{tile_size} x {tile_size}"
        brief["tile_size"] = tile_size
        decision = (
            f"Use a {grid} px tile grid; choose sprite sizes independently."
            if kind == "new-game"
            else f"Use a {grid} px grid for affected tile assets; confirm the existing grid "
            "before changing it, and preserve unrelated sprite dimensions."
        )
        brief["design_steps"].append({"section": "tile-grid", "decide": decision})
        brief["acceptance_checks"].append(
            f"Check affected tile assets against the {grid} px grid: "
            "tile edges align without gaps at the intended display scale."
        )
    if genre is not None:
        _, decision, check = _GENRE_GUIDANCE[genre]
        brief["genre"] = genre
        brief["design_steps"].append({"section": "genre", "decide": decision})
        brief["acceptance_checks"].append(check)
    if canvas_size is not None:
        dimensions = _parse_canvas_size(canvas_size)
        width, height = dimensions["width"], dimensions["height"]
        brief["canvas_size"] = dimensions
        decision = (
            f"Propose a {width} x {height} logical-pixel canvas, not a device resolution. "
            "Plan crisp pixel-art scaling with nearest-neighbor sampling where appropriate."
        )
        if kind != "new-game":
            decision += " Confirm the existing canvas before changing it."
        if (layout == "portrait" and width > height) or (layout == "landscape" and height > width):
            decision += (
                f" Review the aspect mismatch with the selected {layout} layout; decide how to fit "
                "it before implementation rather than silently changing either preference."
            )
        if tile_size is not None:
            horizontal, vertical = width % tile_size, height % tile_size
            if horizontal or vertical:
                decision += (
                    f" Review tile-grid framing: {horizontal} px horizontal and "
                    f"{vertical} px vertical remainder on the chosen {tile_size} px grid."
                )
                if width < tile_size or height < tile_size:
                    decision += " The canvas is smaller than one tile on at least one axis."
                decision += " Are partial edge tiles intentional, or is full-tile framing required?"
        brief["design_steps"].append({"section": "logical-canvas", "decide": decision})
        brief["acceptance_checks"].append(
            f"At the proposed {width} x {height} logical pixels, check readable HUD and crisp, "
            "aligned pixel-art scaling while preserving the intended aspect ratio."
        )
    if palette_size is not None:
        brief["palette_size"] = palette_size
        decision = (
            f"Propose a palette budget of up to {palette_size} opaque colors for the requested "
            "pixel-art assets, treating transparency separately."
        )
        if kind != "new-game":
            decision += " Confirm the existing palette first and preserve unrelated artwork."
        brief["design_steps"].append({"section": "palette-budget", "decide": decision})
        brief["acceptance_checks"].append(
            f"Review the relevant source artwork for at most {palette_size} distinct opaque colors "
            "and readable contrast; exclude transparency and display-scaling artifacts from the count."
        )
    return brief



def format_brief_markdown(brief: GameBrief) -> str:
    """Render the draft; fence the prompt as literal text instead of interpreting markup."""
    request = brief["request"]
    longest_run = max((len(run) for run in re.findall(r"`+", request)), default=0)
    fence = "`" * max(3, longest_run + 1)
    if not request.endswith("\n"):
        request += "\n"

    title = brief["kind"].replace("-", " ").capitalize()
    lines = [
        "# PixelForge game-development brief",
        "",
        brief["note"],
        "",
        f"- **Work type:** {title}",
        f"- **Controls:** {brief['controls'].capitalize()}",
    ]
    if "genre" in brief:
        label, _, _ = _GENRE_GUIDANCE[brief["genre"]]
        lines.append(f"- **Genre:** {label}")
    if "layout" in brief:
        label, _, _ = _VIEWPORTS[brief["layout"]]
        lines.append(f"- **Layout:** {label}")
    if "tile_size" in brief:
        size = brief["tile_size"]
        lines.append(f"- **Tile size:** {size} x {size} px")
    if "canvas_size" in brief:
        dimensions = brief["canvas_size"]
        lines.append(f"- **Logical canvas:** {dimensions['width']} x {dimensions['height']} px")
    if "palette_size" in brief:
        lines.append(f"- **Palette budget:** Up to {brief['palette_size']} opaque colors")
    lines.extend([
        "",
        "## Request",
        "",
        f"{fence}text\n{request}{fence}",
        "",
        "## Design decisions",
        "",
    ])
    for item in brief["design_steps"]:
        label = item["section"].replace("-", " ").capitalize()
        lines.append(f"- **{label}:** {item['decide']}")
    lines.extend(["", "## Acceptance checklist", ""])
    lines.extend(f"- [ ] {check}" for check in brief["acceptance_checks"])
    if brief["defaults"]:
        lines.extend(["", "## Defaults to review", ""])
        lines.extend(f"- {description}" for description in brief["defaults"])
    return "\n".join(lines)
