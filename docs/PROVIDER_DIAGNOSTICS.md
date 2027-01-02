# Read provider capability results

[README](../README.md) · [Architecture](ARCHITECTURE.md) · [First steps](FIRST_STEPS.md)

Start with `pixelforge check-config` when checking local setup. It is
offline and does not authenticate a model. The optional `pixelforge diagnose`
command sends real requests to the configured endpoint and may incur charges.
Run it only when you intend to contact that provider. See
[provider credential admission](PROVIDER_CREDENTIAL_ADMISSION.md) for local
key-shape, secure-transport and output-recovery checks before a request.

## Recover from invalid local settings without a request

Run the offline check first, using the selected local configuration:

```sh
pixelforge check-config
pixelforge check-config --lang tg
```

Exit 2 means local settings need attention. The JSON report names the
setting to correct without printing its raw value. The human-readable
Tajik option describes the same checks. Neither establishes connectivity.

If the model name is present but has surrounding whitespace or invalid
control text, remove those characters without replacing the identifier with
a guessed name. If the URL has raw whitespace, control characters, a query
or a fragment, check the intended base URL against the provider's
documentation. Recent revisions give specific recovery guidance in all
15 supported setup-report languages; older human-readable reports may
show only a generic setting error. Use the default JSON report for the
exact known validation message if the human guidance is too general.
Both formats omit the configured values; neither tests credentials,
connectivity or model availability.

| Setting | Check before choosing a provider request |
| --- | --- |
| `PIXELFORGE_BASE_URL` | Absolute HTTP(S) endpoint; no embedded credentials, raw whitespace, control characters, query or fragment. Use the base URL, not a completion-route URL. |
| `PIXELFORGE_MODEL` | A nonblank model identifier of at most 200 characters for planning or agent work. Newer revisions also reject surrounding whitespace and invalid control text. |
| `PIXELFORGE_TIMEOUT` | Finite value between 1 and 600 seconds. |
| `PIXELFORGE_MAX_STEPS` | Integer; the existing effective range is 1–32. |

### Set the numeric limits locally

`PIXELFORGE_TIMEOUT` accepts a finite number of seconds from 1 to 600,
including fractional values such as `2.5`. Use a decimal point; do not
append a unit suffix such as `60s`. Nonfinite values such as `NaN` or
`inf`, and values outside the range, fail the offline check. Recent
human-readable setup reports provide a numeric correction example in
all 15 supported languages; older reports may give only the range.

`PIXELFORGE_MAX_STEPS` is an integer limit per agent run, not a promise
that every permitted step will be used. Environment values below 1 or
above 32 are clamped to the supported range: for example, `0` becomes
1 and `99` becomes 32. A noninteger value fails the offline check.
The existing JSON report retains the effective value in its explanatory
message; newer human-readable reports explicitly call it a maximum.
These limits neither verify the provider nor predict the duration or
cost of a model-assisted run. Check them with `pixelforge check-config`
before deliberately contacting a provider.

Do not replace an invalid setting with a guessed endpoint or copy a key
into a URL or prompt. Recent revisions apply the same local validation
before the existing `diagnose` capability requests; invalid settings
stop before provider construction with a fixed error, not a capability
report. Older revisions may attempt a provider request before returning
an error, so use `check-config` first.

There is one deliberate distinction: an empty model name fails the
offline readiness check for `plan` and `ask`, but recent `diagnose`
revisions still permit listing models without a selected model name.
That is an explicit provider request, not an offline substitute for
`check-config`; the chat probe remains skipped. Do not run it automatically.

### When the base URL contains a non-ASCII path

The configured HTTP client requires an ASCII request path. Newer local
validation reports an unencoded non-ASCII path before a capability or
model request. Use the provider's documented base URL; if its path
contains non-ASCII characters, use the corresponding percent-encoded
UTF-8 path rather than replacing characters or changing the host.

These are synthetic examples, not endpoints to contact:

| Endpoint example | Interpretation |
| --- | --- |
| `https://fixture.invalid/боғ/v1` | Unencoded path; it can fail before an HTTP request is sent. |
| `https://fixture.invalid/%D0%B1%D0%BE%D2%93/v1` | ASCII request path containing percent-encoded Unicode. |

The offline check does not silently rewrite the URL. Percent encoding the
path is different from encoding an entire URL, which would destroy its
scheme and separators. It does not establish that the provider accepts the
path, that a model is available, or that the service is reachable.
Model identifiers can still contain supported Unicode text.

An ASCII path can still contain malformed percent escapes. Newer
validation requires each percent sign to be followed by exactly the
two hexadecimal digits of a byte (`%HH`): for example, `%25` is a
syntactically valid encoding of a literal percent sign, while `%`,
`%2` and `%GG` are malformed. Use the exact path documented by the
provider rather than guessing or double-encoding existing escapes.
The local check validates escape syntax only; it does not decode,
normalize or rewrite encoded bytes, or confirm that the decoded path
is valid UTF-8 or accepted by the provider. Older revisions may accept
malformed escapes in the offline check. Correct the configuration
against the provider documentation and check it again offline.


**Check again locally:** `pixelforge check-config` or
`pixelforge check-config --lang tg`. A recent revision explains the path
encoding problem in the selected supported interface language without
printing the configured URL. Older revisions may not detect it until
request construction. Do not run a provider command just to verify syntax.

## Read the existing JSON fields

| Field | What it records |
| --- | --- |
| `endpoint` | The configured base URL, or a fixed omission indicator if it contains the configured credential-like text. Inspect it privately; do not publish a URL containing private details. |
| `models` | Whether the model-list response met the source revision's validation rules. |
| `model_ids` | Up to 100 recorded IDs eligible for display (distinct, excluding credential-like values), not proof of availability for your credentials or task. |
| `chat_completions` | Whether the bounded chat probe accepted a response under the source revision's validation rules. |
| `diagnostics` | Local explanatory messages about the two independent checks. |

Newer revisions require a list of objects with nonblank string IDs.
An empty, well-formed list is valid but advertises no IDs. A malformed
list returns `models: false` and an empty `model_ids` list; it does not
certify the valid-looking subset or repeat malformed payload values.
Older revisions may accept a list with invalid entries. A count larger
than 100 describes the list, not the number of IDs shown. A supporting revision also
withholds endpoint or model-ID fields containing credential-like text; see
[capability display privacy](PROVIDER_CAPABILITY_PRIVACY.md) for the precise
limits and interpretation of omitted identifiers.

### Understand repeated IDs and the display limit

Recent revisions keep the first 100 distinct, selectable model IDs in
their original order and spelling. Repeated rows no longer consume
places in the displayed list. Case and Unicode are preserved exactly;
names that look similar are not necessarily the same ID. The first
diagnostic still counts all recorded rows. When rows repeat, another
diagnostic reports the distinct count; when more than 100 distinct IDs
were returned, a separate message explains the display limit.

For example, a synthetic list containing 110 repetitions of `local-a`
followed by `local-b` has 111 rows and two distinct IDs. A newer result
displays both IDs; older revisions may display 100 copies of the first
ID and omit the second. A missing ID in a capped list does not establish
that a model is unavailable. Check the provider's own documented
model list instead of guessing an ID or repeatedly sending requests.

A malformed entry anywhere in the response still invalidates the list;
the display limit does not discard validation of later entries.
Selecting a listed ID means copying its exact value deliberately, not
automatically switching models. Use `pixelforge check-config` to verify
local settings without another provider request. That offline check
does not prove availability or model quality.

The chat check is independent. When no model name is configured, it is
skipped, and `chat_completions` is false. Otherwise the existing bounded
probe sends the selected model a small literal message. Recent revisions
reject unexpected tool calls and malformed chat reply fields. Neither
successful check proves that the model can generate a good game plan,
operate the tool registry, produce working code, or meet a device target.
No tool calls are executed by `diagnose`.

## A bounded probe is not a finished model reply

The existing chat capability check requests at most one token. A
well-formed reply ending at the length limit can therefore satisfy that
bounded probe, without establishing that a full task can finish.

Newer revisions also reject invalid Unicode in the probe's message
content or finish reason, including isolated surrogate escapes inside
otherwise valid JSON. The fixed diagnostic is
`/chat/completions unavailable: Bounded chat probe returned invalid UTF-8 text.`
The model-list result remains independent; a valid list can coexist with
`chat_completions: false`. Older revisions may report that this malformed
probe succeeded. Valid non-English text and a well-formed length-limited
reply are still supported. No probe text or native exception is printed,
no tools run and no request is automatically repeated. Check the
provider's JSON encoding documentation; use a synthetic offline fixture
before deciding whether to issue another explicit, potentially billable
request. The probe does not certify model quality.

For real model requests, revisions that inspect the provider's
`finish_reason` distinguish these explicit incomplete outcomes:

| Recorded reason | Meaning for the requested completion |
| --- | --- |
| `length` | The provider reached its output length limit; the reply did not complete. |
| `content_filter` | The provider reports filtered content; the reply is not complete. |

These revisions stop with a fixed error rather than returning a partial
answer as finished or executing a partial tool call. They do not
automatically retry or print the provider's partial reply. A length
failure can warrant a smaller, clearly defined request after reviewing
the task; for filtering, respect the provider's limits. A new explicit
model request may incur charges. Review any existing workspace changes
before deciding whether to request another completion: earlier completed
agent steps are not automatically rolled back.

Newer revisions share the completion check across the OpenAI-compatible
adapter, direct agent runtime and text-only planner. A custom provider
returning a `ModelReply` with `length` or `content_filter` cannot bypass
the incomplete-reply rule: the current reply is rejected before a final
answer or any tool call is accepted. Invalid finish metadata is also
rejected with bounded diagnostics:

- `Provider completion finish metadata is not valid UTF-8.`
- `Provider returned malformed completion finish metadata.` (direct
  provider replies with a non-text, non-null reason).

An invalid HTTP reply field may instead be rejected by the adapter as
`Invalid Chat Completions response.` Older direct-provider integrations
may not perform the completion check themselves. Keep the same limits
and permissions; validate custom integrations with synthetic responses
offline. No new requests, tool permissions or rollback of earlier
completed work are implied by this validation.

For a custom provider used by the text-only planner, the Python
interface returns a `ModelReply` object, with text `content`, a list
of `tool_calls` and optional text `finish_reason`. The planning
request supplies an empty tool list and accepts no returned calls.
An empty list is different from a missing list, an empty dictionary,
or a tuple. Newer revisions reject an incorrect reply shape before
presenting partial plan text:

- `Provider returned an invalid planning response object.`
- `Provider returned malformed planning content or tool calls.`

These errors describe the local integration contract, not model
quality, endpoint availability, or a complete rejected game plan.
A successful response still needs the usual content and completion
checks. Older revisions may raise a generic Python error or accept
some malformed fields. Validate custom adapters with synthetic
`ModelReply` fixtures offline; do not retry automatically or use live
model requests to test the shape. No workspace or tool is created by
the text-only plan command, even when the response is rejected.

Providers may omit finish metadata; compatibility with such replies
does not prove completeness or quality. Older PixelForge revisions may
not distinguish these reported reasons. The offline preview and
`check-config` cannot establish whether a real model request will finish.

## Distinguish transport failures from unreadable responses

An endpoint can respond without returning a usable completion. Newer
revisions classify failures with bounded diagnostics:

| Diagnostic | Interpretation |
| --- | --- |
| `Provider request failed: URLError.` | The native transport raised an error before a usable reply was available; the class is not proof of a particular cause. |
| `Provider returned HTTP 503.` | The HTTP status indicates a server-side failure; the body and remote reason phrase are not printed. |
| `Provider returned an invalid HTTP error status.` | Newer built-in adapter: the recorded status is not an integer from 100 through 599. No raw status text is printed. |
| `Provider returned an incomplete or malformed HTTP response.` | The native HTTP client could not read a valid status line or complete response. |
| `Provider response was not valid UTF-8 JSON.` | The received response could not be decoded or parsed as JSON. |
| `Invalid Chat Completions response.` | The JSON was readable but lacked the expected completion shape. |

These are synthetic examples of errors, not proof of a particular
provider's behavior. A failed completion does not return a partial
answer or initiate a retry. The separate model-list and bounded chat
checks may fail independently; read both results. Recent fixed
diagnostics withhold raw response text, and older versions may
describe the same failure as a generic request error.

A newer built-in adapter also closes a raised HTTP response without
reading the error body. Cleanup failure does not replace a valid status
diagnostic or cause another request. Earlier revisions may display
malformed adapter status data or native reason phrases; do not share
those raw diagnostics.
A real numeric HTTP 401, 429 or 503 remains a failed provider request,
not an answer or a reason to issue an automatic retry. For invalid
adapter metadata, inspect the local adapter in a mock-only test rather
than sending malformed requests to the provider. This behavior does not
confirm a model's availability, validate its output, or remove costs
already incurred by a request.

Updated revisions also validate an explicitly returned HTTP status
before reading the response body. A returned 401, 429 or 503 receives
the same fixed HTTP failure diagnostic as a raised HTTP error, even
when the adapter supplies otherwise parseable JSON. Explicit non-integer
or out-of-range statuses receive the fixed malformed-response diagnostic.
A valid complete 2xx response that permits a JSON representation still
needs normal framing and JSON validation; it is not proof of a successful
model task.
Legacy adapters that omit status metadata keep their existing reply
contract, but an explicitly null status is not an omitted attribute.
Earlier revisions may accept JSON behind a failed returned status.
Inspect with a synthetic response fixture, not another live request.

A newer revision also rejects **HTTP 204 No Content** and
**HTTP 205 Reset Content** before reading the body. Like 206, they
cannot certify the requested complete JSON representation. A custom
adapter that attaches otherwise valid JSON to one of these statuses
receives the fixed incomplete-or-malformed-response diagnostic.
Earlier revisions may accept a parseable body behind a 204 or 205;
that is not evidence of a completed model task. Both completion and
capability discovery use the same rejection rule. Use offline synthetic
response fixtures to inspect adapter compatibility; no automatic retry,
extra request, or raw body logging is added.

A supporting revision requires the response reader to return bytes,
as the built-in HTTP reader does. An explicit non-byte body (for
example a string, null, or mutable bytearray returned by a custom
adapter) receives `Provider response was not valid UTF-8 JSON.`.
Neither model discovery nor the chat capability probe treats this as a
successful response. Older revisions may raise a local type exception
or accept a mutable bytearray. Inspect the local adapter with synthetic
fixtures and return complete UTF-8 JSON bytes; do not automatically
retry an external provider or log the malformed body.

A newer built-in adapter also distinguishes HTTP framing failures from
JSON parsing. A response that ends before its advertised Content-Length
is incomplete, even if the received bytes form valid JSON. In revisions
with bounded-length validation, the same fixed incomplete-response
diagnostic applies; bodies beyond the 5 MiB safety limit retain their
separate size-limit diagnostic.

A supporting revision also validates explicit HTTP framing metadata.
Identical repeated decimal Content-Length values are accepted when
the complete received body matches that length. Conflicting lengths,
negative or nondecimal lengths, and simultaneous Transfer-Encoding
and Content-Length are rejected with the same fixed incomplete-response
diagnostic. This prevents ambiguous framing from being interpreted as a
complete JSON reply. The built-in HTTP adapter checks the declared size
against the bounded body; an oversized body retains the existing size
limit diagnostic. Earlier revisions may accept otherwise parseable JSON
despite these malformed headers or inconsistent length. Review local
adapter configuration and synthetic response fixtures; raw header values
are not printed, and there is no automatic retry.

The updated framing check also handles Transfer-Encoding without a
Content-Length. A single chunked coding that the native HTTP client
actually decodes is supported. Unsupported coding chains, duplicate
Transfer-Encoding fields and empty or unrecognized codings are rejected
before the body is read. Ordinary connection-close responses without
either framing header remain supported, subject to bounded reading and
JSON validation. Earlier revisions may accept parseable JSON despite an
unsupported transfer coding. Do not reinterpret those historical
results as proof of valid framing. Use an offline synthetic HTTP
response to test the adapter; no new provider request is required.

A revision with content-representation validation accepts absent
Content-Encoding or one explicit `identity` coding. Unsupported,
empty, combined or repeated Content-Encoding fields are rejected
before the body is read; the built-in adapter does not decode gzip or
other compressed representations. Earlier revisions may accept
otherwise parseable JSON behind an unsupported Content-Encoding.
This is not the same as supported chunked transfer framing.
The fixed malformed-response diagnostic does not expose header values.

Newer length preflight also rejects an unambiguous declared
Content-Length greater than the 5 MiB safety limit before reading the
body. The size diagnostic is unchanged; an exact 5 MiB complete JSON
representation is still eligible for parsing. Earlier revisions may
attempt the bounded read first and report an incomplete response if
the actual body is shorter than the oversized declaration. Unknown
lengths still require the bounded read, and conflicting or malformed
lengths remain framing failures. Do not infer that a historical probe
validated the declared length or content representation. Inspect local
adapter fixtures without automatic retry or real provider calls.

For a full JSON request, a revision with partial-response handling
rejects **HTTP 206 Partial Content** before reading its body. A byte
range is not a complete provider reply. Neither the model-list check
nor the chat probe certifies this partial response. Ordinary complete
successful responses remain usable. Older revisions may accept a parseable partial response
when the native bounded read or HTTP success handling returns it.
Review the adapter using synthetic HTTP fixtures, not a real provider
request. No range request or automatic retry is added.

A supporting revision additionally rejects unsolicited Content-Range
metadata on an otherwise successful full JSON response, even HTTP 200.
A range field, including an empty or repeated field, cannot certify a
complete representation for this request. The built-in adapter rejects
it before reading the body, with the same fixed malformed-response
diagnostic. An ordinary complete response without Content-Range remains
supported. Earlier revisions may accept parseable JSON behind such
metadata, despite already rejecting HTTP 206. A partial reply must not
be treated as a successful capability or planning result.
Check the local adapter with synthetic fixtures; no new range request,
automatic retry or raw header output is introduced.

### Distinguish a local request error from a provider response

Newer source revisions can reject a malformed outgoing payload or fail
to construct the HTTP request itself before transport:

| Fixed diagnostic | Next step |
| --- | --- |
| `Provider request payload is not supported JSON.` | Inspect the caller's local data types; use finite JSON numbers and serializable values. |
| `Provider request could not be constructed. Check the endpoint configuration.` | Review the endpoint format with the offline configuration check before another request. |

Newer direct provider calls apply the same local endpoint validation as setup
before request construction. A malformed URL receives the corresponding
fixed configuration guidance instead of a constructor error.

For a direct Python completion call, newer revisions validate the
outer request shape as well. `Provider messages must be a list of objects.`
and `Provider tools must be a list of objects.` mean that the corresponding
argument is malformed. Pass a list of dictionaries; use an empty list
when no tools are requested, not `None`, `{}` or `False`. This check
does not validate the provider-specific semantics of every field.
Earlier revisions may transmit malformed message containers or silently
omit a falsey malformed tool container.

Newer revisions also require every outgoing JSON object key, including
nested message and tool metadata keys, to be text. Python's JSON encoder
can otherwise turn non-text keys into strings, even creating duplicate
fields from `1` and `"1"`. The fixed diagnostic is
`Provider request payload is not supported JSON.` Correct local data
before trying another request; preserve valid numeric-looking text keys
and multilingual values. Use mock-only fixtures to reproduce an old
revision's behavior, never send a deliberately ambiguous request to a
live provider.

These errors occur before the transport opens the request. They are not
HTTP status codes, provider refusals or malformed received JSON. No
automatic retry is issued. In older revisions the same caller error
may appear as a native exception. Do not paste native exceptions,
private endpoint details, or payloads into a bug report.

### Read a failed completion without exposing provider details

The class-only `Provider request failed: URLError.` message does not
identify whether the cause was DNS, timeout, TLS or something else.
Newer provider revisions also suppress the native chained message in
the ordinary displayed Python traceback. This is not a guarantee that
debugger inspection or custom logging cannot access underlying error
context. Older versions may display the native exception chain if a
library caller prints a traceback; report the fixed message instead.

For `Invalid Chat Completions response.`, check the adapter's expected
nonempty `choices` array and the first choice's message. Newer revisions
reject a contradictory non-null top-level `error` even if a choice
looks valid. A missing or malformed choice cannot certify chat support.
A compatible response may omit `error` or set it to null. Do not treat
an error-bearing partial answer as a completed plan or execute a tool
from it. Older revisions may handle these shapes differently. A fixed
diagnostic does not include the provider's response contents.


First review the endpoint using `pixelforge check-config` (offline),
then inspect the configured provider's own logs or service status if
you have access. Do not paste keys, private responses or full service
logs into a bug report. Include the exact fixed diagnostic, local
revision and whether the model-list or chat route failed. Another
explicit provider request may incur charges.

## Recover from an unsupported tool-call type

A model may support text chat without returning compatible function tool
calls. The read-only `plan --preview` and `check-config` commands do not
test the model's ability to use agent tools.

For a real `ask` run, newer runtime revisions report
`Model returned an unsupported tool call type.` when a returned call
explicitly declares a type other than `function`. An omitted type remains
accepted for compatible older local providers. A malformed non-object
call in an HTTP reply is rejected by the response adapter. Direct
runtime callers also receive a fixed non-object diagnostic on newer
revisions. These are format errors, not permission to execute another
type of tool.

The runtime checks the batch before executing any call in that batch,
including otherwise valid calls listed ahead of the malformed one.
Earlier completed steps are not automatically rolled back. Inspect the
workspace for any earlier changes before deciding on another request.
Do not enable a new tool, weaken workspace restrictions, or repeatedly
retry an incompatible reply. Review the configured model's documented
function-call support; an explicit new provider request may incur
charges. Older revisions may handle an unexpected type differently.
An offline test with a synthetic reply can validate this rejection
without certifying a live model or endpoint.

## Recover from invalid Unicode in agent requests or replies

Even a syntactically valid JSON reply can contain an isolated Unicode
surrogate encoded as a JSON escape. That value cannot be represented as
valid UTF-8 text. Newer agent runtimes distinguish these fixed diagnostics:

| Diagnostic | Where it failed |
| --- | --- |
| `Prompt is not valid UTF-8 text.` | Local request, before provider initialization. |
| `System prompt must be valid UTF-8 text.` | Direct runtime system prompt, before provider use. |
| `Provider request payload is not valid UTF-8 text.` | Newer built-in direct provider, before transport: invalid Unicode in a message value, nested key or tool description. |
| `Provider reply content is not valid UTF-8 text.` | Built-in provider completion, before returning malformed content to its caller. |
| `Provider reply tool calls contain invalid UTF-8 text.` | Newer built-in direct completion rejected decoded tool-call text or keys before returning any part of the batch. |
| `Model response content is not valid UTF-8.` | Runtime guard for a received model message from a provider without the earlier check. |
| `Planning reply is not valid UTF-8 text.` | Text-only planning reply, including a direct custom provider reply. |
| `Model returned a tool call ID that is not valid UTF-8.` | Received tool identifier. |
| `Model returned a tool name that is not valid UTF-8.` | Received function name. |
| `Model returned tool arguments that are not valid UTF-8.` | Received function arguments string. |

For a malformed local request, correct the source text; retain the
intended wording and language. In the newer direct provider, malformed
Unicode anywhere in the outbound JSON payload is rejected before transport:
no HTTP request is made and the fixed diagnostic contains no caller text.
Older direct providers could serialize an isolated surrogate as an ASCII
JSON escape and send that request. Valid multilingual message and tool text
retain the same decoded JSON values even if the wire representation changes.
Validate this boundary with a mock-only completion fixture; do not send
malformed text to a live endpoint. A provider-side reply error is different:
review the provider's documented JSON and Unicode support, not the
game's files or the allowed workspace. The current batch is rejected
before any tool is executed, but earlier completed steps are not rolled
back. Older revisions may instead surface a generic encoding exception
or process some malformed call metadata differently.

A newer direct completion also validates the whole returned tool-call
batch for UTF-8 representability, including nested keys and extension
metadata. It rejects an invalid second call before returning even a valid
first call. The fixed diagnostic contains no private reply text; the
request already occurred and no automatic retry is made. Earlier direct
provider revisions could return malformed tool-call metadata; custom
providers may still reach the runtime's separate identity and argument
guards. These guards do not parse or execute tools on behalf of a direct
completion caller. Valid multilingual tool IDs, argument strings and
metadata retain their decoded values. A Unicode-valid tool call is not
proof of proper argument structure or permission to execute it.

If `ask` reports `Model returned malformed response metadata.`, the runtime
rejected an incorrectly typed received message or nested tool-call field.
No tool in that malformed batch is executed; earlier completed steps are
not rolled back. The CLI exits 1 with a fixed diagnostic, without echoing
provider-selected names or argument contents. The prior model request may
already have completed; no automatic retry is made. Direct Python runtime
callers retain a `TypeError`-compatible exception for this shape failure.

For a text-only `plan` reply, isolated high or low surrogate escapes
can survive JSON decoding even when the transport itself is valid.
Recent revisions reject this content with the fixed planning diagnostic
above, without exposing the invalid text, presenting a partial plan,
or making another request. A newer built-in provider rejects it earlier
with its own fixed content diagnostic, even if the reply contains tool
calls. Valid multilingual text and correctly paired surrogate escapes
remain unchanged. An injected custom provider may still reach the
separate planning or runtime guard. Older revisions may instead raise a generic
encoding exception. Validate using a synthetic reply to the same local
planner, not a live model. This does not establish provider quality or
endpoint availability, and no project files or tools are involved.

Do not paste the full reply or API key into an issue, disable validation,
or enable new tools to work around the error. Reproduce with synthetic
JSON offline first; this does not certify a live endpoint. A new explicit
provider request may incur charges.

## Example from synthetic data

This illustrative response is not evidence of a live provider connection:

```json
{
  "endpoint": "https://fixture.invalid/v1",
  "models": true,
  "chat_completions": false,
  "model_ids": ["local-example"],
  "diagnostics": [
    "/models returned 1 model id(s).",
    "Chat probe skipped because no model name is configured."
  ]
}
```

The provider returned an acceptable model list in this example, but chat
has not been checked. A false model-list result and a true chat result
are also possible. Review both results rather than treating either one
as overall certification. Use the offline `check-config` and
`plan --preview` paths to inspect settings and the exact planning request
without contacting the provider. Do not paste keys or private report
contents into a public issue.
