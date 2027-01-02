# Offline sprite animation metadata review

PixelForge is an agent specialized in building and improving 2D pixel-art games. This companion workflow is an **offline review of an explicitly supplied artist/developer animation contract**, intended for use alongside the existing `brief --profile sprite-animation` and the agent's textual planning workflow. It does not create a sprite sheet, render pixels, download assets, inspect a project directory, run a game, contact a model, or establish permission. It does not parse or trust prose as a finished asset plan.

## Start with a brief, then make the asset plan concrete

The existing brief command is a deterministic way of eliciting design decisions:

```sh
pixelforge brief --profile sprite-animation --asset-source undecided \
  --kind new-game --prompt "Plan idle and action animations for a 2D pixel game."
```

That produces a planning checklist, not the animation handoff schema. Decide proposed sheet/frame dimensions, identifiers, playback, timing and transition behavior in the checklist. If using a configured model for a separate request, ask it for a draft following the explicit handoff contract below. Read and correct the draft before supplying it to the offline reviewer. No provider is needed to create the blank template or review the resulting metadata.

Print an editable skeleton to a fresh filename. Ordinary shell `>` can truncate
an existing file even when the command fails; in Bash only, use a fresh name or
an appropriate `set -C` (noclobber) subshell. This is not an atomic publication
guarantee:

```sh
python -m pixelforge.animation_handoff --template > animation-plan.json
```

Fill in the fields yourself or with a reviewed agent draft. Keep unknown decisions explicitly `null` (or empty arrays) until decided. Do not substitute tile size for frame size or animation FPS for monitor refresh. Ask for clarification instead of inventing an unconfirmed asset license.

Review the exact file you have chosen to pipe into stdin:

```sh
python -m pixelforge.animation_handoff --stdin < animation-plan.json
python -m pixelforge.animation_handoff --stdin --format markdown < animation-plan.json
```

The reviewer does not open or discover paths. Shell redirection supplies one explicitly chosen input. JSON produces a structured result; Markdown produces a compact artist handoff with declared frame rectangles, origins, collision, frame sequences, calculated nominal timing, state transitions, actionable ordinal issues, and acceptance tasks that remain unchecked. Both outputs are deterministic for the same input. Neither contains hidden paths or an executed action. Review the identifiers and declared metadata before sharing them externally.

## Input contract

The exact schema name is `pixelforge.animation-handoff.v1`. Use [the complete invented example](animation-handoff-example.json) to see the shape, or use the blank template above. The example is **synthetic metadata, not an actual game asset**.

Root object:

- `schema`: exact schema name.
- `assets`: 1–16 asset records, in the desired review order.

Each asset has these exact fields:

| Field | Meaning |
| --- | --- |
| `id` | Safe ASCII identifier: one letter followed by up to 47 letters, digits, hyphens or underscores. Unique among assets. Not a path. |
| `source` | `{kind, permission_confirmed}`. Kind is `original`, `authorized`, or `undecided`. For an authorized source, declare whether permission has been independently confirmed; `false`/`null` keep a decision open. Use `null` for permission on original/undecided sources. The reviewer cannot verify that declaration. |
| `sheet` | Proposed source sheet width and height, as `{width,height}` integer pixels 1–4096, or `null` when undecided. Not a measured image size. |
| `frames` | Ordered frame metadata records, described below. Empty means not decided. |
| `clips` | Ordered animation definitions described below. Empty means not decided. |
| `transitions` | Explicit state edges described below. Empty means no edge has been declared; it does not imply a completed state machine. |

Each frame record has `id`, `rect`, `anchor`, and `collision`:

- `id`: safe unique frame identifier within this asset.
- `rect`: `{x,y,width,height}` in source sheet pixels, or `null`. Position 0–4096; width/height 1–4096. Once a sheet size is declared, every known rectangle must fit inside it. Identical rectangle aliases are allowed; partial overlap opens a review decision rather than claiming that pixels intersect unintentionally.
- `anchor`: `{x,y}` integer pixels local to the source frame, or `null`. Edge anchors at the frame width/height are allowed. Origins outside the frame are inconsistent in this contract. Logical coordinates are not screen or tile units.
- `collision`: `{"kind":"none"}` for explicitly non-colliding frames; `{"kind":"box","x":0,"y":0,"width":16,"height":16}` for a frame-local declared box; or `null`. A declared box outside the source graphic opens a review decision because intended collision may be larger than art. No collision engine is executed.

Each animation record has these exact fields:

| Field | Allowed values |
| --- | --- |
| `id` | Unique safe animation identifier within the asset. |
| `frames` | Ordered list of frame identifiers within the same asset. Entry repetition is allowed and affects duration; unknown or ambiguous identifiers conflict. Empty means sequence undecided. |
| `timing` | `null`, `{"kind":"fps","value":12}` with 1–240 integer FPS, or `{"kind":"durations_ms","values":[100,80]}` with 1–60,000 ms per entry. Exactly one duration per sequence entry. No mixed timing. |
| `playback` | `loop`, `once`, or `null`. |
| `completion` | `none`, `hold`, `transition`, or `null`. Loop playback cannot use one-shot completion. For `transition`, exactly one completion edge must be declared; for `none` or `hold`, no completion edge is expected. |
| `anchor_policy` | `stable`, `variable`, or `null`. Stable requires known referenced anchors to agree; variable explicitly permits differences. |
| `collision_policy` | `stable`, `variable`, `none`, or `null`. Stable requires known referenced collision declarations to agree; none disallows referenced collision boxes. |
| `restart` | `on_state_enter`, `explicit_only`, or `null`. A declaration, not proof held input is handled properly. |
| `interruption` | `cancel_completion`, `not_interruptible`, `not_applicable`, or `null`. One-shot playback must specify applicable handling. A non-interruptible clip conflicts with a declared interruption edge. |

Each transition has `from`, `to`, and `trigger`. From/to are known animation IDs within the same asset. Trigger is `input`, `completion`, or `interrupt`. Duplicate edges, missing/ambiguous states, or inconsistent completion/interruption settings are reported. This does not inspect actual runtime state, delayed callbacks, interruption or repeated events.

## Output and interpretation

The result uses `pixelforge.animation-handoff-review.v1`. It contains one fixed `status`, bounded counts, the supplied safe identifiers and geometry/sequence metadata, exact rational nominal cycle duration in milliseconds, and fixed issue codes with asset/frame/animation/transition/list-entry ordinals. Rational duration is represented as `{numerator_ms,denominator}`: for a two-entry sequence at 12 FPS this is 500/3 ms, without silently rounding to a runtime timing guarantee. A repeated loop's full running duration is not predicted.

| Status | Exit | Meaning |
| --- | --- | --- |
| `consistent` | 0 | The supported declared metadata checks found no open decisions or conflicts. It remains only a contract for review. |
| `needs_decisions` | 1 | One or more design/provenance decisions remain. A report is still returned. |
| `inconsistent` | 1 | One or more contradictory metadata declarations remain. A report is still returned. |
| Invalid/unsupported input or incomplete output | 2 | A fixed error is written to stderr when possible. Invalid input returns no report. Do not treat a partial stream as a complete report. |

The review never certifies pixels, animation smoothness, readability, actual image dimensions, real asset ownership/permission, gameplay, completion side effects, device performance or the correctness of generated code. The output explicitly marks image/files not read, permission not verified, rendering/runtime/gameplay/device tests not run. The Markdown handoff includes unchecked follow-up acceptance tasks.

Input limits: 128 KiB raw UTF-8 including an optional single BOM, max JSON nesting depth 32, no duplicate object names, fractional/nonfinite or unbounded numeric values; aggregate maximum 256 frames, 64 animations, 1,024 sequence entries, 1,024 explicit duration entries, and 128 transition edges across all assets. Unknown fields, invalid identifiers and type mismatches fail closed; no raw input text or file path is echoed in an error. No model/provider settings or API key are read.

## Verified local review workflow

The repository's targeted tests exercise the actual standalone Python entry point with a network-inaccessible scripted configuration, including original input/template, metadata contradiction vs open decision, rational timing, explicit unknowns, overlap/permission/transition and identity boundaries, byte/nesting/duplicate JSON limits, and incomplete output. They test that no workspace is changed and no provider or device is claimed to have been contacted. Actual asset file inspection, artist review, playtest and real device tests remain later steps; a verified source metadata plan is not a delivered game.
