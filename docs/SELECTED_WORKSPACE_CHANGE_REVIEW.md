# Optional selected workspace change review

PixelForge's existing read-only review evidence counts prepared tool results;
it does not establish whether a file's contents changed. This library-level
review helper is a separate, opt-in capability for a host that has an
explicit user-selected set of local text paths.

## Host-controlled selection

Choose 1–16 workspace-relative file paths yourself, under the existing
guarded workspace policy. Each selected path must be valid UTF-8, at most
4,096 bytes and 64 path components. Duplicate normalized selections,
protected paths, or unsafe traversal are refused. The selection order stays
fixed for that review instance. File contents are not read when constructing
the instance or tool.

```python
from pixelforge.workspace import Workspace
from pixelforge.workspace_change_review import SelectedWorkspaceChangeReview

workspace = Workspace("./my-project", create=False)
selected_paths = ["src/main.js", "src/style.css", "docs/GAME_BRIEF.md"]
review = SelectedWorkspaceChangeReview(workspace, selected_paths)
baseline = review.capture()
# A separate authorized workflow or the project author may make changes.
comparison = review.compare()
```

The host may explicitly register an optional model tool over that same
locked selection:

```python
from pixelforge.tools import ToolRegistry
from pixelforge.workspace_change_review import create_selected_workspace_review_tool

registry = ToolRegistry()
registry.register(create_selected_workspace_review_tool(workspace, selected_paths))
```

The model can request only `{"action":"capture"}` or `{"action":"compare"}`.
It cannot supply or enlarge the selected paths. Registration or schema access
alone does not perform reads. The default editing and read-only review
registries, CLI commands and existing review-evidence contract are unchanged;
this helper is not automatically activated for an ordinary `ask`.

## Evidence and limitations

Each accepted action attempts one guarded read per selected file, at most
128 KiB of UTF-8 text per file: at most 2 MiB of accepted bytes over the
maximum selection, plus the existing reader's bounded one-byte lookahead per
attempt. No directory enumeration, recursive discovery, writes, game
execution, verification, network requests or automatic retries are involved.
Rejected actions do not read file content and a repeated capture does not
silently replace the original baseline. A new explicitly approved selection
requires a new review instance.

The session retains only a fixed-size content digest and a fixed observation
state per selected path, in memory. The public baseline and comparison
records contain position numbers (one-based in the host's selection order),
fixed states, and counts. They do not contain filenames, paths, byte sizes,
file contents, digests, or native error messages. The host can map positions
to its own selection locally without sending that mapping to a provider.

| Comparison state | Meaning |
| --- | --- |
| unchanged | Both reads succeeded and their observed SHA-256 content fingerprints matched. |
| changed | Both reads succeeded and their observed SHA-256 content fingerprints differed. |
| created | The first observation was missing; the second was readable text. |
| removed | The first was readable text; the second was missing. |
| absent | Both observations were missing; no content match is claimed. |
| unverified | At least one observation was unavailable, over the read limit or not UTF-8 text, so a change cannot be established. |

The observations are sequential, not atomic filesystem snapshots.
An unchanged result does not rule out intermediate changes, metadata
changes, concurrent writes, or changes outside the explicit selection.
A read-limit or other unavailable observation never becomes unchanged
merely because the same error happened twice. Neither capture nor comparison
is evidence of static verification, a successful build, gameplay, device
testing, provider behavior, or overall project safety.
