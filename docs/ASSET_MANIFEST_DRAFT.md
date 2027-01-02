# Optional explicit local asset manifest drafting

The [local asset integrity reviewer](LOCAL_ASSET_INTEGRITY.md) requires
an explicit `pixelforge-assets.json` with expected original PNG digests and
dimensions. This optional draft API removes the manual digest/dimension
bookkeeping for files the caller has explicitly chosen. It does not produce
artwork, discover assets, scan a directory, call a model, or run a game.

## Select existing local PNGs

Supply one original UTF-8 JSON selection document to the review:

```json
{
  "schema": "pixelforge.asset-selection.v1",
  "assets": [
    {
      "id": "HeroSheet",
      "path": "assets/hero.png",
      "kind": "sprite_sheet",
      "frame_width": 16,
      "frame_height": 16
    }
  ]
}
```

For a simple `image`, use exactly `id`, `path` and `kind`, without the
grid fields. No caller-provided digest or sheet dimensions are admitted.
The complete selection is structurally validated before opening the chosen
workspace: exact fields, unique case-insensitive IDs and paths, the existing
bounded relative `assets/` PNG path grammar, and bounded integer grid
dimensions. Protected paths, links and non-regular files are not eligible.
No other file is selected implicitly.

The chosen project's existing manifest (if any) is not read or replaced.
The reader observes only the selected PNGs through the existing bounded
no-follow, regular single-link file primitive. Before accepting a read, this
primitive rechecks the original reachable parent and selected file identity
through the no-follow directory path without rereading the payload. A
detectably rebound selected ancestor/name is an unverified `asset_changed`
result, never a successful draft from detached bytes. It derives the actual
original SHA-256 and CRC-checked IHDR dimensions, then requires the complete existing
narrow PNG integrity profile (including actual CRC/zlib/scanline checks)
and the existing manifest grid geometry. A header alone is not accepted.
The complete newly drafted manifest must pass the prior exact manifest
parser before it is returned.

## Separate safe review and private draft

```python
from pathlib import Path
from pixelforge.asset_manifest_draft import (
    review_asset_selection, draft_asset_manifest, validate_asset_draft_report,
)

root = Path("my-existing-project")
# selection_bytes must be the original explicitly selected JSON bytes.
status = review_asset_selection(root, selection_bytes)
validate_asset_draft_report(status)  # fixed, nonrevealing report only

# Request private selected-file metadata separately.
draft = draft_asset_manifest(root, selection_bytes)
if draft.report["eligible_for_manifest"]:
    private_manifest = draft.private_manifest
    # Inspect and decide how to save this private draft locally.
```

`review_asset_selection` returns only the fixed
`pixelforge.asset-manifest-draft.v1` status projection (counts, fixed
issue codes, a failure ordinal if known, and fixed caveats). It does not
return paths, IDs, digests, dimensions, pixels or native exceptions.
`verified_selection` means every explicit file passed the narrow profile
and a valid draft can be constructed. It does **not** mean a manifest has
been saved.

The separate `draft_asset_manifest` call explicitly returns an
`AssetManifestDraft` containing that report and, only on complete success,
the private `pixelforge.local-assets.v1` manifest data. The private
manifest contains the selected local relative paths, identifiers, actual
original-file SHA-256 digests, observed dimensions and applicable grid
settings. Treat it as project data, not as the status-only projection;
do not share it as if it were anonymous. Any invalid/unsupported file,
resource limit, observed read change or failure to complete the draft
prevents private manifest output. No partial private draft is returned.
No existing or new file is automatically written by either API.

## Optional standalone review-only CLI

The standalone module requires explicit output mode selection:

```sh
python -m pixelforge.asset_manifest_draft --workspace ./project --status < selected-assets.json
python -m pixelforge.asset_manifest_draft --workspace ./project --manifest < selected-assets.json
```

The first prints the fixed status-only projection. The second is an explicit
request for the private manifest on stdout when fully verified; on failed
review it emits only the safe status to stderr, leaving stdout empty. The
module does not publish or save the generated manifest automatically. Do not
redirect output over an existing project manifest before confirming a
successful review. A caller may deliberately save a reviewed successful
draft locally and rerun the existing integrity review; that is a separate
explicit operation. Exit 0 means complete verified selection, exit 1 means
the review could not complete, and exit 2 denotes argument/stream/output
failure. A failed output sink may have received incomplete bytes; it is not
a successful draft.

This isolated optional module is not registered in the production agent
runtime or main `pixelforge` CLI. Provider configuration is not used.

## Bounds and limitations

The selection is limited to 128,000 original UTF-8 bytes, with the existing
strict duplicate-name, numeric, nesting, and structural resource policy.
At most 64 selected files are allowed; dimensions and uniform grid inputs
are bounded at 2,048 pixels; one asset at most 4 MiB original bytes, total
16 MiB original bytes; decoded scanline budget at most 16 MiB + 2,048 per file
and 64 MiB total. All other prior PNG profile, frame-grid and path limits
apply. Draft output must pass the existing 128,000-byte actual manifest
parser. The reader retains at most one bounded raw asset payload at a time,
and no decoded image. Identical content in separate explicitly selected
regular files is permitted.

The result reflects observations made during the bounded reads, not an
atomic multi-file snapshot or future guarantee; later changes require a
new verification. Missing descriptor primitives remain unverified.
No permissions/license, stylized appearance, rendered pixels, animation,
game runtime or device performance has been established. Synthetic local
fixtures exercise the missing-manifest → explicit draft → separately saved
scratch manifest → existing integrity review workflow, original bytes,
supported/unsupported formats, safe selection and path policy, mutation,
resource limits, selected-directory rebinding, selected path removal,
metadata-only rewalk faults, descriptor cleanup, cancellation and fixed
private/status-only CLI behavior.
No user assets or live provider are used.
