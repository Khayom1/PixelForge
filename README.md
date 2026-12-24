# PixelForge

![Illustrated PixelForge project banner (not a gameplay screenshot)](assets/pixelforge-banner.svg)

**An open-source AI development agent for editable 2D game projects.**

Plan a game, generate a working Phaser 3 starter, inspect an existing project,
and use your chosen tool-capable model to review or make focused changes.
PixelForge is a developer's CLI, not a general chatbot, hosted game maker,
or replacement for testing your game.

[![CI](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
**Python 3.11+ · Phaser 3 / Vite · v0.2.0**

[Quick start](#quick-start) · [First steps in 12 languages](docs/FIRST_STEPS.md) · [Command reference](#command-reference) · [Agent workflow](docs/AGENT_WORKFLOW.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)

## What you can do today

| Capability | Without a model | With a configured model |
|---|---|---|
| Plan a new game, feature or fix | Deterministic JSON or Markdown brief with design and acceptance checks | Workspace-free text-only `plan` or project-specific `ask` review |
| Generate a game scaffold | Editable Phaser 3 / Vite platformer starter with keyboard and touch controls | Ask for changes or a new scaffold |
| Inspect a project | Bounded file listing and static verification | Read-only review of existing project text |
| Implement a focused change | Edit files yourself | Guarded model-directed text edits and scaffolding |
| Validate the result | Static checks; separate local build and optional starter browser fixture | Agent can request static verification in normal mode |

The starter is a small playable platformer example, not an engine for arbitrary
genres and not a complete game produced from a one-sentence idea. Model behavior
and resulting code quality depend on your selected model, project and review.
You retain the source files and choose when to build, test and accept changes.

## Quick start

Install Python 3.11 or newer. The Python runtime has no third-party dependencies.
For the Phaser build/play steps, install Node.js/npm; the checked-in CI uses
Node.js 24.

```bash
git clone https://github.com/Khayom1/PixelForge.git
cd PixelForge
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
pixelforge --version
```

Source acquisition and installation may need package downloads. Once installed,
the offline `brief`, scaffold, inspection and static verification commands do
not use an AI model or contact a provider. The optional `plan` and `ask`
commands explicitly use the model you configure.

### 0. Draft a plan offline

Prefer instructions in your own language? Print the static command guide:

```bash
pixelforge guide --lang tg
```

The guide lists example commands and distinguishes offline steps from
model-assisted steps. It does not run the examples, inspect a project or
read model settings. Use a supported locale listed by `pixelforge guide --help`.

Start with an editable, deterministic brief, not a model answer:

```bash
pixelforge brief --kind new-game --controls both --genre platformer --format markdown --prompt "Make a small game about collecting stars."
```

Review the suggested design steps, defaults and acceptance checks. Specify
layout, tile size, logical canvas or palette budget only when those decisions
are settled. For a longer UTF-8 request, `brief --stdin` accepts redirected text.
This command creates no game files and does not infer or generate art.
See [the game-brief walkthrough](docs/AGENT_WORKFLOW.md).

If you have not decided the work type or input target, leave either choice
open explicitly instead of accepting a default:

```bash
pixelforge brief --lang tg --kind undecided --controls undecided --format markdown --prompt "Бозии хурди пикселӣ барои ҷамъ кардани ситораҳо."
```

The opt-in `undecided` values ask localized scope, player-goal, constraint
and input questions rather than inferring requirements from the prompt.
Omitting the flags still selects `feature` and `both` with disclosed
defaults. JSON consumers must allow the new string enum `undecided` for
each of the existing `kind` and `controls` fields when explicitly selected.
No model, project files or device tests are involved.

Use `--lang` (or `--language`) to choose human-facing brief messages:

```bash
pixelforge brief --lang tg --kind new-game --controls touch --format markdown --prompt "Бозии хурди ҷамъ кардани ситораҳо."
```

The deterministic brief (including all four planning profiles and neutral
choices) supports 15 languages. The static guide and opt-in human-readable
configuration and static verification summaries currently support these 12:
English (`en`), Tajik (`tg`), Russian (`ru`), Uzbek Latin (`uz`), Turkish
(`tr`), Spanish (`es`), French (`fr`), German (`de`), Portuguese (`pt`),
Italian (`it`), Indonesian (`id`) and Azerbaijani Latin (`az`). Briefs also
support Simplified Chinese (`zh`), Hindi (`hi`) and Japanese (`ja`).
This is local deterministic text, not model-response translation.
Check each installed command's `--help` for its own available languages.
For example, draft a Japanese brief with work type and input left open:

```bash
pixelforge brief --lang ja --kind undecided --controls undecided --format markdown --prompt "小さな庭のピクセルパズルを作る。"
```

It prints three unchecked acceptance items without deciding requirements,
generating game assets or sending the request. To record explicitly agreed
choices, for example, draft an Italian brief:

```bash
pixelforge brief --lang it --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown --prompt "Pianifica un piccolo rompicapo in pixel art: porta il seme al vaso."
```

This is an editable plan with eight unchecked acceptance items, not a built
or tested puzzle game. Guide/brief default to English; `check-config` and
`verify` default to full JSON, not localized text. Briefs preserve the original
request and canonical machine-readable fields. CLI flags, argparse help and
parser errors stay English; the opt-in `verify --lang` view also localizes
exceptional verification failures. This does not translate model replies or
generated game text. The
localization tests check catalog completeness and behavior, not native-speaker
editorial certification.

For a sprite animation change, choose its planning profile explicitly if
`pixelforge brief --help` lists `--profile`:

```bash
pixelforge brief --lang tg --kind feature --controls both --profile sprite-animation --format markdown --prompt "Барои қаҳрамон аниматсияи роҳгардӣ илова кун."
```

This adds one localized sprite-animation design section and two unchecked
acceptance items (frame alignment/order and playback timing/transitions). It
asks for decisions, not completed animation assets or gameplay. See
[planning sprite animations](docs/AGENT_WORKFLOW.md#plan-a-sprite-animation).

For an existing tilemap problem, choose the tilemap profile explicitly:

```bash
pixelforge brief --lang tg --kind fix --controls both --profile tilemap --format markdown --prompt "Дар харитаи боғ канори тайлҳоро рост ва бархӯрдҳоро дуруст кун."
```

It adds decisions for logical grid, tileset IDs, layer order and collision
rules, plus two unchecked grid/import-alignment and collision/boundary
checks. No map is generated or imported. See
[planning tilemaps](docs/AGENT_WORKFLOW.md#plan-a-tilemap).

For a scene transition or restart problem, choose the scene lifecycle profile:

```bash
pixelforge brief --lang tg --kind fix --controls both --profile scene-flow --format markdown --prompt "Пас аз бозоғозӣ хол бояд сифр шавад; саҳнаҳои дигар ва идоракунӣ бетағйир монанд."
```

It adds one localized scene lifecycle section and two unchecked acceptance
items: transition/active-scene input behavior and correct reset or persistence
of state. Only plan scene roles and pause/resume when in scope; no scenes
or code are created. See
[planning scene flow](docs/AGENT_WORKFLOW.md#plan-scene-flow).

For a stuck-input or control usability problem, choose the input-accessibility
profile explicitly when `brief --help` lists it:

```bash
pixelforge brief --lang tg --kind fix --controls both --profile input-accessibility --format markdown --prompt "Ҳангоми раҳо кардани тугма ҳаракат қатъ шавад; идоракунии боқимонда бетағйир монад."
```

It adds one localized design section and two unchecked acceptance items:
input binding/release/cancel/recovery and usability at the smallest intended
viewport. Plan only the selected keyboard/touch modes; gamepad is a design
consideration only when explicitly requested, not a new `--controls`
option or verified device support. No code, assets or controls are generated
or tested. See [planning controls and accessibility](docs/AGENT_WORKFLOW.md#plan-input-and-accessibility).

### 1. Generate, check, and play a game

No model or API key is needed for this step. The starter uses Node.js and npm; CI builds it with Node.js 24. Run these commands from the PixelForge checkout:

```bash
pixelforge init --engine phaser --name "Star Runner" --output ./star-runner
pixelforge verify --workspace ./star-runner
npm --prefix ./star-runner install
npm --prefix ./star-runner run build
```

The final directory name in `--output` must use lowercase letters, digits, and
internal hyphens (parent names can contain spaces). Invalid project directory names
are rejected before any parent directories are created.

Run `verify` before installing dependencies. It checks the project structure and does not install packages, run code, or write files. On a fresh starter, the missing-lockfile warning is expected and does not fail verification. A passing check is not a successful build: `npm run build` compiles the starter into `star-runner/dist/`. The install needs npm registry access or a populated cache; add `--offline` to the install command to use only the cache.

To play the build you just made, serve `dist/` with the starter's local preview:

```bash
npm --prefix ./star-runner run preview -- --host 127.0.0.1 --strictPort
```

Open the local URL printed by Vite to play with keyboard or touch, then press Ctrl+C to stop preview. Preview is for checking the built files on this computer, not for deployment. If the port is already in use, add `--port 4174` or choose another free port.

While editing the game, use `npm --prefix ./star-runner run dev` instead. It serves the source with live updates; rebuild before previewing those edits. Both commands can run from the PixelForge checkout, so `./star-runner` stays the right path for the next steps.

### 2. Connect a model when you need AI assistance

PixelForge uses a replaceable OpenAI-compatible chat-completions endpoint.
For `plan`, choose a model that supports text chat completions. For `ask`,
choose a server and model that support the supplied JSON tool schemas and tool
calls; an OpenAI-compatible URL alone does not guarantee tool use. For example,
your own local model server may expose an endpoint at `http://localhost:11434/v1`.

Set the endpoint and the actual model name available to you. These are example
settings; substitute your own supported local or hosted values.

```bash
export PIXELFORGE_BASE_URL="http://localhost:11434/v1"
export PIXELFORGE_MODEL="your-tool-capable-model"
pixelforge check-config
```

For a hosted endpoint, set the appropriate HTTPS URL and provide credentials
privately in the environment if your provider requires them. Do not put API keys
in generated games or committed files. `check-config` checks local settings only;
it does not validate credentials or model availability. It keeps JSON output
by default; use `pixelforge check-config --lang tg` (or `--language tg`)
for a readable status in a language listed by `check-config --help`. For
a UTF-8-aware reader or redirected output when the current text stream
cannot encode that language, explicitly choose:

```bash
pixelforge check-config --lang tg --utf8
```

The flag writes UTF-8 bytes to the existing stdout buffer, not a new file
or a changed terminal configuration. It requires `--lang` and an open
binary stdout stream. Without it, the original text behavior is unchanged;
omit `--lang` for the original full JSON. The localized view does not expose
raw model names, endpoint values or credentials. Local validation and its
result exit status remain unchanged: 0 if settings pass, 2 if they need changes. Optional
`pixelforge diagnose` makes real requests to your configured endpoint and may
incur provider usage or cost. Neither command is needed for offline planning or
scaffolding.

### 2a. Ask for a workspace-free planning draft

When you want the configured model to interpret an ordinary 2D pixel-art
game idea before a project exists, use `plan` explicitly. For example:

```bash
pixelforge plan --prompt "Барои Android бозии хурди пикселӣ бисоз: бо ламс тухмро ба гулдон расон. Шумораи сатҳҳо ва рангҳо ҳанӯз муайян нашудаанд."
```

This sends the supplied text and a specialized planning instruction to your
configured model using one application-level chat-completion call. Provider
charges may apply. No workspace or project files are read or created, no
tool schemas are sent. Returned text is not executed; the command creates
no code files, game assets or run traces and performs no builds or tests.
Unexpected tool
calls exposed by the adapter are rejected instead of dispatched. The
existing transport and response limits apply; there is no agent loop,
retry or automatic follow-up at the application level.

The model is asked to distinguish explicit requirements from assumptions,
interpret the work type, propose the relevant core loop, controls, scenes
and pixel-art limits, leave undecided quantities open, and list unchecked
acceptance tests. Its answer is labeled a planning draft, not validated
understanding, completed code or a successful game. Review and correct it.
The model is asked to reply in the requested language, but the quality
and language of real model replies depend on that model. Do not put
credentials or sensitive project data in the request.

To send text that you have explicitly reviewed, `plan --stdin` accepts
piped UTF-8 input (up to 64 KiB including an optional leading BOM).

To examine the exact request messages before deciding whether to send them,
use an offline preview:

```bash
pixelforge plan --preview --prompt "Барои Android як муаммои пикселӣ ба нақша гир."
```

The preview prints an ASCII-safe JSON array with only the public PixelForge
planning instruction and your literal supplied user text on stdout; stderr
states that no provider was contacted. The same validated message builder
is used when `plan` actually sends a request. No model settings, endpoint,
credentials, tool schemas, project files or model replies are included.
This is not an AI-generated plan or a provider availability check. You may
also explicitly pipe the reviewed text to `plan --preview --stdin` under
the same input limit. Your prompt itself may contain sensitive text;
review the JSON locally before sharing or redirecting it. Remove
`--preview` only when you intentionally want to send the prompt to your
configured model, which may charge.

For deterministic planning with no provider request, use `brief` instead;
for review of an actual existing workspace, use `ask --read-only`.
Nothing in a `plan` reply is automatically applied to a project. See
[the model-assisted planning acceptance tests](docs/DEVELOPMENT.md#model-assisted-planning-acceptance)
and [the scripted example](docs/AGENT_WORKFLOW.md#optional-ask-a-model-for-a-draft-before-creating-a-workspace)
for mock-only evidence of the command's behavior.

### 3. Review first, then approve a focused change

The read-only option uses your configured model but only exposes guarded
listing and reading tools. It requires an existing project and writes no edits
or local run trace.

```bash
pixelforge ask --read-only --workspace ./star-runner --prompt "Inspect the restart flow and propose a fix. Preserve controls and scoring."
```

If you need a compact record of what the read-only agent actually did,
check that `pixelforge ask --help` offers `--review-evidence`:

```bash
pixelforge ask --read-only --review-evidence --workspace ./star-runner --prompt "Inspect the restart flow and propose a fix. Preserve controls and scoring."
```

The reply remains on stdout. The opt-in JSON record on stderr gives
fixed tool-result counts, final-reply status, and explicitly marks static
verification, build, gameplay and device tests as `not_run`. A successful
read or final reply is not proof of a correct fix. No extra tool calls,
permissions or project trace are added; the configured model is still
contacted. See the [evidence guide and example](docs/AGENT_WORKFLOW.md#read-review-evidence)
before sharing the record or interpreting it as a test result.

Once you review the proposal, run normal `ask` on a clean project copy or under
version control to implement the specific change you approve.

```bash
pixelforge ask --workspace ./star-runner --prompt "Add a visible restart button that resets the game. Preserve controls and scoring."
```

Use `--stdin` instead of `--prompt` to send a reviewed UTF-8 text prompt
(up to 64 KiB; optional leading UTF-8 BOM). In a POSIX shell, for example:

```bash
pixelforge ask --read-only --workspace ./star-runner --stdin < reviewed-request.txt
```

The prompt and requested project text reach your configured model even in
read-only mode. Select a project appropriate to share with that provider.
Review the returned plan or diff, run `verify`, rebuild, and play the actual
changed game before accepting a fix. `ask` does not automatically load an
offline brief or guarantee that the code builds.

## Command reference

| Command | Purpose | Model / provider access |
|---|---|---|
| `pixelforge guide --lang tg` | Static localized example commands and model/offline distinctions | None |
| `pixelforge brief --prompt "..."` | Editable offline design and acceptance checklist; JSON or Markdown | None |
| `pixelforge plan --prompt "..."` | Specialized text-only planning draft; no workspace or tools | Explicit model request; possible provider cost |
| `pixelforge plan --preview --prompt "..."` | Examine only the public planning instruction and supplied user text as JSON; no model reply | None |
| `pixelforge init --name "My Game" --output ./my-game` | Generate a new Phaser 3 starter | None |
| `pixelforge inspect --workspace ./my-game --json` | Bounded project-relative file list | None |
| `pixelforge verify --workspace ./my-game` | Read-only static verification; default JSON or localized text with `--lang`, optional explicit UTF-8 output with `--utf8` | None |
| `pixelforge check-config` | Check model settings locally; default JSON or localized text with `--lang`, optional explicit UTF-8 stdout with `--utf8`; exit 2 if settings need changes | None |
| `pixelforge diagnose` | Probe configured provider capabilities | Real provider requests |
| `pixelforge ask --read-only --workspace ./my-game --prompt "..."` | Model-assisted review of an existing project | Yes |
| `pixelforge ask --read-only --review-evidence --workspace ./my-game --prompt "..."` | Same review, with fixed aggregate JSON evidence on stderr | Yes |
| `pixelforge ask --workspace ./my-game --prompt "..."` | Model-directed changes within a workspace | Yes |

Use `pixelforge --help` or `pixelforge COMMAND --help` for exact options.
`brief`, `plan` and `ask` each accept one of `--prompt` or `--stdin`.

### Read a file listing

Use the text listing for a quick look or JSON when a script needs exact names:

```bash
pixelforge inspect --workspace ./my-game
pixelforge inspect --workspace ./my-game --json
```

JSON output is an object with a `files` array of project-relative path strings.
For example: `{"files": ["index.html", "src/main.js"]}`. The text listing puts
each path on one line, escaping nonprinting characters when necessary.

Both forms show at most 200 eligible files. If the listing is partial, the
command still succeeds and writes a warning to stderr, leaving JSON on stdout
parseable. Inspect a narrower subfolder when you need to see more. Use
`verify` for project structure checks rather than treating a listing as a
build or validity check.

### Read a verification report

Run `pixelforge verify --workspace ./star-runner` before installing dependencies. By default it prints full JSON with an overall `ok` value and individual `checks`, each with a name, result and detail.

If `pixelforge verify --help` lists `--lang`, choose a compact human-readable
summary in a language listed by `verify --help`:

```bash
pixelforge verify --workspace ./star-runner --lang tg
```

This displays the same recorded static-check outcome, recognized check
categories and counts of passes, blocking failures and advisories. A
missing/empty lockfile is advisory, not a blocking failure. The check
may stop early, so unreported checks are not passes. Text omits filesystem
paths, filenames and detailed diagnostics; omit `--lang` for unchanged
full JSON (including details for local troubleshooting). Even explicit
`--lang en` selects text. A recorded passing result exits 0 and a
recorded failed check result exits 2; invalid arguments or an unsupported
terminal encoding can also return 2. If verification raises an exceptional
failure before producing a result, exit 1 remains unchanged. With
`--lang`, stderr gives a fixed localized no-result message without raw
technical details. Omit the language option for the original diagnostic
(which may contain a local path); use it only for local troubleshooting.
Use a UTF-8 terminal for localized text. For a UTF-8-aware reader or
redirected output with an incompatible text stream, explicit `--utf8`
requires `--lang` and writes to the existing open binary stdout buffer:

```bash
pixelforge verify --workspace ./star-runner --lang tg --utf8
```

It also writes localized exceptional errors to an existing binary stderr
buffer when available. No stream is created or reconfigured. Invalid flags
or unavailable binary stdout fail before project inspection (exit 2).
Exceptional verification failure still exits 1, as does failure to write
the complete UTF-8 summary. Without `--utf8`, the original text behavior
and fixed English fallback for unencodable exceptional messages remain.
The default JSON, static check rules and their recorded results are unchanged.
No provider request, build, gameplay or physical-device/accessibility test
is performed. See
[reading localized verification](docs/AGENT_WORKFLOW.md#read-a-localized-static-verification).

| Workspace | Exit code | What the JSON reports |
|---|---:|---|
| Fresh Phaser starter without a lockfile | `0` | `ok: true`, `project_type: "phaser"`; the `lockfile` check is false but does not fail the report. |
| Path does not exist | `2` | `ok: false`; the `workspace` check explains the missing directory. |
| More than 2,000 files | `2` | `ok: false`; the `file_count` check stops verification before deeper inspection. |

The file count skips directories named `node_modules` so already-installed npm dependencies do not count toward the limit. A passing report does not run the declared build script or test gameplay; use the build and play steps above for those checks.

Verification checks the manifest shape, build script, entrypoint, Phaser detection, lockfile presence, and HTML module entrypoint. It accepts UTF-8 `package.json` files with or without an initial byte-order mark. Bare `NaN`, `Infinity`, and `-Infinity` are rejected as invalid JSON, just as in npm. A missing or zero-byte `src/main.js` fails verification without reading JavaScript. Missing or zero-byte lockfiles are reported as advisory; verification does not parse lockfile contents. It never installs packages, executes project code, or mutates the workspace.

### Environment variables

| Variable | Meaning | Default |
|---|---|---|
| `PIXELFORGE_BASE_URL` | Configured OpenAI-compatible base URL | `https://api.openai.com/v1` |
| `PIXELFORGE_MODEL` | Actual model name | Required for `plan` and `ask` |
| `PIXELFORGE_API_KEY` | Provider credential | Optional; depends on provider |
| `PIXELFORGE_TIMEOUT` | Request timeout in seconds (1–600) | `60` |
| `PIXELFORGE_MAX_STEPS` | Target agent step limit (1–32) | `8` |

Read-only and normal agent sessions both require suitable configured models;
local versus hosted refers to the endpoint you choose, not to a built-in model.

## Architecture and boundaries

PixelForge keeps the model separate from project tools. Normal `ask` registers
five explicit capabilities:

| Tool | Available in read-only mode? |
|---|---|
| `list_project_files` — list bounded relative paths | Yes |
| `read_text_file` — read guarded text | Yes |
| `write_text_file` — write guarded text | No |
| `verify_project` — static JavaScript/Phaser checks | No |
| `create_phaser_game` — create a new starter directory | No |

The specialized prompts ask the agent to respect an existing project's declared
engine version, distinguish a dependency range from installed-version proof, and
avoid silently mixing Phaser 3 and 4 APIs or migrating engines. This is guidance
to the model, not automatic version certification.

The runtime limits agent steps, tool calls and bytes. A normal run can record
compact metadata in `.pixelforge/traces.jsonl` (not prompts, keys or full file
contents); read-only review does not create a trace. With
`--review-evidence`, read-only review can report aggregate prepared tool
results without recording file paths or contents. Run the separate `verify`
command for static checks in either workflow.

There is no unrestricted shell, subprocess, network-fetch or package-install
tool available to the model. Workspace file operations guard against traversal,
links and common secret/private metadata paths. These controls reduce risk,
but a normal model run can still modify ordinary project files, and the local
process is not an operating-system sandbox. Use a disposable copy or version
control, and avoid exposing private files to a hosted model.

Read the [architecture](docs/ARCHITECTURE.md) and [security notes](docs/SECURITY.md)
for detailed boundaries and limitations.

## Development and verification

```bash
python -m pip install -e ".[dev]"
pytest
ruff check src tests
python scripts/smoke_no_model.py
```

The [multilingual prompt acceptance corpus](tests/fixtures/prompt-acceptance-corpus.json)
contains 36 benign planning requests (three scenarios in 12 languages).
Its offline tests check literal prompt preservation, explicitly chosen
machine fields, deterministic Markdown/JSON checklists and the scripted
read-only request wire. The strict brief registry now requires all 15
locales; the original 36 corpus requests remain covered, with separate
complete brief tests for the three additional languages. Explicit older
9- or 12-locale baseline modes check earlier installed help and retain
the original corpus and wire cases rather than silently shrinking coverage. These
tests are not a benchmark of model understanding, asset quality or gameplay
performance. See
[how to run the corpus](docs/DEVELOPMENT.md#multilingual-prompt-acceptance).

The no-model smoke uses the installed CLI to generate, inspect and verify a
disposable Phaser starter. Its optional npm-cache mode checks an offline
production build; it does not play the game. The
[local development guide](docs/DEVELOPMENT.md) provides exact cache, failure and
timeout guidance. A separate [Chromium starter touch fixture](tests/phaser-touch.md)
checks generated starter behavior in an emulated browser viewport, not general
games, physical phones, or Safari.

The repository's CI is configured for Python 3.11–3.13 tests and a generated
Phaser build. It is not a certificate of the quality of an AI-generated game.

## Roadmap

The current focus is a reliable Phaser workflow. Engine-specific scene/asset
inspection, safe opt-in build adapters, general browser playtesting, Godot 4
and Pygame adapters, and cross-session memory remain future work.
See the [roadmap](docs/ROADMAP.md) for delivered work and planned milestones.

## License

MIT — free for personal and commercial use.

Created and maintained by [Khayom Abdurahmonov (@Khayom1)](https://github.com/Khayom1).
