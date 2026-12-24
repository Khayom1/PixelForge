# Architecture

PixelForge separates model reasoning from project execution. The selected
model is replaceable; registered tools and verification rules remain
application-owned.

## Command paths

- **Offline:** `brief` produces a deterministic design checklist with an optional human-facing language and explicit sprite-animation planning profile; `init`
  generates a Phaser starter; `inspect` and `verify` are bounded, read-only
  project checks. `check-config` validates local model settings without
  verifying credentials or availability. None contacts a model.
- **Provider diagnostics:** `diagnose` makes bounded capability requests to
  the configured endpoint. It does not run the agent loop; it does not prove
  that a particular model can reliably use tools.
- **Agent sessions:** `ask` explicitly sends the supplied prompt to the
  configured model and runs the registered tool-calling loop. The
  `--read-only` mode requires an existing workspace and exposes only guarded
  listing and text reads. Normal sessions additionally expose guarded writes,
  static verification and Phaser scaffolding.

## Agent request lifecycle

1. Validate the explicitly supplied prompt and model configuration.
2. Select a user-chosen workspace and compatible chat-completions endpoint.
3. Inject the specialized 2D-game system prompt (review prompt for read-only),
   including guidance to respect the evidenced engine version rather than
   silently migrate dependencies.
4. Send messages and registered JSON tool schemas to the provider.
5. Dispatch only registered, bounded tool requests; workspace file operations
   enforce path, file-size and common secret-path boundaries.
6. Return tool results to the model. Stop at a final answer or applicable
   runtime limit.
7. In normal mode, append compact run metadata to
   `.pixelforge/traces.jsonl`. The trace does not contain prompts, keys or full
   file contents. Read-only mode creates no run trace.

The configured provider receives prompt and requested file text, even in
read-only mode. A model reply is not proof that a change compiles or plays
correctly. Use the separate verification and local build steps.

## Components

| Component | Responsibility |
|---|---|
| `brief.py` | Offline planning/checklist generation, including explicitly selected planning profiles |
| `brief_i18n.py` | Human-facing localized brief text; canonical fields and request preserved |
| `provider.py` | Chat-completions transport and response parsing; compatible tool-capable model required for agent tooling |
| `prompts.py` | Specialized 2D-game and review system prompts |
| `runtime.py` | Bounded agent loop, tool dispatch and normal-run tracing |
| `tools.py` | Explicit normal and read-only capability registries |
| `workspace.py` | Workspace filesystem boundary and guarded text policy |
| `verify.py` | Bounded static JavaScript/Phaser structure checks |
| `cli.py` | User entry point and command routing |
| `config.py` | Environment settings and offline config check |

## Design principles

- **A narrow tool surface.** No unrestricted shell, package installation or
  network-fetch tool is exposed to the model.
- **Provider choice, not universal compatibility.** A compatible API must
  support the required message and tool-call behavior for agent functionality.
- **Deterministic scaffolds.** The generated Phaser starter is an editable
  playable project fixture after dependency installation and build.
- **Bounded operations.** File, byte, step and tool-call limits and guarded
  workspace operations reduce risk; they are not OS-level isolation.
- **Honest verification.** Static checks, actual build results, and gameplay
  evidence are different.

## Future engine adapters

Future adapters should inspect and validate project structure, perform
explicit opt-in builds/exports in isolated environments, launch appropriate
test sessions, and collect diagnostics. An adapter must never claim a
successful build without an actual engine result.
