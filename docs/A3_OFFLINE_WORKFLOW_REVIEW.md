# Local project and artist handoff review

PixelForge is an assistant specialized in making and improving 2D pixel-art
games. The source-level workflow below is a bounded engineering review, not a
finished game, an animation renderer, a live provider test, or a claim that a
project runs on a particular phone.

## Separate decisions, operations, and evidence

The local setup checker and the explicit model-assisted commands are distinct.
A configured provider is only used when the user deliberately requests a
model operation. Literal host, port and encoded-path validation occurs locally before
an explicit model request; see [provider authority admission](PROVIDER_AUTHORITY_ADMISSION.md)
and [credential admission](PROVIDER_CREDENTIAL_ADMISSION.md).
The optional capability report withholds literal or once-percent-decoded
copies of the configured credential from its displayed endpoint/model
identifiers; [this is a narrow display rule](PROVIDER_CAPABILITY_PRIVACY.md),
not generic anonymization or a changed transport destination. The offline
source tests use synthetic endpoint settings, a scripted provider response,
and no real credentials or network access.

For an explicitly selected project:

- A read-only agent review exposes only bounded listing and guarded UTF-8
  text reads. The model-facing [bounded project navigation](MODEL_PROJECT_NAVIGATION.md)
  reports proven truncation beyond the 200-file response window and accepts
  a narrower explicitly selected workspace-relative directory. It does not
  silently claim a complete inventory on scan exhaustion. Its fixed evidence
  counts describe tool outcomes, not tests of the project. It does not write
  project files or a trace.
- A user-authorized write session can create or update permitted workspace
  files through the declared tools. Unexpected or ambiguous argument
  members are refused rather than interpreted as writes. An agent's final
  answer is not proof that each selected file changed; review tool results
  and the resulting files. The registry also bounds and validates the JSON
  result before returning it to the model. A failed result admission does
  not roll back a completed action: inspect the selected file rather than
  blindly retrying a write.
- The separate static verifier checks the selected manifest, script
  declarations, local entrypoint and supported HTML module declarations.
  A passing result does not execute JavaScript, install dependencies, run
  the declared build command, validate images, or test gameplay.

The agent runtime's [call protocol and output bounds](RUNTIME_BOUNDARIES.md)
validate a complete tool batch before dispatch. IDs cannot be reused across
turns of one run. A contradictory final-stop/tool-call response or repeated
ID is refused; already completed earlier actions are not undone. The next
provider request carries the validated call shape, not arbitrary extra
provider metadata. Result budgets or logging failure may interrupt a run,
so review actual files before deliberately retrying a write.

The bounded manifest parser enforces its documented byte, JSON nesting and
structure limits. The HTML check uses the existing guarded workspace reader
with its 1 MiB byte limit and observes the selected regular single-link file
before and after reading. The ordinary entrypoint and simple local module
references use no-follow local metadata, not script execution. Linked outside
HTML is never intentionally opened as a selected project file, and linked,
missing or uninspectable local entrypoints cannot become passing static
checks. A supported descriptor backend guards parent traversal; the portable
fallback is not an atomic filesystem snapshot and external concurrent changes
are not universally eliminated. These checks are not a comprehensive scanner
or security audit.

A host that deliberately selects 1–16 approved workspace text paths can
also opt into the [selected workspace change reviewer](SELECTED_WORKSPACE_CHANGE_REVIEW.md).
Its optional tool accepts capture/compare actions only; the model cannot
expand the fixed selection. It retains bounded in-memory observations and
returns ordinal states/counts without paths, content, sizes or digests.
A repeated capture does not replace the original baseline. These sequential
observations are not an atomic diff, static verification, a build or
evidence about unselected files. The ordinary agent registries and CLI
do not automatically expose this separate capability.

## Explicit animation draft handoff

A model-assisted text session may prepare an artist's proposed metadata in a
permitted project file. The user still chooses whether to review that file.
No model reply, arbitrary prose or discovered path is automatically treated
as an animation plan.

The separate animation handoff reviewer consumes one explicitly supplied
UTF-8 JSON document. The [animation handoff contract](animation-handoff.md)
describes its schema, frame geometry, anchor and collision metadata, playback
and transitions, duration calculations, and status/exit code distinction.

For a selected metadata file, an offline review can be requested with:

```sh
python -m pixelforge.animation_handoff --stdin < animation-plan.json
python -m pixelforge.animation_handoff --stdin --format markdown < animation-plan.json
```

A consistent metadata result means the supported declared relationships agree.
It does not certify that a sprite image exists, that permission has been
verified, that the appearance is correct or that an animation runs at the
declared timing. Unknown provenance/decisions remain visible; image, render,
runtime, gameplay and device checks remain explicitly unrun.

When reviewing two explicitly selected saved drafts, the separate
[animation handoff revision reviewer](animation-handoff-diff.md) compares
declared identifiers, source fields, geometry, clip sequences, rational
nominal timing and transitions. Changed values and before/after metadata
status remain distinct from actual artwork changes. A shorter declared
cycle (for example, an intended 200 ms versus 500/3 ms cycle) is not
measured runtime performance. A comparison of identical identifiers is
not proof of actual asset identity or permission.

The optional [artist schematic SVG](animation-handoff-svg.md) provides a
static vector layout of the same explicitly supplied declaration. It shows
declared rectangles, anchors, collision markers, sequences, nominal timing
and transitions without reading or reconstructing any actual image pixels.
Light/dark pages are metadata reports, not a screenshot or runtime preview;
physical-device readability requires an actual viewer test.

## Explicit binary asset integrity is a different review

The optional [local asset integrity API](LOCAL_ASSET_INTEGRITY.md) reads a
fixed manifest from one explicitly chosen existing project. It admits only
the listed bounded PNG files and checks their original-byte SHA-256,
supported PNG structure and decoding profile, measured dimensions and
declared uniform grid. It returns fixed counts and issue codes without
copying selected paths, identifiers, digests, pixels or native error text.

This is separate from the animation metadata review: consistent proposed
frame timing does not establish the integrity of a recorded PNG, and a
verified PNG profile does not establish permission, appearance, collision
behavior, animation playback or gameplay. A changed file or unsafe local
link invalidates the applicable asset evidence; the declared metadata may
still be internally consistent. Neither reviewer is automatically invoked
by an agent response.

A caller who has chosen existing PNGs but not yet recorded their digests or
sheet dimensions can request the separate
[explicit asset manifest draft](ASSET_MANIFEST_DRAFT.md). The selection
contains only approved IDs, relative PNG paths, kinds and optional grid
dimensions. The reviewer observes actual bounded PNG files and offers a
fixed status projection separately from the complete private draft.
No manifest is automatically written or replaced, and no partial private
manifest is returned on failure. The caller can inspect and deliberately
save a successful draft, then rerun the existing integrity reviewer.

The optional [sprite geometry alignment review](SPRITE_ALIGNMENT.md) connects
the two only when the caller explicitly supplies the original artist plan and
the chosen project manifest. Exact selected IDs and declared frame/sheet
geometry are checked first; only then are the mapped binary PNG profiles
verified against that same observed manifest. Geometry alignment does not
upgrade unresolved permission, playback or other artist decisions to
verification. A failed geometry preflight does not acquire PNG payloads,
and a changed digest or unsafe link cannot inherit an earlier aligned result.

## Reproducible offline acceptance

The independent cross-layer tests exercise the actual callable CLI,
configuration and HTTP request construction with an injected in-memory
scripted response, AgentRuntime, guarded tool execution, a synthetic selected
project, and its static verifier. They compare written bytes and read-only
results, reject malformed arguments/manifests and local file link aliases,
and verify that no declared build command or generated source is executed.
They also refuse malformed provider authority before workspace/provider
access, preserve an explicitly admitted encoded request path, and
recover a known selected path after a truncated model-facing listing. An
actual scripted provider then exercises cross-turn duplicate IDs and
contradictory finish reasons; the entire rejected batch remains unexecuted
and earlier completed work is preserved.
The explicit metadata handoff exercise saves synthetic draft text through
the actual write tool, chooses the saved bytes separately, and compares the
pure review with the standalone JSON/Markdown entrypoint. It also explicitly
selects the before/after drafts and compares exact declared source and timing
changes through the pure and standalone revision reviewer, and exports a
selected metadata-only SVG whose actual XML has accessible title/description
and no image/script/external-link elements. A separate
explicit asset-integrity journey creates tiny original synthetic fixture
PNG bytes, writes a manifest and explicit artist drafts through the actual
agent tool, then verifies only that chosen manifest/profile. A separate
draft review measures explicit chosen files to construct a private manifest
only on complete success, and the test separately writes the reviewed
scratch draft before rerunning verification. An explicitly host-registered
text review tool returns only ordinal observations after fixture changes,
with no default agent registration. The alignment run checks the exact
mapped frames and actual binary bytes while
keeping the artist decision status independent. A misaligned grid is refused
before PNG payload acquisition; a changed digest and outside link are
refused without making the declared animation metadata into a runtime claim.

With the repository's development test dependencies already installed:

```sh
python -m pytest tests/test_a3_crosslane_integration.py
```

These tests use temporary fixture files and block subprocess launches,
name resolution and external connections for the cross-layer workflow. No actual provider key,
user project, browser, device, or generated game is used. The ordinary
repository CI and actual browser/build/device checks remain separate gates;
do not infer those outcomes from this offline review.
