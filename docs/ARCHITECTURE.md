# Architecture

PixelForge separates model reasoning from project execution. The selected
model is replaceable; registered tools and verification rules remain
application-owned.

## Command paths

- **Offline:** `guide` prints static example commands in 15 languages without
  executing them or reading project/model settings. `brief` produces a
  deterministic design checklist in 15 languages with explicit
  sprite-animation, tilemap, scene-flow, input-accessibility or camera-scaling
  planning profiles.
  Either `kind` or `controls` can explicitly remain `undecided`; omission
  retains the existing disclosed defaults. These neutral questions do not
  classify the prompt, select devices or infer requirements. Optional visual
  asset provenance is a user-selected design question, never permission
  verification or actual asset acquisition. All four
  localized surfaces include Simplified Chinese, Hindi and Japanese in
  addition to the original 12 locales. Each command has its own
  supported-locale registry;
  the guide's brief example follows actual brief availability.
  `init` generates a Phaser starter;
  `inspect` and `verify` are bounded, read-only project checks. The verifier
  defaults to full JSON. An explicit `verify --lang` projects the same recorded
  outcome into one of 15 human-facing languages with known-check passes,
  failures and advisories. It does not run additional checks, re-evaluate the
  gate, print raw details or read model settings. Early-exit checks remain
  unrun. Existing exceptional failures still exit 1 without a result; the
  opt-in text path prints a fixed localized stderr message (English fallback
  for an incompatible terminal), rather than exception details. The original
  default error path is unchanged. Opt-in `verify --lang ... --utf8`
  writes UTF-8 bytes to existing binary stdout and localized exceptional
  errors to binary stderr when available. Missing language or unavailable
  binary stdout fails before project inspection; output write failure
  exits nonzero. It changes no stream encoding or verification rule.
  `check-config` validates local model settings without verifying
  credentials or availability. Its default JSON is unchanged; explicit
  `--lang` presents the same four recognized checks in 15 languages, without
  echoing raw setting values. Explicit `check-config --lang ... --utf8`
  writes the same report as UTF-8 bytes to the existing binary stdout
  stream without changing its encoding or opening files. The original
  text stream and JSON paths are unchanged. None contacts a model.
- **Offline plan request preview:** after the same bounded input validation,
  `plan --preview` prints only the public product planning message and
  explicitly supplied user text as ASCII-safe JSON. It returns before
  reading settings or constructing a provider. No model answer, project
  file access, trace, schemas, ability test or provider request.
- **Workspace-free model planning:** with `plan`, the user explicitly
  submits text. The independent route
  validates input and configured model settings, sends a specialized
  planning system message and the exact user message through the existing
  text-chat adapter, and prints the result with a draft notice. No workspace is constructed or read, no tool schemas are sent,
  no tool calls are dispatched, and no traces, code or assets are created. A parsed tool-call reply or unacceptable text is rejected
  without a draft. The route makes one application-level completion call;
  it does not enter the agent loop or make a follow-up request. Called
  providers may charge; language and plan quality depend on the model.
- **Provider diagnostics:** `diagnose` makes bounded capability requests to
  the configured endpoint. It does not run the agent loop; it does not prove
  that a particular model can reliably use tools.
- **Agent sessions:** `ask` explicitly sends the supplied prompt to the
  configured model and runs the registered tool-calling loop. The
  `--read-only` mode requires an existing workspace and exposes only guarded
  listing and text reads. Normal sessions additionally expose guarded writes,
  static verification and Phaser scaffolding. The optional
  `--review-evidence` flag is accepted only with read-only review; it
  does not change the tool registry or step limits.

## Workspace-free planning path

This path is distinct from the agent lifecycle below. The current
`plan` command follows these steps:

1. Accept one explicit inline prompt or bounded UTF-8 stdin; reject invalid
   input before model configuration or adapter construction. With `--preview`,
   use the exact same validated message builder to print the two request
   messages locally, and return without configuration or provider access.
2. Use the existing environment-based settings and chat-completions adapter
   with two messages (fixed planning instruction and exact user text) and
   an empty tools list (no registry is constructed). For this path the wire
   payload omits the tools and tool-choice fields. Only the user's explicitly submitted text is
   provided as game context; project notes or workspace contents are not
   sent. There are no application-level retries or agent steps.
3. Validate the returned text and reject parsed tool calls, blank content,
   unsafe terminal controls and replies above the existing 128 KiB
   content bound. The success notice identifies a draft and unrun checks.
   The returned text is never executed, applied to a project or fed back
   into the model automatically.

The adapter's existing request/response and configuration limits still
apply. Tests intercept the adapter's transport using synthetic fixtures
rather than any configured real provider. A user can still explicitly
submit sensitive text themselves; this route is not a privacy filter or
a validation of the underlying model. See
[the first-run workflow](AGENT_WORKFLOW.md#optional-ask-a-model-for-a-draft-before-creating-a-workspace).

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
   file contents. Registered tool names are retained for diagnostics;
   unregistered tool names are recorded only as `other_requests`, without
   changing the model's tool-result messages. Read-only mode creates no run trace.

### Optional read-only evidence

The read-only runtime can observe each tool result already prepared for the
next model request, after the existing output-budget decision. The
in-memory counters track success, error or omission across the two
registered read tools and a fixed other-request category. A final reply
sets a status flag; an incomplete run keeps partial counts without
claiming completion or provider receipt of every prepared result. The
record always marks static verification, build, gameplay and device tests
as not run.

When the review loop is entered, the CLI emits this fixed JSON record
on stderr at exit from the loop, including on ordinary runtime errors.
Stdout still carries the normal model reply. Earlier setup errors may
produce no record; stderr may also contain a separate error message.
The optional observer adds no model requests, tool capabilities, trace or
project writes. Its fields include no raw tool results, identifiers,
arguments, prompts or paths. This does not redact the rest of stderr,
model output or provider-bound content. See
[the evidence example](AGENT_WORKFLOW.md#read-review-evidence).

The configured provider receives prompt and requested file text, even in
read-only mode. A model reply is not proof that a change compiles or plays
correctly. Use the separate verification and local build steps.

## Components

| Component | Responsibility |
|---|---|
| `brief.py` | Offline planning/checklist generation, including explicitly selected planning profiles |
| `command_guide.py` | Static localized command examples, no command execution or provider requests |
| `brief_i18n.py` and its catalog modules | Complete local brief catalogs in 15 languages; canonical fields and request preserved |
| `planning.py` | Workspace-free single completion, specialized problem interpretation, draft-only text validation |
| `provider.py` | Chat-completions transport and response parsing; text support for planning, compatible tool-call support for agent tooling |
| `prompts.py` | Specialized 2D-game and review system prompts |
| `runtime.py` | Bounded agent loop, tool dispatch and normal-run tracing |
| `review_evidence.py` | Opt-in, fixed in-memory prepared-result counts and explicit not-run checks |
| `tools.py` | Explicit normal and read-only capability registries |
| `workspace.py` | Workspace filesystem boundary and guarded text policy |
| `verify.py` | Bounded static JavaScript/Phaser structure checks |
| `verify_text.py` | Fixed localized view of the existing static result and reported check counts; no additional inspection or change to the gate |
| `cli.py` | User entry point and command routing |
| `config.py` | Environment settings and offline config check |
| `config_text.py` | Localized presentation of the four recognized configuration checks; no credential or provider access |

## Design principles

- **A narrow tool surface.** No unrestricted shell, package installation or
  network-fetch tool is exposed to the model.
- **Provider choice, not universal compatibility.** A compatible API must
  support the required message and tool-call behavior for agent functionality.
- **Deterministic scaffolds.** The generated Phaser starter is an editable
  playable project fixture after dependency installation and build.
- **Bounded operations.** File, byte, step and tool-call limits and guarded
  workspace operations reduce risk; they are not OS-level isolation.
- **Honest verification.** Static checks (including a localized summary),
  actual build results, gameplay, control/accessibility checks and physical
  device evidence are different. Planning profile items are unchecked until
  the intended behavior has actually been tested.

## Future engine adapters

Future adapters should inspect and validate project structure, perform
explicit opt-in builds/exports in isolated environments, launch appropriate
test sessions, and collect diagnostics. An adapter must never claim a
successful build without an actual engine result.
