# Model-directed tool actions

PixelForge is an AI agent for creating and reviewing pixel-style 2D projects.
A model's requested action is not itself permission to execute arbitrary code.
The project tool registry is an additional admission boundary, including when
called directly instead of through the bounded agent loop.

## Argument admission

- Registered project tools accept JSON objects in text form. An empty argument
  string remains equivalent to an empty object for tools without arguments.
- Arguments must be valid UTF-8 and no more than 64 KiB in UTF-8 bytes,
  including JSON syntax. A 64-level JSON nesting limit applies.
- Duplicate object members (including equivalent escaped keys), non-finite
  numbers, malformed JSON and unpaired Unicode surrogate values are rejected.
- The registry enforces the top-level required fields, closed-field policy and
  declared primitive types of the built-in project tool schemas. The handler's
  own checks still enforce non-empty names/paths and other project rules.
  This is not a general-purpose JSON Schema implementation.
- Advertised schema objects are detached copies, so mutating one in a provider
  adapter does not modify the registered admission policy.

An invalid argument returns a failed tool result **before the handler runs**.
It is not a successful write, and the current model session may make a new,
corrected request subject to the existing runtime step and tool-call budgets.
Malformed or undeclared arguments do not disclose the supplied field values
in the registry's validation error. Unknown bounded tool names may be repeated
to the model that supplied them; traces use registered names or a fixed
fallback category.

## Text-file writes

Use one relative UTF-8 text path inside the selected workspace. The existing
absolute-path, traversal, symlink, protected-path and size checks still apply.
Existing hard-linked text targets are refused, consistently with the guarded
reader. The write budget counts bytes, not characters; empty text remains valid.

Writes create an exclusive temporary file, verify that all validated bytes
were accepted, flush and synchronize it, and then atomically replace the
ordinary destination. A failed write before replacement does not report
success or replace the previous file. Native I/O failures use fixed
model-facing messages rather than native absolute paths. Temporary
`.pixelforge-write-*` names are reserved and hidden from model file tools.
If an operating system refuses temporary-file cleanup, the tool reports
failure; an orphaned staging file can still remain on disk and require local
operator cleanup.

Descriptor-relative path operations are used where available. Portable
path-based operation has the existing race-resistance limitations. These
controls do not provide whole-project transactions, power-loss recovery,
concurrent-process isolation or operating-system sandboxing, and do not
validate arbitrary generated game code before it is run elsewhere. Ordinary
project text and permitted tool results may intentionally be shared with the
configured model provider. Use an appropriate workspace and a separate
runtime for executing generated games. No live provider compatibility or
physical device behavior is established by the synthetic local tests.
