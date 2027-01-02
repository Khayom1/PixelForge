"""PixelForge CLI — specialized AI agent for 2D game development."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from pathlib import Path, PurePath, PureWindowsPath

from pixelforge import __version__
from pixelforge.brief import (
    BRIEF_ASSET_SOURCES,
    BRIEF_CONTROLS,
    BRIEF_GENRES,
    BRIEF_KINDS,
    BRIEF_LAYOUTS,
    BRIEF_PROFILES,
    build_game_brief,
    format_brief_markdown,
    read_brief_input,
)
from pixelforge.brief_i18n import BRIEF_LANGUAGES
from pixelforge.brief_review import review_briefs
from pixelforge.brief_review_io import read_review_pair
from pixelforge.command_guide import GUIDE_LANGUAGES, render_command_guide
from pixelforge.config import Settings, check_model_setup
from pixelforge.config_text import CONFIG_TEXT_LANGUAGES, render_config_text
from pixelforge.planning import (
    PLAN_NOTICE,
    PLAN_PREVIEW_NOTICE,
    build_plan_messages,
    generate_game_plan,
    validate_plan_prompt,
)
from pixelforge.prompts import REVIEW_SYSTEM_PROMPT
from pixelforge.provider import OpenAICompatibleProvider, ProviderError
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime, MalformedModelReply, validate_user_prompt
from pixelforge.tools import (
    build_registry,
    build_review_registry,
    normalize_phaser_title,
    validate_phaser_directory,
)
from pixelforge.verify import verify_project
from pixelforge.verify_text import VERIFY_TEXT_LANGUAGES, render_verify_failure, render_verify_text
from pixelforge.workspace import Workspace

INSPECT_FILE_LIMIT = 200



def _explicit_workspace(value: str) -> str:
    if not value:
        raise argparse.ArgumentTypeError("expected a non-empty path (use . for the current directory)")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pixelforge",
        description=(
            "PixelForge — open-source AI agent specialized for 2D game development.\n"
            "Model-assisted commands use a configured OpenAI-compatible API or local model server;\n"
            "compatibility depends on the endpoint and model."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Start offline (no model requests):\n"
            "  pixelforge guide --help\n"
            "  pixelforge guide --lang tg\n"
            "  pixelforge brief --prompt \"Plan a small pixel-art puzzle\" --format markdown\n"
            "  pixelforge plan --preview --prompt \"Plan a small pixel-art puzzle\"\n"
            "  pixelforge check-config\n"
            "  Replace tg with your language code; guide --help lists language codes and names.\n"
            "  check-config reads local settings, not credentials, and does not test model availability.\n"
            "\n"
            "Local project examples (init writes files; inspect and verify read the project):\n"
            "  pixelforge init --name \"Star Runner\" --output ./star-runner\n"
            "  pixelforge inspect --workspace ./star-runner\n"
            "  pixelforge verify --workspace ./star-runner\n"
            "\n"
            "Model-assisted examples (contact the configured provider; charges may apply):\n"
            "  pixelforge plan --prompt \"Plan a small pixel-art puzzle\"\n"
            "  pixelforge ask --workspace ./star-runner --prompt \"Add a restart button\"\n"
            "  pixelforge diagnose\n"
            "  The ask example permits edits: ask may modify project files and save a trace.\n"
            "  Use --read-only for review without edits or trace.\n"
            "\n"
            "Environment:\n"
            "  PIXELFORGE_BASE_URL   OpenAI-compatible endpoint (default: https://api.openai.com/v1)\n"
            "  PIXELFORGE_MODEL     Model name (required for plan, ask and diagnose chat probe)\n"
            "  PIXELFORGE_API_KEY   API key (optional for local servers)\n"
            "  PIXELFORGE_TIMEOUT   Request timeout in seconds (1-600, default 60)\n"
            "  PIXELFORGE_MAX_STEPS Max agent steps (1-32, default 8)\n"
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser(
        "init", help="Generate a Phaser 3 starter project on supported Linux filesystems.",
        description="Create the five-file editable starter using Linux descriptor-relative "
        "no-replace publication. Unsupported platforms or filesystems are refused; "
        "no overwrite fallback or game build is performed.",
    )
    init.add_argument("--engine", choices=["phaser"], default="phaser")
    init.add_argument("--name", required=True, help="Display name of the game")
    init.add_argument("--output", default="./game", help="Output directory (default: ./game)")

    ask = sub.add_parser(
        "ask", help="Ask the AI agent to inspect or modify a game project.",
        description="Send your explicitly supplied prompt to the configured model.",
    )
    ask.add_argument("--workspace", required=True, help="Path to the game project directory")
    ask_input = ask.add_mutually_exclusive_group(required=True)
    ask_input.add_argument("--prompt", help="Natural-language instruction for the agent")
    ask_input.add_argument(
        "--stdin", action="store_true",
        help="Send piped UTF-8 prompt text to the model (optional BOM; up to 64 KiB including the marker)",
    )
    ask.add_argument(
        "--read-only", action="store_true",
        help="Review an existing project with guarded listing/reading only; no project edits or trace",
    )
    ask.add_argument(
        "--review-evidence", action="store_true",
        help="With --read-only, add a fixed JSON record to stderr: tool result counts, "
        "final reply status, and checks not run. No paths or content are included.",
    )

    plan = sub.add_parser(
        "plan", help="Ask your configured model for a text-only 2D pixel-art game plan.",
        description="Send your explicitly supplied prompt to your configured model for one "
        "text-only planning reply; no workspace, no tools, no project file access, no edits "
        "or tests. Provider requests may incur provider charges. Use --preview to examine "
        "request messages without a provider call, or brief for offline deterministic planning.",
    )
    plan_input = plan.add_mutually_exclusive_group(required=True)
    plan_input.add_argument("--prompt", help="Describe the 2D game, feature, or fix inline")
    plan_input.add_argument(
        "--stdin", action="store_true",
        help="Accept piped UTF-8 prompt text (optional BOM; up to 64 KiB including the marker)",
    )
    plan.add_argument(
        "--preview", action="store_true",
        help="Print only the two request messages as JSON with no provider contacted; not a model answer",
    )

    brief = sub.add_parser(
        "brief",
        help="Draft a 2D pixel-art game brief without a model.",
        description="Print an editable brief with design decisions and acceptance checks. "
        "Does not run the agent, read project files, or contact a model.",
    )
    brief_input = brief.add_mutually_exclusive_group(required=True)
    brief_input.add_argument("--prompt", help="Describe the 2D game, feature, or fix inline")
    brief_input.add_argument(
        "--stdin", action="store_true",
        help="Read piped UTF-8 text (optional BOM; up to 64 KiB including the marker)",
    )
    brief.add_argument(
        "--kind", choices=BRIEF_KINDS,
        help="Work type; undecided leaves the choice open (default: feature)",
    )
    brief.add_argument(
        "--controls", choices=BRIEF_CONTROLS,
        help="Input target; undecided leaves the choice open (default: both)",
    )
    brief.add_argument(
        "--genre", choices=BRIEF_GENRES,
        help="Optional genre guidance for the requested mechanics (default: unspecified)",
    )
    brief.add_argument(
        "--layout", choices=BRIEF_LAYOUTS,
        help="Explicit screen layout; auto requests checks in both orientations (default: unspecified)",
    )
    brief.add_argument(
        "--tile-size", type=int,
        help="Square tile side in pixels (1-256; default: unspecified; does not set sprite size)",
    )
    brief.add_argument(
        "--canvas-size", metavar="WIDTHxHEIGHT",
        help="Proposed logical resolution (1-4096 pixels per axis; default: unspecified)",
    )
    brief.add_argument(
        "--palette-size", type=int,
        help="Proposed opaque-color budget (1-256; default: unspecified; excludes transparency)",
    )
    brief.add_argument(
        "--asset-source", choices=BRIEF_ASSET_SOURCES,
        help="Optional visual asset provenance decision; authorized requires verified permission (default: unspecified)",
    )
    brief.add_argument(
        "--format", choices=["json", "markdown"], default="json",
        help="Output format; Markdown is ready to edit or share (default: json)",
    )
    brief.add_argument(
        "--utf8", action="store_true",
        help="With --format markdown, write UTF-8 bytes to stdout for a UTF-8-aware reader or "
        "redirected file. Does not change terminal encoding or JSON output.",
    )
    brief.add_argument(
        "--profile", choices=BRIEF_PROFILES,
        help="Optional design checklist for specific mechanics; values remain undecided (default: unspecified)",
    )
    brief.add_argument(
        "--language", "--lang", choices=BRIEF_LANGUAGES, default="en",
        help="Brief content language: en English, tg Tajik, ru Russian, uz Uzbek Latin, "
        "tr Turkish, es Spanish, fr French, de German, pt Portuguese, it Italian, "
        "id Indonesian, az Azerbaijani Latin, zh Simplified Chinese, hi Hindi, "
        "ja Japanese (default: en). "
        "CLI arguments and errors stay English.",
    )

    review = sub.add_parser(
        "brief-review",
        help="Compare an explicitly edited offline brief with its original JSON draft.",
        description="Read only the two selected local JSON files (up to 256 KiB each), "
        "check the original generated draft and compare explicit prose edits. Prints a "
        "JSON report to stdout; no file writes, model requests, or gameplay verification.",
    )
    review.add_argument("--workspace", required=True, type=_explicit_workspace,
                        help="Existing directory containing the selected JSON files")
    review.add_argument("--base", required=True, help="Original brief JSON, relative to workspace")
    review.add_argument("--edited", required=True, help="Edited brief JSON, relative to workspace")
    review.add_argument("--language", "--lang", choices=BRIEF_LANGUAGES, required=True,
                        help="Language used to generate the original brief")

    inspect = sub.add_parser(
        "inspect",
        help="List files in an existing game project.",
        description=f"List up to {INSPECT_FILE_LIMIT} project files. "
        "If more are available, the warning goes to stderr. "
        "Names the terminal cannot display are escaped; --json preserves exact paths.",
    )
    inspect.add_argument(
        "--workspace", required=True, type=_explicit_workspace, help="Path to an existing project directory"
    )
    inspect.add_argument(
        "--json",
        action="store_true",
        help='Output the same bounded project-relative paths as a JSON object with a "files" array.',
    )

    check_config = sub.add_parser(
        "check-config",
        help="Check local model settings without contacting a provider.",
        description="Check model, endpoint and agent settings offline. Reports JSON by default "
        "or localized text with --lang, and exits with code 2 if settings need changes. "
        "Does not check credentials or model availability.",
    )
    check_config.add_argument(
        "--language", "--lang", choices=CONFIG_TEXT_LANGUAGES,
        help="Opt in to human-readable text: en English, tg Tajik, ru Russian, uz Uzbek Latin, "
        "tr Turkish, es Spanish, fr French, de German, pt Portuguese, it Italian, "
        "id Indonesian, az Azerbaijani, zh Simplified Chinese, hi Hindi, ja Japanese. Omit for unchanged JSON.",
    )
    check_config.add_argument(
        "--utf8", action="store_true",
        help="With --lang, write UTF-8 bytes to stdout for a UTF-8-aware reader or redirected file. "
        "Does not change the terminal encoding. Omit to use the existing text stream.",
    )
    sub.add_parser("diagnose", help="Probe provider capabilities without running the agent loop.")
    verify = sub.add_parser(
        "verify",
        help="Run bounded, read-only checks on a game project.",
        description="Run bounded, read-only project checks. Installed node_modules "
        "directories do not count toward the project-file limit. Reports JSON by default "
        "or a localized static-check summary with --lang; does not build or play the game. "
        "With --lang, exceptional failures omit raw diagnostic details on stderr.",
    )
    verify.add_argument(
        "--workspace", required=True, type=_explicit_workspace, help="Path to the game project directory"
    )
    verify.add_argument(
        "--language", "--lang", choices=VERIFY_TEXT_LANGUAGES,
        help="Opt in to a human-readable summary: en English, tg Tajik, ru Russian, uz Uzbek Latin, "
        "tr Turkish, es Spanish, fr French, de German, pt Portuguese, it Italian, "
        "id Indonesian, az Azerbaijani, zh Simplified Chinese, hi Hindi, ja Japanese. Omit for unchanged full JSON.",
    )
    verify.add_argument(
        "--utf8", action="store_true",
        help="With --lang, write UTF-8 bytes to stdout for a UTF-8-aware reader or redirected file; "
        "localized exceptional errors use binary stderr when available. Does not change terminal encoding.",
    )
    guide = sub.add_parser(
        "guide", help="Read a localized offline overview of existing commands.",
        description="Print command examples and explain which need a model. No example is executed.",
    )
    guide.add_argument(
        "--language", "--lang", choices=GUIDE_LANGUAGES, default="en",
        help="Guide language: en English, tg Tajik, ru Russian, uz Uzbek Latin, "
        "tr Turkish, es Spanish, fr French, de German, pt Portuguese, it Italian, "
        "id Indonesian, az Azerbaijani, zh Simplified Chinese, hi Hindi, ja Japanese (default: en). "
        "Does not change other commands or CLI errors.",
    )
    guide.add_argument(
        "--utf8", action="store_true",
        help="Write UTF-8 bytes to stdout for a UTF-8-aware reader or redirected file. "
        "Does not change terminal encoding.",
    )
    return parser


def _display_inspect_path(path: str) -> str:
    """Keep each listing row intact, escaping names the terminal cannot represent."""
    if not path.isprintable():
        return json.dumps(path)
    encoding = getattr(sys.stdout, "encoding", None)
    if encoding:
        try:
            path.encode(encoding, errors="strict")
        except UnicodeEncodeError:
            # Reversible ASCII JSON escaping also avoids silent replacement.
            return json.dumps(path)
    return path


def _project_navigation_hint(output: PurePath) -> str:
    if isinstance(output, PureWindowsPath):
        return "Open a terminal in the project folder shown above, then run:"
    return f"cd {shlex.quote(str(output))}"


def _read_prompt_from_stdin() -> str:
    """Keep all stdin prompt routes byte-preserving and fail before setup."""
    stream = sys.stdin
    try:
        closed = stream is not None and getattr(stream, "closed", False)
        terminal = stream is None or (not closed and stream.isatty())
        binary = None if terminal or closed else getattr(stream, "buffer", None)
        ready = (binary is not None and not getattr(binary, "closed", False)
                 and callable(getattr(binary, "read", None)))
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        raise ValueError("Could not read prompt input from stdin.") from None
    if terminal:
        raise ValueError("Pipe or redirect prompt text to --stdin; use --prompt in a terminal.")
    if not ready:
        raise ValueError("Use an open UTF-8 binary stdin stream, or use --prompt.")
    return read_brief_input(binary)


def _open_binary_output(stream):
    """Return an existing open binary buffer; never create or reconfigure a stream."""
    try:
        binary = getattr(stream, "buffer", None)
        if (binary is not None and not getattr(binary, "closed", False)
                and callable(getattr(binary, "write", None))
                and callable(getattr(binary, "flush", None))):
            return binary
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        pass
    return None


class _IncompleteOutput(SystemExit):
    """The requested presentation could not be delivered."""


def _write_utf8_output(binary, message: str) -> bool:
    """Write a fixed presentation to an existing stream, detecting incomplete output."""
    try:
        payload = (message + "\n").encode("utf-8")
        if binary.write(payload) != len(payload):
            return False
        binary.flush()
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        return False
    return True


def _print_lossless_human_output(message: str) -> None:
    """Reject lossy terminal encoding before writing a localized human report.

    A stream may silently replace, ignore or escape unrepresentable characters.
    Use its advertised encoding strictly for a preflight check, then keep its
    existing text writer, newline handling and error diagnostics.
    """
    encoding = getattr(sys.stdout, "encoding", None)
    if encoding:
        (message + "\n").encode(encoding, errors="strict")
    print(message)


def _fixed_output_diagnostic(message: str) -> None:
    """Best-effort fixed ASCII diagnostic, without leaking a sink exception."""
    if sys.stderr is None:
        return
    try:
        print(message, file=sys.stderr, flush=True)
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        pass  # A failed diagnostic sink does not change the nonzero exit status.


def _require_model_reply_stream(command: str) -> None:
    """Refuse an already unavailable output stream before a model request."""
    stream = sys.stdout
    try:
        ready = (stream is not None and not getattr(stream, "closed", False)
                 and callable(getattr(stream, "write", None)))
        if ready and callable(getattr(stream, "writable", None)):
            ready = stream.writable()
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        ready = False
    if not ready:
        _fixed_output_diagnostic(
            f"PixelForge {command}: an open stdout stream is required for the reply; "
            "no model request was made."
        )
        raise SystemExit(2)



def _write_model_reply(command: str, content: str) -> None:
    """Report incomplete output without implying a model request can be repeated safely."""
    stream = sys.stdout
    payload = content + "\n"
    recovery = (
        "The model request may already have completed; "
        + ("check the workspace before retrying." if command == "ask"
           else "check your output destination before making another request.")
    )
    try:
        encoding = getattr(stream, "encoding", None)
        if encoding:
            payload.encode(encoding, errors="strict")
        if stream.write(payload) != len(payload):
            raise OSError("incomplete reply write")
        stream.flush()
    except UnicodeEncodeError:
        _fixed_output_diagnostic(
            f"PixelForge {command}: the reply requires UTF-8 output. {recovery}"
        )
        raise SystemExit(2) from None
    except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
        _fixed_output_diagnostic(
            f"PixelForge {command}: could not write the complete reply to stdout. {recovery}"
        )
        raise _IncompleteOutput(2) from None


def main() -> None:
    args = build_parser().parse_args()
    try:
        if args.command == "guide":
            if args.utf8:
                binary_stdout = _open_binary_output(sys.stdout)
                if binary_stdout is None:
                    _fixed_output_diagnostic(
                        "PixelForge guide: --utf8 requires an open binary stdout stream; "
                        "omit --utf8 for the existing text stream."
                    )
                    raise SystemExit(2)
                if not _write_utf8_output(binary_stdout, render_command_guide(args.language)):
                    _fixed_output_diagnostic("PixelForge guide: could not write the complete UTF-8 guide to stdout.")
                    raise _IncompleteOutput(1)
                return
            try:
                _print_lossless_human_output(render_command_guide(args.language))
            except UnicodeEncodeError:
                print("PixelForge guide: use a UTF-8 terminal for this language.", file=sys.stderr)
                raise SystemExit(2) from None
            return

        if args.command == "init":
            output = Path(args.output).expanduser().resolve()
            # Validate user input before workspace construction can create output parents.
            validate_phaser_directory(output.name)
            title = normalize_phaser_title(args.name)
            result = build_registry(Workspace(output.parent)).execute(
                "create_phaser_game",
                json.dumps({"name": title, "directory": output.name}),
            )
            if not result["ok"]:
                raise RuntimeError(result["error"])
            # A project may already have been created when a legacy console cannot
            # encode its path. Report success without printing an unusable cd command.
            location = str(output)
            encoding = getattr(sys.stdout, "encoding", None)
            display_location = (
                location.encode(encoding, errors="backslashreplace").decode(encoding)
                if encoding else location
            )
            print(f"Created Phaser 3 project at {display_location}")
            for item in result["result"]["files"]:
                print(f"  + {item}")
            print("\nNext steps:")
            hint = (
                _project_navigation_hint(output) if display_location == location
                else "Open a terminal in the generated project folder, then run:"
            )
            print(f"  {hint}")
            print("  npm install")
            print("  npm run dev")
            return

        if args.command == "verify":
            binary_stdout = None
            if args.utf8:
                if args.language is None:
                    _fixed_output_diagnostic("PixelForge verify: --utf8 requires --lang.")
                    raise SystemExit(2)
                binary_stdout = _open_binary_output(sys.stdout)
                if binary_stdout is None:
                    _fixed_output_diagnostic(
                        "PixelForge verify: --utf8 requires an open binary stdout stream; "
                        "omit --utf8 for the existing text stream."
                    )
                    raise SystemExit(2)
            try:
                result = verify_project(Path(args.workspace)).as_dict()
            except (ValueError, RuntimeError, OSError):
                if args.language is None:
                    raise  # Preserve the existing default error handler and exit.
                message = render_verify_failure(args.language)
                if args.utf8:
                    binary_stderr = _open_binary_output(sys.stderr)
                    if binary_stderr is None or not _write_utf8_output(binary_stderr, message):
                        _fixed_output_diagnostic(
                            "PixelForge verify: static verification failed; no result was produced. "
                            "Could not write the localized UTF-8 error to stderr."
                        )
                        raise _IncompleteOutput(1) from None
                    raise SystemExit(1) from None
                try:
                    # stderr can use backslash replacement instead of failing on
                    # a legacy terminal. Prefer a readable fixed ASCII fallback.
                    encoding = getattr(sys.stderr, "encoding", None)
                    if encoding:
                        message.encode(encoding)
                    print(message, file=sys.stderr)
                except UnicodeEncodeError:
                    print("PixelForge verify: static verification failed; no result was produced. "
                          "Use a UTF-8 terminal for a localized error.", file=sys.stderr)
                raise SystemExit(1) from None
            if args.language is None:
                print(json.dumps(result, indent=2))
            elif binary_stdout is not None:
                if not _write_utf8_output(binary_stdout, render_verify_text(result, args.language)):
                    _fixed_output_diagnostic(
                        "PixelForge verify: could not write the complete UTF-8 static verification summary to stdout."
                    )
                    raise _IncompleteOutput(1)
            else:
                try:
                    _print_lossless_human_output(render_verify_text(result, args.language))
                except UnicodeEncodeError:
                    print("PixelForge verify: use a UTF-8 terminal or omit --lang for JSON.",
                          file=sys.stderr)
                    raise SystemExit(2) from None
            if not result["ok"]:
                raise SystemExit(2)
            return

        if args.command == "inspect":
            # One lookahead distinguishes an exact-limit project from a partial listing.
            files = Workspace(args.workspace, create=False).list_files(limit=INSPECT_FILE_LIMIT + 1)
            shown = files[:INSPECT_FILE_LIMIT]
            try:
                listing = (json.dumps({"files": shown}, indent=2) if args.json else
                           "\n".join(map(_display_inspect_path, shown)) if shown else "No project files found.")
                payload = listing + "\n"
                stream = sys.stdout
                if stream is None or stream.write(payload) != len(payload):
                    raise OSError("incomplete listing write")
                stream.flush()
            except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
                _fixed_output_diagnostic(
                    "PixelForge inspect: could not write the complete project listing to stdout. "
                    "Check your output destination."
                )
                raise _IncompleteOutput(2) from None
            if len(files) > INSPECT_FILE_LIMIT:
                print(
                    f"Showing only the first {INSPECT_FILE_LIMIT} project files. "
                    "Inspect a specific subfolder to see a narrower listing.",
                    file=sys.stderr,
                )
            return

        if args.command == "brief":
            binary_stdout = None
            if args.utf8:
                if args.format != "markdown":
                    _fixed_output_diagnostic("PixelForge brief: --utf8 requires --format markdown.")
                    raise SystemExit(2)
                binary_stdout = _open_binary_output(sys.stdout)
                if binary_stdout is None:
                    _fixed_output_diagnostic(
                        "PixelForge brief: --utf8 requires an open binary stdout stream; "
                        "omit --utf8 for the existing text stream."
                    )
                    raise SystemExit(2)
            try:
                if args.stdin:
                    prompt = _read_prompt_from_stdin()
                else:
                    prompt = args.prompt
                draft = build_game_brief(
                    prompt, kind=args.kind, controls=args.controls, layout=args.layout,
                    tile_size=args.tile_size, genre=args.genre,
                    canvas_size=args.canvas_size, palette_size=args.palette_size,
                    asset_source=args.asset_source, profile=args.profile, language=args.language,
                )
            except ValueError as error:
                print(f"PixelForge brief: {error}", file=sys.stderr)
                raise SystemExit(2) from error
            if args.format == "markdown":
                if binary_stdout is not None:
                    if not _write_utf8_output(binary_stdout, format_brief_markdown(draft, language=args.language)):
                        _fixed_output_diagnostic("PixelForge brief: could not write the complete UTF-8 Markdown to stdout.")
                        raise _IncompleteOutput(1)
                    return
                try:
                    _print_lossless_human_output(format_brief_markdown(draft, language=args.language))
                except UnicodeEncodeError:
                    print(
                        "PixelForge brief: use UTF-8 output or --format json to preserve "
                        "non-ASCII text.",
                        file=sys.stderr,
                    )
                    raise SystemExit(2) from None
            else:
                print(json.dumps(draft, indent=2))
            return

        if args.command == "brief-review":
            try:
                base, edited = read_review_pair(
                    args.base, args.edited, workspace_root=args.workspace,
                )
                report = review_briefs(base, edited, args.language)
                # JSON, never interpreted as Markdown; ASCII escaping keeps input
                # controls and non-ASCII text intact on legacy output streams.
                payload = json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
            except (ValueError, RuntimeError, OSError, TypeError, RecursionError):
                _fixed_output_diagnostic(
                    "PixelForge brief-review: selected draft inputs are invalid or unsafe; "
                    "use the original generated JSON and an explicit prose-only edit."
                )
                raise SystemExit(2) from None
            try:
                stream = sys.stdout
                if stream is None or stream.write(payload) != len(payload):
                    raise OSError("incomplete review write")
                stream.flush()
            except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
                _fixed_output_diagnostic(
                    "PixelForge brief-review: could not write the complete JSON report to stdout."
                )
                raise _IncompleteOutput(2) from None
            return

        if args.command == "check-config":
            binary_stdout = None
            if args.utf8:
                if args.language is None:
                    _fixed_output_diagnostic("PixelForge check-config: --utf8 requires --lang.")
                    raise SystemExit(2)
                binary_stdout = _open_binary_output(sys.stdout)
                if binary_stdout is None:
                    _fixed_output_diagnostic(
                        "PixelForge check-config: --utf8 requires an open binary stdout stream; "
                        "omit --utf8 to use the existing text stream."
                    )
                    raise SystemExit(2)
            result = check_model_setup()
            if args.language is None:
                print(json.dumps(result, indent=2))
            elif binary_stdout is not None:
                # Explicitly select UTF-8 for the existing stdout stream, not
                # a new file and not a global terminal/stream reconfiguration.
                if not _write_utf8_output(binary_stdout, render_config_text(result, args.language)):
                    _fixed_output_diagnostic("PixelForge error: Could not write the complete UTF-8 setup report.")
                    raise _IncompleteOutput(1)
            else:
                try:
                    _print_lossless_human_output(render_config_text(result, args.language))
                except UnicodeEncodeError:
                    print("PixelForge check-config: use a UTF-8 terminal or omit --lang for JSON.",
                          file=sys.stderr)
                    raise SystemExit(2) from None
            if not result["ok"]:
                raise SystemExit(2)
            return

        if args.command == "plan":
            # This independent route never constructs a workspace or an agent.
            prompt = args.prompt
            if args.stdin:
                prompt = _read_prompt_from_stdin()
            if args.preview:
                # Share the exact validated message builder with actual planning.
                # Escape control text using ASCII-safe JSON; never inspect model settings.
                payload = json.dumps(build_plan_messages(prompt), indent=2) + "\n"
                try:
                    stream = sys.stdout
                    if stream is None or stream.write(payload) != len(payload):
                        raise OSError("incomplete preview write")
                    stream.flush()
                except (OSError, ValueError, RuntimeError, TypeError, AttributeError):
                    _fixed_output_diagnostic(
                        "PixelForge plan preview: could not write the complete request messages to stdout. "
                        "No provider contacted; check your output destination."
                    )
                    raise _IncompleteOutput(2) from None
                _fixed_output_diagnostic(PLAN_PREVIEW_NOTICE)
                return
            validate_plan_prompt(prompt)
            _require_model_reply_stream("plan")
            settings = Settings.from_env()
            settings.validate_for_model_use()
            provider = OpenAICompatibleProvider(
                settings.base_url, settings.model, settings.api_key, settings.timeout_seconds,
            )
            content = generate_game_plan(provider, prompt)
            _write_model_reply("plan", f"{PLAN_NOTICE}\n\n{content}")
            return

        if args.command == "ask":
            if args.review_evidence and not args.read_only:
                raise ValueError("--review-evidence requires --read-only.")
            # Invalid request text must not create directories or initialize a model.
            prompt = args.prompt
            if args.stdin:
                prompt = _read_prompt_from_stdin()
                if "\x00" in prompt:
                    raise ValueError("Prompt contains NUL characters. Save the source as UTF-8 plain text.")
            validate_user_prompt(prompt)
            _require_model_reply_stream("ask")

        if args.command == "diagnose":
            _require_model_reply_stream("diagnose")
        settings = Settings.from_env()
        if args.command == "diagnose":
            settings.validate_for_capability_discovery()
            provider = OpenAICompatibleProvider(
                settings.base_url,
                settings.model,
                settings.api_key,
                settings.timeout_seconds,
            )
            capabilities = provider.discover_capabilities()
            _write_model_reply("diagnose", json.dumps({
                "endpoint": capabilities.endpoint,
                "models": capabilities.models,
                "chat_completions": capabilities.chat_completions,
                "model_ids": list(capabilities.model_ids),
                "diagnostics": list(capabilities.diagnostics),
            }, indent=2))
            return

        if args.read_only and not args.workspace.strip():
            raise ValueError("Choose an existing workspace directory for --read-only.")
        # Shared Settings admission rejects a malformed or insecure
        # credential before any workspace creation. Preserve the existing
        # read-only workspace validation before provider construction.
        settings.validate_for_model_use()
        workspace = Workspace(args.workspace, create=not args.read_only)
        provider = OpenAICompatibleProvider(
            settings.base_url,
            settings.model,
            settings.api_key,
            settings.timeout_seconds,
        )
        evidence = ReviewEvidence() if args.review_evidence else None
        runtime = AgentRuntime(
            provider,
            build_review_registry(workspace) if args.read_only else build_registry(workspace),
            max_steps=settings.max_agent_steps,
            trace_path=None if args.read_only else workspace.root / ".pixelforge" / "traces.jsonl",
            review_evidence=evidence,
        )
        if args.read_only:
            try:
                reply = runtime.run(prompt, system_prompt=REVIEW_SYSTEM_PROMPT)
            finally:
                if evidence is not None:
                    print(json.dumps({"review_evidence": evidence.as_dict()}), file=sys.stderr)
        else:
            reply = runtime.run(prompt)
        _write_model_reply("ask", reply)
    except MalformedModelReply:
        _fixed_output_diagnostic("PixelForge error: Model returned malformed response metadata.")
        raise SystemExit(1) from None
    except (ValueError, RuntimeError, ProviderError, OSError) as exc:
        if args.command in ("ask", "diagnose") or (args.command == "plan" and not args.preview):
            # A missing/failed stderr must not redirect a model-command
            # error into a machine-readable stdout response.
            _fixed_output_diagnostic(f"PixelForge error: {exc}")
        else:
            print(f"PixelForge error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


def console_main() -> None:
    """Exit the standalone command without retrying a failed output write.

    A buffered CPython stream can retain bytes after a failed flush. Normal
    interpreter shutdown tries to flush it again and may replace the documented
    exit status with exit 120. Only the process entry point avoids that second flush, after
    the available diagnostic has been written. The callable main() keeps
    its SystemExit contract and never terminates an embedding process.
    """
    try:
        main()
    except _IncompleteOutput as error:
        os._exit(error.code)


if __name__ == "__main__":
    console_main()
