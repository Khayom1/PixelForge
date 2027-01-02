# Artist schematic SVG (offline, declared metadata only)

The [animation metadata handoff](animation-handoff.md) records a proposed sprite-sheet layout, anchor/collision policy, animation sequence, nominal timing and state transitions. This optional standalone export turns an explicitly supplied valid handoff contract into a static, paginated vector diagram for artist/developer discussion. It is a **metadata schematic, not a screenshot, actual sprite sheet, animation playback, playable game, rendered asset, quality score or performance test**. It does not read image bytes, inspect a project, access a provider, generate game assets or determine permission. PixelForge remains the specialized 2D game-development agent; this is one local review artifact in its planning workflow.

## Generate one artist page

The input uses the same bounded `pixelforge.animation-handoff.v1` shape and explicit stdin parser as the metadata handoff. Use fresh output filenames in all examples: ordinary shell `>` can truncate an existing schematic even on failure. Bash-only `set -C` (noclobber) can refuse an existing regular destination, but is not an atomic publication guarantee:

```sh
python -m pixelforge.animation_handoff_svg --stdin < animation-plan.json > schematic.svg
```

For a contract with multiple assets, select the exact unique declared identifier:

```sh
python -m pixelforge.animation_handoff_svg --stdin --asset player --page 2 \
  --theme dark < animation-plan.json > schematic-page-2.svg
```

The command requires the caller's explicit stdin stream, does not discover or open source paths, and outputs one standalone SVG to stdout. The shell redirection is the caller's explicit output action. Open the generated vector locally in an SVG reader; there is no bundled web app, remote fonts, JavaScript, image links, or default network. The SVG is intended to be zoomed on smaller displays; use the full text/JSON [handoff](animation-handoff.md) alongside it for exact values and accessibility.

Try the supplied invented handoff:

```sh
python -m pixelforge.animation_handoff_svg --stdin --theme light \
  < docs/animation-handoff-example.json > example-schematic.svg
```

Its proposed 48 x 16 sheet, 3 source rectangles, 2 declared animation clips, and 3 transition edges are invented metadata, not assets in a game. You will see a 3-rectangle schematic with declared frame marker information and the nominal 500/3 ms loop and 235 ms one-shot cycle. There are no sprite pixels in the diagram.

## Reading the visual

- **Declared sheet:** proportional sheet outline, schematic guide grid (not an actual pixel grid), and all declared frame rectangles with a visible intersection. Frame ordinals relate to frame metadata and timeline segments; current-page details are highlighted. A rectangle exceeding the sheet is explicitly marked as an outside-sheet declaration, clipped numerically and graphically to the visible sheet. Entirely outside rectangles have no drawn body and remain present in the metadata details. Sheet or frame rectangle unknown? No geometry is invented.
- **Anchor/collision symbols:** declared anchors and collision boxes are indicated on sufficiently large highlighted frame rectangles, using dot and dashed outlines. These are logical metadata positions; very small rectangles may show only an outline, while their exact values remain in the page's details and full handoff. No collision is simulated or verified.
- **Frame metadata:** safe frame IDs, rectangle, anchor and collision values in logical pixels, ordered by the plan, with unknown values explicitly marked.
- **Timing bars:** known integer FPS or valid per-entry duration declarations produce proportional nominal single-cycle segments. Unknown/mismatched timing instead produces equal order-only blocks, explicitly labeled *not equal time*. A broken/ambiguous frame reference uses a distinct unresolved label and prevents a usable cycle estimate. Frame-entry order is preserved, including repeated frame references. Tiny time-proportional segments may be below a screen pixel at an initial zoom, but all entries are represented; view exact sequence/durations in the full metadata report.
- **State transitions and unresolved metadata:** declared edges and fixed issue categories/ordinal locations, not an executed FSM or proof of completion handling.
- **Status:** the badge is the **whole manifest's metadata status**, not the selected asset's acceptance or an actual image result. The selected asset's issue count is shown separately.

The SVG includes a root title and description, group/text and frame/entry labels, fixed color-contrast palettes, non-color status labels, and proportional vector geometry. Light and dark themes are deliberately optional. WCAG-style contrast calculations for key metadata text are covered by tests, but screen-reader traversal, zoom behavior and physical phone readability require real viewer/device evaluation.

## Bounded pages

Each asset schematic page includes the declared sheet overview and up to 16 frame detail rows, 4 animation clips, 12 state edges, and 10 issue rows. Page badges and range text identify what is shown and the total. Out-of-range pages fail instead of silently redirecting; all known visible rectangles remain on every selected asset page. Long or difficult-to-read labels retain their exact identifiers in details/labels. Input byte/count limits come from the underlying handoff parser, including 128 KiB raw JSON, max depth 32, aggregate 256 frames/64 clips/1,024 sequence entries/128 transitions. A page is bounded to 760 logical SVG units wide, at most 3,200 high, no more than 1 MiB UTF-8 output, and fixed diagram primitives. It is a schematic report, not generated game graphics.

Exit codes mirror the handoff:

| Exit | Meaning |
| --- | --- |
| 0 | One complete schematic emitted; the declared whole plan's metadata is consistent under supported rules. |
| 1 | One complete schematic emitted; the declared metadata has remaining decisions or contradictions. |
| 2 | Fixed invalid input, ambiguous/unavailable asset selection, unsupported/out-of-range page, or incomplete output. Invalid input/selection returns no SVG. |

Do not interpret exit 0 or the `CONSISTENT` badge as permission, file integrity, visual quality, actual animation completion timing, a game build, playtest or device certification. The command performs none of those checks.

## Verification

The local tests validate actual XML structure, no external/script/image elements, proportional source rectangles and anchor/collision symbols, rational timing and duration proportions, unknown/broken references and order-only labels, partially or entirely outside-source geometry, exact aliases and duplicate identities, pagination, dense subpixel segments and output bounds, contrast and accessibility title/description, safe identifier/argument handling, actual command stdout and complete-output errors. The generated light/dark example was also rasterized with a local static vector renderer and visually inspected as a **metadata diagram only**, not as a browser/device or game verification. The underlying immutable metadata validator is reused, no inferred source pixels or provider calls.
