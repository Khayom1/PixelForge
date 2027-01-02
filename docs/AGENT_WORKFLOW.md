# From an idea to a pixel-art game brief

PixelForge is the development agent; the Phaser starter is a project scaffold,
not PixelForge itself. Draft and review an idea offline first.
`plan --preview` can show the request locally before `plan` explicitly
sends a reviewed idea to your configured model, even before a project exists. Use `ask` for later, deliberate workspace-based review or edits.

## Choose a command guide in your language

Start with the [15-language first-step walkthrough](FIRST_STEPS.md) for an
ordinary prompt, an offline brief and optional offline request preview,
with clearly separated model-assisted planning and read-only review.
For an existing game with a save/load bug, follow the
[save compatibility planning example](SAVE_PLANNING.md).
For a movement-speed, pause, or rhythm-timing bug, follow the
[timing, pause, and rhythm planning example](TIMING_PLANNING.md).
For a blocked game action or unclear player feedback, follow the
[readable action feedback recipe](FEEDBACK_PLANNING.md).
The walkthrough explains how to check installed help on older revisions;
its offline steps do not require a provider.

```sh
pixelforge guide --lang tg
```

The static guide describes which example commands are offline and which
contact your configured model. It does not run the examples or read
project/model settings. Both `guide` and `brief` accept `--lang` (alias
`--language`) with a locale listed by the corresponding command’s `--help`.
The current source supports `en`, `tg`, `ru`, `uz`, `tr`, `es`, `fr`, `de`,
`pt`, `it` (Italian), `id` (Indonesian), `az` (Azerbaijani Latin),
`zh` (Simplified Chinese), `hi` (Hindi) and `ja` (Japanese) on both
surfaces, as well as opt-in `check-config` and `verify` summaries. English is
the default for guide and brief; the summary commands default to full JSON.
Command names, flags, argparse help and usage errors remain English. Localized text
does not translate the original request, model replies or generated game text.

## 1. Draft without a project or model

On a build that lists `brief` in `pixelforge --help`, start with a one-sentence idea:

```sh
pixelforge brief --kind new-game --controls both --prompt 'Make a small pixel-art game about catching falling seeds in a basket.'
```

`brief` prints JSON by default. It keeps your original `request` and
adds a `kind`, `controls`, `design_steps`, `acceptance_checks`, and `defaults`.
It is a deterministic checklist, not a generated model answer. It does not
read a project, create a file, or contact a provider. If you leave out both
options, it assumes a feature-sized change for keyboard and touch and lists
those assumptions. Use `--kind fix` for a bug, and `--controls touch` or
`--controls keyboard` when only one input mode is in scope.

### Leave choices open explicitly

If your installed `brief --help` lists `undecided` for either option,
you can keep the request literal without classifying it or choosing a
control target:

```sh
pixelforge brief --kind undecided --controls undecided --lang tg --format markdown --prompt "Бозии хурди пикселӣ барои ҷамъ кардани ситораҳо."
```

Both choices are independent: for example, `--kind undecided --controls touch`
keeps the work type open while recording touch as the explicit target.
Missing flags retain the disclosed defaults, not `undecided`. The neutral
work-type draft asks about scope, the player's objective and constraints.
The neutral input draft asks which input mode is wanted. The three baseline
acceptance items remain unchecked and ask you to agree on requirements and
tests before implementation. Optional profiles and numeric choices still
reflect only the flags you supplied; existing-project advice is conditional
when the work type is undecided. The command does not infer a task, device
support or model-generated design. The same two canonical JSON fields can
now carry the opt-in string value `undecided`; consumers with an enum
validator should allow it. All fifteen brief languages include the neutral
questions and labels.

### Additional localized brief examples

The README uses English examples. The following original localized examples
remain here, along with [first steps in all 15 languages](FIRST_STEPS.md).
They demonstrate deterministic brief presentation, not inferred requirements
or model translation.

A Tajik brief with the work type and touch input explicitly selected:

```sh
pixelforge brief --lang tg --kind new-game --controls touch --format markdown --prompt "Бозии хурди ҷамъ кардани ситораҳо."
```

A Japanese draft with both choices deliberately open:

```sh
pixelforge brief --lang ja --kind undecided --controls undecided --format markdown --prompt "小さな庭のピクセルパズルを作る。"
```

It contains three unchecked acceptance items. An Italian draft with
explicitly agreed layout, geometry and palette choices:

```sh
pixelforge brief --lang it --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown --prompt "Pianifica un piccolo rompicapo in pixel art: porta il seme al vaso."
```

This is an editable draft with eight unchecked acceptance items, not a
generated or tested game. The planning and acceptance items use the
selected language, while the literal request and canonical JSON fields
remain unchanged. Neither example contacts a model.

### Keep an editable Markdown checklist

If `pixelforge brief --help` lists `--format`, use Markdown for a brief you want
to read or edit by hand:

```sh
pixelforge brief --format markdown --kind new-game --controls both --prompt 'Make a small pixel-art game about catching falling seeds in a basket.'
```

This is the same draft as the JSON above. It shows the original request as
literal text, followed by design decisions and unchecked acceptance items.
If you omit `--kind` or `--controls`, review the **Defaults to review** section
before treating those choices as requirements. The command prints the draft;
it does not save a file. Copy the output into a new `.md` file when you want an
editable copy. Keep the checks open until you have actually tested them.

### Draft from a saved, multi-line idea

If `pixelforge brief --help` lists `--stdin`, you do not have to place a long
or multi-line idea inside shell quotes. Save this example in a new UTF-8
plain-text file called `idea.txt`:

```text
A tiny portrait pixel-art railway puzzle.
Tap tiles to complete a route for the train.
Keep labels «Оғоз» and «Бозӣ аз нав». Leave the move limit undecided.
```

From the directory containing that file, run this in a POSIX shell:

```sh
pixelforge brief --stdin --kind new-game --controls touch --format markdown < idea.txt
```

The shell supplies the contents of `idea.txt`; PixelForge does not open a
project or create an output file. Markdown displays the original request as
literal multi-line text for ordinary printable content. In revisions that
protect Markdown from terminal controls, paired CRLF line endings become
LF, and nonprinting terminal control characters are displayed as visible
Unicode escapes (for example, `\u001b` represents an escape character).
JSON preserves the decoded request string, including its original line
endings. Choose JSON when exact decoded text matters; Markdown is the
human-readable display, not a byte-for-byte copy of the input file. The draft
does not decide your move limit or translate the supplied labels; review the
design choices yourself.

Use either `--stdin` with piped or redirected text or `--prompt` with inline
text, not both. Recent source also gives fixed recovery guidance for a closed
or unavailable input stream before setup: reopen the redirected UTF-8 input
or use `--prompt`. No model request or workspace creation is required to
recover from this input error. `--stdin` rejects a terminal, blank text,
non-UTF-8 input, and
more than 64 KiB (65,536 bytes), including line breaks. It does not read other
files by itself. Use JSON output if your console cannot display the Markdown
text. Do not put private information in idea files you intend to share or
later send to a model. On builds that also list `--stdin` in
`pixelforge ask --help`, supply a separate, reviewed prompt when you are
ready to contact the model (see step 3 below).

### If your editor saves UTF-8 with a BOM

Some text editors offer “UTF-8 with BOM,” which adds a three-byte encoding
marker at the start of the file. On builds whose `brief --help` mentions an
optional BOM, use the same `idea.txt` command above. No conversion is needed:
`--stdin` removes one leading UTF-8 marker, while preserving the actual text,
including Tajik letters, spaces, line breaks, and characters inside the text.
It does not modify your file or send it to a model.

The 65,536-byte limit includes that marker, so a file with one BOM may have
up to 65,533 bytes of text, including line breaks. This is a byte count, not
a character count. An empty file or a file with only the marker is not a
brief. If the command says the input must be UTF-8, save a **copy** of the
idea in UTF-8 rather than UTF-16 or another encoding and retry the same
command. Keep your original file.

### Specify a screen layout when it is decided

On builds that list `--layout` in `pixelforge brief --help`, add an explicit
layout choice to the draft. For example, if you decide the railway puzzle
above should be played vertically:

```sh
pixelforge brief --stdin --kind new-game --controls touch --layout portrait --format markdown < idea.txt
```

- `portrait`: plan a narrow play area with readable controls and HUD.
- `landscape`: plan a wide but short play area without clipping the HUD or controls.
- `auto`: plan both orientations, including a check that state and usable
  controls persist when the screen rotates during play.

Each explicit choice adds a viewport design decision and an acceptance item
in both Markdown and JSON. If the layout is undecided, leave the option out:
the offline draft does not infer it from words such as “portrait” in your
request. The input target (`--controls`) remains a separate choice.

These are design and test requirements, not generated layout code or proof
of a responsive game. Check the chosen orientation, and rotation if in
scope, in the actual built game and on the target phone before marking those
acceptance items complete.

### Choose the logical tile grid, not the display resolution

If your installed `brief --help` lists `--tile-size` and you have decided the
railway puzzle should use 16×16 tiles, combine that decision with the input
and layout choices above:

```sh
pixelforge brief --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --format markdown < idea.txt
```

`--tile-size` is the side of a **square logical tile**, in whole pixels from
1 to 256. A 16×16 tile does not mean the phone displays it as exactly 16
screen pixels, and sprites do not have to use the same dimensions. Both
Markdown and JSON add a tile-grid design decision and a check that tile
edges align without gaps at the intended display scale. The viewport check
from `--layout` remains separate.

If the grid is undecided or the game is not tile-based, omit the option.
The offline draft does not infer a tile size from the request text. For an
existing game, confirm the current grid before approving a change and keep
unrelated sprites unchanged. The brief is only a plan: it creates no art,
does not rescale the game, and does not verify actual pixels on a phone.

### Add genre-specific checks when the genre is decided

On builds that list `--genre` in `pixelforge brief --help`, choose a genre
explicitly to add game-specific planning and acceptance guidance. The
railway idea above is a puzzle, so its approved draft might use:

```sh
pixelforge brief --stdin --kind new-game --controls touch --genre puzzle --layout portrait --tile-size 16 --format markdown < idea.txt
```

- `platformer`: consider traversal and landing where relevant. It does not
  require jumping just because you chose this genre.
- `top-down`: consider movement axes, boundaries, and interaction feedback
  for the requested slice.
- `puzzle`: consider valid actions, state changes, and solve feedback; plan
  a reset check only if reset is part of the request.

The genre option adds one design decision and one acceptance item to the
offline draft in JSON and Markdown. It stays separate from the work type,
controls, layout, and tile size. If the genre is undecided or not listed,
omit the option: `brief` preserves the text of your idea but does not infer
the genre or add mechanics for you. Adapt the resulting checklist to the
rules you actually want and only carry approved decisions into `ask`.

### Choose a logical canvas without changing phone resolution

On builds that list `--canvas-size` in `pixelforge brief --help`, you can
record a target logical playfield size separately from its screen layout
and tile grid. For the portrait railway puzzle, if you want a 192×320-pixel
canvas with 16×16 tiles:

```sh
pixelforge brief --stdin --kind new-game --controls touch --genre puzzle --layout portrait --tile-size 16 --canvas-size 192x320 --format markdown < idea.txt
```

The Markdown draft shows **Logical canvas: 192 x 320 px** and a scaling
check; the default JSON output records
`"canvas_size": {"width": 192, "height": 320}`. The tile-grid and viewport
checks remain separate. The canvas fits twelve by twenty 16-pixel tiles
before reserving any space for HUD or controls. That calculation does not
require the entire screen to be filled with tiles.

Supply width first, then height, with whole pixels from 1 to 4096 per axis.
The logical canvas is not the physical phone resolution, texture resolution,
or a promise of a particular frame rate. Omit the option if undecided;
the draft will not infer dimensions from your prompt.

For example, pairing `--layout portrait --canvas-size 320x192` leaves both
choices in the draft and flags their aspect mismatch for review. Decide
how the playfield should fit the screen before approving a change.
For a feature or fix in an existing game, confirm the current canvas before
changing it. The command does not resize a project, generate art, or prove
that the game scales crisply. Leave the acceptance checks open until you
verify the actual build at its intended display sizes.

### Review partial tiles before choosing a canvas size

A logical canvas does not have to be an exact multiple of the tile size.
For example, try a shorter canvas for the same portrait railway puzzle:

```sh
pixelforge brief --stdin --kind new-game --controls touch --genre puzzle --layout portrait --tile-size 16 --canvas-size 192x300 --format markdown < idea.txt
```

On builds with tile-grid framing review, the logical-canvas decision now
notes **0 px horizontal and 12 px vertical remainder**. The width fits
twelve whole tiles; the height fits eighteen whole tiles with twelve
logical pixels left over. The remainder is not an error or a prescription
to change either dimension.

Choose deliberately: for example, allow partially visible tiles when the
camera scrolls, reserve space for non-tile UI, or use a different logical
canvas if the design requires full-tile framing. A height of 304 would
fit nineteen whole 16-pixel tiles. Change the argument yourself only if
that choice fits your game. If the chosen canvas is smaller than one tile
on either axis, the review calls that out as well.

This review appears in both output formats when both dimensions and tile
size are explicitly supplied and at least one axis has a remainder. It
does not change the tile size, canvas, or layout, or add a second canvas
check. The aspect-mismatch review may appear alongside it. Verify actual
edge framing, UI space, and scaling when the game is built; the offline
draft has not inspected or changed any assets.

### Set an optional palette budget for the artwork

On builds that list `--palette-size` in `pixelforge brief --help`, add a
proposed color limit if you have chosen one. For example, keep the railway
puzzle's logical canvas and tile grid while proposing up to 16 opaque colors:

```sh
pixelforge brief --stdin --kind new-game --controls touch --genre puzzle --layout portrait --tile-size 16 --canvas-size 192x300 --palette-size 16 --format markdown < idea.txt
```

This records **Palette budget: Up to 16 opaque colors** in Markdown,
`"palette_size": 16` in JSON, and one additional acceptance item for the
requested source artwork and readable contrast. Transparency and colors
introduced only by display scaling are not counted. The option accepts
whole numbers from 1 to 256; leave it out if the palette is undecided.
For an existing game, confirm its current palette and preserve unrelated
artwork before approving changes. The draft does not count, create, or
recolor assets.

### Plan visual asset provenance

If `brief --help` lists `--asset-source`, explicitly choose the intended
source of visual assets: `original`, `authorized`, or `undecided`. This
decision is independent of the palette, tile grid, controls, work type
and planning profile.

```sh
pixelforge brief --lang tg --kind feature --controls both --asset-source authorized --format markdown --prompt "Барои бозии боғ тасвирҳои мавҷударо танҳо баъди санҷиши иҷозатнома ба нақша гир."
```

This option adds one design section and one unchecked acceptance item in
all 15 brief languages. The JSON field is `asset_source`, and the new
design section ID is `asset-source`. These fields appear only when the
option is supplied. Selecting `authorized` is not evidence that any
asset is authorized: verify the actual source, license or permission,
intended use, restrictions and required credit before including it.
`original` asks for documentation of original authorship and source
material. `undecided` leaves the source and rights decisions open
rather than choosing an asset. On a change to an existing project, keep
unrelated artwork and credits unchanged. If work type is undecided,
that existing-project advice is conditional.

The command does not open, create, download, inspect, license-check,
or certify assets; it asks the user to confirm those decisions before
implementation. Keep unresolved resources out of the proposed project.
In JSON and Markdown, omitting the option preserves the original brief
output. No model, provider, workspace or network is involved.

### Plan a sprite animation

When your installed `pixelforge brief --help` lists `--profile`, opt into
a sprite-animation checklist for work that actually needs animation. For a
localized feature draft about an existing character's walk cycle:

```sh
pixelforge brief --lang tg --kind feature --controls both --profile sprite-animation --format markdown --prompt "Барои қаҳрамон аниматсияи роҳгардӣ илова кун."
```

The Tajik Markdown section **Аниматсияи спрайтҳо** asks you to confirm the
existing frame geometry, animation keys and timing first. The profile adds
exactly one design step and two unchecked acceptance items: check frame
geometry/alignment/order at the intended viewport, and check animation
timing, relevant loops, one-shot completion and state transitions across
render rates. It works in all supported brief languages. The original prompt
stays unchanged, and the default JSON version (omit `--format markdown`)
records `"profile": "sprite-animation"` and a design step with
`"section": "sprite-animation"`.

Decide only what your game needs. A typical walk-cycle plan might specify
the existing sheet or atlas, frame dimensions in logical pixels, ordered
frame names or indices, a chosen animation FPS, looping while moving,
and returning to idle when movement stops. Confirm the current character
assets and keep unrelated animation states and game logic unchanged. Frame
dimensions are not the tile size, logical canvas size or phone resolution.
Animation FPS and the game's rendering FPS are separate; test the intended
playback by elapsed game time rather than counting rendered frames.

Phaser 3's version-specific [AnimationManager reference](https://docs.phaser.io/api-documentation/3.90.0/class/animations-animationmanager)
describes creating ordered animation frames, and its
[AnimationState reference](https://docs.phaser.io/api-documentation/3.90.0/class/animations-animationstate)
describes playback state on sprites. Use documentation appropriate to the
engine version declared in your project. The profile does not read the
manifest, inspect the sprite sheet, choose frame numbers or timings, or
implement any Phaser APIs for you.

Leave undecided quantities open. Omit `--profile` when animation planning
isn't in scope; it is not inferred from the request text. This offline
command makes no model/provider call, creates no images, files or assets,
and does not play or test a game. Keep both acceptance items unchecked
until the approved animation has actually been implemented and verified.

### Plan a tilemap

Choose `--profile tilemap` for relevant map work. For example:

```sh
pixelforge brief --lang tg --kind fix --controls both --profile tilemap --format markdown --prompt "Дар харитаи боғ канори тайлҳоро рост ва бархӯрдҳоро дуруст кун."
```

The Tajik **Харитаи тайлӣ** section asks you to decide logical tile width
and height, grid origin, applicable bounds, tileset IDs, layer order and
walkable/blocked rules. For an existing map, confirm current format,
grid, layers and collision rules first; preserve unrelated layers and
map data. Import alignment is a decision only when importing is in scope.

The profile adds one design step and two unchecked acceptance items:
check neighboring tile edges, layer/tileset alignment and any intended
import; test relevant allowed/blocked cells and boundaries without
unintended collisions from decorative layers. In JSON the canonical
`profile` and new step's `section` are both `tilemap`. This works in all
supported brief languages. No dimensions or tile values are inferred, no
map or assets are created/imported, and no model or project is used.
Omit `--profile` when map planning is not needed; keep the acceptance
items open until actual game behavior is tested.

### Plan scene flow

For a repeated level-completion or incorrect retry bug, see the [level progression recipe](PROGRESSION_PLANNING.md). For generated
levels with dead ends, use the [reproducible layout planning recipe](PROCEDURAL_LAYOUT_PLANNING.md). For duplicate pickups or blocked
item actions, see [inventory planning](INVENTORY_PLANNING.md). For conversation nodes and repeated
choices, see [dialogue planning](DIALOGUE_PLANNING.md). To separate tutorial and campaign progress, use the [tutorial planning recipe](TUTORIAL_PLANNING.md). For overlapping eligible objects and stale prompts, see [contextual interaction planning](INTERACTION_PLANNING.md).
For directional collision and drop-through, see [one-way platform planning](PLATFORM_PLANNING.md).

Choose `--profile scene-flow` for an existing lifecycle problem or an
explicitly requested scene plan. For example:

```sh
pixelforge brief --lang tg --kind fix --controls both --profile scene-flow --format markdown --prompt "Пас аз бозоғозӣ хол бояд сифр шавад; саҳнаҳои дигар ва идоракунӣ бетағйир монанд."
```

The Tajik **Давраи кори саҳнаҳо** section asks which scene roles and
keys are relevant, what triggers entry, exit or restart, which state
belongs to a scene or the session, and when input handlers are cleaned
up. Keep undecided scenes open. Consider pause/resume only when supported
and menu/play/pause/result roles only when requested. In a feature or fix,
first confirm the existing scene keys and lifecycle hooks; preserve
unrelated scenes, art and controls.

The profile adds two unchecked acceptance items: test the active scene
and its input behavior across transitions without unintended overlap
or duplicate handlers; check the intended round reset and session
persistence without stale input or loss or duplication, and supported
resume behavior. In JSON the canonical `profile` is `scene-flow` and
the added section is `scene-lifecycle`, distinct from the generic
new-game design section. This works in all supported brief languages. The
offline command does not implement, inspect or test a scene, create
assets or infer actual state values.

### Plan input and accessibility

Select `--profile input-accessibility` only for a relevant input or
usability change, on a build whose `brief --help` lists the profile:

```sh
pixelforge brief --lang tg --kind fix --controls both --profile input-accessibility --format markdown --prompt "Ҳангоми раҳо кардани тугма ҳаракат қатъ шавад; идоракунии боқимонда бетағйир монад."
```

The Tajik section **Идоракунӣ ва дастрасӣ** adds one design decision and
two unchecked acceptance items. Confirm the existing bindings, relevant
action conflicts, one-shot/held/simultaneous input, release and cancellation,
focus loss and resume. For touch controls, when in scope, decide reachable
and separated target sizes/spacing, readable labels/icons, visible focus
and feedback not conveyed by color alone. Preserve unrelated input modes
and layout rather than inventing a new control scheme.

The acceptance items ask you to verify each relevant action without
duplicate or stuck input, and to check controls/readability at the
smallest intended viewport without clipping. The example has five
unchecked items in total (three baseline and two profile-specific).
In JSON, both the canonical `profile` and added `section` are
`input-accessibility`; all supported brief languages are available.

The concrete `--controls` choices are `keyboard`, `touch`, and `both`;
`undecided` keeps that selection open when explicitly requested.
A requested gamepad can be discussed in a plan, but `--controls gamepad`
is not a valid option and the profile does not add controller support.
Leave undecided bindings, target sizes and device details open. This
offline brief reads no project, invokes no model or accessibility checker,
creates no assets or code, and tests no control, physical device or
assistive technology. Keep the checklist open until actual tests on the
intended game and devices support it; a plan is not an accessibility
compliance certificate.

### Plan camera framing and pixel-art scaling

If installed help lists `--profile camera-scaling`, select it for a
camera framing or pixel-art display question:

```sh
pixelforge brief --lang tg --kind feature --controls both --profile camera-scaling --format markdown --prompt "Намоиши равшани пикселӣ ва чорчӯбаи камераро ба нақша гир; идоракунии мавҷударо нигоҳ дор."
```

JSON records the explicitly selected profile and added section as
`camera-scaling`. The profile adds one design section and two unchecked
acceptance items (five baseline-plus-profile items in this example) in
all 15 brief languages. Plan the logical viewport separately from actual
device resolution, pixel-grid alignment and nearest-neighbor sampling
where appropriate. Consider integer scaling where feasible; when the
scale or aspect differs, agree on an explicit fit or letterbox choice
instead of silently changing the requested canvas or aspect ratio.

Decide what play area, HUD and controls must remain visible. A static camera
is a valid design; plan bounds, target tracking, a dead zone, scrolling or
zoom only when requested. Observe the current camera and render settings
before modifying an existing game, preserving unrelated behavior and art.
Unknown dimensions, zoom or camera behavior remain undecided. The checks
ask for crisp scaling without unwanted blur, shimmer, gaps or clipped
essential content, and stable framing, target visibility and relevant HUD
anchors. Viewport resize or rotation is a check only when supported and in
scope. This offline plan neither creates nor inspects a camera, code,
renderer, project, asset or device; it makes no model call and certifies no
physical display or rendering quality. Keep checks open until tested.

#### Repair touch selection after scrolling

A garden tile puzzle may select the wrong tile after the camera moves.
Describe where the player taps, what tile should be selected, and the
camera state when the problem occurs. Preserve the HUD, collision rules
and art. That symptom is not proof of a particular implementation error.

```sh
pixelforge brief --kind fix --controls touch --profile camera-scaling --format markdown --prompt "In an existing garden puzzle, tapping a tile after scrolling selects the wrong tile. Plan a screen-to-world coordinate fix; preserve the HUD, art, and tile rules. Do not add zoom."
pixelforge plan --preview --prompt "In an existing garden puzzle, tapping a tile after scrolling selects the wrong tile. Plan a screen-to-world coordinate fix; preserve the HUD, art, and tile rules. Do not add zoom."
```

For a Tajik-language brief and the same literal plan request:

```sh
pixelforge brief --kind fix --controls touch --profile camera-scaling --lang tg --format markdown --prompt "Дар муаммои пикселии боғ пас аз ҳаракати камера ламс ба ҳуҷайраи нодуруст мерасад. Нақшаи ислоҳи координатаҳоро деҳ; интерфейс, тасвир ва қоидаҳои ҳуҷайраҳоро нигоҳ дор. Масштабро тағйир надеҳ."
pixelforge plan --preview --prompt "Дар муаммои пикселии боғ пас аз ҳаракати камера ламс ба ҳуҷайраи нодуруст мерасад. Нақшаи ислоҳи координатаҳоро деҳ; интерфейс, тасвир ва қоидаҳои ҳуҷайраҳоро нигоҳ дор. Масштабро тағйир надеҳ."
```

These commands do not run a game, inspect a workspace, or contact a model.
Review the literal preview and keep the proposed checks open:

- [ ] Tap the same world tile before and after scrolling; its selection is consistent.
- [ ] HUD controls remain reachable and do not issue an unintended tile action.
- [ ] Level edges and any level smaller than the viewport follow the existing camera policy.
- [ ] Re-entry to the scene preserves the intended framing and input mapping.

Only test zoom or rotation when the existing game supports it and the
change actually affects it. The requested game still determines coordinates,
viewport size and bounds; do not infer them from the example.

## 2. Turn the draft into a decision you can test

Replace the generic suggestions with choices for your game. For Seed Catcher:

- **Core loop:** each catch adds one point; the third missed seed ends the round.
- **Controls:** Left and Right keys and two touch buttons move the basket. A
  visible restart action resets score and misses.
- **Pixel art:** keep original sprites, a 16×16 tile grid, and silhouettes that
  distinguish the basket from falling seeds.
- **Acceptance checks:** catch one seed and see the score increase once; miss
  three; restart and check both counters reset; repeat on keyboard and touch.

Carry the decisions you approve into the next `--prompt` or into a reviewed
text file on builds that support `ask --stdin`. `ask` does not load the
`brief` JSON or Markdown automatically. On builds without `brief`, make
this checklist by hand and use the same review step.


### Optional: ask a model for a draft before creating a workspace

Choose the next step according to what you actually need:

| Goal | Command | Does the selected provider receive data? |
|---|---|---|
| Organize an idea without a model | `brief` | No; deterministic local checklist |
| Examine the exact planning messages | `plan --preview` | No; only the public planning template and supplied user text |
| Interpret an idea before a project exists | `plan` | Yes; the explicitly supplied text and specialized planning instruction |
| Review an existing project | `ask --read-only --workspace ...` | Yes; the prompt and any permitted text reads |
| Apply an approved change | Normal `ask --workspace ...` | Yes; guarded model-directed operations |

This source includes `plan` and `plan --preview`; check installed help
if using an older revision. Use `brief` instead on builds without `plan`.
For an offline look at the exact public planning instruction and user
message, run the following (no model settings needed):

```sh
pixelforge plan --preview --prompt "Барои Android як муаммои пикселӣ ба нақша гир."
```

The JSON array on stdout contains only these two messages, with text safely
escaped. Stderr explicitly states that no provider was contacted. You can
also use `--preview --stdin` with input you deliberately supply. The same
validated message builder is used for actual planning; the preview does
not include model settings or a model answer and does not assess provider
availability. The supplied user message may itself contain private text;
review it locally before sharing. For the model-assisted route, set up your own
chosen compatible text-chat endpoint and model, then use `pixelforge check-config` for the existing
local settings check. It does not contact the model or prove that the
provider will respond. Do not configure or share a credential for this
documentation or its tests.

The following is an example **only for a user who intentionally chooses to
send the reviewed prompt to their configured provider**. The provider may
charge for that request, even though no game is built. No real provider was
contacted to create this documentation example.

```sh
pixelforge plan --prompt "Барои Android бозии хурди пикселӣ бисоз: бо ламс тухмро ба гулдон расон. Шумораи сатҳҳо ва рангҳо ҳанӯз муайян нашудаанд."
```

**Scripted example — no real model was contacted.** The integration fixture
below returns fixed Tajik text through the existing mocked adapter. It
demonstrates the actual draft notice and output placement, not what any
real model understands or would answer:

```text
Model-generated planning draft; no project inspected or changed, no checks run.

Ҷавоби санҷишии сохта — ин натиҷаи модели воқеӣ нест.
Талабот: бозии муаммоии пикселӣ барои Android, бо ламс тухмро ба гулдон расондан.
Пешниҳод: ламс → ҳаракати тухм → расидан ба гулдон → бозоғозӣ.
Қарорҳои боз: шумораи сатҳҳо, палитра, андоза ва муҳаррик.
- [ ] Пас аз сохтани бозӣ ламс, расидан ба гулдон ва бозоғозиро санҷед.
- [ ] Хондашавии интерфейсро дар дастгоҳи воқеӣ санҷед.
```

Here, the only agreed platform/interaction requirements are Android and
touch input. The round behavior is a proposal. The level count, palette,
dimensions and engine are still decisions for the user, and the tests
are deliberately unchecked. Review the result for assumptions, omissions
and any unrelated suggestions. A real provider's language and response
quality depend on that provider; a successful completion does not establish
that it understood the request.

For longer text, `plan --stdin` consumes only explicitly piped or redirected
UTF-8 input (maximum 64 KiB including one optional leading BOM). Review the
text before sending it. Choose either one inline prompt or stdin; the
command does not load a brief, project notes, current files or a workspace
by itself.

The planning command makes one application-level call through the configured
adapter. It sends no tool schemas or tool-choice instruction, does not
construct an agent or read/write project files, and creates no trace,
assets, build or test results. It treats returned text as an untrusted
draft and never applies it automatically. If the adapter reports a parsed
tool call, an empty reply, unsafe terminal control characters or an oversized
planning reply, the command stops without printing a draft; there is no
application-level retry or follow-on action. Check stderr and the actual
exit status; malformed input or a provider error is not a completed plan.

Revisions that normalize planning reply line endings accept paired CRLF
and display them as LF, so an ordinary Windows-style reply is not rejected
merely for its line endings. The original UTF-8 byte count is checked
against the 128 KiB reply limit before normalization. A bare carriage
return or other disallowed terminal control still causes rejection, not
partial output or execution. This affects display only; it does not change
the request sent to the configured model or certify its content. Older
builds may reject CRLF replies; check your installed source version.

Newer revisions also reject explicit bidirectional formatting controls
(U+202A–U+202E and U+2066–U+2069) in a returned plan, because those invisible
characters can reorder the displayed text. Ordinary right-to-left letters,
combining marks and mixed-script text are preserved. This is a display
validation error, not a language restriction. The configured model request
has already occurred; the rejected reply is not printed or retried.
If PixelForge reports this error, review the provider's output settings before
deciding whether to make another request. The offline brief's canonical
JSON instead preserves the decoded request, while its Markdown display
shows explicit formatting controls as visible escapes. Check the installed
revision: older planning builds may not reject these controls.

A supporting revision additionally rejects the explicit directional
marks U+061C (Arabic Letter Mark), U+200E (Left-to-Right Mark), and
U+200F (Right-to-Left Mark) in a returned plan. The same fixed
unsafe-terminal-control diagnostic applies; no part of the rejected
reply is displayed. Ordinary Arabic or other RTL letters, combining
marks, mixed digits, and the shaping joiners U+200C/U+200D remain valid.
Earlier builds may accept the three additional direction marks.
This check is not a judgment of the language or the model's reasoning.
The request may already have incurred a cost; no automatic retry or
new provider call is made. The offline brief continues to preserve
source text in JSON and display explicit direction marks as visible
escapes in its Markdown representation.

Carry only the decisions you approve into the next local setup or explicit
workspace request. Do not automatically feed the entire model reply back to
a model as instructions. For a separate text-only, mock-only regression of
this route, see [the multilingual plan acceptance test](DEVELOPMENT.md#model-assisted-planning-acceptance).

## 3. Ask for a written brief before implementation

Create a clean project or use a copy of an existing one. New starter creation
requires a supported Linux descriptor-relative filesystem and native no-replace
publication; unsupported environments fail without an overwrite fallback. It is
not a game build. See [scaffold publication](SCAFFOLD_PUBLICATION.md). For example:

```sh
pixelforge init --engine phaser --name "Seed Catcher" --output ./seed-catcher
```

If the project has constraints, put them in `PROJECT_NOTES.md` inside that
project. For this example you could write: “Keyboard and touch; a 16×16 tile
grid.” After configuring a compatible model, you can use `check-config` on
builds that list it in `pixelforge --help`:

```sh
pixelforge check-config
```

Exit `0` means the settings passed local checks; exit `2` means the JSON report
lists fields that need attention. The check does not read your key, contact the
provider, or prove that a model is available. Keep the default JSON for
scripts. For readable status messages instead, choose a supported configuration
text language, for example:

```sh
pixelforge check-config --lang tg
```

This changes presentation only; the same four setting names, underlying
checks and validation exit status apply, and raw setting values are not printed.
For a UTF-8-aware reader or redirected output when the ordinary text stream
cannot encode the selected language, choose the explicit byte-output option:

```sh
pixelforge check-config --lang tg --utf8
```

The option requires `--lang` and an open binary stdout stream. It writes
UTF-8 bytes to that stream without changing its encoding or opening files.
Without the flag, the original localized behavior remains; omit `--lang`
for the original full JSON. Use installed help on older revisions. Command
flags and parser errors remain English. Unlike `brief`, `plan --preview`
and `check-config`, `plan` without preview and `ask` do contact your selected
model. Do not put credentials in the prompt.

Point the agent at the project context and ask for a specific deliverable:

```sh
pixelforge ask --workspace ./seed-catcher --prompt 'Make a small pixel-art game about catching falling seeds in a basket. Read PROJECT_NOTES.md first. Before coding, write a short game brief to docs/GAME_BRIEF.md with the core loop, controls, visual limits, and acceptance checks. Plan one point per catch, an end after three misses, and a restart that resets both counters. Do not edit game code.'
```

If you don't have project notes, omit the sentence asking to read them.
“Do not edit game code” is an instruction to the model, not a read-only mode.
Review the brief and inspect the actual project diff before asking for
implementation. Keep the next `ask` focused on the approved slice. A written
brief is not code, and a successful file write or static project check is not
a playable build.

### Send a reviewed, multi-line request explicitly

If your installed `pixelforge ask --help` lists both `--stdin` and
`--read-only`, save only the decisions you want the model to receive in
a separate UTF-8 text file, for example `approved-review.txt`:

```text
Inspect the existing Seed Catcher restart logic.
On the Results screen after three misses, tapping «Бозӣ аз нав» should reset score and misses.
Keep existing art, scoring rules, and keyboard controls unchanged.
Report a proposed fix and acceptance checks; do not implement it.
```

With the existing `seed-catcher` project, run:

```sh
pixelforge ask --read-only --workspace ./seed-catcher --stdin < approved-review.txt
```

Unlike `brief --stdin`, this sends the supplied text to your configured
model. The shell redirects only the file you selected. PixelForge treats
it as prompt text, not an automatically imported or executed brief. The
read-only mode limits the agent to guarded project listing and text reads,
with no project creation, editing, or usual trace write. Selected project
text may also reach your model, so this is **not offline**.

Keep the reply as a proposal until you approve implementation. If you
later intentionally authorize a particular edit, write those decisions
in a separate `approved-task.txt` and use ordinary ask:

```sh
pixelforge ask --workspace ./seed-catcher --stdin < approved-task.txt
```

Ordinary ask can edit the workspace and record its usual trace, just as
with an inline `--prompt`. Do not automatically pipe an unreviewed
`brief` into `ask`; keep credentials and unrelated private content out of
the selected input. The input choices are mutually exclusive, and the
64 KiB raw-byte limit includes any leading UTF-8 BOM. Invalid, blank, or
NUL-containing piped text is rejected before model or workspace setup.
If your installed ask does not list `--stdin`, keep using an explicit
inline `--prompt` instead.

Newer shared prompt validation also rejects embedded NUL characters and
invalid Unicode text supplied inline, before either editing or read-only
ask initializes settings, a provider, or a workspace. The fixed errors
`Prompt contains NUL characters. Save the source as UTF-8 plain text.`
and `Prompt is not valid UTF-8 text.` describe the request text, not a
provider rejection. Make a clean UTF-8 plain-text copy of the intended
request; do not paste malformed text, private content or an API key into
an error report. Check the local command and input before submitting again.
Valid Unicode text, including its original leading and trailing whitespace,
is preserved. Older revisions can differ in the inline error wording.

## Report a gameplay bug without redesigning the game

Write what you did, where it happened, what you saw, and what should have
happened instead. Include the affected controls or device when known. Start
with an offline fix draft on builds that support `brief` and its format option:

```sh
pixelforge brief --kind fix --controls touch --format markdown --prompt 'On the Results screen after three misses, tapping Play again starts another round with three misses instead of zero. Keep the current scoring, keyboard controls, and sprites.'
```

Replace the generic checks with this game's specific scenarios: the restart
should clear the miss counter on touch, and a neighboring action, such as
scoring a catch or restarting by keyboard, should still work. Do not label a
suspected cause as confirmed unless you have evidence for it.

If you want the agent to inspect the project first, request a diagnosis before
approving an edit. For example:

```sh
pixelforge ask --workspace ./seed-catcher --prompt 'On the Results screen after three misses, tapping Play again starts another round with three misses instead of zero. Inspect the existing restart logic. Report the smallest likely fix and how to verify it. Do not edit project files. Keep scoring, keyboard controls, and sprites unchanged.'
```

Review the findings before asking the agent to implement a fix. This is an
instruction to the model, not a sandbox-enforced read-only mode. `ask` can
still record its usual compact trace in `.pixelforge/traces.jsonl`. Neither
a diagnosis nor a passing static check proves the bug is fixed in play.

### Restrict a review to existing project reads

If your installed `pixelforge ask --help` lists `--read-only`, you can use
it with an existing workspace for a diagnosis before approving edits:

```sh
pixelforge ask --read-only --workspace ./seed-catcher --prompt 'Inspect the restart logic and propose a touch-control fix. Keep the art and scoring unchanged.'
```

In this mode the agent's registered tools only list files and read guarded
project text. File-writing and project-creation tools are not available;
the command does not create a workspace or write its usual run trace. It
returns the plan in the reply. Run the separate `verify` command if you
need the static project report. A reply is not proof that a suggested fix
works.

Unlike the offline `brief`, a read-only `ask` still uses your configured
model. The request and file text read by the agent can be sent to that
provider. Select a workspace appropriate to share with your model; this
mode restricts project tools, not what your provider does with the request.

### Read review evidence

When `pixelforge ask --help` lists `--review-evidence`, request it explicitly
with `--read-only`. Unlike ordinary `ask`, this never grants editing,
scaffolding or static verification tools. The provider still receives the
prompt and text requested by the review. This is not an offline command.

Here is a POSIX-shell example using a project you have already created and
a compatible, configured model. Run from the folder containing
`seed-catcher`:

```sh
pixelforge ask --read-only --review-evidence --workspace ./seed-catcher --prompt 'Inspect the restart flow and propose a fix.' > review-plan.txt 2> review-evidence.log
```

The shell, not PixelForge, creates or replaces the two named files; choose
fresh private destinations outside the project and do not overwrite an
earlier record. The final reply goes to `review-plan.txt`. A run that
reaches the review loop emits one JSON evidence record to stderr; failure
can also emit a plain-text error line, and configuration or usage failures
before the loop may emit no evidence. Check the command's exit status;
do not assume the entire stderr stream is a single JSON document.

For example, if a scripted review lists the project once, reads one text
file successfully and then returns a proposal, its evidence is:

```json
{
  "review_evidence": {
    "reply_status": "final_reply_received",
    "tool_results": {
      "list_project_files": {"success": 1, "error": 0, "omitted": 0},
      "read_text_file": {"success": 1, "error": 0, "omitted": 0},
      "other_requests": {"success": 0, "error": 0, "omitted": 0}
    },
    "checks": {
      "static_verification": "not_run",
      "build": "not_run",
      "gameplay": "not_run",
      "device_tests": "not_run"
    }
  }
}
```

This example describes synthetic review behavior, not an actual model answer
or a tested fix. Counts refer to prepared tool results, not unique files
or confirmed provider receipt:

| Field | Meaning |
|---|---|
| `reply_status` | `final_reply_received` means the loop received a final nonempty reply; `no_final_reply` means it did not. Neither proves the plan is correct. |
| `success` | A prepared list/read tool result indicated success. Repeated requests count separately; a list may be bounded. |
| `error` | A prepared result indicated failure (for example, an unavailable file or unregistered tool). |
| `omitted` | The tool result was replaced with an omission message to respect the run's output budget. It is not successful evidence. |
| `other_requests` | Fixed aggregate category for other requested tool names, without echoing their names or granting additional tools. |
| `checks` | All four fields are `not_run`: a read-only review does not verify, build, play, or physically test the game. |

A failed or interrupted loop can leave partial counts, including results
prepared before the next provider call. A successful read does not establish
that the model examined all relevant code, or that its answer is correct.
The evidence record is generated from the runtime's fixed counters, not
from claims in the model reply.

The record contains neither paths, prompts, file contents, raw tool
arguments, IDs nor arbitrary tool names. It is not a privacy filter for
model replies, provider requests, or unrelated error messages. Review the
whole log before sharing it; the separate plan can contain project text.
Read-only review writes no usual trace and the evidence itself does not save
a project file. Omit the flag for the existing reply-only workflow.

**Accept a change only with separate evidence.** Approve the proposed
edit, use a clean copy or version control, inspect the actual diff, run
`pixelforge verify --workspace ./seed-catcher`, build the game with its
actual dependencies, then play the relevant acceptance scenarios on the
intended controls/device. Static, build, gameplay and physical-device
results remain distinct even if the model says all tests passed.

### Read a localized static verification

After an approved edit (or before dependencies are installed in a fresh
starter), choose the static verifier. If its installed help lists
`--lang` or `--language`, you can read the result in a preferred language:

```sh
pixelforge verify --workspace ./seed-catcher --lang tg
```

For an ordinary fresh Phaser starter with no dependency lockfile, the
localized result should say **Санҷиши статикӣ гузашт** with a
**ТАВСИЯ** for the lockfile check. Missing or empty lockfiles are advisories;
a missing game entry point or invalid manifest can be blocking failures.
The recognized categories and their statuses are summaries of existing
static checks, not a new set of checks. The summary distinguishes passed,
failed and advisory counts and does not infer passes for checks that never
ran (for example, when the manifest could not be read). Early failures
may produce only one reported check. Any unrecognized records are omitted
with a count rather than echoed as arbitrary text.

The same underlying verification decision and exit codes apply to full
JSON and text: exit 0 indicates a passing static result, including possible
advisories; exit 2 indicates a failed static result, invalid arguments or
a localized output encoding problem. Check stderr and the recorded
result, not just a count of the displayed rows. Use a UTF-8 terminal or
omit the language option if the localized text cannot be printed.

If installed help lists `--utf8`, use it with `--lang` to write the same
localized summary as UTF-8 bytes for a UTF-8-aware reader or redirected
output:

```sh
pixelforge verify --workspace ./seed-catcher --lang tg --utf8
```

This opt-in requires an existing open binary stdout buffer. Verification
does not begin if the language is omitted or that buffer is unavailable
(exit 2). It neither changes terminal encoding nor opens output files;
the caller controls any redirection. A failure to write the complete
summary returns exit 1, so partial output is not a successful result.
Localized exceptional failures use the existing binary stderr buffer
when available, with a fixed ASCII diagnostic attempted otherwise.
The verifier and its recorded result, default JSON and ordinary text
paths remain unchanged.

To diagnose a blocking static problem locally or automate a script,
use the original full structured output:

```sh
pixelforge verify --workspace ./seed-catcher
```

Omitting `--lang` preserves the full default JSON with its original
fields and details, which may include local project information. Explicit
`--lang en` also selects text; `--language tg` is the same as `--lang tg`.
Check `verify --help` for the available text languages; argparse help and usage errors stay English.
An exceptional failure with explicit `--lang` exits 1, emits a
fixed localized stderr explanation and no result on stdout. Without
`--utf8`, an incompatible terminal gets a fixed English fallback. It is distinct
from a recorded failed check (exit 2); the default JSON/error behavior is
unchanged without the language option and exceptional stderr may include
local diagnostic details. On older revisions, check installed help to learn
whether the localized exception path is available.
The text option omits raw paths, filenames, detailed messages and
diagnostics, but a summary is still project information to review before
sharing. It does not change files, execute the build, play a game,
measure accessibility, test devices or evaluate a model. Verify the
actual build and relevant acceptance scenarios separately.

## Test the route without a model

The development tests script provider conversations to check the real CLI,
request serialization, workspace tools, and compact trace without opening a
connection or requiring a key, service, Node.js, or browser:

```sh
python -m pytest tests/test_agent_brief_workflow.py
```

It checks that the reviewed pitch reaches the provider adapter, that the tools
read notes and write and read back a brief, and that the source is unchanged.
A second scripted route reads restart code without editing it. Neither test
evaluates real model answers, compliance, or game quality.

The separate review-evidence fixture checks opt-in/default output, partial
counts at the step limit, and the read-only flag requirement using scripted
provider responses and private synthetic sentinels:

```sh
python -m pytest tests/test_review_evidence.py
```

It does not call a real model or run a game.
