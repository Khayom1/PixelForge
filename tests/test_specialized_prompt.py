"""Check the system/user messages actually serialized by the `ask` entry point."""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge.cli import main
from pixelforge.prompts import SYSTEM_PROMPT
from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES


@pytest.mark.parametrize(
    ("pitch", "unchanged"),
    [
        (
            (
                "Plan hit timing in my existing two-key pixel rhythm game. Use the existing "
                "local original audio, preserve chart timestamps in milliseconds and the score. "
                "Each event is judged once; leave calibration and window size undecided."
            ),
            ("two-key pixel rhythm game", "milliseconds", "calibration and window size undecided"),
        ),
        (
            (
                "  Барои бозии парвариши гулҳо нақшаро ба тоҷикӣ навис. "
                "Дар худи бозӣ тугмаҳо «Начать» ва «Заново» ба русӣ бошанд. "
                "Ба src/game.js тағйир надеҳ.\n"
            ),
            ("Начать", "Заново", "src/game.js"),
        ),
        (
            (
                "On the Results screen, tapping 'Play again' after the third miss keeps "
                "the miss counter at three. The new round should start at zero. "
                "Fix touch only; leave scoring and the basket sprites unchanged."
            ),
            ("Results screen", "Play again", "Fix touch only"),
        ),
        (
            (
                "Plan a tiny tile puzzle about watering flowers on one portrait screen. "
                "I haven't decided between moves or time as a limit; suggest options. "
                "Keep the 16×16 sprites and do not write code yet."
            ),
            ("watering flowers", "moves or time", "16×16"),
        ),
        (
            (
                "The 24×24 tiles in my mobile garden game look fuzzy after camera zoom. "
                "Plan a fix; keep the teal and gold four-color palette, all existing sprites, "
                "and scoring. Do not download new art or change code yet."
            ),
            ("24×24", "teal and gold", "camera zoom"),
        ),
        (
            (
                "My 2D garden cart moves farther in one second on a 120Hz display than at 60Hz. "
                "Plan a fix that keeps 90 pixels/sec and the existing pause behavior. "
                "Do not add a save system or edit code yet."
            ),
            ("garden cart", "120Hz", "90 pixels/sec"),
        ),
        (
            (
                "In my garden puzzle the tap selects the wrong tile after scrolling. "
                "Plan a camera-coordinate fix. Preserve the existing HUD and every tile rule; "
                "do not add zoom or scrolling to other scenes."
            ),
            ("wrong tile after scrolling", "existing HUD", "every tile rule"),
        ),
        (
            (
                "The final stage of my garden puzzle advances twice when two completion "
                "events happen together. Plan a fix; preserve all three stages, existing "
                "score rules and retry action. Do not add rewards or edit files yet."
            ),
            ("final stage", "all three stages", "retry action"),
        ),
        (
            (
                "A locked tile in my garden puzzle only gives a red flash. Plan a clearer cue "
                "for players who cannot distinguish red or who play muted. Keep the existing HUD "
                "and layout; no extra buttons or code edits yet."
            ),
            ("locked tile", "red flash", "no extra buttons"),
        ),
        (
            (
                "Some randomly generated garden puzzles have no route to the flower. "
                "Plan a reproducible fix; keep the authored tutorial and current retry rule. "
                "Do not introduce new rewards, levels or saves."
            ),
            ("route to the flower", "authored tutorial", "current retry rule"),
        ),
        (
            (
                "Plan a fix to our alternating seed-placement game. Tapping a blocked "
                "tile keeps the current turn; an accepted placement advances only once. "
                "Keep the existing win rule and do not add a timer or AI opponent."
            ),
            ("alternating seed-placement game", "blocked tile", "existing win rule"),
        ),
        (
            (
                "Plan a replayable touch tutorial for my existing flower garden game. "
                "Teach watering using the Water icon, let players skip to the current stage, "
                "and preserve existing scores and saves. Do not add a reward or a new menu."
            ),
            ("Water icon", "skip to the current stage", "preserve existing scores and saves"),
        ),
        (
            (
                "Plan a moving garden lift at 40 pixels/sec between two existing stops. "
                "Carry the player only while supported; keep the current floor and pause rules. "
                "Leave blocked-path behavior undecided; do not change the game yet."
            ),
            ("40 pixels/sec", "only while supported", "blocked-path behavior undecided"),
        ),
        (
            (
                "Plan respawning at the last garden checkpoint after a fall. Keep collected keys "
                "and score, reset the moving platforms, and leave the save format unchanged. "
                "The blocked spawn recovery is undecided; do not edit files."
            ),
            ("collected keys", "reset the moving platforms", "save format unchanged", "recovery is undecided"),
        ),
        (
            (
                "Plan undo and redo for a 2D garden tile puzzle. Restore the original board and "
                "move count together; blocked taps must not add history. Scope history to the "
                "current level, leave score and persistence unchanged. Do not edit files."
            ),
            ("original board and move count", "blocked taps", "current level", "persistence unchanged"),
        ),
        (
            (
                "Plan a one-way wooden garden platform that allows jumping up and landing from above. "
                "Keep solid floors, leave drop-through input undecided and do not edit files."
            ),
            ("wooden garden platform", "solid floors", "drop-through input undecided"),
        ),
    ],
    ids=[
        "rhythm-timing-scope",
        "multilingual-new-game-brief", "bounded-game-bug-fix", "undecided-puzzle-mechanic",
        "preserve-pixel-art-direction",
        "consistent-timed-game-mechanics",
        "camera-input-coordinate-fix", "level-progression-once", "clear-feedback-without-extra-mechanics",
        "procedural-puzzle-solvability", "turn-based-action-scope", "tutorial-replay-scope", "moving-platform-scope", "checkpoint-respawn-scope", "puzzle-history-scope", "one-way-platform-scope",
    ],
)
def test_ask_sends_game_brief_rules_separately_from_the_original_pitch(
    tmp_path, monkeypatch, capsys, pitch, unchanged
):
    workspace = tmp_path / "pitch-fixture"
    workspace.mkdir()
    requests = []

    def never_network(*_args, **_kwargs):
        raise AssertionError("The prompt serialization fixture must never use the network")

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://prompt-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        requests.append(json.loads(request.data))
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted response."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    monkeypatch.setattr(socket.socket, "connect", never_network)
    monkeypatch.setattr(socket.socket, "connect_ex", never_network)
    monkeypatch.setattr(socket, "getaddrinfo", never_network)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://prompt-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "offline-pixel-fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(workspace), "--prompt", pitch,
    ])

    main()

    assert len(requests) == 1 and requests[0]["model"] == "offline-pixel-fixture"
    messages = requests[0]["messages"]
    assert messages == [
        {"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": pitch},
    ]
    assert pitch.strip() not in SYSTEM_PROMPT
    assert len(SYSTEM_PROMPT.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
    for concept in (
        "pixel-art", "genre", "mechanics", "controls", "scenes", "assets",
        "acceptance checks", "assumptions", "benign", "registered tools",
    ):
        assert concept in SYSTEM_PROMPT.lower()
    rules = messages[0]["content"]
    for rule in (
        "New game: define the genre", "Feature: name the existing scene and behavior to preserve",
        "Bug fix: state the observed and expected behavior", "flag the missing step",
        "as a hypothesis until verified", "neighboring normal action",
        "defaults as proposals, not approved requirements",
    ):
        assert rule in rules
    assert "## Player feedback and usable controls" in rules
    for rule in (
        "successful action, blocked action", "recovery action for a blocked input",
        "preserve game state on invalid input", "Do not rely only on color or sound",
        "or shape cue", "when effects", "Do not add unrelated overlays, effects, or controls",
        "visible keyboard focus where relevant", "reachable touch controls",
        "Do not claim screen-reader or device tests were performed",
        "When a tutorial or first-play onboarding is requested", "entry and completion",
        "from normal progression", "must not grant normal rewards",
        "where normal play resumes", "preserve existing progress and save behavior",
        "completion or persistence policies open", "blocked input, repeated completion",
        "tutorials, persistence, or new menus in unrelated requests",
    ):
        assert rule in rules
    assert "## Game state, timing, and input checks" in rules
    for rule in (
        "elapsed game time or the engine's simulation step", "rather than counting rendered frames",
        "same play duration gives the intended result at different frame rates",
        "does not establish device performance or FPS", "which round state resets",
        "which session state persists", "check its intended time policy", "held input does not become stuck",
        "Do not add saves or background", "one-shot presses from held actions",
        "Include only checks relevant to the requested change",
        "When input remapping or controller support is requested", "logical actions from physical bindings",
        "Preserve stated default bindings and supported devices", "duplicate or conflicting bindings",
        "cancelled or invalid rebind, preserve the existing binding", "unspecified conflict policy open",
        "device disconnect or focus loss", "input is no longer active without changing game progress",
        "Do not add devices or remapping menus", "invent controller compatibility", "claim device testing was completed",
        "When local co-op or shared-device play is requested", "stated player count",
        "supported devices and camera rules", "each player's input ownership",
        "shared and per-player state", "simultaneous interactions resolve", "one completion event twice",
        "player join, leave, retry and disconnect", "both players acting together",
        "preservation of the stated shared progress", "Do not introduce network play",
        "additional controllers or multiplayer to unrelated requests", "or claim device testing",
        "When a pause menu or modal overlay is requested", "separate menu input from gameplay input",
        "which game updates stop or continue", "passing through the overlay into gameplay",
        "release stale held inputs on resume", "Resume preserves the stated game state",
        "apply restart once to the stated scope", "active input on opening", "menu focus",
        "Leave unspecified pause or restart policies open", "or claim the overlay was tested",
        "When undo or redo of puzzle moves is requested", "only committed moves",
        "blocked or cancelled attempts create no entry", "Restore the whole affected state",
        "history boundary", "new committed move after undo", "abandoned redo branch",
        "while a blocked attempt does not", "empty history", "Do not add undo, redo or saving",
        "When checkpoints, respawns, or retry from a checkpoint are requested",
        "activation conditions and the last valid spawn position",
        "collected items, score, hazards, and scene state", "restoring the checkpoint",
        "retry once", "recovery policy open", "before the first checkpoint",
        "after activation, repeated deaths, and a blocked spawn",
        "introduce checkpoints in unrelated games",
        "When persistent saves are requested", "transient round state",
        "Preserve existing slots and save format", "missing or corrupt save",
        "erase player progress",
        "intended slot, schema version", "Validate a candidate",
        "preserve active progress", "A failed save must not destroy the previous valid slot",
        "do not report success before completion", "autosave cadence, overwrite",
        "invalid-scene case", "Do not add persistence or cloud storage",
        "If movement or collision changes are requested", "intended collision shape",
        "simultaneous-input checks", "collision tolerance",
        "When turn-based gameplay is requested", "active player or actor",
        "selecting an action from committing it", "must not consume the turn",
        "Resolve an accepted action once", "input policy during resolution",
        "stated turn order and win conditions", "pass, timeout and opponent behavior open",
        "repeated submission", "Do not add turns to unrelated real-time games",
        "invent opponent AI", "or claim gameplay testing",
        "When rhythm or beat-timed gameplay is requested", "authored event timeline",
        "actual input timestamp", "hit-window boundaries", "one judgment per event",
        "same event twice", "calibration offsets", "unmatched-input policy open",
        "inside and outside a hit window", "final event", "original or authorized audio",
        "rhythm mechanics to unrelated games",
        "When moving platforms are requested", "route, speed, endpoints",
        "only to an actor supported by the moving surface, once per simulation step",
        "order of platform movement, rider carry and collision resolution",
        "cannot be bypassed", "blocked-path, crushing, jump departure and reversal rules open",
        "riding a reversal, leaving the platform", "moving platforms to unrelated requests",
        "When one-way platforms or drop-through surfaces are requested",
        "permitted crossing direction", "land only on the supporting side",
        "after clearing it", "reactivation timing", "approaching from both sides",
        "next solid surface below", "one-way platforms to unrelated games",
    ):
        assert rule in rules
    assert "## Pixel-art direction and visual checks" in rules
    for rule in (
        "preserve the existing tile grid, sprite dimensions, palette", "logical pixel",
        "nearest-neighbor filtering", "pixel-aligned positions", "integer scaling where the target viewport permits",
        "authorized local assets", "Flag unknown permission before use", "do not fetch or copy unapproved",
        "crisp sprite edges", "readable HUD/controls", "not a claim that",
        "If sprite animation is in scope", "frame dimensions", "loop or one-shot",
        "state transitions", "Preserve existing timing",
        "frame anchor", "does not shift its collision shape or position",
        "Start an animation on the intended state transition", "not on every update",
        "process that completion once", "distinguish interruption from completion",
        "unspecified priorities and cancellation", "without adding unrelated animations",
        "or claiming runtime animation tests",
        "When camera or scrolling is in scope", "world coordinates", "viewport bounds",
        "HUD anchored to the viewport", "screen-to-world input mapping", "smaller than the viewport",
        "Do not introduce camera motion",
        "When level progression or scoring is in scope", "completion and retry conditions",
        "advance exactly once", "final level", "existing progression order",
        "do not add levels, rewards, or persistence",
        "When procedural layouts or randomness are requested", "reachability and solvability",
        "fixed seed", "same generation inputs", "invalid layouts",
        "do not add procedural generation to authored levels",
        "When inventory, pickups, or consumable items are requested",
        "inventory exactly once", "full and empty inventory", "duplicate input",
        "Do not add inventory or saving",
            "When dialogue or branching choices are requested", "available choices",
            "valid next node or ending", "blocked or cancelled choice",
            "re-entering the conversation", "Do not add dialogue or story branches",
    ):
        assert rule in rules
    for rule in (
        "for a platformer consider", "for a puzzle consider legal moves, a solvable arrangement",
        "top-down exploration consider paths", "examples are not requested features",
        "at most two feasible alternatives", "trade-offs for player controls, scene complexity, and assets",
        "as a proposal and leave the choice open", "major design choice the user reserved",
    ):
        assert rule in rules
    assert "## Brief language and in-game text" in rules
    for rule in (
        "player-facing text is a separate choice", "preserve existing locales",
        "locale as undecided", "Preserve exact labels", "Do not translate unrelated UI",
        "font glyphs", "reading direction", "wrapping at the smallest target viewport",
    ):
        assert rule in rules
    assert all(value in messages[1]["content"] and value not in rules for value in unchanged)
    assert "get_project_summary" not in SYSTEM_PROMPT
    assert "read_project_notes" not in SYSTEM_PROMPT
    available = {tool["function"]["name"] for tool in requests[0]["tools"]}
    for name in (
        "list_project_files", "read_text_file", "write_text_file", "verify_project",
        "create_phaser_game",
    ):
        assert name in SYSTEM_PROMPT and name in available
    output = capsys.readouterr()
    assert output.out.strip() == "Scripted response."
    assert output.err == ""
    assert [p.name for p in workspace.iterdir()] == [".pixelforge"]
