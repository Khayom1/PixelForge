# Model and tool turns: bounded execution and recovery

PixelForge's runtime is a model-assisted development agent, not a game,
build system, test runner certification or a transaction engine.
A successful tool result means the tool reported success and the runtime
prepared a compatible response. A final model reply is not proof that
the described game was built, tested or approved.

## One run, one tool history

A run starts with a new message history and review counters. A model tool
batch is checked in full before any of that batch's actions execute.
Tool-call IDs must be unique throughout the run, not just in one response.
A duplicate rejects the entire new batch; already completed actions are
not undone. Separate sequential runs may reuse IDs. IDs and registered
tool names are protocol fields, not authentication or authorization.

Only validated function call fields (ID, type, name, JSON argument string)
are returned in the assistant's tool-call messages. A provider's extra
metadata cannot change the runtime's conversation history. An explicit
final-stop response containing calls, or an explicit tool-turn finish
with no calls while tools are advertised, is rejected. Omitted finish
metadata remains compatible; incomplete response reasons are still rejected.

An `AgentRuntime` admits one in-process attempt at a time, including a
reentrant callback or overlapping thread. If callers deliberately share one
`ReviewEvidence`, only one attempt can own those counters at a time, even
across distinct runtime instances. An overlap raises the fixed
`AgentAttemptInProgress` error before resetting evidence, requesting a model,
starting a tool or writing a trace for the rejected attempt. The currently
active attempt continues with the evidence object captured when it started.
Public evidence mutation (`reset`, `record`, `mark_final_reply`) is rejected
while that evidence is owned; `as_dict()` remains available as a detached
snapshot. After a sequential attempt is admitted, evidence resets as before,
including ordinary early validation failures. Completion, failure or ordinary
interruption releases the ownership so a caller may deliberately start a new
attempt.

These guards are not a cross-process lock, a transaction, a lock over the
workspace or provider, or a guarantee against process termination or arbitrary
asynchronous interruption at every instruction. Separate runtime instances
with independent evidence are not prevented from running at the same time.

## Tool results and limits

An injected registry follows the same result envelope as the built-in
registry: a Boolean `ok` flag and either an object-valued `result` on
success or a non-empty text `error` on failure. JSON must contain valid
UTF-8, string keys, finite numbers and bounded nesting (payload depth 64,
not counting the outer protocol envelope). Malformed or
unrepresentable results become a fixed error, not an invented success.
A tool operation that raises an unexpected ordinary exception also yields
a fixed failure; the runtime does not automatically retry or claim rollback.
An interruption still stops the current run.

The existing limits remain: at most 1–32 configured model steps, eight
calls per step, 32 calls per run, and 64 KiB of UTF-8 tool arguments per
call. A serialized tool response is limited to 256 KiB; the sum of
serialized tool response bodies is limited to 1 MiB per run, including
the fixed error/omission responses. These are not an entire provider
request size limit or an estimate of model tokens, runtime memory or cost.

Before any tool in a batch executes, there must be room for one bounded
fallback response per call. Larger valid result bodies may be omitted to
preserve the remaining batch's response correlation. A later batch is
rejected before dispatch if there is insufficient space. An omission
does not mean the tool ran without side effects: inspect any changed
workspace before choosing a new request.

## Recover deliberately

After a rejected or interrupted run, review which changes actually
exist. If read-only review evidence is enabled, its counters describe
prepared results from that attempt: success, error and omitted. They
do not assert that the provider received every result. A logging
failure can stop a run after an action and after its result was prepared.
Do not rerun a write operation blindly or interpret a partial counter
as proof that no other action was attempted.

### Trace failure and safe recovery

The compact JSONL event schema remains unchanged. Each prepared trace
record is encoded before opening a trace target and uses one application-level
append request. The existing regular-file, single-link and supported no-follow
checks remain in place. A short write is a failed record, not a successful
trace append. Encoding, open, write and close failures raise fixed
`TraceFailure` categories (`trace_encode_failed`, `trace_open_failed`,
`trace_write_failed`, `trace_close_failed`) instead of reflecting underlying
OS error strings or selected paths in the normal CLI diagnostic.

The runtime keeps explicit ownership of the native file descriptor, including
parent-directory transfer and cleanup. On failure it makes a single cleanup
close attempt without retrying a descriptor number that may already have been
released; an ordinary cleanup error does not replace the primary failure or
interruption. A failed append may leave no record, a partial line, or a complete
line whose close failed. This is not an atomic or crash-durable transaction,
and no cross-process trace serialization is promised. The runtime does not
retry the action or append a guessed remainder. Inspect the actual selected
workspace and trace state before choosing a fresh trace or deliberately issuing
another request. Counters record prepared results, not delivery guarantees, and
a failed final model-response trace does not mark a final reply.

The runtime's fixed validation and exceptional failure messages do not
include arbitrary model-supplied names, arguments, invalid result data
or exception text. This is not a general data-anonymization mechanism:
valid tool payloads and protocol names are still sent to the deliberately
configured provider. Use only a workspace and model endpoint you trust,
and do not include secrets in prompts or project files selected for review.

The automated regression tests exercise these boundaries with synthetic
providers and temporary fixture workspaces. They do not contact a live
model, certify an external provider, build a game or validate a device.
