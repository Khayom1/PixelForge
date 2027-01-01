"""Deterministic, offline planning drafts for 2D pixel-art game projects."""

from __future__ import annotations

import re
import unicodedata
from functools import partial
from typing import BinaryIO, NotRequired, TypedDict

from pixelforge.brief_i18n import BRIEF_LANGUAGES, brief_text
from pixelforge.runtime import MAX_PROMPT_BYTES, validate_user_prompt

_KIND_STEPS = {
    "new-game": ("core-loop", "scene-flow", "pixel-art"),
    "feature": ("mechanic", "compatibility", "pixel-art"),
    "fix": ("player-observation", "smallest-change", "pixel-art"),
    "undecided": ("work-scope", "player-goal", "constraints"),
}

BRIEF_KINDS = tuple(_KIND_STEPS)
BRIEF_CONTROLS = ("keyboard", "touch", "both", "undecided")
BRIEF_LAYOUTS = ("portrait", "landscape", "auto")
BRIEF_GENRES = ("platformer", "top-down", "puzzle")
BRIEF_ASSET_SOURCES = ("original", "authorized", "undecided")
_PROFILE_STEPS = {
    "sprite-animation": ("sprite-animation", "frames_check", "timing_check"),
    "tilemap": ("tilemap", "grid_check", "collision_check"),
    # Distinguish this from the generic new-game "scene-flow" decision.
    "scene-flow": ("scene-lifecycle", "transition_check", "state_check"),
    "input-accessibility": ("input-accessibility", "binding_check", "usability_check"),
    "camera-scaling": ("camera-scaling", "scale_check", "motion_check"),
}
BRIEF_PROFILES = tuple(_PROFILE_STEPS)

# One catalog-choice contract for both constructing and rendering a draft.
# A builder can omit choices; a stored draft must have kind and controls.
_CHOICE_RULES = {
    "kind": (BRIEF_KINDS, "Unknown brief kind."),
    "controls": (BRIEF_CONTROLS, "Unknown control choice."),
    "layout": (BRIEF_LAYOUTS, "Unknown layout."),
    "genre": (BRIEF_GENRES, "Unknown genre."),
    "asset_source": (BRIEF_ASSET_SOURCES, "Unknown asset source."),
    "profile": (BRIEF_PROFILES, "Unknown design profile."),
}


def _validate_choice(field: str, value: object) -> None:
    choices, message = _CHOICE_RULES[field]
    if not isinstance(value, str) or value not in choices:
        raise ValueError(message)


_NUMERIC_CHOICE_ERRORS = {
    "tile_size": "Tile size must be a whole number between 1 and 256 pixels.",
    "palette_size": "Palette size must be a whole number between 1 and 256 opaque colors.",
}


def _validate_numeric_choice(field: str, value: object) -> None:
    if type(value) is not int or not 1 <= value <= 256:
        raise ValueError(_NUMERIC_CHOICE_ERRORS[field])


def _validate_canvas_dimensions(value: object) -> None:
    if not isinstance(value, dict) or not all(
        type(value.get(axis)) is int and 1 <= value[axis] <= 4096
        for axis in ("width", "height")
    ):
        raise ValueError("Canvas size must contain width and height of 1-4096 logical pixels each.")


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
    asset_source: NotRequired[str]
    profile: NotRequired[str]
    design_steps: list[BriefStep]
    acceptance_checks: list[str]
    defaults: list[str]
    note: str


def read_brief_input(stream: BinaryIO) -> str:
    """Read only a caller-supplied stream, keeping the prompt byte limit before decoding."""
    data = bytearray()
    try:
        # Raw streams may return fewer bytes than requested without reaching
        # EOF. Keep reading to EOF or the one-byte overflow sentinel, so a
        # split UTF-8 character or a short initial read cannot truncate a brief.
        while len(data) <= MAX_PROMPT_BYTES:
            remaining = MAX_PROMPT_BYTES + 1 - len(data)
            try:
                chunk = stream.read(remaining)
            except (OSError, ValueError):
                # Closed streams can raise ValueError instead of OSError.
                raise OSError("Invalid binary stream read") from None
            if not isinstance(chunk, bytes):
                raise OSError("Invalid binary stream read")
            if len(chunk) > remaining:
                raise ValueError("Prompt input from stdin exceeds the 64 KiB limit.")
            if not chunk:
                break
            data.extend(chunk)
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
    match = (
        re.fullmatch(r"\s*([0-9]{1,4})\s*[xX×]\s*([0-9]{1,4})\s*", value)
        if isinstance(value, str) else None
    )
    if match is not None:
        width, height = int(match[1]), int(match[2])
        if 1 <= width <= 4096 and 1 <= height <= 4096:
            return {"width": width, "height": height}
    raise ValueError("Canvas size must be WIDTHxHEIGHT, with 1-4096 logical pixels per axis.")


def _validate_brief_prompt(prompt: str) -> None:
    validate_user_prompt(prompt)
    # Format controls alone cannot describe a request. Keep meaningful prompts
    # exactly as supplied, including shaping joiners and other format controls.
    if all(character.isspace() or unicodedata.category(character) == "Cf" for character in prompt):
        raise ValueError("Prompt cannot be empty.")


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
    asset_source: str | None = None,
    profile: str | None = None,
    language: str = "en",
) -> GameBrief:
    """Make an editable draft; the request is text, not code or inferred requirements."""
    _validate_brief_prompt(prompt)
    # CLI choices are already validated by argparse. Library callers need
    # the same bounded contract instead of catalog KeyError or implicit coercion.
    for field, value in (
        ("kind", kind), ("controls", controls), ("layout", layout), ("genre", genre),
        ("asset_source", asset_source), ("profile", profile),
    ):
        if value is not None:
            _validate_choice(field, value)
    if language not in BRIEF_LANGUAGES:
        raise ValueError("Unknown brief language.")
    for field, numeric_value in (("tile_size", tile_size), ("palette_size", palette_size)):
        if numeric_value is not None:
            _validate_numeric_choice(field, numeric_value)
    t = partial(brief_text, language)
    defaults = []
    if kind is None:
        kind = "feature"
        defaults.append(t("default.kind"))
    if controls is None:
        controls = "both"
        defaults.append(t("default.controls"))
    brief: GameBrief = {
        "draft": True,
        "request": prompt,
        "kind": kind,
        "controls": controls,
        "design_steps": [
            {"section": label, "decide": t(f"step.{kind}.{label}")} for label in _KIND_STEPS[kind]
        ],
        "acceptance_checks": [
            t(f"check.{kind}.first"), t(f"check.{kind}.second"), t(f"control.{controls}.check"),
        ],
        "defaults": defaults,
        "note": t("note"),
    }
    if controls == "undecided":
        brief["design_steps"].append(
            {"section": "input-choice", "decide": t("control.undecided.decide")},
        )

    def existing_only(decision: str) -> str:
        if kind == "undecided":
            return t("scope.existing_only") + " " + decision
        return decision

    if layout is not None:
        decision, check = t(f"layout.{layout}.decide"), t(f"layout.{layout}.check")
        brief["layout"] = layout
        brief["design_steps"].append({"section": "viewport", "decide": decision})
        brief["acceptance_checks"].append(check)
    if tile_size is not None:
        grid = f"{tile_size} x {tile_size}"
        brief["tile_size"] = tile_size
        if kind == "undecided":
            decision = t("tile.new", grid=grid) + " " + existing_only(t("tile.confirm_existing"))
        else:
            decision = t("tile.new" if kind == "new-game" else "tile.existing", grid=grid)
        brief["design_steps"].append({"section": "tile-grid", "decide": decision})
        brief["acceptance_checks"].append(t("tile.check", grid=grid))
    if genre is not None:
        decision, check = t(f"genre.{genre}.decide"), t(f"genre.{genre}.check")
        brief["genre"] = genre
        brief["design_steps"].append({"section": "genre", "decide": decision})
        brief["acceptance_checks"].append(check)
    if canvas_size is not None:
        dimensions = _parse_canvas_size(canvas_size)
        width, height = dimensions["width"], dimensions["height"]
        brief["canvas_size"] = dimensions
        decision = t("canvas.decide", width=width, height=height)
        if kind != "new-game":
            decision += " " + existing_only(t("canvas.existing"))
        if (layout == "portrait" and width > height) or (layout == "landscape" and height > width):
            decision += " " + t("canvas.aspect", layout=t(f"layout.{layout}.label").lower())
        if tile_size is not None:
            horizontal, vertical = width % tile_size, height % tile_size
            if horizontal or vertical:
                decision += " " + t(
                    "canvas.tile_remainder", horizontal=horizontal, vertical=vertical,
                    tile_size=tile_size,
                )
                if width < tile_size or height < tile_size:
                    decision += " " + t("canvas.small_tile")
                decision += " " + t("canvas.partial_question")
        brief["design_steps"].append({"section": "logical-canvas", "decide": decision})
        brief["acceptance_checks"].append(t("canvas.check", width=width, height=height))
    if palette_size is not None:
        brief["palette_size"] = palette_size
        decision = t("palette.decide", size=palette_size)
        if kind != "new-game":
            decision += " " + existing_only(t("palette.existing"))
        brief["design_steps"].append({"section": "palette-budget", "decide": decision})
        brief["acceptance_checks"].append(t("palette.check", size=palette_size))
    if asset_source is not None:
        brief["asset_source"] = asset_source
        decision = t(f"asset.{asset_source}.decide")
        if kind != "new-game":
            decision += " " + existing_only(t("asset.existing"))
        brief["design_steps"].append({"section": "asset-source", "decide": decision})
        brief["acceptance_checks"].append(t(f"asset.{asset_source}.check"))
    if profile is not None:
        brief["profile"] = profile
        prefix = f"profile.{profile}"
        decision = t(f"{prefix}.decide")
        if kind != "new-game":
            decision += " " + existing_only(t(f"{prefix}.existing"))
        section, *checks = _PROFILE_STEPS[profile]
        brief["design_steps"].append({"section": section, "decide": decision})
        brief["acceptance_checks"].extend(t(f"{prefix}.{check}") for check in checks)
    return brief



_DESIGN_SECTIONS = frozenset(
    section for sections in _KIND_STEPS.values() for section in sections
) | frozenset(
    steps[0] for steps in _PROFILE_STEPS.values()
) | frozenset({
    "input-choice", "viewport", "tile-grid", "genre", "logical-canvas",
    "palette-budget", "asset-source",
})


def _valid_brief_prose(value: object) -> bool:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _validate_edited_brief_structure(brief: GameBrief) -> None:
    if not _valid_brief_prose(brief.get("note")):
        raise ValueError("Brief note must be nonempty UTF-8 text.")
    steps = brief.get("design_steps")
    if not isinstance(steps, list) or not all(
        isinstance(item, dict) and isinstance(item.get("section"), str)
        and item["section"] in _DESIGN_SECTIONS and _valid_brief_prose(item.get("decide"))
        for item in steps
    ):
        raise ValueError("Brief design steps must be a list of valid section and decision objects.")
    for field, label in (("acceptance_checks", "acceptance checks"), ("defaults", "defaults")):
        values = brief.get(field)
        if not isinstance(values, list) or not all(_valid_brief_prose(value) for value in values):
            raise ValueError(f"Brief {label} must be a list of nonempty UTF-8 text.")


def _display_brief_text(value: str) -> str:
    # The JSON draft retains exact text. Markdown can be printed
    # directly to a terminal, so render nonprinting control characters as
    # visible Unicode escapes and treat paired CRLF as normal line endings.
    # Explicit bidirectional formatting controls can visually reorder even
    # fenced text. Show those controls as escapes without changing the actual
    # letters, combining marks or shaping joiners of right-to-left languages.
    return "".join(
        f"\\u{ord(character):04x}"
        if (ord(character) < 32 and character not in "\n\t")
        or 127 <= ord(character) <= 159
        or ord(character) in (0x061C, 0x200E, 0x200F)
        or 0x202A <= ord(character) <= 0x202E
        or 0x2066 <= ord(character) <= 0x2069
        else character
        for character in value.replace("\r\n", "\n")
    )


_ACCEPTANCE_TASK_LINE = re.compile(
    r"^[ \t]*(?:(?:[-+*]|[0-9]{1,9}[.)])[ \t]+|>[ \t]*)+(?=\[[ xX]\](?:[ \t]|$))"
)
_ACCEPTANCE_FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")


def _display_acceptance_check(value: str) -> str:
    # Keep one unchecked task per structured acceptance string. Escape
    # task-shaped prose prefixes, but not literal examples in code fences.
    lines = _display_brief_text(value).split("\n")
    fence = ""
    for index, line in enumerate(lines):
        marker = _ACCEPTANCE_FENCE.fullmatch(line)
        if fence:
            if (marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence)
                    and not marker[2].strip()):
                fence = ""
            continue
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
            continue
        match = _ACCEPTANCE_TASK_LINE.match(line)
        if match:
            prefix = re.sub(r"[>+*\-]|(?<=[0-9])[.)]", r"\\\g<0>", match[0])
            lines[index] = prefix + line[match.end():]
    return "\n".join(lines)


def format_brief_markdown(brief: GameBrief, *, language: str = "en") -> str:
    """Render the draft; fence the prompt as literal text instead of interpreting markup."""
    # Library callers receive the same fixed locale error as brief creation.
    if language not in BRIEF_LANGUAGES:
        raise ValueError("Unknown brief language.")
    # An editable draft may have been modified since build_game_brief.
    # Reapply the same text/UTF-8/size contract without changing the draft.
    if not isinstance(brief, dict) or brief.get("draft") is not True:
        raise ValueError("Brief must be a draft object.")
    _validate_brief_prompt(brief.get("request"))
    for field in _CHOICE_RULES:
        if field in ("kind", "controls") or field in brief:
            _validate_choice(field, brief.get(field))
    for field in _NUMERIC_CHOICE_ERRORS:
        if field in brief:
            _validate_numeric_choice(field, brief[field])
    if "canvas_size" in brief:
        _validate_canvas_dimensions(brief["canvas_size"])
    _validate_edited_brief_structure(brief)
    request = _display_brief_text(brief["request"])
    longest_run = max((len(run) for run in re.findall(r"`+", request)), default=0)
    fence = "`" * max(3, longest_run + 1)
    if not request.endswith("\n"):
        request += "\n"

    t = partial(brief_text, language)
    title = t(f"label.kind.{brief['kind']}")
    lines = [
        f"# {t('md.title')}",
        "",
        _display_brief_text(brief["note"]),
        "",
        f"- **{t('md.work_type')}:** {title}",
        f"- **{t('md.controls')}:** {t('label.controls.' + brief['controls'])}",
    ]
    if "genre" in brief:
        label = t(f"genre.{brief['genre']}.label")
        lines.append(f"- **{t('md.genre')}:** {label}")
    if "layout" in brief:
        label = t(f"layout.{brief['layout']}.label")
        lines.append(f"- **{t('md.layout')}:** {label}")
    if "tile_size" in brief:
        size = brief["tile_size"]
        lines.append(f"- **{t('md.tile_size')}:** {size} x {size} px")
    if "canvas_size" in brief:
        dimensions = brief["canvas_size"]
        lines.append(f"- **{t('md.logical_canvas')}:** {dimensions['width']} x {dimensions['height']} px")
    if "palette_size" in brief:
        value = t("md.palette_value", size=brief["palette_size"])
        lines.append(f"- **{t('md.palette_budget')}:** {value}")
    if "asset_source" in brief:
        label = t(f"asset.{brief['asset_source']}.label")
        lines.append(f"- **{t('md.asset_source')}:** {label}")
    if "profile" in brief:
        label = t(f"profile.{brief['profile']}.label")
        lines.append(f"- **{t('md.profile')}:** {label}")
    lines.extend([
        "",
        f"## {t('md.request')}",
        "",
        f"{fence}text\n{request}{fence}",
        "",
        f"## {t('md.design')}",
        "",
    ])
    for item in brief["design_steps"]:
        label = t(f"section.{item['section']}")
        lines.append(f"- **{label}:** {_display_brief_text(item['decide'])}")
    lines.extend(["", f"## {t('md.acceptance')}", ""])
    lines.extend(f"- [ ] {_display_acceptance_check(check)}" for check in brief["acceptance_checks"])
    if brief["defaults"]:
        lines.extend(["", f"## {t('md.defaults')}", ""])
        lines.extend(f"- {_display_brief_text(description)}" for description in brief["defaults"])
    return "\n".join(lines)
