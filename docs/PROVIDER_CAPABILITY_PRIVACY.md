# Display provider capability evidence without echoing the configured key

[Provider diagnostics](PROVIDER_DIAGNOSTICS.md) ·
[Credential admission](PROVIDER_CREDENTIAL_ADMISSION.md)

The optional `pixelforge diagnose` command contacts the explicitly selected
provider and can incur provider charges. It reports model-list shape and an
independent bounded chat check; it is not a game result, a credential
authenticity certificate, or an anonymized public report. Start with the
offline `pixelforge check-config` command, which does not read credentials or
contact a provider.

## What is withheld

The configured API key is used only as the credential for the selected
provider; it is never an intended model identifier or display value. A
provider might nevertheless return an identifier that contains the key, or
the user might mistakenly put key-like text into the configured base URL.
An ordinary capability report previously displayed these user/provider
strings directly.

Before presenting the capability summary, supporting revisions compare the
two displayed kinds of values with the nonempty credential snapshot used for
that discovery:

- The reported endpoint is normally the exact configured base URL. If it
  contains credential-like text, it is replaced in the **display only** with
  `<endpoint omitted>` and a fixed explanatory diagnostic.
- Individual model identifiers containing credential-like text are withheld
  from the displayed list. The remaining valid distinct identifiers retain
  their exact original spelling, case, Unicode and order. No identifier is
  partly redacted or rewritten into another selectable name.
- A literal case-sensitive occurrence, including text recovered by one
  ordinary percent-decoding pass, triggers withholding. No credential
  characters or withheld identifiers are copied into the explanatory
  diagnostic.

An unset or empty credential changes neither endpoint nor valid identifiers.
The filter is intentionally conservative: a short local key can also occur
in innocent host text or model names. Those ambiguous entries are omitted
rather than risking echoing a credential. For example, with a synthetic
one-character key, several unrelated IDs may contain the same character.
Use the provider's documented model list and your private local settings
to distinguish them, not repeated live diagnose requests.

## How to interpret the result

The existing JSON field names and types are unchanged. Model-list shape
validation still applies to every received row, even those beyond the
display limit. A malformed row or an explicit provider error envelope
invalidates the list and does not certify its valid-looking subset.

A structurally valid list remains `models: true` even if one or more
identifiers are withheld for display privacy. The local diagnostic reports
the number of distinct withheld IDs. Repeated rows and the original count
are still recorded; the first 100 **displayable** distinct IDs remain in
their original order. All IDs might be withheld, in which case the displayed
list is empty and the diagnostic explains the omission. That does not prove
models are unavailable or that the provider is trustworthy.

The bounded chat evidence remains independent of list display. The filter
does not automatically select another model or retry the provider, and
does not display the chat reply content as part of the capability report.

## What this does not do

- No general secret scanner or anonymization guarantee. Endpoint and model
  IDs that do not contain the configured credential may still reveal internal
  hosts, project names, other tokens, or private model identifiers. Inspect
  the entire diagnostic before sharing it.
- No detection of arbitrary transformations, different case, repeated
  encoding, hashes, or every possible representation of a key. Fixed English
  diagnostic strings can coincidentally contain the same character as a
  very short key; no user-derived matching field is echoed.
- No modification of the endpoint sent to the chosen provider, request
  credential, or model identifier. Withholding a display field does **not**
  make it safe to embed a key in a URL; never do that.
- No change to model-assisted planning answers, tool execution, or arbitrary
  model content. This projection is confined to the capability report.
- No evidence that the actual provider supports, accepts or protects a key.

Tests exercise this projection with synthetic credential markers and mock
responses, including complete module-entry diagnostics under guards that
forbid real network/native execution. They do not contact any real provider.
