"""Workspace-free PixelForge idea-to-plan entry point, with scripted transport only."""

import io
import json
import socket
import subprocess
import sys
import urllib.error
import urllib.request

import pytest

from pixelforge import cli
from pixelforge.runtime import MAX_MODEL_CONTENT_BYTES, MAX_PROMPT_BYTES

PROMPT = (
    "  Барои Android бозии хурди пикселӣ бисоз: бо ламс тухмро ба гулдон расон.\n"
    "Шумораи сатҳҳо ва рангҳо ҳанӯз муайян нашудаанд.\n"
)
SCRIPTED_REPLY = (
    "Ҷавоби санҷишии сохта — на натиҷаи модели воқеӣ.\n"
    "Дархост: бозии нави муаммои пикселӣ барои Android.\n"
    "Даври бозӣ: бо ламс тухмро ба гулдон расондан.\n"
    "Сатҳҳо ва палитра: қарорҳои боз, ҳанӯз тасдиқ нашудаанд.\n"
    "- [ ] Ламс ва расидани тухмро баъди иҷрои бозӣ санҷед."
)
NOTICE = "Model-generated planning draft; no project inspected or changed, no checks run."


@pytest.fixture
def guarded_transport(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    notes = tmp_path / "PROJECT_NOTES.md"
    notes.write_bytes(b"synthetic-private-notes-not-for-planning\n")

    def forbidden(*_args, **_kwargs):
        pytest.fail("plan cannot construct tools, inspect a project, run code, or use the network")

    for attr in ("Workspace", "AgentRuntime", "build_registry", "build_review_registry",
                 "verify_project", "check_model_setup", "build_game_brief"):
        monkeypatch.setattr(cli, attr, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://plan-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-planning-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    def assert_untouched():
        assert list(tmp_path.iterdir()) == [notes]
        assert notes.read_bytes() == b"synthetic-private-notes-not-for-planning\n"

    return assert_untouched


def _scripted_transport(monkeypatch, reply, expected_prompt=PROMPT):
    payloads = []

    def urlopen(request, *, timeout):
        assert request.full_url == "https://plan-fixture.invalid/v1/chat/completions"
        assert timeout == 5 and request.get_method() == "POST"
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert set(payload) == {"model", "messages"}
        assert payload["model"] == "synthetic-planning-model"
        system, user = payload["messages"]
        assert system["role"] == "system"
        assert user == {"role": "user", "content": expected_prompt}
        for requirement in (
            "benign 2D pixel-art game development", "new game, feature, or fix",
            "explicit requirements", "assumptions", "core loop", "controls",
            "touch", "pixel-art", "scene", "acceptance checks", "unchecked",
            "Do not claim", "No tools", "no project context", "user's requested language",
            "Only when persistent saves are requested", "transient round state",
            "Preserve existing slots and format", "missing or corrupt save",
            "silently erasing progress",
            "If movement or collision is in scope", "collision shape",
            "preserve existing movement", "boundary and input checks",
            "elapsed game time", "rather than counting rendered frames",
            "same play duration", "which round state resets",
            "which session state persists", "held input does not become stuck",
            "Do not add background simulation",
            "When a pause menu or modal overlay is requested",
            "menu input from gameplay input", "does not pass through the overlay",
            "restore focus", "apply restart once", "Do not introduce a pause menu",
            "successful, blocked, and pending", "recovery path", "state on invalid input",
            "Do not rely only on color or sound", "visible keyboard focus", "reachable touch controls",
            "recovering from a blocked input", "Do not add unrelated menus",
            "When input remapping or controller support is requested",
            "logical actions from physical bindings", "duplicate or conflicting bindings",
            "device disconnect or focus loss", "release held actions",
            "preserve the existing binding", "Do not add devices or remapping menus",
            "When local co-op or shared-device play is requested",
            "separate each player's input ownership", "shared and per-player state",
            "simultaneous interactions", "one completion event",
            "Do not introduce network play",
            "When turn-based gameplay is requested", "active player or actor", "legal actions",
            "rule that ends a turn", "selecting an action from committing it",
            "must not consume the turn", "Resolve an accepted action once",
            "input policy during resolution", "stated turn order and win conditions",
            "pass, timeout and opponent behavior open", "repeated submission",
            "Do not add turns to unrelated real-time games", "invent opponent AI",
            "When a level editor or authored map tool is requested", "editing state from a",
            "committed placement", "existing map format, grid, layer roles",
            "map bounds, required start/goal objects", "Reject invalid edits",
            "separate preview state", "does not overwrite the authored level or player saves",
            "unsaved-change policies open", "validation failure",
            "Do not introduce an editor",
            "When drag-and-drop interactions are requested", "transient",
            "drag preview and committed destination", "valid drop regions",
            "accepted drop once", "cancelled gesture restores the original position",
            "pointer or touch", "cancellation, and repeated release",
            "do not introduce drag gestures or new controls",
            "When benign crafting or item-combination rules are requested", "stated recipe",
            "before changing either", "consumes its ingredients and adds its output once",
            "full destination or cancelled selection leaves both unchanged",
            "recipe discovery, batch size and overflow policy open",
            "Do not add crafting, rewards or new item types",
            "When a replenishing gameplay resource is requested", "recorded resource balance",
            "elapsed active game time or", "committed turns", "eligible refill interval or turn",
            "without exceeding", "blocked or cancelled action must not spend",
            "fractional carry, missed-interval policy and persistence open",
            "insufficient resources, exact capacity", "refill at the stated",
            "Do not add automatic regeneration or new resource",
            "When rhythm or beat-timed gameplay is requested", "authored event timeline",
            "actual input timestamp", "hit-window boundaries", "one judgment per event",
            "same event twice", "calibration offsets", "unmatched-input policy open",
            "inside and outside a hit window", "final event", "original or authorized audio",
            "rhythm mechanics to unrelated games",
            "When moving platforms are requested", "route, speed, endpoints",
            "rider's own movement", "remains supported", "movement, rider carry and collision resolution",
            "blocked-path, crushing, jump departure and reversal rules open",
            "riding a reversal", "rider blocked", "Do not add moving platforms to unrelated",
            "When one-way platforms or drop-through surfaces are requested",
            "permitted crossing direction", "required approach and contact state",
            "land only on the supporting side", "after clearing it",
            "reactivation timing", "approaching from both sides",
            "next solid surface below", "one-way platforms to unrelated games",
            "When grid-based movement is requested", "logical cell coordinates",
            "visual interpolation between cells", "requested move directions", "occupancy rules",
            "when a move commits", "blocked move does not change the logical position",
            "consume a turn unless stated", "diagonal movement, corner crossing",
            "input buffering open", "rapid input during movement", "stated corner rule",
            "Do not introduce grid movement to unrelated games",
            "When a tile-matching puzzle is requested", "stated match rule",
            "committed board from visual removal or falling tiles", "stated rollback rule",
            "resolve each matching group and its score once", "dead-board recovery",
            "overlapping matches", "Do not add matching or cascades to unrelated puzzles",
            "When undo or redo of puzzle moves is requested", "reversible action",
            "board, move count and affected score", "only committed moves in the undo history",
            "blocked or cancelled attempt creates no entry", "requested history boundary",
            "invalidates the abandoned redo branch", "history limits, completion locks and persistence open",
            "empty history", "do not add undo, redo or saving",
            "When difficulty or optional gameplay assistance is requested",
            "separate the selected setting from the affected game rules",
            "when a change takes effect", "preserve current progress",
            "Do not invent difficulty levels",
            "When audio or volume settings are requested",
            "master and individual channels", "mute and restore the previous volume",
            "visual or text cue", "pause or scene transitions",
            "original or authorized audio", "Do not invent additional audio settings",
            "When visual effects such as particles, screen shake or flashes are requested",
            "effect trigger from the committed game-state change", "move collision shapes",
            "shift input mapping", "advance the simulation clock", "reduced-motion options",
            "effect cleanup on restart or scene exit", "simultaneous-effect limits open",
            "Do not introduce effects or new settings in unrelated games",
            "If sprite animation is in scope", "frame dimensions", "loop or one-shot",
            "state transitions", "Preserve existing timing",
            "When camera or scrolling is in scope", "world coordinates", "viewport bounds",
            "HUD anchored to the viewport", "screen-to-world input mapping", "smaller than the viewport",
            "Do not introduce camera motion",
            "When responsive layout, resizing, or orientation changes are requested",
            "logical pixel-art canvas from the display viewport",
            "aspect ratio", "integer scaling", "letterboxing",
            "safe areas", "touch hit regions", "input coordinates",
            "resize without restarting the current game",
            "Do not add orientation support",
            "When game localization or translated UI is requested",
            "game language from the language of this planning draft",
            "stable text keys", "preserve placeholders",
            "authorized fonts", "glyph coverage", "text expansion",
            "missing translation", "language switching",
            "Do not invent supported languages",
            "When level progression or scoring is in scope", "completion and retry conditions",
            "advance exactly once", "final level", "existing progression order",
            "do not add levels, rewards, or persistence",
            "When procedural layouts or randomness are requested", "reachability and solvability",
            "fixed seed", "same generation inputs", "invalid layouts",
            "do not add procedural generation to authored levels",
            "When inventory, pickups, or consumable items are requested",
            "inventory exactly once", "full and empty inventory", "duplicate input",
            "Do not add inventory or saving",
            "When a minimap or map overlay is requested", "scaled map coordinates",
            "stated visibility and discovery rules", "must not move the character",
            "separate marker selection from a committed gameplay action",
            "refresh cadence, and discovery persistence open", "closing the overlay",
            "Do not introduce navigation aids or map features",
            "When pathfinding for benign 2D characters is requested", "logical walkable cells or waypoints",
            "blocked or unreachable destination", "replanning cadence and arrival tolerance open",
            "a changed obstacle", "Do not introduce pathfinding or new NPC behavior",
            "When contextual interaction with an existing object or character is requested",
            "overlapping eligible targets", "selection from activation", "clears stale prompts",
            "out-of-range target", "cancelled", "preserve state for blocked actions",
            "Do not introduce interaction ranges",
            "When dialogue or branching choices are requested", "available choices",
            "valid next node or ending", "blocked or cancelled choice",
            "re-entering the conversation", "Do not add dialogue or story branches",
            "When checkpoints, respawns, or retry from a checkpoint are requested",
            "activation conditions", "restore the last valid checkpoint",
            "before the first checkpoint", "repeated deaths", "blocked spawn",
            "Do not treat checkpoint state as a persistent save",
            "When a tutorial or first-play onboarding is requested", "trigger and completion",
            "practice state", "skip or replay", "resume normal play",
            "do not change existing progress", "Do not introduce tutorials",
        ):
            assert requirement in system["content"]
        assert "synthetic-private" not in request.data.decode()
        payloads.append(payload)
        if isinstance(reply, BaseException):
            raise reply
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return payloads


@pytest.mark.parametrize("stdin", [False, True])
def test_plan_one_text_only_completion_preserves_prompt_and_prints_draft_notice(
    monkeypatch, capsys, guarded_transport, stdin
):
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY})
    if stdin:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(
            io.BytesIO(b"\xef\xbb\xbf" + PROMPT.encode("utf-8")), encoding="ascii",
        ))
        args = ["pixelforge", "plan", "--stdin"]
    else:
        args = ["pixelforge", "plan", "--prompt", PROMPT]
    monkeypatch.setattr(sys, "argv", args)
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert "tools" not in payloads[0] and "tool_choice" not in payloads[0]
    guarded_transport()


@pytest.mark.parametrize(("reply", "message"), [
    ({"content": "Do not print this partial reply", "tool_calls": [
        {"id": "unrequested", "type": "function", "function": {
            "name": "write_text_file", "arguments": "{}",
        }},
    ]}, "unexpected tool call"),
    ({"content": "", "tool_calls": []}, "empty planning reply"),
    ({"content": " \n\t"}, "empty planning reply"),
    ({"content": "x" * (MAX_MODEL_CONTENT_BYTES + 1)}, "128 KiB"),
    ({"content": "private fixture\ud800"}, "Provider reply content is not valid UTF-8 text"),
    ({"content": "private fixture low\udfff"}, "Provider reply content is not valid UTF-8 text"),
    ({"content": "\x1b[2J unsafe control text"}, "control characters"),
    ({"content": "embedded\x00NUL"}, "control characters"),
    ({"content": "private synthetic prefix\ud800tail"}, "Provider reply content is not valid UTF-8 text"),
    ({"content": {"invalid": "object"}}, "Invalid Chat Completions response"),
    (urllib.error.URLError("synthetic transport failure"), "Provider request failed"),
])
def test_plan_rejects_unsuitable_reply_without_followup_or_output(
    reply, message, monkeypatch, capsys, guarded_transport
):
    payloads = _scripted_transport(monkeypatch, reply)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and message in captured.err
    assert "private fixture" not in captured.err and "Traceback" not in captured.err
    assert len(payloads) == 1
    guarded_transport()


@pytest.mark.parametrize(("flags", "data", "message"), [
    (["--prompt", " \n"], None, "Prompt cannot be empty."),
    (["--prompt", "x" * (MAX_PROMPT_BYTES + 1)], None, "64 KiB limit"),
    (["--prompt", "an embedded\x00NUL"], None, "NUL characters"),
    (["--prompt", "synthetic\ud800text"], None, "Prompt is not valid UTF-8 text"),
    (["--stdin"], b"\xff", "UTF-8 text"),
    (["--stdin"], b"x" * (MAX_PROMPT_BYTES + 1), "64 KiB limit"),
    (["--stdin"], b"\x00", "NUL characters"),
])
def test_plan_input_preflight_does_not_read_settings_or_create_provider(
    flags, data, message, monkeypatch, capsys, guarded_transport
):
    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid prompt must stop before config or provider setup")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    if data is not None:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(data), encoding="ascii"))
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", *flags])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert message in captured.err and not captured.out
    guarded_transport()


@pytest.mark.parametrize("args", [
    [], ["--prompt", "Game", "--stdin"], ["--workspace", "ignored", "--prompt", "Game"],
    ["--read-only", "--prompt", "Game"], ["--review-evidence", "--prompt", "Game"],
])
def test_plan_does_not_accept_workspace_or_agent_arguments(args, monkeypatch, capsys):
    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid options must not initialize settings")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", *args])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2 and not capsys.readouterr().out


def test_plan_help_explains_explicit_provider_request_and_offline_alternative(monkeypatch, capsys):
    def forbidden(*_args, **_kwargs):
        pytest.fail("help must not initialize model config")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--help"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert all(term in help_text for term in (
        "configured model", "provider charges", "no workspace", "no tools", "brief",
    ))


def test_plan_missing_model_stops_before_provider(monkeypatch, capsys, guarded_transport):
    monkeypatch.setenv("PIXELFORGE_MODEL", "")

    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid settings must not initialize provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with pytest.raises(SystemExit) as error:
        cli.main()
    captured = capsys.readouterr()
    assert error.value.code == 1 and not captured.out
    assert "PIXELFORGE_MODEL is required" in captured.err
    guarded_transport()


def test_plan_input_limit_preserves_exact_utf8(monkeypatch, capsys, guarded_transport):
    prefix = "  Бозӣ\n"
    prompt = prefix + "x" * (MAX_PROMPT_BYTES - len(prefix.encode("utf-8")) - 2) + " \n"
    assert len(prompt.encode("utf-8")) == MAX_PROMPT_BYTES
    requests = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    assert capsys.readouterr().out.startswith(NOTICE)
    assert len(requests) == 1
    guarded_transport()


def test_plan_rejects_interactive_stdin_before_configuration(monkeypatch, capsys):
    class TTY:
        @staticmethod
        def isatty():
            return True

    def forbidden(*_args, **_kwargs):
        pytest.fail("interactive stdin must be rejected before setup")

    monkeypatch.setattr(sys, "stdin", TTY())
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--stdin"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    captured = capsys.readouterr()
    assert error.value.code == 1 and not captured.out
    assert "Pipe or redirect prompt text" in captured.err


@pytest.mark.parametrize("errors", ["strict", "replace", "ignore", "backslashreplace"])
def test_plan_refuses_lossy_ascii_output(errors, monkeypatch, capsys, guarded_transport):
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY})
    raw = io.BytesIO()
    terminal = io.TextIOWrapper(raw, encoding="ascii", errors=errors, write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", terminal)
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 2
        assert sys.stdout is terminal and terminal.encoding == "ascii"
    assert raw.getvalue() == b""
    assert capsys.readouterr().err == (
        "PixelForge plan: the reply requires UTF-8 output. The model request may already have completed; "
        "check your output destination before making another request.\n"
    )
    assert len(payloads) == 1
    guarded_transport()


def test_checkpoint_plan_preserves_explicit_state_and_only_plans(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my 2D pixel platformer, respawn at the last checkpoint after a fall. "
        "Keep collected keys, reset moving platforms, and leave saving unchanged."
    )
    reply = {"content": SCRIPTED_REPLY}
    payloads = _scripted_transport(monkeypatch, reply, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    assert set(payloads[0]) == {"model", "messages"}
    guarded_transport()

def test_tutorial_plan_keeps_skip_replay_and_progress_constraints(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Add a short first-play tutorial for the existing 2D farming game. "
        "Let players skip or replay it, but never change the saved farm or inventory."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()



def test_interaction_plan_retains_target_and_control_constraints(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my existing 2D garden game, two nearby objects display competing prompts. "
        "Fix the selected target and clear its prompt when I walk away. "
        "Keep the existing touch button and object effects unchanged."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_input_remapping_plan_retains_requested_devices_and_existing_actions(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my existing 2D pixel puzzle, allow changing the keyboard action key. "
        "Preserve the default arrow movement and existing controller bindings. "
        "If the window loses focus, stop a held action; do not change saved progress."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_audio_settings_plan_preserves_requested_channels_and_game_state(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my existing pixel garden game, plan a separate effects-volume control and mute. "
        "Restore the previous volume when unmuted; keep music behavior and saved game progress unchanged. "
        "The watering action must remain understandable with sound off."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


@pytest.mark.parametrize(("encoding", "reply"), [("utf-8", SCRIPTED_REPLY), ("ascii", "Plan garden puzzle.")])
def test_plan_preserves_reply_when_stdout_can_encode_it(
    encoding, reply, monkeypatch, capsys, guarded_transport,
):
    requests = _scripted_transport(monkeypatch, {"content": reply})
    output = io.BytesIO()
    stream = io.TextIOWrapper(output, encoding=encoding, errors="replace", newline="\n")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with monkeypatch.context() as context:
        context.setattr(sys, "stdout", stream)
        cli.main()
    stream.flush()
    assert output.getvalue().decode(encoding) == NOTICE + "\n\n" + reply + "\n"
    assert not capsys.readouterr().err
    assert len(requests) == 1
    guarded_transport()


def test_pause_overlay_plan_retains_existing_round_and_input_rules(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my existing pixel maze game, add a pause overlay with Resume and Restart. "
        "Stop the round timer while paused. Keep collected stars when resuming; "
        "restart resets the current round only. Support the existing touch and keyboard controls."
    )
    requests = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(requests) == 1
    assert set(requests[0]) == {"model", "messages"}
    assert requests[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_plan_accepts_native_crlf_reply_without_weakening_control_checks(
    monkeypatch, capsys, guarded_transport
):
    reply = SCRIPTED_REPLY.replace("\n", "\r\n")
    payloads = _scripted_transport(monkeypatch, {"content": reply})
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    guarded_transport()


@pytest.mark.parametrize("reply", [
    "first line\rrewritten line",
    "first line\r\r\nsecond line",
    "first line\r\n\x1b[2Jsecond line",
])
def test_plan_rejects_carriage_rewrites_and_unsafe_mixed_line_endings(
    reply, monkeypatch, capsys, guarded_transport
):
    payloads = _scripted_transport(monkeypatch, {"content": reply})
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and "control characters" in captured.err
    assert len(payloads) == 1
    guarded_transport()

@pytest.mark.parametrize("control", [chr(code) for code in (0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A))])
def test_plan_rejects_explicit_bidi_formatting_in_displayed_reply(
    control, monkeypatch, capsys, guarded_transport
):
    reply = "Planning note " + control + "hidden fixture marker"
    payloads = _scripted_transport(monkeypatch, {"content": reply})
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    with pytest.raises(SystemExit) as error:
        cli.main()
    captured = capsys.readouterr()
    assert error.value.code == 1
    assert captured.out == "" and "control characters" in captured.err
    assert control not in captured.err and "hidden fixture marker" not in captured.err
    assert len(payloads) == 1
    guarded_transport()


def test_plan_preserves_normal_rtl_letters_combining_marks_and_mixed_digits(
    monkeypatch, capsys, guarded_transport
):
    reply = "خُطَّة اللعبة: 2 levels.\n- [ ] تَحقّق من الحركة. می\u200cروم / ع\u200dر"
    payloads = _scripted_transport(monkeypatch, {"content": reply})
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", PROMPT])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + reply + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    guarded_transport()


def test_local_coop_plan_preserves_requested_player_roles_and_shared_state(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan local two-player cooperation for my existing pixel garden. "
        "Player one uses the keyboard; player two uses the existing gamepad. "
        "Watering is shared, and simultaneous success must advance the level once. "
        "Keep the same camera and do not add online play."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_difficulty_plan_preserves_current_round_and_requested_assistance(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "In my existing pixel garden puzzle, add a slower timer option for practice. "
        "Apply it to the next round, not a round already running. "
        "Keep the default timer, scoring, level order, controls and saved progress unchanged. "
        "Leave the practice timer value undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_turn_based_plan_preserves_turn_order_and_invalid_action_rules(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a local two-player turn-based pixel garden puzzle. "
        "Players alternate placing one seed on an empty tile. "
        "Tapping an occupied tile or cancelling selection keeps the current turn. "
        "Each valid placement ends exactly one turn; preserve the existing win condition. "
        "Do not add a timer, computer opponent or online multiplayer."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_puzzle_undo_plan_preserves_committed_moves_and_unrelated_state(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan undo and redo for my existing pixel tile puzzle within the current level. "
        "Undo restores the board and move count; blocked moves must not enter history. "
        "A valid new move after undo clears redo history. "
        "Keep saved progress and scoring of other levels unchanged. "
        "Leave maximum history length undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_grid_movement_plan_preserves_cell_occupancy_and_requested_directions(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a fix for my existing pixel garden puzzle. Move one cell per valid tap "
        "in four directions only. A wall or occupied cell does not change the position "
        "or move count. The sprite may animate between cells, but the logical cell "
        "updates exactly once. Leave repeated input buffering undecided and keep "
        "the existing board size, controls and scoring."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_level_editor_plan_preserves_authored_map_and_preview_isolation(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a small tile map editor for my existing pixel garden. Keep the current map "
        "format, grid and object IDs. Let the designer place paths and plants on the "
        "existing layers, reject out-of-bounds placements, and require one start and "
        "one goal before playtest. A preview must not overwrite the authored map or "
        "saved player progress. Leave export and unsaved-change behavior undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_drag_and_drop_plan_keeps_preview_separate_from_committed_state(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a touch drag-and-drop feature for my existing pixel garden puzzle. "
        "Drag a flower tile from its original spot to an empty pot. Preview follows "
        "the finger; release in a valid pot commits exactly one move. Dropping outside "
        "a pot or cancelling touch restores the original tile and move count. "
        "Keep existing levels, controls and saved progress; leave snapping undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_matching_plan_preserves_board_rules_and_unresolved_recovery(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a fix for my existing pixel tile-matching puzzle. Adjacent swaps only, "
        "a match of three equal tiles is allowed. A swap without a match returns the "
        "tiles without spending a move. Resolve a cascade before accepting another "
        "input; keep the existing scoring rule, board size and saved progress. "
        "Leave dead-board recovery and cascade scoring details undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_moving_platform_plan_keeps_rider_and_platform_rules_separate(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a moving platform in my pixel garden platformer. It travels sideways "
        "between two existing markers, reverses at each end, and carries a player "
        "while standing on it. Leave jump momentum and blocked-route behavior "
        "undecided. Preserve the current collision layers, levels, controls and saves."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_one_way_platform_plan_preserves_requested_rules_and_controls(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan one-way wooden platforms in my pixel garden platformer. Jump through "
        "from below and land from above. Down plus jump drops through only the "
        "current platform; keep solid floors below and existing keyboard controls. "
        "Leave reactivation timing and collision tolerances undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_rhythm_plan_keeps_timing_judgments_and_unspecified_calibration_open(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a tiny pixel timing game with a local original audio track already supplied. "
        "Each falling icon has one chart timestamp in milliseconds. Press Space once within "
        "the stated hit window and never score the same icon twice. Pause freezes the chart. "
        "Keep existing scoring and controls; leave window size and calibration undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_requested_visual_effects_preserve_game_rules_and_keep_limits_open(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

    for clause in (
        "effect trigger from the committed game-state change",
        "shift input mapping", "advance the simulation clock",
        "effect cleanup on restart or scene exit",
        "Do not introduce effects or new settings in unrelated games",
    ):
        assert clause in REVIEW_SYSTEM_PROMPT
    prompt = (
        "Plan a little pixel dust burst when a puzzle tile settles. Keep collision, "
        "score and controls unchanged. Retain the existing reduced-motion option, "
        "and leave effect intensity and duration open."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_benign_pathfinding_plan_preserves_walkability_and_open_recovery(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

    for clause in (
        "logical walkable cells or waypoints",
        "blocked or unreachable destination",
        "replanning cadence and arrival tolerance open",
        "Do not introduce pathfinding or new NPC behavior",
    ):
        assert clause in REVIEW_SYSTEM_PROMPT
    prompt = (
        "Plan a gardener character walking to a requested flower bed on our existing "
        "2D pixel garden map. Respect its existing cell boundaries, walking speed and "
        "blocked paths. Leave the route cost, diagonal movement and retry policy open."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_requested_minimap_keeps_read_only_markers_and_discovery_scoped(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

    for clause in (
        "scaled map coordinates", "stated visibility and discovery rules",
        "must not move the character", "closing the overlay",
        "Do not introduce navigation aids or map features",
    ):
        assert clause in REVIEW_SYSTEM_PROMPT
    prompt = (
        "Plan a read-only pixel map overlay for our existing garden maze. Show "
        "only discovered areas and the gardener's current location. Keep the "
        "existing controls, level boundaries and pause behavior. Leave zoom, "
        "marker categories and persistence undecided. Closing it must not move "
        "the gardener or advance any game state."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_requested_resource_refill_plan_preserves_time_basis_and_capacity(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

    for clause in (
        "recorded resource balance", "elapsed active game time or",
        "committed turns", "eligible refill interval or turn",
        "blocked or cancelled action must not spend",
        "fractional carry, missed-interval policy and persistence open",
        "Do not add automatic regeneration or new resource",
    ):
        assert clause in REVIEW_SYSTEM_PROMPT
    prompt = (
        "Plan a watering resource in our existing pixel garden: start with 2 units, "
        "maximum 5, spend one only on a valid watering action, restore one unit "
        "every 3 seconds of active game time. Freeze time while paused. "
        "Keep controls and scenes. Leave fractional carry and persistence open."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()

def test_requested_benign_item_combination_plan_is_atomic_and_scoped(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT

    for clause in (
        "stated recipe", "before changing either",
        "consumes its ingredients and adds its output once",
        "full destination or cancelled selection leaves both unchanged",
        "recipe discovery, batch size and overflow policy open",
        "Do not add crafting, rewards or new item types",
    ):
        assert clause in REVIEW_SYSTEM_PROMPT
    prompt = (
        "Plan a flower bouquet recipe in our existing pixel garden. Combine "
        "2 daisies and 1 ribbon for 1 bouquet only if there is output space. "
        "A missing ingredient or cancelled confirmation must not consume anything. "
        "Keep item identifiers and controls; leave recipe unlocks and batch size open."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_requested_collection_objective_counts_committed_events_once(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.planning import PLAN_SYSTEM_PROMPT
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
    from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

    for system in (PLAN_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT):
        assert len(system.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
        for clause in (
            "qualifying event, target quantity and current recorded progress",
            "progress counter distinct from inventory",
            "qualifying event once, not each frame, reload or duplicate callback",
            "distinguishing objective completion from collecting any",
            "explicitly requested reward",
            "unspecified progress reset, over-target counting and reward-claim rules open",
            "an unrelated event, a repeated event, exact target",
            "Do not add quests, rewards, narrative or persistence",
            "or claim objective tests ran",
        ):
            assert clause in system
    prompt = (
        "Plan a checklist in our existing 2D pixel garden: deliver three distinct "
        "seed packets to the named planter. Only a committed delivery counts; a "
        "duplicate delivery notification must not advance the counter. Carrying a "
        "packet does not count as delivery. Keep the existing inventory, stage and "
        "retry rule. Mark the objective complete at three. Do not add rewards, "
        "quests or saves; leave reset and over-target policy undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][0]["content"] == PLAN_SYSTEM_PROMPT
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_requested_puzzle_switch_plans_occupancy_and_state_without_repeated_toggle(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.planning import PLAN_SYSTEM_PROMPT
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
    from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

    for system in (PLAN_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT):
        assert len(system.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
        for clause in (
            "puzzle switch, pressure plate or linked gate",
            "recorded mechanism state",
            "momentary, latched or toggle-based",
            "held input must not toggle repeatedly",
            "track eligible occupants separately",
            "still occupied by another",
            "closing behavior while blocked",
            "Do not add switches, gates or new puzzles",
            "or claim mechanism tests ran",
        ):
            assert clause in system
    prompt = (
        "Plan our existing pixel garden puzzle: open the wooden garden gate while "
        "either eligible crate or gardener occupies its named pressure plate. "
        "If both occupy the plate, one leaving must not close the gate. A held "
        "switch input must not repeatedly toggle it. Keep existing collision "
        "layers and retry behavior. Leave blocked closing and trigger priorities "
        "undecided. Do not add puzzles or extra controls."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][0]["content"] == PLAN_SYSTEM_PROMPT
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_requested_named_scene_travel_preserves_source_until_valid_arrival(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.planning import PLAN_SYSTEM_PROMPT
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
    from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

    for system in (PLAN_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT):
        assert len(system.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
        for clause in (
            "named doorways or scene-to-scene travel",
            "destination scene and intended arrival position",
            "validate the destination and arrival before discarding source state",
            "preserve the current scene and progress",
            "Resolve one eligible transition once",
            "release stale input",
            "Preserve existing scene-specific and shared state",
            "blocked-arrival policies open",
            "Do not add travel or new scenes to unrelated games",
            "or claim scene transition tests ran",
        ):
            assert clause in system
    prompt = (
        "Plan a fix for our existing pixel garden. The named shed door leads to the "
        "shed entrance; its exit returns to the garden path. Preserve collected flowers "
        "and the existing camera and controls. Holding the action key must not travel "
        "twice. If the shed destination is missing, leave the garden active. "
        "The blocked-arrival policy is undecided. No new scenes or saving."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][0]["content"] == PLAN_SYSTEM_PROMPT
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_requested_crate_puzzle_plans_atomic_push_without_inventing_rules(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.planning import PLAN_SYSTEM_PROMPT
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
    from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

    for system in (PLAN_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT):
        assert len(system.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
        for clause in (
            "movable-crate or object-pushing puzzle",
            "before committing either position",
            "A blocked push preserves both",
            "one legal push commits once",
            "occupancy from visual movement",
            "stated goals, grid and retry behavior",
            "chain pushing, pulling, sliding and undo rules open",
            "wall or occupied destination",
            "Do not add pushable objects to unrelated games",
            "or claim puzzle movement tests ran",
        ):
            assert clause in system
    prompt = (
        "Plan a fix for the existing pixel garden crate puzzle. The gardener can "
        "push one wooden crate one cell onto its marked bed. If the destination "
        "contains a wall or another crate, neither the gardener nor the crate moves. "
        "Preserve the grid, goal rules, retry and controls. Leave chain pushes, "
        "pulling, sliding and undo unspecified. Do not add new objects."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][0]["content"] == PLAN_SYSTEM_PROMPT
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


def test_requested_benign_npc_schedule_separates_time_task_and_location(
    monkeypatch, capsys, guarded_transport
):
    from pixelforge.planning import PLAN_SYSTEM_PROMPT
    from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
    from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

    for system in (PLAN_SYSTEM_PROMPT, REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT):
        assert len(system.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
        for clause in (
            "ordinary non-player character schedules",
            "current game time, active task and actual location",
            "reachable routes",
            "rather than teleporting to certify on-time arrival",
            "Preserve pause, scene",
            "missed-task recovery, offscreen simulation and time",
            "blocked routes",
            "pause/resume and returning to a scene",
            "Do not add routines to unrelated games",
            "character schedules were runtime-tested",
        ):
            assert clause in system
    prompt = (
        "Plan a routine for the librarian in my existing 2D pixel village. "
        "At game-time 09:00 walk from home to the library; at 17:00 walk home. "
        "Use existing walkable routes and freeze the clock during pause. "
        "If a route is blocked, preserve the actual position. Do not assume teleporting, "
        "offscreen simulation or a missed-task recovery policy. Keep existing dialogue."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert not captured.err
    assert len(payloads) == 1
    assert payloads[0]["messages"][0]["content"] == PLAN_SYSTEM_PROMPT
    assert payloads[0]["messages"][1]["content"] == prompt
    guarded_transport()


@pytest.mark.parametrize("reason", ["length", "content_filter", "private-fixture\ud800", False])
def test_direct_planner_rejects_incomplete_or_malformed_finish_metadata(reason):
    from pixelforge.planning import generate_game_plan
    from pixelforge.provider import ModelReply, ProviderError

    class Direct:
        calls = 0

        def complete(self, messages, tools):
            self.calls += 1
            assert tools == []
            return ModelReply("private partial response", [], reason)

    provider = Direct()
    with pytest.raises(ProviderError, match="Provider") as failure:
        generate_game_plan(provider, PROMPT)
    assert "private" not in str(failure.value)
    assert provider.calls == 1


def test_requested_jump_buffer_and_coyote_window_remain_bounded(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a fix for my existing pixel platformer: retain the 80 ms jump buffer "
        "before landing and a 100 ms coyote window after leaving the ground. "
        "A buffered press may trigger just one jump; no additional air jumps. "
        "Keep existing movement, levels, controls and saved progress. "
        "Leave exact boundary ordering undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When jump buffering or coyote time is requested",
        "queued jump intent", "grounded or recently supported",
        "consume a qualifying press once", "without adding air jumps",
        "elapsed active game time", "expiry and boundary ordering open",
        "just inside and outside each window", "held or repeated input",
        "landing and departure in the same update", "do not add jump assistance",
    ):
        assert constraint in " ".join(messages[0]["content"].split())
    guarded_transport()


def test_dialogue_reveal_plan_preserves_text_and_separates_advance(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a typewriter text fix in my existing pixel story game. "
        "The action key first reveals the complete line and a later press advances it. "
        "Keep the Tajik and Russian dialogue, choices, translations and saved progress. "
        "Do not advance a choice while text is still revealing. Leave text speed undecided."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When typewriter dialogue or progressive text reveal is requested",
        "authored complete line", "transient visible text",
        "do not split a grapheme cluster",
        "completing the reveal from advancing", "one input must not do both",
        "keep choice conditions and state", "speed and wait policy open",
        "fast repeated input", "right-to-left or combining text",
        "do not add a text-reveal effect",
    ):
        assert constraint in " ".join(messages[0]["content"].split())
    guarded_transport()


def test_depth_order_plan_preserves_collision_and_authored_layers(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a fix for my existing top-down pixel game. A walking character "
        "should appear behind a tree above its trunk and in front below it. "
        "Keep the collision cells, existing foreground layers, pixel scale and maps. "
        "Do not change movement or add new art; leave equal-depth ordering unspecified."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When top-down depth sorting or occlusion is requested",
        "render order from logical position", "ground-contact anchor",
        "preserve authored background and foreground layers",
        "must not change collision", "equal-depth tie policy open",
        "crossing in front of and behind", "equal-depth positions",
        "overlapping sprites", "do not add occlusion",
        "claim visual tests ran",
    ):
        assert constraint in " ".join(messages[0]["content"].split())
    guarded_transport()


def test_in_game_shop_plan_keeps_virtual_currency_and_inventory_consistent(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a shop fix in my existing pixel farming game. Buying a seed packet "
        "costs 3 fictional coins and puts one packet in inventory. If the bag is full "
        "or the player cancels, no coins should be spent. Keep the existing prices, "
        "controls and progress. Do not add real payments or new products."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When an ordinary in-game shop or virtual-currency exchange is requested",
        "fictional balance", "quoted price", "selection from a committed exchange",
        "validate the stated balance and inventory capacity",
        "one accepted exchange changes the balance and item state once",
        "cancelled or unaffordable exchange", "preserve both",
        "price, stock and restocking rules open",
        "repeated confirmation", "do not add real payments",
        "claim shop tests ran",
    ):
        assert constraint in " ".join(messages[0]["content"].split())
    guarded_transport()


def test_equipment_swap_plan_preserves_inventory_and_selected_slot(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a wardrobe fix for my existing pixel exploration game. "
        "Equipping a yellow raincoat replaces the equipped blue raincoat "
        "and returns the old coat to the bag. If the bag has no space after "
        "removing the selected item, cancel the change without losing either coat. "
        "These are cosmetic outfits only. Keep inventory, controls, and progress."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When equipment slots or cosmetic outfit switching is requested",
        "selected item from the committed slot",
        "validate the complete proposed swap",
        "space released by the selected item",
        "commit all affected item and slot state once",
        "preserve the original slot and inventory",
        "cosmetic appearance from gameplay effects",
        "do not invent stat bonuses",
        "empty slot, occupied slot",
        "cancelled or invalid change",
        "repeated confirmation",
        "do not add equipment or wardrobe",
        "claim equipment tests ran",
    ):
        assert constraint.casefold() in " ".join(messages[0]["content"].split()).casefold()
    guarded_transport()


def test_title_menu_plan_distinguishes_continue_and_confirmed_new_game(
    monkeypatch, capsys, guarded_transport
):
    prompt = (
        "Plan a title-menu fix for my existing pixel adventure. Continue must "
        "load the most recent compatible saved game. New Game begins a separate "
        "empty slot. If the selected slot is occupied, ask before replacing it; "
        "cancel keeps that save and returns to the title menu. Keep the existing "
        "save format, controls and audio settings. Do not add cloud saves."
    )
    payloads = _scripted_transport(monkeypatch, {"content": SCRIPTED_REPLY}, expected_prompt=prompt)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", prompt])
    cli.main()
    captured = capsys.readouterr()
    assert captured.out == NOTICE + "\n\n" + SCRIPTED_REPLY + "\n"
    assert captured.err == ""
    assert len(payloads) == 1
    assert set(payloads[0]) == {"model", "messages"}
    messages = payloads[0]["messages"]
    assert messages[1]["content"] == prompt
    for constraint in (
        "When title-menu Continue, New Game or save-slot selection is requested",
        "selected slot from a committed load or new-game action",
        "compatible saved game",
        "do not silently create new progress",
        "explicit confirmation before the requested replacement",
        "cancelled or failed operation preserves existing saves",
        "preserve unrelated settings",
        "missing, corrupt or incompatible save",
        "repeated confirmation",
        "do not add cloud saves",
        "claim menu or save tests ran",
    ):
        assert constraint.casefold() in " ".join(messages[0]["content"].split()).casefold()
    guarded_transport()
