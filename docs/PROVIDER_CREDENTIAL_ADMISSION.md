# Keep provider credentials private and validate before a request

[Provider diagnostics](PROVIDER_DIAGNOSTICS.md) · [Security](SECURITY.md)

PixelForge is an AI-assisted 2D game development agent. Its offline
planning tools do not require credentials. Model-assisted commands contact
the provider chosen by the user and may incur that provider's charges.

## Configure the selected provider

Set the variables in your own local environment:

| Setting | What it does |
| --- | --- |
| `PIXELFORGE_BASE_URL` | The provider's documented HTTP(S) base URL. |
| `PIXELFORGE_MODEL` | An actual configured model identifier. |
| `PIXELFORGE_API_KEY` | The optional raw provider credential, not an entire Authorization header. |
| `PIXELFORGE_TIMEOUT` | Existing bounded request timeout, 1–600 seconds. |
| `PIXELFORGE_MAX_STEPS` | Existing effective agent step limit, 1–32. |

For literal host, numeric port, IDN, IPv6 and encoded path syntax, see
[provider authority admission](PROVIDER_AUTHORITY_ADMISSION.md).

Do not put a real key in a command example, prompt, URL, generated project,
trace issue, source file, or screenshot. The environment variable
`PIXELFORGE_API_KEY` is the explicit credential source. An unset or empty
value means no Authorization header is added. The agent does not
automatically adopt `OPENAI_API_KEY` or another application's credential.

Start with the offline command:

```sh
pixelforge check-config
```

This command checks local model/endpoint/numeric settings. It deliberately
does **not read** the API key, validate credentials, establish connectivity,
or prove model availability. A successful offline check is not proof that
the selected credential is present, valid or permitted for that provider.
`guide`, `brief` and `plan --preview` are also offline workflows.

## Local credential admission for model-assisted commands

Before `plan`, `ask` or `diagnose` sends a provider request, the selected
configuration is checked locally. An explicitly supplied nonempty credential
must be a visible ASCII token without whitespace or control characters,
at most 8192 characters. This is a bounded request-header shape check, not
a provider-issued-key format or authentication check. Do not silently trim,
transliterate, prepend another "Bearer" prefix, or guess a replacement
key; use the credential exactly as issued for the intended endpoint.

The existing transport rule is preserved:

- Remote endpoints carrying an API key require HTTPS.
- Plain HTTP with a key is allowed only for the lexical loopback cases
  already supported: `localhost` (including its trailing-dot form) or a
  loopback IP literal such as `127.0.0.1` or `[::1]`.
- A remote HTTP endpoint without an API key remains an explicit supported
  configuration. This is not a judgment that its connection is secure.
- The local transport policy does not resolve hostnames or establish the
  trustworthiness of the selected provider. Confirm its endpoint separately.

Invalid key shape or insecure credential transport produces a fixed
local configuration error, with exit 1 and no model request. Invalid
credential configuration for `ask` is rejected before opening/creating
its workspace. These errors never echo the credential. The ordinary
`Settings` representation omits the API key and endpoint fields; this
reduces accidental debugging exposure, not a guarantee that arbitrary
serialization, logging or application code is secret-safe.

A well-formed credential is **not** a validated credential. Only a
deliberately chosen provider request could establish that the remote service
accepts it, and that request may incur charges.

## Direct provider clients and capability reports

The built-in OpenAI-compatible provider uses the same local shape and
transport checks for direct library calls. Every request uses a validated
snapshot of its endpoint, credential and timeout. Changing public provider
fields between operations does not bypass the transport check. During one
capability discovery, a changed configuration after the model-list result
causes the chat probe to be skipped; the recorded list remains attributed to
the original endpoint. Do not reconfigure a provider concurrently.

The optional `pixelforge diagnose` command may issue a model-list request
and, if a model is selected, a small chat request. No real provider request
is sent when stdout is already known to be unavailable. If the output
destination fails **after** a request, the command returns exit 2 with fixed
output-recovery guidance rather than silently retrying. A provider request
may already have completed; inspect the output destination before choosing
to send another request.

See [provider diagnostics](PROVIDER_DIAGNOSTICS.md) for how to interpret the
independent recorded capability results. Do not treat a capability result
as proof of model quality, security, permission to modify a project, or
credential authenticity. Development tests for credential admission should
use synthetic values and a guarded local mock transport, never a real key
or live provider merely to exercise a refusal path.
