# Read provider capability results

[README](../README.md) · [Architecture](ARCHITECTURE.md) · [First steps](FIRST_STEPS.md)

Start with `pixelforge check-config` when checking local setup. It is
offline and does not authenticate a model. The optional `pixelforge diagnose`
command sends real requests to the configured endpoint and may incur charges.
Run it only when you intend to contact that provider.

## Recover from invalid local settings without a request

Run the offline check first, using the selected local configuration:

```sh
pixelforge check-config
pixelforge check-config --lang tg
```

Exit 2 means local settings need attention. The JSON report names the
setting to correct without printing its raw value. The human-readable
Tajik option describes the same checks. Neither establishes connectivity.

| Setting | Check before choosing a provider request |
| --- | --- |
| `PIXELFORGE_BASE_URL` | Absolute HTTP(S) endpoint; no embedded credentials, raw whitespace, control characters, query or fragment. Use the base URL, not a completion-route URL. |
| `PIXELFORGE_MODEL` | A nonblank model identifier of at most 200 characters for planning or agent work. Newer revisions also reject surrounding whitespace and invalid control text. |
| `PIXELFORGE_TIMEOUT` | Finite value between 1 and 600 seconds. |
| `PIXELFORGE_MAX_STEPS` | Integer; the existing effective range is 1–32. |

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

## Read the existing JSON fields

| Field | What it records |
| --- | --- |
| `endpoint` | The configured base URL. Inspect it privately; do not publish a URL containing private details. |
| `models` | Whether the model-list response met the source revision's validation rules. |
| `model_ids` | Up to 100 recorded IDs from that response, not proof of availability for your credentials or task. |
| `chat_completions` | Whether the bounded chat probe accepted a response under the source revision's validation rules. |
| `diagnostics` | Local explanatory messages about the two independent checks. |

Newer revisions require a list of objects with nonblank string IDs.
An empty, well-formed list is valid but advertises no IDs. A malformed
list returns `models: false` and an empty `model_ids` list; it does not
certify the valid-looking subset or repeat malformed payload values.
Older revisions may accept a list with invalid entries. A count larger
than 100 describes the list, not the number of IDs shown.

The chat check is independent. When no model name is configured, it is
skipped, and `chat_completions` is false. Otherwise the existing bounded
probe sends the selected model a small literal message. Recent revisions
reject unexpected tool calls and malformed chat reply fields. Neither
successful check proves that the model can generate a good game plan,
operate the tool registry, produce working code, or meet a device target.
No tool calls are executed by `diagnose`.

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
