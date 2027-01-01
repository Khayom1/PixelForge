# Optional sprite geometry alignment

PixelForge is an AI agent specialized for 2D pixel-game development, not a
game or image renderer. This optional, offline review connects two existing,
explicit contracts:

1. The original JSON bytes of a proposed
   `pixelforge.animation-handoff.v1` (see the
   [animation handoff example](animation-handoff-example.json)).
2. A selected project's root-level `pixelforge-assets.json`, declaring
   `pixelforge.local-assets.v1` with the expected digest, dimensions and
   optional uniform sprite-grid dimensions for each chosen PNG file
   (see [local asset integrity](LOCAL_ASSET_INTEGRITY.md)).

The selected ID sets must match exactly, case-sensitive. Ambiguous case-folded
plan IDs or duplicate frame IDs are rejected. A missing or extra selected
asset is not silently inferred, dropped, or loaded. To review a different
explicit subset, prepare corresponding declarations in both contracts.

## Review scope

The original artist metadata is passed through the existing strict bounded
animation parser and its planning review. The local manifest is observed
once through the bounded no-follow reader. Before reading any PNG payload,
all corresponding declared sheet sizes, known frame rectangles and applicable
uniform grid geometry must agree. Missing sheet or frame geometry remains
unverified. A metadata mismatch means the two declarations do not agree; it
does not establish actual PNG dimensions.

A declared `sprite_sheet` requires each reviewed frame's rectangle to match
one complete declared uniform grid cell, including aligned x/y coordinates.
Unused cells, gaps between used cells, and exact rectangle aliases with
distinct frame identifiers are allowed. A declared `image` can be an
irregular or gapped atlas: only containment within the declared sheet is
required, not a uniform grid. The independent artist review retains its own
overlap, anchor, collision, timing, reference, transition and permission
decisions.

Only after this preflight does the existing local asset-integrity reader
check each selected PNG’s original SHA-256, actual dimensions, CRC, supported
PNG profile and complete bounded zlib scanlines against the **same observed
manifest specifications**. Prior success statuses, proposed dimensions,
or matching filenames alone cannot establish actual-file evidence. Actual
files are verified in artist plan order. No payload for an unmapped or
unrequested asset is read. The observations do not form an atomic
multi-file snapshot of a mutable workspace: later edits may invalidate them.
The review does not generate, modify or render a file.

## Python API

```python
from pathlib import Path
from pixelforge.sprite_alignment import (
    verify_sprite_alignment,
    validate_sprite_alignment_result,
)

# The caller must supply the original explicitly selected, bounded plan bytes.
result = verify_sprite_alignment(Path("my-existing-project"), selected_plan_bytes)
validate_sprite_alignment_result(result)
print(result["status"])
print(result["planning_status"])
```

The result is the small, fixed schema `pixelforge.sprite-alignment.v1`.
`geometry_aligned` can be true only when all the explicit mapped files
pass integrity review and all planned rectangles align with their sheet
profile. This is **geometry alignment only**, not a declaration that the
planning contract is consistent or ready for a game. In particular,
`planning_status` can be `needs_decisions` or `inconsistent` due to
independent animation/provenance/permission decisions even where geometry
aligns. A planning status is not a license verification.

Other result states are `invalid` (observed inconsistency), `unverified`
(missing evidence or unsupported capability), and `resource_limited`.
Failures stop without an overall successful partial result. Verified asset,
frame and grid-frame counts refer only to assets whose actual PNG bytes
passed the profile; declared geometry preflight alone does not increase
these counts. Fixed issues and, when known, the one-based failing plan
asset/frame ordinal explain the failure without raw values. Underlying
asset-integrity errors are fixed codes. The result contains no paths, IDs,
digests, dimensions, frame rectangles, raw pixels or native exception text.

The validator checks projection consistency, not the provenance of an
arbitrary supplied result. The library verifies the actual selected files
rather than trusting a previously generated or supplied status object.

## Optional standalone review CLI

The review-only module can be invoked against an explicitly selected existing
project and the original plan JSON on stdin:

```sh
python -m pixelforge.sprite_alignment --workspace ./project < animation-handoff.json
```

This standalone review API is intentionally not registered as an agent tool
or integrated into the production `pixelforge` command. It does not find,
read, execute or upload any other project content; provider configuration is
not used. Stdout is one fixed JSON result. Exit 0 means geometry aligned,
exit 1 means the review did not align, and exit 2 means the invocation,
input-stream or output operation failed. A failed output stream may have
received incomplete bytes; it is not a successful result. No output file
is created automatically.

## Resource limits and boundaries

The artist parser admits at most 128 KiB of explicit plan bytes, 16 plan
assets, 256 frame records total, and its other existing bounded metadata
limits. The actual reader independently enforces the prior PNG profile
limits: 128,000 original manifest bytes; 4 MiB original bytes per PNG;
16 MiB aggregate original bytes; 2,048-pixel dimensions; 64 MiB aggregate
decoded scanlines; bounded chunk counts and streaming input/output.
The exact selection equality means this alignment reviews at most 16 of the
64 files that the standalone asset-integrity manifest schema can otherwise
describe. Invalid artist geometry and selection mismatches are rejected before
any selected PNG content reads.

No asset permission, pixel interpretation, visual quality, rendered frame,
runtime sequence, collision behavior, game performance or device claim is
established. Missing native descriptor primitives do not silently fall back
to a weaker local reader. Synthetic tests use only local generated fixtures,
including the actual artist example, regular-grid and irregular atlas
geometry, unknown/mismatched mappings, bounds, aliases, actual digest/header/
zlib failure, partial file validity, resource exhaustion signals, and
fixed CLI/result behavior. No live provider, third-party artwork or game
runtime is used.
