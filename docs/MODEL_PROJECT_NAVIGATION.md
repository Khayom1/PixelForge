# Bounded model project navigation

The project agent can inspect a narrower folder without changing the user's
selected workspace. Both normal and read-only agent sessions use the same
guarded listing tool.

## Requests and results

`list_project_files` accepts an optional relative `directory` string. An
omitted directory or `"."` lists from the workspace root.

```json
{"directory":"src"}
```

All returned paths remain relative to the **workspace**, not to the selected
subdirectory. They can be passed directly to `read_text_file`.

A complete result within the accessible listing window retains the original
shape:

```json
{"files":["src/main.js","src/ui/panel.js"]}
```

If at least one more visible file is observed beyond the 200-file output
limit, the result includes `"truncated": true`. Narrow the directory and
retry rather than treating the first 200 names as a complete project inventory.

## Work and path limits

Each request can inspect at most 4,096 directory entries, including excluded
entries, and descend at most 64 directory levels below the selected scope.
The directory selection itself must be a relative UTF-8 path of at most
4,096 bytes and 64 components. Each scanned directory's names are sorted
before producing results, in the existing files-first, depth-first order.
If the scan or depth budget is exhausted, the tool returns a fixed failure
instead of presenting an arbitrary, falsely complete subset. The agent can
select a narrower known directory; there is no unbounded offset or cursor.

Absolute and parent-traversal paths, backslashes, symlinked scope paths,
protected metadata and normally excluded dependency/build/staging
directories are not selectable. Discovered symlinks and non-regular files
are not enumerated. Where descriptor-relative traversal and bounded scanning
are supported, the tool opens each discovered directory without following
symlinks, retaining a bounded stack of directory descriptors only during
the walk. The path-based portable fallback rechecks directory components
and uses non-following metadata checks, but cannot provide the same
concurrent path-swap guarantees. If guarded descriptor listing is available
but bounded descriptor scanning is not, the tool fails rather than
silently downgrading its traversal policy.

A listing is a bounded observation of eligible files, not an immutable
filesystem snapshot. Concurrent changes may make entries disappear or
change after an observation. The ordinary local operator `inspect` and
`Workspace.list_files` interfaces are unchanged; the model-specific result
and resource limits are separate. Invalid UTF-8 filenames in the returned
window retain the fixed model-facing failure described in
[Model-facing tool results](TOOL_RESULT_CONTRACT.md).
