# PixelForge

![PixelForge project illustration, not a gameplay screenshot](assets/pixelforge-banner.svg)

**An open-source AI agent specialized in 2D pixel-art game development.**

Turn an ordinary game-development request into a structured brief, preview the
instructions sent to your chosen model, review an existing project, and make
focused changes to editable source files. PixelForge provides game-specific
planning and project tools through a command-line interface. It is not itself
a game, a universal game engine, or a hosted game-building service.

[![CI](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Python 3.11+ | Phaser 3 / Vite | v0.2.0 | 15 localized output languages**

[Quick start](#quick-start) |
[What you can do today](#what-you-can-do-today) |
[Planning options](#planning-options) |
[Languages](#languages) |
[Command reference](#command-reference) |
[Architecture](#architecture-and-boundaries) |
[Roadmap](docs/ROADMAP.md)

## What you can do today

| Development stage | Offline workflow | Optional model assistance |
|---|---|---|
| Define requirements | Editable JSON or Markdown brief with open decisions and acceptance checks | Text-only, workspace-free `plan` |
| Review the request | Inspect exactly what the planning endpoint would receive with `plan --preview` | Send only when you choose to run `plan` |
| Create a project | Generate an editable Phaser 3 starter with keyboard and touch controls | Request a scaffold or approved changes |
| Inspect and review | Bounded file listing and static project validation | Read-only review using guarded project reads |
| Implement and validate | Edit, build, and test the source yourself | Guarded model-directed text edits and static verification |

The existing Phaser scaffold is a small playable platformer example. The agent
does not guarantee a complete game from a one-sentence request, engine
compatibility, model accuracy, or a successful build. You retain control over
the project, the configured provider, and when to accept changes.

## Quick start

Python 3.11 or newer is required. The Python runtime has no third-party
dependencies. Node.js and npm are needed only for the starter build and play
steps; the checked-in CI configuration uses Node.js 24.

```bash
git clone https://github.com/Khayom1/PixelForge.git
cd PixelForge
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
pixelforge --version
```

On Windows PowerShell, activate the environment with
`.venv\Scripts\Activate.ps1` instead of the `source` command. Source acquisition
and installation may require package downloads. Once installed, offline
planning, scaffolding, inspection and static verification do not contact a model.

### 1. Start with an offline brief

No model or API key is needed. Keep uncertain decisions open explicitly:

```bash
pixelforge brief --kind undecided --controls undecided --format markdown --prompt "Make a small pixel-art puzzle about guiding a seed to its pot."
```

This produces an editable design draft with three unchecked acceptance
items. It preserves the literal idea without guessing the task type, target
input, or game requirements. Omit `--format markdown` for structured JSON.
The two choices can be left open independently; if you omit them entirely,
the existing defaults are `feature` and `both`, with explicit disclosures.

When the design choices are agreed, record them in the brief:

```bash
pixelforge brief --kind new-game --controls touch --genre puzzle --layout portrait --tile-size 16 --canvas-size 192x320 --palette-size 12 --format markdown --prompt "Plan a small portrait pixel-art puzzle in which the player taps tiles to guide a seed to its pot."
```

This example has eight unchecked acceptance items. It does not generate
artwork, write a project, infer requirements, or test a game. Review and
edit the result before implementation.

For a longer reviewed UTF-8 prompt, use `brief --stdin` with an input file
you explicitly select. `brief`, `plan`, and `ask` each accept either
`--prompt` or `--stdin`; the input limit is 64 KiB of UTF-8, including an
optional leading byte-order mark for piped input.

### Preview the model request without sending it

Inspect the exact planning messages offline, without a configured model:

```bash
pixelforge plan --preview --prompt "Plan a small Android pixel-art puzzle: tap tiles to guide a seed to its pot. Leave the number of levels and colors undecided."
```

The preview prints ASCII-safe JSON containing only the public PixelForge
planning instruction and your literal user message. It uses the same
validated message builder as `plan` and does not read model settings,
contact an endpoint, inspect a workspace, or generate a model answer.
The text itself may contain private information; review it locally before
sharing or saving it.

### 2. Connect a model when you need AI assistance

This step is optional. PixelForge uses a compatible OpenAI-style
chat-completions endpoint that you configure. A text-chat model is sufficient
for `plan`; project-based `ask` also requires support for the supplied JSON
tool schemas and tool calls. A compatible endpoint URL alone does not prove
that the selected model supports tools.

For example, your own local model server may expose an endpoint at
`http://localhost:11434/v1`. Substitute your actual endpoint and model name:

```bash
export PIXELFORGE_BASE_URL="http://localhost:11434/v1"
export PIXELFORGE_MODEL="your-tool-capable-model"
pixelforge check-config
```

For a hosted model, use the appropriate HTTPS endpoint and provide any required
credential privately in the environment. Never put API keys in prompts,
generated projects, or committed files.

| Environment variable | Purpose | Default |
|---|---|---|
| `PIXELFORGE_BASE_URL` | Compatible chat-completions base URL | `https://api.openai.com/v1` |
| `PIXELFORGE_MODEL` | Name of a model available at that endpoint | Required for `plan` and `ask` |
| `PIXELFORGE_API_KEY` | Provider credential, if required | Not set |
| `PIXELFORGE_TIMEOUT` | Request timeout in seconds (1-600) | `60` |
| `PIXELFORGE_MAX_STEPS` | Agent step limit, clamped to 1-32 | `8` |

`check-config` validates recognized local settings without reading a key or
contacting the provider. It does not validate credentials or model availability.
The optional `pixelforge diagnose` command does make real capability requests
to the configured endpoint and may incur provider charges.
See [provider diagnostics](docs/PROVIDER_DIAGNOSTICS.md) for how to read the independent results and their limits.

### 3. Request a text-only planning draft

After reviewing the preview and choosing to send your idea, remove
`--preview`:

```bash
pixelforge plan --prompt "Plan a small Android pixel-art puzzle: tap tiles to guide a seed to its pot. Leave the number of levels and colors undecided."
```

This explicitly sends your text and the specialized planning instruction to
your configured provider in one application-level completion call. Provider
charges may apply. The model is asked to distinguish requirements from
assumptions, work type, core loop, controls, scenes, pixel-art constraints
and unchecked acceptance tests.

The returned text is a planning draft, not validated understanding or
completed work. No tools or tool schemas are provided, no project files
are read or created, and no response is executed or automatically applied.
There is no agent loop, retry, or automatic follow-up at the application
level. Unexpected tool calls exposed by the adapter are rejected. Model
response quality and language depend on your selected model.

See the [model-assisted planning workflow](docs/AGENT_WORKFLOW.md#optional-ask-a-model-for-a-draft-before-creating-a-workspace)
and [scripted acceptance tests](docs/DEVELOPMENT.md#model-assisted-planning-acceptance)
for explicitly mock-only evidence.

### 4. Generate, verify, and play a starter

Scaffolding does not require a model. The create-only starter publication
requires a Linux environment with descriptor-relative filesystem operations
and native no-replace directory publication. Unsupported environments fail
closed, rather than fall back to a weaker publication operation. Native
Windows/macOS compatibility is not established for this reviewed path. See
[scaffold publication and recovery](docs/SCAFFOLD_PUBLICATION.md).

From the PixelForge checkout:

```bash
pixelforge init --engine phaser --name "Star Runner" --output ./star-runner
pixelforge verify --workspace ./star-runner
npm --prefix ./star-runner install
npm --prefix ./star-runner run build
```

The final output directory name must use lowercase letters, digits, and
internal hyphens. Parent directory names may contain spaces. A fresh starter
has no lockfile yet; that advisory does not fail verification.

The static verification report is not a build result. The install step uses
the npm registry or an existing cache; add `--offline` for cache-only install.
The build compiles the project into `star-runner/dist/`.

Serve those explicitly built files using the local preview:

```bash
npm --prefix ./star-runner run preview -- --host 127.0.0.1 --strictPort
```

Open the local URL printed by Vite, then press Ctrl+C to stop the server.
Choose a free port with `--port 4174` if necessary. For source editing, use
`npm --prefix ./star-runner run dev` and rebuild before previewing the changed
production files. Local preview is not deployment.

### 5. Review before making project changes

Use an existing project and a configured tool-capable model. Read-only review
exposes only guarded listing and text reads; it creates no edits or local run
trace. The prompt and any permitted requested text reach the configured
provider, so select only a project appropriate to share with that provider.

```bash
pixelforge ask --read-only --workspace ./star-runner --prompt "Inspect the restart flow and propose a fix. Preserve controls and scoring."
```

For aggregate evidence of the review, use:

```bash
pixelforge ask --read-only --review-evidence --workspace ./star-runner --prompt "Inspect the restart flow and propose a fix. Preserve controls and scoring."
```

The reply remains on stdout. The optional fixed JSON record on stderr
reports prepared tool-result counts and final-reply status. Static checks,
build, gameplay and device tests are explicitly marked `not_run`.
A successful read or final reply is not proof that the proposed fix works.
The record adds no extra tools or permissions. Read the
[review evidence guide](docs/AGENT_WORKFLOW.md#read-review-evidence)
before sharing or interpreting it as a test result.

After you approve a specific change, use normal `ask` on a clean project copy
or under version control:

```bash
pixelforge ask --workspace ./star-runner --prompt "Add a visible restart button that resets the game. Preserve controls and scoring."
```

Normal `ask` can modify ordinary project files. It does not automatically
load an offline brief or guarantee a successful build. Review the diff,
run `verify`, rebuild, and actually play the changed game before accepting
the implementation.

To pass an explicitly reviewed request from a file:

```bash
pixelforge ask --read-only --workspace ./star-runner --stdin < reviewed-request.txt
```

## Planning options

Only supply optional values when they are agreed. The deterministic brief
does not infer game mechanics, geometry, devices, or assets from your text.

| Option | Explicit choices or limits |
|---|---|
| `--kind` | `new-game`, `feature`, `fix`, or `undecided` |
| `--controls` | `keyboard`, `touch`, `both`, or `undecided` |
| `--genre` | `platformer`, `top-down`, `puzzle` |
| `--layout` | `portrait`, `landscape`, `auto` |
| `--tile-size` | 1-256 logical pixels per square tile |
| `--canvas-size` | Logical width and height, 1-4096 pixels per axis |
| `--palette-size` | 1-256 opaque colors; transparency is separate |
| `--asset-source` | `original`, `authorized`, or `undecided` (visual asset provenance planning only) |
| `--profile` | One optional design profile from the table below |
| `--format` | `json` (default) or `markdown` |

Each optional profile adds a focused design section and two unchecked
acceptance items without producing assets or code.

| Planning profile | What it helps you evaluate |
|---|---|
| [`sprite-animation`](docs/AGENT_WORKFLOW.md#plan-a-sprite-animation) | Frame geometry, atlas order, timing, playback and transitions |
| [`tilemap`](docs/AGENT_WORKFLOW.md#plan-a-tilemap) | Logical grid, layer order, tile identifiers, imports and collision rules |
| [`scene-flow`](docs/AGENT_WORKFLOW.md#plan-scene-flow) | Entry and exit triggers, transitions, restart and state ownership |
| [`input-accessibility`](docs/AGENT_WORKFLOW.md#plan-input-and-accessibility) | Input bindings, release/cancellation, recovery and control usability |
| [`camera-scaling`](docs/AGENT_WORKFLOW.md#plan-camera-framing-and-pixel-art-scaling) | Logical viewport, crisp pixel scaling, camera framing, bounds and HUD stability |

For example, plan a feature without creating animation assets:

```bash
pixelforge brief --kind feature --controls both --profile sprite-animation --format markdown --prompt "Plan a walking animation for the player. Preserve the existing sprite scale and unrelated animations."
```

For a camera or pixel-scaling design question, choose the separate profile:

```bash
pixelforge brief --kind feature --controls both --profile camera-scaling --format markdown --prompt "Plan crisp pixel-art camera framing and keep existing controls unchanged."
```

It asks for logical viewport and pixel-alignment decisions, and camera
movement details only if movement is requested. Its two unchecked items
cover scaling/fit and the relevant framing/HUD behavior. Unknown zoom
and dimensions remain open; this profile does not implement a camera or
verify any actual display, device, or rendering quality.

Record the intended source of visual assets separately, only when it is
an explicit design decision:

```bash
pixelforge brief --kind feature --controls both --asset-source authorized --format markdown --prompt "Plan garden sprites using existing artwork only after checking its license."
```

This adds one visual-asset provenance section and one unchecked acceptance
item. The `authorized` choice means permission must be verified for the
intended use; it is not proof of permission or a license finding. Choose
`original` to plan original art or `undecided` to leave the source open.
Omission produces the original brief without an `asset_source` field.
No assets are acquired, generated, opened or certified. See
[planning visual asset provenance](docs/AGENT_WORKFLOW.md#plan-visual-asset-provenance).

Unknown values remain open. Existing-project checks are conditional when
the work type is undecided. Gamepad support is not a new concrete
`--controls` option or a verified device capability. JSON consumers should
allow the opt-in string value `undecided` in the existing `kind` and
`controls` fields. The original request and canonical values are preserved.

## Languages

The static guide, deterministic brief (all five planning profiles and neutral
choices), and opt-in human-readable configuration and verification summaries
support the following languages.

| Language | Code | Language | Code | Language | Code |
|---|---|---|---|---|---|
| English | `en` | Tajik | `tg` | Russian | `ru` |
| Uzbek (Latin) | `uz` | Turkish | `tr` | Spanish | `es` |
| French | `fr` | German | `de` | Portuguese | `pt` |
| Italian | `it` | Indonesian | `id` | Azerbaijani (Latin) | `az` |
| Simplified Chinese | `zh` | Hindi | `hi` | Japanese | `ja` |

Use `--lang` or `--language` with a locale listed by the installed command's
help. For example, print the English guide:

```bash
pixelforge guide --lang en
```

The guide lists examples, including the offline request preview and a
separate optional model-planning request; it does not run them or inspect
project/model settings. See [choosing a planning output](docs/PLANNING_OUTPUTS.md)
for the difference between a local brief, preview messages and a model draft. English is the default for `guide` and `brief`; `check-config`
and `verify` default to full JSON. Their opt-in text reports omit raw
settings, paths or detailed diagnostics. CLI names, flags, argparse help
and usage errors remain English. Localized text does not translate the
literal request, model responses, or generated game content, and native
editorial quality has not been independently certified.

When your ordinary text stream cannot represent the selected language,
`guide --utf8` or `brief --format markdown --utf8` can explicitly write
UTF-8 to an existing open binary stdout buffer. The brief flag requires
Markdown; default JSON remains unchanged. Neither flag changes terminal
encoding or opens output files. See the
[localized UTF-8 output guide](docs/UTF8_OUTPUT.md) for byte-preserving
redirection, supported-version checks and exit codes.

Explore [first steps in all 15 languages](docs/FIRST_STEPS.md) and the
[complete localized planning examples](docs/AGENT_WORKFLOW.md). For existing-game fixes, start with
[save compatibility planning](docs/SAVE_PLANNING.md),
[timing, pause, and rhythm planning](docs/TIMING_PLANNING.md), or
[repairing touch selection after scrolling](docs/AGENT_WORKFLOW.md#repair-touch-selection-after-scrolling). For repeated completion or incorrect retry, use the [level progression recipe](docs/PROGRESSION_PLANNING.md). For generated puzzles, see the
[reproducible layout planning recipe](docs/PROCEDURAL_LAYOUT_PLANNING.md). For pickup or item-count bugs,
see [inventory planning](docs/INVENTORY_PLANNING.md). For repeated conversation choices, see the
[dialogue planning recipe](docs/DIALOGUE_PLANNING.md). For tutorial skip, replay, and practice state, use the [tutorial planning recipe](docs/TUTORIAL_PLANNING.md). For competing object prompts, see [contextual interaction planning](docs/INTERACTION_PLANNING.md).
For directional collision and drop-through, see [one-way platform planning](docs/PLATFORM_PLANNING.md).

## Command reference

| Command | Purpose | Provider access |
|---|---|---|
| `pixelforge guide` | Static localized command examples; optional explicit UTF-8 output | None |
| `pixelforge brief --prompt "..."` | Deterministic, editable design brief; optional explicit UTF-8 Markdown | None |
| `pixelforge plan --preview --prompt "..."` | Offline preview of the two request messages | None |
| `pixelforge plan --prompt "..."` | Workspace-free, specialized model planning draft | Explicit model request |
| `pixelforge init --name "My Game" --output ./my-game` | Generate a Phaser 3 starter | None |
| `pixelforge inspect --workspace ./my-game --json` | Bounded project-relative file list | None |
| `pixelforge verify --workspace ./my-game` | Read-only static verification; JSON or localized text | None |
| `pixelforge check-config` | Validate recognized local settings; JSON or localized text | None |
| `pixelforge diagnose` | Probe configured provider capabilities | Real provider requests |
| `pixelforge ask --read-only --workspace ./my-game --prompt "..."` | Model-assisted read-only review | Explicit model requests |
| `pixelforge ask --read-only --review-evidence --workspace ./my-game --prompt "..."` | Same review with fixed aggregate evidence | Explicit model requests |
| `pixelforge ask --workspace ./my-game --prompt "..."` | Model-directed guarded project changes | Explicit model requests |

Use `pixelforge --help` or `pixelforge COMMAND --help` for the exact installed
options. Model-consuming commands may incur provider charges.

### Read a file listing

```bash
pixelforge inspect --workspace ./star-runner
pixelforge inspect --workspace ./star-runner --json
```

Both forms show at most 200 eligible project-relative paths. Partial listings
still succeed and write a warning to stderr; JSON remains parseable on stdout.
Text output escapes nonprinting characters and, in current source revisions,
filenames the terminal cannot represent. JSON preserves exact names. Inspect a narrower folder when
you need more detail. A listing is not a project validation or build.
Check the exit status and output before using a listing. Newer revisions
report incomplete output as an error, distinct from the deliberate 200-path
limit. See [listing output recovery](docs/UTF8_OUTPUT.md#offline-file-listing-output).

### Read a verification report

```bash
pixelforge verify --workspace ./star-runner --lang en
pixelforge verify --workspace ./star-runner --lang en --utf8
pixelforge check-config --lang en --utf8
```

The `verify` JSON report contains the overall `ok` result and each recorded
check. Localized summaries show the same recorded gate, check categories,
passes, blocking failures and advisories. An early stop leaves other checks
unrun; they must not be treated as passes. A missing or empty lockfile is
an advisory, not a blocking failure.

| Verification outcome | Exit code |
|---|---:|
| Recorded passing result, including advisory-only issues | 0 |
| Recorded blocking result, invalid flags or unavailable output encoding | 2 |
| Exceptional failure before a result, or incomplete explicit UTF-8 write | 1 |

Verification checks the manifest, build script declaration, nonempty
entrypoint, Phaser detection, lockfile presence and HTML module entrypoint.
Workspaces exceeding 2,000 counted files fail before deeper inspection;
directories named `node_modules` are skipped in that count. UTF-8 manifests may begin with a byte-order mark.
Nonstandard JSON values such as `NaN` or `Infinity` are rejected. The check
does not execute the build, interpret JavaScript, install dependencies,
parse lockfile contents, or alter the workspace.

For a UTF-8-aware reader or redirected output, `--utf8` with `--lang`
writes to the existing open binary stdout buffer without changing terminal
configuration or opening a new file. Invalid flags and unavailable buffers
fail before settings or project access. The `verify` option also writes
localized exceptional errors to existing binary stderr when available,
otherwise attempts a fixed ASCII diagnostic. Without `--utf8`, the original
text encoding behavior and fixed English exceptional fallback remain.
Omit `--lang` for the original JSON and default diagnostics; detailed
diagnostics may contain local information. See
[localized verification](docs/AGENT_WORKFLOW.md#read-a-localized-static-verification).

`check-config` exits 0 for valid settings or 2 when changes are needed.
It does not test provider availability.

## Architecture and boundaries

PixelForge separates model reasoning from application-owned project tools.
Normal `ask` registers five explicit capabilities:

| Project tool | Read-only mode | Normal mode |
|---|:---:|:---:|
| `list_project_files` - bounded relative path listing | Yes | Yes |
| `read_text_file` - guarded text reads | Yes | Yes |
| `write_text_file` - guarded text edits | No | Yes |
| `verify_project` - static project checks | No | Yes |
| `create_phaser_game` - create a new starter directory | No | Yes |

Specialized prompts ask the model to respect existing engine versions,
distinguish declared dependency ranges from installed-version evidence,
and avoid silently mixing Phaser 3 and 4 APIs or migrating engines. This
is model guidance, not automatic compatibility certification.

The runtime bounds agent steps, tool calls and bytes. Normal runs can
record compact metadata in `.pixelforge/traces.jsonl`, not prompts, keys
or full file contents. Unregistered tool names are recorded only as
`other_requests`. Read-only review creates no trace. There is no
unrestricted shell, subprocess, network-fetch, or package-install tool
available to the model. Guarded workspace operations reduce traversal,
link, and common secret/private-metadata risks, but a normal run can edit
ordinary project files and the process is not an operating-system sandbox.
Use version control or a disposable copy. Review any prompt and project
text before sending it to a hosted model.

See the [architecture](docs/ARCHITECTURE.md) and
[security notes](docs/SECURITY.md) for implementation details and limits.

## Development and verification

```bash
python -m pip install -e ".[dev]"
pytest
ruff check src tests
python scripts/smoke_no_model.py
```

The [versioned acceptance corpus](tests/fixtures/prompt-acceptance-corpus.json)
contains 45 ordinary planning requests across 15 languages and three game
development scenarios. Its deterministic brief and scripted request tests
verify literal prompt preservation, canonical fields, UTF-8 input,
acceptance items and model-request structure. Each brief locale has a
complete 141-message catalog. Explicit older 9- and 12-locale baseline
modes test unsupported options without silently omitting mock wire cases.

The verified runtime baseline `1a9524b` passed 1,287 installed Python tests,
Ruff, both no-model smokes and 20 Chromium starter fixture check groups on
Linux. The optional offline npm-cache smoke checks a generated starter
build, and the separate [browser fixture](tests/phaser-touch.md) exercises
that starter in emulated viewports. These are not benchmarks of live model
understanding, generated game quality, physical devices or Safari.
The CI configuration targets Python 3.11-3.13 and a generated Phaser build.

See the [development guide](docs/DEVELOPMENT.md) for reproducible test
commands, cache-only build instructions, the multilingual
[prompt acceptance workflow](docs/DEVELOPMENT.md#multilingual-prompt-acceptance),
and explicit limits. Contributions are welcome; start with the
[contributing guide](CONTRIBUTING.md).

## Roadmap

The current implementation focuses on a reliable Phaser 3 workflow.
Engine-specific scene and asset inspection, safe opt-in build adapters,
general browser playtesting, Godot 4 and Pygame adapters, and cross-session
memory remain future work. Read the [roadmap](docs/ROADMAP.md) for delivered
features and planned milestones.

## License

Released under the [MIT License](LICENSE) for personal and commercial use.

Created and maintained by [Khayom Abdurahmonov (@Khayom1)](https://github.com/Khayom1).
