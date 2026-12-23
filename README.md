# PixelForge

**Open-source AI agent specialized for 2D game development.**

Works with cloud APIs **and** local models. Turns natural-language ideas into real, editable, playable 2D game projects.

[![CI](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Khayom1/PixelForge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## What it is

PixelForge is a focused AI game engineer. It is not a general chatbot.

It can:

- Create a complete playable Phaser 3 starter (Vite + keyboard + touch)
- Inspect and modify real project files
- Implement features, fix bugs, and improve game logic
- Work with any OpenAI-compatible endpoint (OpenAI, Groq, Together, Ollama, LM Studio, vLLM, etc.)

## Current status (v0.2.0)

| Capability | Status |
|---|---|
| OpenAI-compatible provider (cloud + local) | Done |
| Specialized 2D-game system prompt | Done |
| Bounded tool-calling agent loop | Done |
| Guarded workspace (path / symlink / secrets) | Done |
| Phaser 3 playable starter generator | Done |
| Project summary + file tools | Done |
| CLI (`init`, `ask`, `inspect`, `diagnose`, `verify`) | Done |
| Automated tests + CI | Done |
| Godot / Pygame adapters | Planned |
| Visual / browser testing | Planned |
| Project memory across sessions | Planned |

Honest note: this is a solid foundation, not a finished multi-engine studio.

---

## Quick start

Requires **Python 3.11+**.

```bash
git clone https://github.com/Khayom1/PixelForge.git
cd PixelForge
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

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

### 2. Configure an AI model

**Cloud (example: OpenAI)**

```bash
export PIXELFORGE_BASE_URL="https://api.openai.com/v1"
export PIXELFORGE_MODEL="gpt-4o-mini"
export PIXELFORGE_API_KEY="sk-..."
```

**Local (example: Ollama)**

```bash
export PIXELFORGE_BASE_URL="http://localhost:11434/v1"
export PIXELFORGE_MODEL="qwen2.5-coder:14b"
# API key not required for most local servers
```

**Other local options that work:** LM Studio, llama.cpp server, vLLM, text-generation-webui, any OpenAI-compatible endpoint.

### 3. Ask the agent to modify the game

```bash
pixelforge ask --workspace ./star-runner --prompt "Add a restart button that appears when the player falls."
```

Want to plan before changing code? See [the pixel-art brief walkthrough](docs/AGENT_WORKFLOW.md).

---

## CLI

```bash
pixelforge --version
pixelforge init --name "My Game" --output ./my-game
pixelforge inspect --workspace ./my-game
pixelforge diagnose
pixelforge verify --workspace ./my-game
pixelforge ask --workspace ./my-game --prompt "Make the player jump higher"
```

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

Run `pixelforge verify --workspace ./star-runner` before installing dependencies. It prints JSON with an overall `ok` value and individual `checks`, each with a name, result and detail.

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
| `PIXELFORGE_BASE_URL` | OpenAI-compatible base URL | `https://api.openai.com/v1` |
| `PIXELFORGE_MODEL` | Model name | *(required for ask)* |
| `PIXELFORGE_API_KEY` | API key | optional (needed for most cloud providers) |
| `PIXELFORGE_TIMEOUT` | Timeout in seconds (1–600) | `60` |
| `PIXELFORGE_MAX_STEPS` | Max agent steps (1–32) | `8` |

---

## How it works

1. You give a natural-language instruction.
2. The agent receives a specialized 2D-game system prompt.
3. It inspects the project with tools (`list_project_files`, `get_project_summary`, `read_text_file`).
4. It makes precise file changes with `write_text_file` or creates a new game with `create_phaser_game`.
5. Every run is bounded (steps, tool calls, byte budgets) and leaves a compact JSONL trace.

The model never gets unrestricted shell access. All file operations stay inside the chosen workspace.

---

## Safety

- Path traversal and symlinks are rejected
- Common secret/config paths are blocked
- Tool arguments and results have hard size limits
- Agent steps and tool calls are capped
- API keys stay in environment variables and are never written to the workspace

See [docs/SECURITY.md](docs/SECURITY.md).

---

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

Replay the no-model setup in a temporary workspace using the same Python virtual
environment where you installed PixelForge:

```bash
python scripts/smoke_no_model.py
```

The smoke check confirms that the installed `pixelforge` command is registered, then
generates, inspects, and verifies a fresh Phaser starter. It checks that the
expected verification checks pass individually and that its source stylesheet
exists and is non-empty. It also confirms that removing its entry
point fails verification with exit 2. It checks that inspection and verification do not
change the game or leave new files beside it in the temporary workspace.
It needs only the installed Python package, not a model, Node.js, or network access. By default it does not build
or play the game. If the check says PixelForge is not installed, activate the intended
virtual environment and run `python -m pip install -e .` from the checkout before retrying.

To also check the production build locally, use Node.js/npm and a cache already populated
with the starter dependencies for this platform (for example, by the quick-start install above).
The check verifies that npm locks both Phaser and Vite in the disposable starter before building:

```bash
python scripts/smoke_no_model.py --npm-cache "$(npm config get cache)"
```

This optional check creates a separate temporary starter, installs only from the supplied cache
with package lifecycle scripts disabled, and checks that the generated HTML references non-empty
local JavaScript and CSS build assets. Inactive references in HTML templates or
JavaScript-disabled fallback content do not count. The module script also needs
an explicit closing tag.
The smoke check does not run gameplay or launch a server.

Pass an existing cache directory. Quoted home-relative paths like `--npm-cache "~/.npm"`
are supported. Empty values (such as an unset shell variable), missing paths,
and regular files are rejected before npm runs. The optional build also checks that both
`node` and `npm` are on your PATH before it creates a temporary project. If either is missing,
install the missing tool or omit the flag to run the Python-only checks.

If npm reports `ENOTCACHED`, the optional build check exits with code 1 without downloading.
Retry with the cache used for a successful starter install on the same platform. If you don't
have one, omit `--npm-cache` to run the Python-only checks, or run the quick-start install
separately when network access is available.


Each Python CLI step has a 15-second limit. The smoke check names the step if it
times out; retry when the machine is less busy.

The optional check allows up to 120 seconds each for npm install and build. A timeout names
the stage and exits with code 1; retry when the machine is less busy, or omit `--npm-cache`
for the Python-only checks.

CI tests Python 3.11–3.13 and builds a real Phaser project.

---

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).

Next priorities: bounded project verification, Phaser scene/asset inspection, richer game skills, Godot/Pygame adapters, and safe verification loops.

---

## License

MIT — free for personal and commercial use.

Created and maintained by [Khayom Abdurahmonov (@Khayom1)](https://github.com/Khayom1).
