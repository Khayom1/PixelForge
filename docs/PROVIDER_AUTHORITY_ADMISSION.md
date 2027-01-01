# Configure a literal provider host, port and path

[Provider credential admission](PROVIDER_CREDENTIAL_ADMISSION.md) ·
[Provider diagnostics](PROVIDER_DIAGNOSTICS.md)

PixelForge takes the base URL of the user's chosen OpenAI-compatible provider.
Use the actual provider documentation, not a guessed host or an automatically
selected remote endpoint. The examples below are synthetic and are not
instructions to contact those endpoints.

## Authority and HTTP request consistency

The authority is the part of an HTTP(S) URL containing its host and optional
port, before the first slash of the path. A configured hostname must be
a literal hostname, IP address or IDN; an explicitly written port must contain
ASCII decimal digits and be between 1 and 65535. Do not leave a trailing empty
port separator.

The built-in Python HTTP request adapter decodes percent escapes in the
authority. A percent-encoded newline, slash, at-sign or colon there can
therefore produce a malformed or different request host from the checked
URL. PixelForge rejects ordinary percent-encoded hostnames before a request,
rather than guessing the intended name or directing a credential to it. Use
a literal IDN or its documented punycode spelling. No provider host is
rewritten by this local check.

| Synthetic endpoint | Local interpretation |
| --- | --- |
| `https://fixture.invalid/v1` | Literal host, default port. |
| `https://fixture.invalid:443/v1` | Explicit numeric port. |
| `http://_model-gateway.local:11434/v1` | Local underscore alias; this does not prove loopback or reachability. |
| `https://bücher.fixture.invalid/v1` | Literal IDN; the same standard-library IDNA encoder checks its hostname shape. |
| `https://xn--bcher-kva.fixture.invalid/v1` | Punycode spelling, preserved verbatim. |
| `https://fixture%2Finvalid/v1` | Invalid encoded hostname separator. |
| `https://fixture%0Ainvalid/v1` | Invalid encoded hostname control. |
| `https://fixture.invalid%40other.invalid/v1` | Invalid encoded authority delimiter. |
| `https://fixture.invalid:/v1` | Invalid empty explicit port. |

Host labels may use ordinary letters, digits, hyphens and underscores in
their ASCII/IDNA representation; dots separate labels, and one final root
dot is permitted. Empty labels, oversized labels/hostname, malformed
separators and invisible Unicode format characters in the host are refused.
This is a local request-host shape check, not a DNS lookup or assurance
that a syntactically admitted hostname is reachable, authentic or trustworthy.

## IPv6 literal and scope syntax

Use brackets around a literal IPv6 address. If a scoped address is needed,
write the URI zone separator as `%25` followed by a nonempty unreserved
zone identifier (letters, digits, underscore, dot, tilde or hyphen).
Do not use an empty decoded zone, a raw percent scope separator, or encoded
controls/delimiters within the zone.

| Synthetic endpoint | Local interpretation |
| --- | --- |
| `http://[::1]:11434/v1` | Bracketed IPv6 loopback literal. |
| `https://[2001:db8::1]:443/v1` | Literal IPv6 with a numeric port. |
| `https://[fe80::1%25eth0]:443/v1` | Encoded scope separator with a nonempty zone. |
| `https://[::1%25]/v1` | Invalid empty decoded scope. |
| `https://[::1%lo]/v1` | Invalid raw scope separator. |
| `https://[::1]suffix.invalid/v1` | Invalid suffix outside the brackets. |
| `https://[v1.example]/v1` | Not an IPv6 literal supported by the built-in HTTP transport. |

This validation checks syntax only; it does not guarantee the platform
supports a particular scope, interface or IPv6 connection. Credential
transport admission remains a separate lexical restriction: a valid IDN,
hostname or IPv6 address is not automatically a trusted loopback endpoint.

## Encoded path bytes are different from authority escapes

The path after the host is still governed by the existing ASCII URI path
contract. Valid percent escapes in that path, including percent-encoded
UTF-8, retain their spelling and bytes:

```text
https://fixture.invalid/a%20b/%D0%B1/v1
https://bücher.fixture.invalid/%e5%ba%ad/v1
```

This does not interpret the provider's server-side route or guarantee its
security. Do not copy a credential into either the host or the path. Existing
raw whitespace/control, backslash, userinfo, query and fragment refusals
continue to apply. No endpoint, host or credential value is echoed by a
local configuration failure.

Use `pixelforge check-config` for local settings validation. It does not
read credentials, resolve hostnames or contact a provider. Model-assisted
`plan`, `ask` and `diagnose` reject a malformed authority before transport;
invalid configuration for `ask` does not create its workspace. Offline
`plan --preview` remains independent of model configuration. Model
availability, authentication and actual connectivity require a separately
chosen user-authorized provider request, which may incur charges.

The authority admission suite uses synthetic URL values, actual local
configuration/CLI paths, mocked HTTP transport and a network guard. It does
not test DNS, a real provider, or a specific platform's interface/IPv6
availability.
