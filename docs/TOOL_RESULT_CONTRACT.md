# Model-facing tool results

A registered project tool is considered successful only if its action completes
and its result is usable as a bounded, ordinary JSON object. The registry
checks the result before it is returned to the model runtime:

- Object member names are strings; ambiguous coercion of numeric or other
  keys is refused.
- Text must be valid Unicode that can be encoded as UTF-8. Non-finite
  numbers, unsupported Python objects and cyclic containers are refused.
  Ordinary lists and tuples are valid array-like results.
- The validator bounds the traversed structure to 64 levels, 262,144
  visited nodes and 1,048,576 characters of text and estimated integer decimal
  representation. Individual integers are bounded to 16,384 bits and
  must meet Python's decimal conversion policy. These guardrails constrain
  validation work; they are **not** the runtime's output-byte budget.
- Existing per-result and total serialized-byte limits still apply in
  the agent runtime. A valid result that exceeds those separate limits
  is omitted under the runtime's existing policy.

An unusable result is replaced by a fixed failed-tool result, without copying
the invalid data into its error. A valid local tool action and a valid JSON
result are separate conditions: failure to admit a result does not undo an
action that has already executed. Ordinary fixed workspace guidance is kept;
unusable or overly large exception text is replaced by fixed guidance
rather than included in model messages.

## Local filename boundary

Some POSIX filesystems permit filenames with bytes that are not valid UTF-8.
Local inspection retains its existing operator-oriented representation.
The model's `list_project_files` result cannot represent such a name as valid
UTF-8 JSON. If one occurs in the selected listing window, the tool reports a
fixed failure rather than silently dropping that item or falsely claiming
the project is empty. The model may request another valid, known path
under the ordinary guarded read policy. To obtain a complete model-facing
listing, rename the affected file locally using a UTF-8 filename and retry.

These controls concern the model-facing registry and its synchronous,
trusted local handlers. They are not general validation of every possible
provider, extension or concurrently modified result. They cannot guarantee
recovery from process termination or resource exhaustion, do not undo
completed writes, and do not authenticate or execute generated game code.
