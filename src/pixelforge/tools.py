"""Explicit tools exposed to the model."""

from __future__ import annotations

import html
import json
import math
import re
import shutil
import string
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Any

from pixelforge.verify import verify_project
from pixelforge.workspace import Workspace, WorkspaceError

# Match the runtime's outer call budget; direct registry callers need it too.
MAX_TOOL_ARGUMENT_BYTES = 64 * 1024
MAX_TOOL_ARGUMENT_DEPTH = 64

# These are shape-validation bounds, not replacements for the runtime's
# serialized per-result and aggregate byte budgets.
_MAX_RESULT_DEPTH = 64
_MAX_RESULT_NODES = 256 * 1024
_MAX_RESULT_TEXT_CHARS = 1024 * 1024
_MAX_RESULT_INTEGER_BITS = 16_384
_MAX_ERROR_BYTES = 4 * 1024
_INVALID_RESULT = "Tool operation returned an invalid result."
_TOOL_IO_ERROR = "Tool operation could not be completed safely."


class _ToolArgumentError(ValueError):
    """A fixed model-facing argument error, independent of untrusted input."""


class _ToolResultError(ValueError):
    """An unusable result must not be sent to the model as successful data."""


def _validate_result(result: Any) -> None:
    """Validate a bounded ordinary JSON result without serializing or reshaping it."""
    if type(result) is not dict:
        raise _ToolResultError(_INVALID_RESULT)

    nodes = 0
    text_chars = 0
    ancestors: set[int] = set()

    def use_text_chars(count: int) -> None:
        nonlocal text_chars
        text_chars += count
        if text_chars > _MAX_RESULT_TEXT_CHARS:
            raise _ToolResultError(_INVALID_RESULT)

    def visit(value: Any, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > _MAX_RESULT_NODES or depth > _MAX_RESULT_DEPTH:
            raise _ToolResultError(_INVALID_RESULT)
        kind = type(value)
        if kind is str:
            use_text_chars(len(value))
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                raise _ToolResultError(_INVALID_RESULT) from None
        elif kind is int:
            bits = value.bit_length()
            if bits > _MAX_RESULT_INTEGER_BITS:
                raise _ToolResultError(_INVALID_RESULT)
            # Bound total decimal conversion work too. The multiplier is a
            # conservative upper approximation of log10(2).
            use_text_chars((bits * 30103) // 100000 + 1 + (value < 0))
            try:
                str(value)
            except ValueError:
                # Python's configurable integer-to-decimal limit may be lower.
                raise _ToolResultError(_INVALID_RESULT) from None
        elif kind is float:
            if not math.isfinite(value):
                raise _ToolResultError(_INVALID_RESULT)
        elif value is None or kind is bool:
            return
        elif kind in (dict, list, tuple):
            identity = id(value)
            if identity in ancestors:
                raise _ToolResultError(_INVALID_RESULT)
            ancestors.add(identity)
            try:
                if kind is dict:
                    for key, item in value.items():
                        if type(key) is not str:
                            # JSON would coerce non-string keys, potentially
                            # creating duplicate member names.
                            raise _ToolResultError(_INVALID_RESULT)
                        visit(key, depth + 1)
                        visit(item, depth + 1)
                else:
                    for item in value:
                        visit(item, depth + 1)
            finally:
                ancestors.remove(identity)
        else:
            raise _ToolResultError(_INVALID_RESULT)

    visit(result, 1)


def _safe_handler_error(exc: Exception) -> str:
    """Preserve ordinary trusted guidance, but never emit unusable error text."""
    try:
        message = str(exc)
        if (
            message and len(message) <= _MAX_ERROR_BYTES
            and len(message.encode("utf-8")) <= _MAX_ERROR_BYTES
        ):
            return message
    except Exception:  # noqa: BLE001 -- custom exception rendering is an extension boundary.
        # Do not log unusable exception content into the model-facing channel.
        return _TOOL_IO_ERROR
    return _TOOL_IO_ERROR


def _unique_members(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _ToolArgumentError("Tool arguments contain duplicate JSON members.")
        result[key] = value
    return result


def _invalid_number(_value: str) -> Any:
    raise _ToolArgumentError("Tool arguments contain a non-finite JSON number.")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        _invalid_number(value)
    return number


def _validate_argument_tree(args: dict[str, Any]) -> None:
    # JSON escape sequences can decode to invalid Unicode scalar values even
    # when the original JSON text is valid UTF-8. Check both keys and values.
    pending: list[tuple[Any, int]] = [(args, 1)]
    while pending:
        value, depth = pending.pop()
        if depth > MAX_TOOL_ARGUMENT_DEPTH:
            raise _ToolArgumentError("Tool arguments exceed the JSON nesting limit.")
        if isinstance(value, dict):
            pending.extend((key, depth + 1) for key in value)
            pending.extend((item, depth + 1) for item in value.values())
        elif isinstance(value, list):
            pending.extend((item, depth + 1) for item in value)
        elif isinstance(value, str):
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                raise _ToolArgumentError("Tool arguments contain invalid Unicode text.") from None


def _decode_arguments(raw_arguments: str) -> dict[str, Any]:
    if not isinstance(raw_arguments, str):
        raise _ToolArgumentError("Tool arguments must be a JSON string.")
    # A code point requires at least one byte. Avoid allocating a second
    # unbounded copy before measuring any multibyte input.
    if len(raw_arguments) > MAX_TOOL_ARGUMENT_BYTES:
        raise _ToolArgumentError("Tool arguments exceed the 64 KiB limit.")
    try:
        if len(raw_arguments.encode("utf-8")) > MAX_TOOL_ARGUMENT_BYTES:
            raise _ToolArgumentError("Tool arguments exceed the 64 KiB limit.")
    except UnicodeEncodeError:
        raise _ToolArgumentError("Tool arguments must be valid UTF-8.") from None
    try:
        args = json.loads(
            raw_arguments or "{}",
            object_pairs_hook=_unique_members,
            parse_constant=_invalid_number,
            parse_float=_finite_float,
        )
    except _ToolArgumentError:
        raise
    except RecursionError:
        raise _ToolArgumentError("Tool arguments exceed the JSON nesting limit.") from None
    except (ValueError, TypeError, OverflowError):
        raise _ToolArgumentError("Tool arguments are not valid JSON.") from None
    if not isinstance(args, dict):
        raise _ToolArgumentError("Arguments must be a JSON object.")
    _validate_argument_tree(args)
    return args


def _matches_json_type(value: Any, declared: str) -> bool:
    if declared == "number":
        return type(value) in {int, float}
    json_types = {
        "string": str, "integer": int, "boolean": bool,
        "object": dict, "array": list, "null": type(None),
    }
    expected = json_types.get(declared)
    return expected is None or type(value) is expected


def _validate_declared_arguments(args: dict[str, Any], schema: dict[str, Any]) -> None:
    """Enforce the top-level contract used by the registered project tools."""
    properties = schema.get("properties", {})
    for key in schema.get("required", []):
        if key not in args:
            raise _ToolArgumentError(f"Missing required argument: {key}.")
    if schema.get("additionalProperties") is False and any(key not in properties for key in args):
        raise _ToolArgumentError("Tool arguments contain undeclared fields.")
    for key, value in args.items():
        property_schema = properties.get(key, {})
        if property_schema is False:
            raise _ToolArgumentError(f"{key} is not an allowed argument.")
        declared = property_schema.get("type") if isinstance(property_schema, dict) else None
        if isinstance(declared, str) and not _matches_json_type(value, declared):
            if declared == "string":
                raise _ToolArgumentError(f"{key} must be text.")
            raise _ToolArgumentError(f"{key} has the wrong argument type.")


def _valid_tool_name(name: Any) -> bool:
    if not isinstance(name, str) or not name or len(name) > 128:
        return False
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


@dataclass(frozen=True, slots=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[[dict[str, Any]], dict[str, Any]]

    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": deepcopy(self.parameters),
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Duplicate tool: {tool.name}")
        # A provider receives schemas as mutable JSON objects. Neither its
        # changes nor mutations of the caller's Tool may change admission.
        self._tools[tool.name] = replace(tool, parameters=deepcopy(tool.parameters))

    def schemas(self) -> list[dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    def trace_name(self, name: str) -> str:
        """Keep registered identifiers, never persist arbitrary model-supplied names."""
        return name if _valid_tool_name(name) and name in self._tools else "other_requests"

    def execute(self, name: str, raw_arguments: str) -> dict[str, Any]:
        if not _valid_tool_name(name):
            return {"ok": False, "error": "Tool name is invalid."}
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        try:
            args = _decode_arguments(raw_arguments)
            _validate_declared_arguments(args, tool.parameters)
        except _ToolArgumentError as exc:
            return {"ok": False, "error": str(exc)}
        try:
            result = tool.handler(args)
        except (OSError, UnicodeError):
            # Native failures can contain absolute filenames or malformed text.
            return {"ok": False, "error": _TOOL_IO_ERROR}
        except (ValueError, TypeError, WorkspaceError) as exc:
            return {"ok": False, "error": _safe_handler_error(exc)}
        try:
            _validate_result(result)
        except (_ToolResultError, RuntimeError):
            return {"ok": False, "error": _INVALID_RESULT}
        return {"ok": True, "result": result}


def required_string(args: dict[str, Any], key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string.")
    return value


def required_text(args: dict[str, Any], key: str) -> str:
    """Return text without imposing a non-empty constraint."""
    value = args.get(key)
    if not isinstance(value, str):
        raise TypeError(f"{key} must be text.")
    return value


def validate_phaser_directory(directory: str) -> None:
    """Validate the project basename, which also becomes the package name."""
    slug = re.sub(r"[^a-z0-9-]+", "-", directory.lower()).strip("-")
    if not slug or slug != directory:
        raise ValueError("directory must use lowercase letters, numbers, and hyphens.")


def normalize_phaser_title(name: str) -> str:
    """Check the display name without needing a workspace or creating files."""
    title = name.strip()
    if not title:
        raise ValueError("name must be a non-empty string.")
    if len(title) > 64 or any(ord(char) < 32 for char in title):
        raise ValueError("name must contain 1 to 64 printable characters.")
    return title


def create_phaser_game(workspace: Workspace, name: str, directory: str) -> dict[str, Any]:
    validate_phaser_directory(directory)
    slug = directory
    title = normalize_phaser_title(name)
    safe_title = html.escape(title, quote=True)
    # Keep the README heading literal in Markdown, not just safe in HTML.
    markdown_title = "".join(
        f"&#{ord(char)};" if char in string.punctuation else char for char in title
    )
    files = {
        "package.json": json.dumps({
            "name": slug,
            "version": "1.0.0",
            "private": True,
            "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
            "dependencies": {"phaser": "^3.90.0"},
            "devDependencies": {"vite": "^6.0.0"},
        }, indent=2) + "\n",
        "index.html": (
            "<!doctype html>\n<html lang=\"en\">\n<head>\n"
            "<meta charset=\"UTF-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\">\n"
            f"<title>{safe_title}</title>\n</head>\n<body>\n"
            f'<main id="stage" aria-label="{safe_title} game" aria-describedby="control-help">\n'
            f'<header><h1 id="game-title" dir="auto">{safe_title}</h1>\n'
            '<p id="control-help"><strong>Keyboard:</strong> <kbd>Left</kbd> / <kbd>Right</kbd> '
            'to move; <kbd>Up</kbd> or <kbd>Space</kbd> to jump. '
            '<strong>Touch:</strong> use the buttons below.</p>\n'
            '<p id="game-score" role="status" aria-atomic="true">'
            'Stars: <span id="score-value">0</span></p></header>\n'
            '<div id="game"></div>\n'
            '<div id="controls" role="group" aria-label="Game controls">\n'
            '  <div class="directions">\n'
            '    <button type="button" id="move-left">Left</button>\n'
            '    <button type="button" id="move-right">Right</button>\n'
            '  </div>\n'
            '  <button type="button" id="jump">Jump</button>\n'
            '</div>\n</main>\n'
            "<script type=\"module\" src=\"/src/main.js\"></script>\n</body>\n</html>\n"
        ),
        "src/main.js": """import Phaser from 'phaser';
import './style.css';

const JUMP_BUFFER_MS = 110;

class MainScene extends Phaser.Scene {
  constructor() { super('main'); this.score = 0; this.heldDirections = new Map(); }
  create() {
    const { width, height } = this.scale;
    this.physics.world.setBounds(0, 0, width, height);
    this.add.rectangle(width / 2, height / 2, width, height, 0x17243a);
    this.scoreValue = document.getElementById('score-value');
    this.scoreValue.textContent = String(this.score);
    this.platforms = this.physics.add.staticGroup();
    const ground = this.add.rectangle(width / 2, height - 24, width, 48, 0x456b58);
    // Mark the landing surface without changing its collision boundary.
    const edgeHeight = 6;
    this.add.rectangle(ground.x, ground.y - ground.height / 2 + edgeHeight / 2,
      ground.width, edgeHeight, 0xa6cdb1);
    this.physics.add.existing(ground, true);
    this.platforms.add(ground);
    this.player = this.add.rectangle(90, height - 90, 32, 42, 0x69c4ff);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.physics.add.collider(this.player, this.platforms);
    // A five-point silhouette identifies the collectible without relying on color.
    this.star = this.add.star(width * 0.68, height - 100, 5, 6.5, 13, 0xffd166);
    this.physics.add.existing(this.star, true);
    this.physics.add.overlap(this.player, this.star, () => {
      this.score += 1;
      this.scoreValue.textContent = String(this.score);
      // Spawn beyond the player's immediate reach, but no higher than a normal jump.
      const middle = width / 2;
      const [left, right] = this.player.x < middle ? [middle + 40, width - 40] : [40, middle - 40];
      this.star.setPosition(Phaser.Math.Between(left, right),
        Phaser.Math.Between(height - 140, height - 90));
      this.star.body.updateFromGameObject();
    });
    // Only capture keys the game uses; Down must still scroll a short page.
    this.keys = this.input.keyboard.addKeys({
      left: 'LEFT', right: 'RIGHT', up: 'UP', space: 'SPACE'
    });
    // Phaser Key's down event fires only on a new press, not OS repeats.
    this.lastKeyboardDirection = 0;
    this.keys.left.on('down', () => { this.lastKeyboardDirection = -1; });
    this.keys.right.on('down', () => { this.lastKeyboardDirection = 1; });
    const jumpOnPress = event => { if (!event.repeat) this.jump(); };
    this.input.keyboard.on('keydown-UP', jumpOnPress);
    this.input.keyboard.on('keydown-SPACE', jumpOnPress);
    this.virtualDirection = 0;
    this.jumpQueuedUntil = 0;
    const controls = new AbortController();
    this.bindControl('move-left', -1, controls.signal);
    this.bindControl('move-right', 1, controls.signal);
    this.bindControl('jump', 0, controls.signal);
    const resetControls = () => {
      this.heldDirections.clear();
      this.clearVirtualStep();
      this.jumpQueuedUntil = 0;
    };
    const resetHiddenInput = () => {
      // A page can become hidden without giving Phaser a blur event.
      resetControls();
      this.input.keyboard.resetKeys();
    };
    this.game.events.on('blur', resetControls);
    this.game.events.on('hidden', resetHiddenInput);
    this.events.once('shutdown', () => {
      controls.abort();
      this.game.events.off('blur', resetControls);
      this.game.events.off('hidden', resetHiddenInput);
      resetControls();
    });
  }
  bindControl(id, direction, signal) {
    const button = document.getElementById(id);
    const keyboardPrefix = 'key:' + id + ':';
    const keyId = event => keyboardPrefix + (event.code || event.key);
    const press = key => {
      if (!direction) { this.jump(); return; }
      // Most recent held direction wins; a jumping finger never changes it.
      this.heldDirections.delete(key);
      this.heldDirections.set(key, direction);
    };
    const listen = (event, handler) => button.addEventListener(event, handler, { signal });
    listen('pointerdown', event => {
      if (event.button !== 0) return;
      // Touch directions must not leave Space bound to movement on hybrid devices.
      if (direction && event.pointerType === 'touch') event.preventDefault();
      button.setPointerCapture(event.pointerId);
      press(event.pointerId);
    });
    const release = event => this.heldDirections.delete(event.pointerId);
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) listen(type, release);
    listen('pointermove', event => {
      if (!this.heldDirections.has(event.pointerId)) return;
      const { left, right, top, bottom } = button.getBoundingClientRect();
      if (event.clientX < left || event.clientX > right ||
          event.clientY < top || event.clientY > bottom) release(event);
    });
    listen('keydown', event => {
      if (event.key !== ' ' && event.key !== 'Enter') return;
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat) press(keyId(event));
    });
    listen('keyup', event => {
      if (event.key !== ' ' && event.key !== 'Enter') return;
      event.preventDefault();
      event.stopPropagation();
      this.heldDirections.delete(keyId(event));
    });
    listen('blur', () => {
      // Drop every keyboard press for this button without cancelling its pointers.
      for (const key of this.heldDirections.keys()) {
        if (typeof key === 'string' && key.startsWith(keyboardPrefix)) {
          this.heldDirections.delete(key);
        }
      }
    });
    // Assistive activation may be a click with no preceding press or release.
    // A touch click can have zero detail after its compatibility events were cancelled.
    listen('click', event => {
      if (event.detail !== 0 || event.pointerType === 'touch') return;
      if (!direction) { this.jump(); return; }
      this.clearVirtualStep();
      this.virtualDirection = direction;
      this.virtualStep = this.time.delayedCall(160, () => {
        this.virtualDirection = 0;
        this.virtualStep = null;
      });
    });
  }
  clearVirtualStep() {
    this.virtualStep?.remove();
    this.virtualStep = null;
    this.virtualDirection = 0;
  }
  grounded() {
    return this.player.body.blocked.down || this.player.body.touching.down;
  }
  jump() {
    if (this.grounded()) {
      this.jumpQueuedUntil = 0;
      this.player.body.setVelocityY(-420);
    } else {
      // Remember a new tap briefly so pressing just before landing still works.
      this.jumpQueuedUntil = this.time.now + JUMP_BUFFER_MS;
    }
  }
  update() {
    if (this.jumpQueuedUntil) {
      if (this.time.now > this.jumpQueuedUntil) this.jumpQueuedUntil = 0;
      else if (this.grounded()) this.jump();
    }
    const { left, right } = this.keys;
    let direction;
    if (left.isDown && right.isDown) direction = this.lastKeyboardDirection;
    else if (left.isDown) direction = -1;
    else if (right.isDown) direction = 1;
    else {
      direction = this.virtualDirection;
      for (const held of this.heldDirections.values()) direction = held;
    }
    this.player.body.setVelocityX(direction * 220);
  }
}
new Phaser.Game({
  type: Phaser.AUTO, parent: 'game', width: 800, height: 480,
  backgroundColor: '#17243a',
  // Touch controls are DOM buttons; swiping on the canvas can scroll the page.
  input: { activePointers: 2, touch: { capture: false } },
  physics: { default: 'arcade', arcade: { gravity: { y: 900 }, debug: false } },
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  scene: [MainScene]
});
""",
        "src/style.css": """* { box-sizing: border-box; }
html, body { margin: 0; width: 100%; min-height: 100%; background: #101827; }
body {
  min-height: 100vh; min-height: 100dvh; display: grid; place-items: center;
  padding: env(safe-area-inset-top) env(safe-area-inset-right)
    env(safe-area-inset-bottom) env(safe-area-inset-left);
}
#stage {
  display: grid; grid-template-rows: auto minmax(96px, 1fr) auto;
  width: min(100%, 960px); min-height: min-content;
  /* Let the page scroll rather than squeezing the canvas away at large text sizes. */
  height: min(calc(100vh - env(safe-area-inset-top) - env(safe-area-inset-bottom)),
    704px, calc(60vw + 128px));
  height: min(calc(100dvh - env(safe-area-inset-top) - env(safe-area-inset-bottom)),
    704px, calc(60vw + 128px));
}
#stage > header {
  display: grid; grid-template-columns: minmax(0, 1fr) auto;
  grid-template-areas: "title score" "help help";
  align-items: baseline;
}
@media (min-width: 760px) {
  #stage > header {
    grid-template-columns: minmax(0, 1fr) minmax(0, 2fr) auto;
    grid-template-areas: "title help score";
  }
}
#game-title {
  grid-area: title; margin: 0; padding: 8px; overflow-wrap: anywhere;
  color: #fff; font: 700 1.125rem/1.3 system-ui, sans-serif;
}
#control-help {
  grid-area: help; margin: 0; padding: 8px;
  color: #d8e5f6; font: 0.875rem/1.5 system-ui, sans-serif;
}
#control-help kbd { font: inherit; font-weight: 600; }
#game-score {
  grid-area: score; margin: 0; padding: 8px;
  color: #b9d7ff; font: 600 1rem/1.5 system-ui, sans-serif;
}
#game { min-width: 0; min-height: 0; }
canvas { display: block; max-width: 100%; max-height: 100%; }
/* Text enlargement can push Jump to another row instead of clipping it. */
#controls { display: flex; flex-wrap: wrap; gap: 8px; padding: 8px; }
.directions { display: flex; flex-wrap: wrap; gap: 8px; min-width: 0; }
#jump { margin-inline-start: auto; }
#controls button {
  min-width: 44px; min-height: 44px; max-width: 100%;
  padding: 0 12px; border: 1px solid #6682a7; overflow-wrap: anywhere;
  border-radius: 6px; background: #314b6b; color: #fff; font: inherit;
  touch-action: none; user-select: none; cursor: pointer;
}
#controls button:active { background: #49688e; }
#controls button:focus-visible { outline: 2px solid #ffd166; outline-offset: 2px; }
@media (forced-colors: active) {
  /* The browser can map both backgrounds to the same color. */
  #controls button:active { border-style: dashed; }
}
""",
        "README.md": (
            f"# {markdown_title}\n\nPhaser 3 starter generated by PixelForge.\n\n"
            "~~~bash\nnpm install\nnpm run dev\n~~~\n\n"
            "Use arrow keys and Space on desktop. Touch controls are available on mobile.\n"
            "A single assistive activation of Left or Right moves the player one short step.\n"
        ),
    }

    target = workspace.resolve(slug)
    if target.exists():
        raise WorkspaceError(f"Project directory already exists; refusing to overwrite: {slug}")
    target.mkdir()
    try:
        for path, content in files.items():
            workspace.write_text(f"{slug}/{path}", content)
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise

    written = [f"{slug}/{path}" for path in files]
    return {"project": slug, "files": written, "engine": "Phaser 3"}


def _list_model_files(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    directory = required_string(args, "directory") if "directory" in args else "."
    files, truncated = workspace.list_model_files(directory)
    if (
        type(files) is not list or type(truncated) is not bool
        or any(type(path) is not str for path in files)
    ):
        raise WorkspaceError("Project file listing is invalid.")
    for path in files:
        try:
            path.encode("utf-8")
        except UnicodeEncodeError:
            # POSIX names may contain undecodable bytes. Do not claim an empty
            # or partial listing, or forward the invalid name to the model.
            raise WorkspaceError(
                "Project listing contains a filename that is not valid UTF-8 text."
            ) from None
    result: dict[str, Any] = {"files": files}
    if truncated:
        result["truncated"] = True
    return result


def build_review_registry(workspace: Workspace) -> ToolRegistry:
    """Allow only the existing guarded listing and text-reading operations."""
    registry = ToolRegistry()
    registry.register(Tool(
        "list_project_files",
        "List up to 200 workspace-relative file paths, optionally within a directory. "
        "If truncated is true or the scan limit is reached, narrow the directory.",
        {"type": "object", "properties": {"directory": {"type": "string"}},
         "additionalProperties": False},
        lambda args: _list_model_files(workspace, args),
    ))
    registry.register(Tool(
        "read_text_file", "Read a UTF-8 text file in the current project.",
        {"type": "object", "properties": {"path": {"type": "string"}},
         "required": ["path"], "additionalProperties": False},
        lambda args: {"path": required_string(args, "path"),
                      "content": workspace.read_text(required_string(args, "path"))},
    ))
    return registry


def build_registry(workspace: Workspace) -> ToolRegistry:
    registry = build_review_registry(workspace)
    registry.register(Tool(
        "write_text_file", "Write a UTF-8 text file in the current project.",
        {"type": "object", "properties": {"path": {"type": "string"},
         "content": {"type": "string"}}, "required": ["path", "content"],
         "additionalProperties": False},
        lambda args: {"written": workspace.write_text(
            required_string(args, "path"), required_text(args, "content"))},
    ))
    registry.register(Tool(
        "verify_project",
        "Run bounded, read-only checks for a generated JavaScript/Phaser project.",
        {"type": "object", "properties": {}, "additionalProperties": False},
        lambda _args: verify_project(workspace.root).as_dict(),
    ))
    registry.register(Tool(
        "create_phaser_game", "Generate a playable Phaser 3 starter project.",
        {"type": "object", "properties": {"name": {"type": "string"},
         "directory": {"type": "string"}}, "required": ["name", "directory"],
         "additionalProperties": False},
        lambda args: create_phaser_game(
            workspace, required_string(args, "name"), required_string(args, "directory")),
    ))
    return registry
