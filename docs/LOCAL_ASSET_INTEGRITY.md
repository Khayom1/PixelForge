# Optional local pixel-asset integrity review

This Python API is an explicit, offline review of selected files in an existing
PixelForge workspace. PixelForge is an AI-agent tool for building 2D pixel games;
this optional review does not create artwork, invoke a model, run a project,
read every asset in a directory, or connect to a provider.

## Declaring the selected files

A caller explicitly chooses an existing project and prepares the root-level
`pixelforge-assets.json`. The exact manifest shape is:

```json
{
  "schema": "pixelforge.local-assets.v1",
  "assets": [
    {
      "id": "HeroSheet",
      "path": "assets/hero.png",
      "sha256": "<replace with the original PNG's 64 lowercase hexadecimal digits>",
      "kind": "sprite_sheet",
      "width": 48,
      "height": 16,
      "frame_width": 16,
      "frame_height": 16
    }
  ]
}
```

The placeholder in this example must be replaced with the SHA-256 of the
original file bytes. The manifest is strict UTF-8 JSON (optional BOM).
Unknown fields, duplicate JSON names, non-integer geometry, invalid Unicode,
and duplicate IDs or relative paths (case-insensitive) are rejected. IDs are
1–48 ASCII letters/digits/underscores/hyphens, starting with an ASCII letter.
Selected paths are ordinary relative PNG paths under the literal `assets/`
directory, using forward slashes and bounded ASCII path segments; absolute,
traversal, protected, hidden, symlink and special-file paths are not
eligible. Hard-linked files are not eligible. Separate actual files may
contain identical artwork. No automatic discovery or directory scan occurs.

The other supported `kind` is `image`, which has exactly the common fields
and no frame geometry. A `sprite_sheet` declares a uniform rectangular grid:
both frame dimensions must divide the corresponding sheet dimension, and
there may be at most 4,096 cells. No padding, atlas offsets, individual
animation frames, anchor points, collision shapes, timing, transitions or
artwork permissions are inferred. An animation planning handoff is a
separate contract, not verified by this API.

## Usage and output

```python
from pathlib import Path
from pixelforge.asset_integrity import verify_local_assets, validate_asset_result

result = verify_local_assets(Path("my-existing-project"))
validate_asset_result(result)
if result["status"] == "verified_profile":
    print("All explicitly declared files passed this bounded PNG profile.")
else:
    print(result["issue_code"])
```

The fixed result schema `pixelforge.asset-integrity.v1` contains
`profile` (`png_rgb_rgba8_noninterlaced`), `ok`, `status`, `selected_count`,
`verified_count`, `failed_position`, a fixed `issue_code`, and fixed
`caveats`. The states are:

* `verified_profile`: every declared file passed this profile.
* `invalid`: a manifest/file or supported profile inconsistency was observed.
* `unverified`: a capability or format was not verified, or a read failed or
  changed during observation. This is not proof of invalid artwork.
* `resource_limited`: a declared or observed resource limit prevented review.

Failures stop at the first issue, never produce an overall successful partial
result, and retain only aggregate counts and the one-based failing asset
ordinal where known. Manifest failures before a complete selected list may
have an unknown selected count. The projection never contains paths, IDs,
digests, pixel data, exception messages or raw metadata. The separate
`parse_asset_manifest` helper returns private selection metadata for program
composition; it is not this status-only shareable projection.

The review checks the original bytes and digest; PNG signature, chunk
framing, ordering and checksums; dimensions and supported IHDR values; the
complete zlib stream; actual scanline byte count; and each scanline filter
byte. It does not reconstruct or inspect rendered pixels. The deliberately
narrow profile supports non-interlaced 8-bit truecolor RGB/RGBA PNGs with a
bounded subset of pre-IDAT metadata (PLTE, sRGB, gAMA, cHRM, pHYs, sBIT,
bKGD and valid RGB tRNS). Other valid encodings, APNG, other color profiles and
unsupported features remain unverified, not silently successful. This is not
a complete general-purpose PNG decoder, a rendering or color-fidelity test,
a license check, visual-quality assessment, animation/runtime verification,
or a device-performance guarantee.

The reader uses the existing Workspace path policy plus no-follow pinned
directory/file descriptors on hosts exposing the required standard-library
primitives. A missing capability remains unverified rather than falling
back to a weaker reader. Regular single-link files are observed before,
during and after bounded reads; size, identity, and modification/change times
must remain consistent. Before accepting a read, the reader also rewalks the
original selected directory path with no-follow descriptors and checks that
the reachable parent and final file still match the admitted identities.
An ancestor renamed, removed or replaced during observation, or a selected
name that no longer refers to the observed file, cannot yield verified
evidence from a detached descriptor. Detectable drift is reported as the
fixed `manifest_changed` or `asset_changed` unverified issue; other native
read failures remain unverified. The second directory walk checks metadata
only; it never opens a replacement payload, reads an extra asset or retries
the selected file automatically. This verifies the observations made, not
an atomic snapshot of a mutable project; a later change or an undetected
change and restoration can still occur. Interrupts are not converted into
successful results.

## Resource boundaries

| Resource | Limit |
| --- | ---: |
| Manifest original bytes | 128,000 |
| Explicit asset count | 64 |
| Original bytes per asset | 4 MiB |
| Original bytes for all assets | 16 MiB |
| Width or height | 2,048 pixels |
| Decoded scanline bytes per asset | 16 MiB + 2,048 |
| Decoded scanline bytes for all assets | 64 MiB |
| PNG chunks per asset | 4,096 |
| Uniform grid cells | 4,096 |
| Input/output streaming chunks | 64 KiB |
| Relative path | 240 characters, at most 8 segments |

The decoded limit accounts for a filter byte plus actual channel bytes in
each row. It is distinct from the stored PNG size. Raw admission precedes
payload reading; decompression output is consumed incrementally within the
declared scanline limit, with no decoded image retained. At most one selected
PNG payload is retained at a time (bounded temporary raw copies are used
during reading). No external executables, optional codecs, paid dependencies,
or live network access are required. The resource bounds do not establish
native support on every platform or a wall-clock deadline.

Synthetic tests exercise valid RGB/RGBA files, split IDAT, digest mismatch,
malformed/truncated/corrupt PNGs, unsupported formats, oversized declarations,
duplicate and malformed manifests, exact dimension/decoded aggregate limits,
dense original-byte aggregate overflow, a compressed-output bomb, symlinks,
hard links, special files, observed growth, identity replacement, mid-read
ancestor/root rebinding and selected name removal, resource/rewalk/close
failure and interruption cleanup, and the fixed privacy-safe result schema.
No real user artwork or external service is used in those tests.
