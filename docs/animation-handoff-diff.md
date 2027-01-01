# Offline animation handoff revision review

The companion [animation metadata handoff](animation-handoff.md) checks one explicitly supplied artist/developer plan. The revision reviewer compares **two such contracts**, not images, generated code or game state. It is intended for a developer or artist reviewing repeated PixelForge agent-generated animation planning drafts before implementation. It does not write either plan, create assets, open a workspace, run an animation, verify permissions, or contact a model. This is specialized animation metadata evidence, separate from general game-plan review and actual image-file inspection.

## Input and entry point

Supply one explicit strict UTF-8 JSON object on stdin. Its exact shape is:

```json
{
  "schema": "pixelforge.animation-handoff-diff-input.v1",
  "before": {"schema": "pixelforge.animation-handoff.v1", "assets": []},
  "after": {"schema": "pixelforge.animation-handoff.v1", "assets": []}
}
```

The empty arrays above are only a shape illustration: each before/after value must contain at least one valid asset and must satisfy the individual animation-handoff contract. Use the [complete invented revision fixture](animation-handoff-diff-example.json) as a working example. Its before/after values are entirely declared synthetic metadata, not measurements or an actual updated sprite sheet.

After preparing a local pair file containing both contracts, explicitly review it:

```sh
python -m pixelforge.animation_handoff_diff --stdin < animation-revision.json
python -m pixelforge.animation_handoff_diff --stdin --format markdown < animation-revision.json
```

You can try the exact invented example using:

```sh
python -m pixelforge.animation_handoff_diff --stdin --format markdown \
  < docs/animation-handoff-diff-example.json
```

No local files are discovered or opened by the comparator. The command takes the caller's stream only. The pair's complete raw input must fit within 128 KiB (including optional single UTF-8 BOM), using the same strict duplicate field, integer, depth and encoding admission policy as one handoff. Each component contract separately retains the frame, asset, sequence, timing and transition count limits. Invalid shape on either side fails closed before a comparison is returned. Exit diagnostics never echo arbitrary source content or paths.

## What is compared

- **Assets:** exact identifier matches, declared source/permission field and proposed sheet dimensions. A changed identifier is shown as a removal and an addition, never as a guessed rename or verified asset identity.
- **Frames:** source rectangle, logical anchor, collision metadata and before/after review positions. Geometry differences include exact bounded before/after values. Intentional alias rectangles can share the same pixel source; distinct exact IDs remain separate. Reordering frame records alone is recorded as a relative review-order change, not an animation sequence change.
- **Animations:** exact clip IDs; ordered frame sequence, timing representation and values, loop/one-shot, completion, anchors/collision policies, restart and interruption. These are independent fields. The reviewer reports both exact changed values and the nominal one-cycle duration before/after as reduced rational milliseconds, plus longer/shorter/same/not-comparable. Equivalent timing may produce the same nominal cycle despite a changed sequence or FPS representation. A missing/ambiguous frame, unknown timing or misaligned duration list makes the cycle unavailable; it is never silently reported as zero.
- **Transitions:** exact declared directed edges (from, to, trigger), represented as multiplicities. Added/removed edges and duplicate-count changes are distinct. Edge-list order is not interpreted as actual runtime precedence; the metadata contract defines no such runtime behavior.
- **Issue categories:** the two independently reviewed metadata status/count summaries and fixed conflict/decision-category counts before/after. More/fewer/same counts do not prove an exact defect was introduced or fixed; issue identity is deliberately not guessed.

The output uses `pixelforge.animation-handoff-diff.v1` and preserves input review ordering within unique ID matches. Shared review-order changes ignore mere additions/removals. If a group contains duplicate IDs, parent or child alignment is explicitly limited. The report preserves safe identifiers and ordinals, plus aggregate uncompared nested counts when a duplicate asset ID makes child matching impossible. It does not silently merge duplicates or assert that an ambiguous group is unchanged. Counts of added/removed/changed/ambiguous records count ID groups, not individual raw definitions in a duplicate group; the latter are preserved by positions/counts. An added/removed unique entity carries its declared unpaired metadata. The Markdown handoff lists exact changed values and nominal cycles for human review, rather than turning them into completed work.

### Example result

The invented fixture changes a proposed sheet from 48 x 16 to 64 x 16 pixels; it relocates one source frame rectangle, reorders shared frame records, and changes one loop from 12 FPS to 10 FPS. An action one-shot retains a 235 ms declared nominal cycle despite different explicit per-frame durations, and its interruption policy updates along with the corresponding declared edge removal. The expected review reports metadata consistency on each side, actual changes to the bounded declarations, and a longer nominal loop cycle. It does not claim a real pixel sheet was edited, any animation was rendered, or the target phone will perform at a particular frame rate.

## Exit semantics and review boundary

| Exit | Meaning |
| --- | --- |
| 0 | Both source contracts were shaped correctly, exact identity alignment was available, and the **after metadata** has no open decision or inconsistency under the supported rules. A before state can still have contained decisions/conflicts; inspect both statuses. It is not game acceptance. |
| 1 | A comparison report is returned, but after metadata has open decisions/conflicts or duplicate identities limit alignment. A human should review the indicated differences. |
| 2 | Fixed invalid input/output diagnostic, no valid complete report. An incomplete stream must not be interpreted as a completed comparison. |

No reported status establishes author permission, image integrity, actual asset identity, visual quality, runtime timing, transition implementation, gameplay or device performance. The result explicitly records asset files not read, permission not verified, rendering/gameplay/device not run. Share locally only after reviewing the supplied metadata IDs and values; the output is not an anonymity guarantee. Actual independently verified PNG dimensions and digest evidence may later be cross-checked only by explicit asset mapping, not inferred from a matching filename or ID.

## Offline tests

The specialized targeted suite exercises exact-ID matches, reordering and source-rectangle aliases, exact rational equality/direction, unknown sequences and timing, added/removed and ambiguous identities, exact before/after geometry and policy values, edge multiplicities, category-count decisions vs conflicts, malicious/invalid shape, duplicate JSON and input/output limits, ASCII Markdown, actual CLI subprocesses, and the absence of provider/network/native operations. The first animation metadata handoff module is left byte-for-byte unchanged. These checks only certify the declared metadata comparison and its CLI contract; they are not real asset acceptance.
