"""OpenAI-compatible Chat Completions provider for cloud or local servers."""

from __future__ import annotations

import http.client
import json
import math
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote_to_bytes

from .config import (
    api_key_error,
    credential_transport_error,
    is_loopback_endpoint,
    model_endpoint_error,
    model_name_error,
    model_timeout_error,
)

MAX_RESPONSE_BYTES = 5 * 1024 * 1024


class ProviderError(RuntimeError):
    """Provider transport or response error."""


@dataclass(frozen=True, slots=True)
class ModelReply:
    content: str
    tool_calls: list[dict[str, Any]]
    finish_reason: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderCapabilities:
    """Bounded capability summary; recorded identifiers are not anonymized."""

    endpoint: str
    models: bool
    chat_completions: bool
    model_ids: tuple[str, ...]
    diagnostics: tuple[str, ...]


_CAPABILITY_ENDPOINT_OMITTED = "<endpoint omitted>"


def _contains_credential_echo(value: str, api_key: str | None) -> bool:
    """Detect literal or ordinarily percent-encoded credential text in a display field."""
    if not api_key or len(value) < len(api_key):
        return False
    if api_key in value:
        return True
    # The configured key is validated visible ASCII. A URL or returned ID
    # may contain its ordinary URI percent spelling; compare bytes without
    # rewriting any admitted display value. This is not general redaction.
    return "%" in value and api_key.encode("ascii") in unquote_to_bytes(value)


def _reject_json_constant(_constant: str) -> None:
    # Python's decoder accepts NaN and infinities by default; they are not
    # JSON values and must not turn a malformed reply into a successful probe.
    raise ProviderError("Provider JSON response contained a non-standard numeric constant.") from None


def _finite_json_float(token: str) -> float:
    # A syntactically valid exponent can overflow Python's float range.
    # Do not allow an infinite decoded value to certify a provider response.
    value = float(token)
    if not math.isfinite(value):
        raise ProviderError("Provider JSON response contained a number outside the supported finite range.") from None
    return value


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    # Duplicate fields make provider evidence ambiguous, particularly a
    # repeated message or tool_calls field. Do not silently keep the last one.
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProviderError("Provider JSON response contained a duplicate object field.") from None
        result[key] = value
    return result


def _require_text_json_keys(value: Any) -> None:
    # json.dumps coerces int, float, bool and None keys into strings.
    # That can silently change callers' data or create duplicate JSON
    # fields (for example 1 and "1") in a tool schema or message.
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be text")
            _require_text_json_keys(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _require_text_json_keys(item)


def _require_matching_response_url(response: Any, requested_url: str) -> None:
    """Reject known endpoint changes before treating a response as route evidence."""
    missing = object()
    try:
        get_url = getattr(response, "geturl", missing)
        if get_url is missing:
            # Legacy adapters may expose no final URL at all. This does not
            # establish that the request reached the configured endpoint.
            return
        if (isinstance(response, http.client.HTTPResponse)
                and getattr(get_url, "__func__", None) is http.client.HTTPResponse.geturl
                and getattr(response, "url", missing) is missing):
            # A directly constructed native HTTPResponse has geturl(), but
            # the urllib adapter has not annotated it with a final URL.
            return
        final_url = get_url()
    except (AttributeError, TypeError, ValueError, OSError, http.client.HTTPException):
        raise ProviderError("Provider returned invalid final response URL metadata.") from None
    if type(final_url) is not str or not final_url:
        raise ProviderError("Provider returned invalid final response URL metadata.") from None
    if final_url != requested_url:
        # The adapter may already have followed redirects. Do not retry,
        # disclose either URL, or attribute the final body to the original.
        raise ProviderError("Provider response URL differs from the requested endpoint.") from None


def _declared_response_length(response: Any) -> int | None:
    """Read an unambiguous explicit HTTP length before accepting a JSON body."""
    if not isinstance(response, http.client.HTTPResponse):
        return None
    # A full JSON request does not request a range. A Content-Range field
    # on an otherwise successful status cannot certify the full reply;
    # partial-status responses have already been rejected by the caller.
    if response.headers.get_all("Content-Range", []):
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    # A non-streamed full JSON request cannot be certified by metadata
    # explicitly declaring an event stream or multipart range. Keep absent
    # and legacy generic media types compatible; JSON still needs validation.
    media_types = response.headers.get_all("Content-Type", [])
    if any(value.split(";", 1)[0].strip().lower() in {"text/event-stream", "multipart/byteranges"}
           for value in media_types):
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    # The native HTTP reader does not decode content codings. Accept absent
    # metadata or a single explicit identity coding; never certify a JSON
    # body behind an unsupported or ambiguous content representation.
    encoding = response.headers.get_all("Content-Encoding", [])
    if encoding and (len(encoding) != 1 or encoding[0].strip().lower() != "identity"):
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    headers = response.headers.get_all("Content-Length", [])
    transfer = response.headers.get_all("Transfer-Encoding", [])
    # urllib decodes a single chunked transfer coding, not arbitrary coding
    # chains or repeated fields. Without this check an unsupported coding
    # can be treated as connection-close JSON and falsely certify a reply.
    if transfer and (len(transfer) != 1 or transfer[0].lower() != "chunked"
                     or not response.chunked or headers):
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    if not headers:
        return None
    # A repeated identical decimal length is unambiguous; conflicting or
    # malformed values and simultaneous transfer encoding cannot certify a
    # complete representation. Keep native header text out of diagnostics.
    values = [token.strip() for field in headers for token in field.split(",")]
    if any(not token.isascii() or not token.isdecimal() for token in values):
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    normalized = {token.lstrip("0") or "0" for token in values}
    if len(normalized) != 1:
        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
    digits = normalized.pop()
    # No need to convert an arbitrarily large integer: preflight rejects
    # an unambiguously oversized declared response.
    if len(digits) > len(str(MAX_RESPONSE_BYTES)):
        return MAX_RESPONSE_BYTES + 1
    return min(int(digits), MAX_RESPONSE_BYTES + 1)


def _parse_chat_reply(data: Any) -> ModelReply:
    try:
        # A successful reply must be an object with a nonempty choice array.
        # A simultaneous provider error cannot certify a completed reply,
        # even when its first choice appears otherwise usable.
        if not isinstance(data, dict) or data.get("error") is not None:
            raise TypeError("invalid response envelope")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise TypeError("choices must be a nonempty array of choice objects")
        choice = choices[0]
        message = choice["message"]
        finish_reason = choice.get("finish_reason")
        if finish_reason is not None and not isinstance(finish_reason, str):
            raise TypeError("finish_reason must be text")
        if not isinstance(message, dict):
            raise TypeError("message must be an object")
        # Old compatible endpoints may omit role metadata. An explicitly
        # supplied role must identify an assistant response, not a user,
        # system, tool or malformed message masquerading as a completion.
        if "role" in message and (
            type(message["role"]) is not str or message["role"] != "assistant"
        ):
            raise TypeError("message role must be assistant")
        content = message.get("content")
        tool_calls = message.get("tool_calls")
        # Optional fields may be absent or null, but a falsey wrong type
        # is still a malformed protocol response.
        if content is None:
            content = ""
        if tool_calls is None:
            tool_calls = []
        if not isinstance(content, str):
            raise TypeError("message content must be text")
        if not isinstance(tool_calls, list) or any(
            not isinstance(call, dict) for call in tool_calls
        ):
            raise TypeError("tool_calls must be a list of objects")
        return ModelReply(content, tool_calls, finish_reason)
    except (KeyError, TypeError):
        raise ProviderError("Invalid Chat Completions response.") from None


def validate_completion_finish_reason(reason: object) -> None:
    """Reject known incomplete or malformed completion metadata before use."""
    if reason is None:
        return
    if not isinstance(reason, str):
        raise ProviderError("Provider returned malformed completion finish metadata.")
    try:
        reason.encode("utf-8")
    except UnicodeEncodeError:
        raise ProviderError("Provider completion finish metadata is not valid UTF-8.") from None
    if reason == "length":
        raise ProviderError("Provider did not complete the reply: output length limit reached.")
    if reason == "content_filter":
        raise ProviderError("Provider did not complete the reply: content was filtered.")


class OpenAICompatibleProvider:
    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/") if isinstance(base_url, str) else base_url
        self.model = model
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        key_error = api_key_error(self.api_key)
        if key_error is not None:
            raise ValueError(key_error) from None
        if self.api_key:
            endpoint_error = model_endpoint_error(self.base_url)
            if endpoint_error is not None:
                raise ValueError(endpoint_error) from None
            transport_error = credential_transport_error(self.base_url, self.api_key)
            if transport_error is not None:
                raise ValueError(transport_error) from None

    def _request_json(
        self, path: str, method: str = "GET", payload: dict[str, Any] | None = None,
        *, transport: tuple[str, str | None, float] | None = None,
    ) -> Any:
        # Public provider fields can change after construction. Use one
        # validated endpoint/key/timeout snapshot for request construction
        # and transport; direct calls still revalidate the current fields.
        base_url, api_key, timeout = (
            transport if transport is not None else
            (self.base_url, self.api_key, self.timeout_seconds)
        )
        endpoint_error = model_endpoint_error(base_url)
        if endpoint_error is not None:
            raise ProviderError(endpoint_error) from None
        key_error = api_key_error(api_key)
        if key_error is not None:
            raise ProviderError(key_error) from None
        transport_error = credential_transport_error(base_url, api_key)
        if transport_error is not None:
            raise ProviderError(transport_error) from None
        timeout_error = model_timeout_error(timeout)
        if timeout_error is not None:
            raise ProviderError(timeout_error) from None
        headers = {"Accept": "application/json"}
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            try:
                # Refuse malformed caller payloads before any transport.
                # The default encoder otherwise emits NaN/Infinity tokens.
                # Escaping isolated surrogates as ASCII JSON would hide
                # malformed caller text from this UTF-8 boundary. Encode
                # valid Unicode directly, preserving the decoded JSON.
                _require_text_json_keys(payload)
                data = json.dumps(payload, allow_nan=False, ensure_ascii=False).encode("utf-8")
            except UnicodeEncodeError:
                raise ProviderError("Provider request payload is not valid UTF-8 text.") from None
            except (TypeError, ValueError, OverflowError, RecursionError):
                raise ProviderError("Provider request payload is not supported JSON.") from None
        try:
            request = urllib.request.Request(
                f"{base_url}{path}",
                data=data,
                headers=headers,
                method=method,
            )
            if api_key:
                request.add_unredirected_header("Authorization", f"Bearer {api_key}")
        except (TypeError, ValueError):
            # Request construction can fail before urlopen (for example
            # when a direct library caller supplied a URL without a scheme).
            # Native errors can contain the endpoint; keep guidance fixed.
            raise ProviderError("Provider request could not be constructed. Check the endpoint configuration.") from None
        try:
            requested_url = request.full_url
            if api_key and is_loopback_endpoint(base_url):
                # ProxyHandler can rewrite an HTTP loopback request to an
                # ambient proxy without stripping the unredirected bearer
                # header. Keep configured local credentials on a direct
                # per-request opener; never alter global proxy settings.
                open_request = urllib.request.build_opener(
                    urllib.request.ProxyHandler({})
                ).open
            else:
                open_request = urllib.request.urlopen
            with open_request(request, timeout=timeout) as response:
                missing_status = object()
                status = getattr(response, "status", missing_status)
                # Some library adapters omit status. Retain that legacy shape,
                # but a supplied status must actually confirm a full 2xx
                # response; returned HTTP failures match raised HTTP errors.
                if status is not missing_status:
                    if type(status) is not int or not 100 <= status <= 599:
                        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
                    if not 200 <= status <= 299:
                        raise ProviderError(f"Provider returned HTTP {status}.") from None
                    # No-content/reset-content responses cannot provide the
                    # requested JSON representation. Partial content cannot
                    # certify a complete reply. Reject before reading even
                    # if an adapter supplies an otherwise parseable body.
                    if status in (204, 205, 206):
                        raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
                _require_matching_response_url(response, requested_url)
                declared_length = _declared_response_length(response)
                # An unambiguously oversized declared representation cannot
                # be accepted. Avoid waiting for or reading its body at all.
                if declared_length is not None and declared_length > MAX_RESPONSE_BYTES:
                    raise ProviderError("Provider response exceeded the 5 MiB safety limit.") from None
                body = response.read(MAX_RESPONSE_BYTES + 1)
                # A malformed adapter return must not escape as TypeError or
                # AttributeError or become a successful capability result.
                if not isinstance(body, bytes):
                    raise ProviderError("Provider response was not valid UTF-8 JSON.") from None
                # A bounded read may return parseable JSON despite a truncated
                # or malformed declared length. Preserve the oversized-body
                # diagnostic, otherwise require the complete declared body.
                if len(body) <= MAX_RESPONSE_BYTES and (
                    declared_length is not None and len(body) != declared_length
                    or isinstance(response, http.client.HTTPResponse)
                    and response.length is not None and response.length > 0
                ):
                    raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
        except urllib.error.HTTPError as exc:
            # urllib exposes HTTP errors as response objects. Release the
            # body without reading it; cleanup must not alter error evidence.
            try:
                exc.close()
            except (OSError, http.client.HTTPException):
                pass
            # Keep only a genuine HTTP status. Native reason text and
            # malformed adapter metadata can include sensitive information.
            code = exc.code
            if type(code) is not int or not 100 <= code <= 599:
                raise ProviderError("Provider returned an invalid HTTP error status.") from None
            raise ProviderError(f"Provider returned HTTP {code}.") from None
        except http.client.HTTPException:
            # A malformed status line or interrupted body is not a completed reply.
            # Do not display the native status text or partially received bytes.
            raise ProviderError("Provider returned an incomplete or malformed HTTP response.") from None
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            # Native exception messages can include private endpoint data.
            # Preserve the error class without displaying its chained message.
            raise ProviderError(f"Provider request failed: {exc.__class__.__name__}.") from None
        if len(body) > MAX_RESPONSE_BYTES:
            raise ProviderError("Provider response exceeded the 5 MiB safety limit.")
        try:
            return json.loads(body.decode("utf-8"), parse_constant=_reject_json_constant,
                              object_pairs_hook=_unique_json_object, parse_float=_finite_json_float)
        except (UnicodeDecodeError, json.JSONDecodeError):
            # Distinguish an unreadable reply from a failed connection.
            raise ProviderError("Provider response was not valid UTF-8 JSON.") from None
        except RecursionError:
            # Decoder nesting limits differ by Python version.
            raise ProviderError("Provider JSON response exceeded the supported nesting depth.") from None
        except ValueError:
            # Python can refuse otherwise syntactic JSON numbers at its
            # integer conversion limit. Do not expose the decoder detail or
            # misreport an already received response as a transport failure.
            raise ProviderError("Provider JSON response could not be decoded within supported limits.") from None

    def discover_capabilities(self) -> ProviderCapabilities:
        """Probe only documented, read-only OpenAI-compatible endpoints."""
        # Library callers may bypass the CLI's Settings validation. Only
        # the explicitly empty name permits list-only discovery.
        base_url, model, api_key, timeout = (
            self.base_url, self.model, self.api_key, self.timeout_seconds
        )
        transport = (base_url, api_key, timeout)
        if model != "":
            error = model_name_error(model)
            if error is not None:
                raise ProviderError(error)
        endpoint_error = model_endpoint_error(base_url)
        if endpoint_error is not None:
            raise ProviderError(endpoint_error) from None
        timeout_error = model_timeout_error(timeout)
        if timeout_error is not None:
            raise ProviderError(timeout_error)
        key_error = api_key_error(api_key)
        if key_error is not None:
            raise ProviderError(key_error) from None
        transport_error = credential_transport_error(base_url, api_key)
        if transport_error is not None:
            raise ProviderError(transport_error) from None
        diagnostics: list[str] = []
        display_endpoint = base_url
        if _contains_credential_echo(base_url, api_key):
            display_endpoint = _CAPABILITY_ENDPOINT_OMITTED
            diagnostics.append("Configured endpoint display omitted because it contains credential-like text.")
        models_ok = False
        chat_ok = False
        model_ids: tuple[str, ...] = ()

        try:
            data = self._request_json("/models", transport=transport)
            if isinstance(data, dict) and data.get("error") is not None:
                # Do not certify a model list supplied alongside a provider error.
                diagnostics.append("/models returned an error envelope.")
            elif not isinstance(data, dict) or not isinstance(data.get("data"), list):
                diagnostics.append("/models returned an unexpected JSON shape.")
            elif any(
                not isinstance(item, dict)
                or model_name_error(item.get("id")) is not None
                for item in data["data"]
            ):
                diagnostics.append("/models returned a malformed model list.")
            else:
                # Keep exact selectable IDs in first-seen order. Repeated
                # rows must not hide other names behind the existing cap.
                # An empty, well-formed list remains valid.
                ids = [item["id"] for item in data["data"]]
                unique_ids = list(dict.fromkeys(ids))
                models_ok = True
                # Shape-valid IDs stay independent from display privacy.
                # Never rewrite an opaque ID; withhold credential-like
                # entries before the cap so other exact IDs can still be
                # selected. A shape-malformed row above still fails all.
                display_ids = [
                    identifier for identifier in unique_ids
                    if not _contains_credential_echo(identifier, api_key)
                ]
                model_ids = tuple(display_ids[:100])
                diagnostics.append(f"/models returned {len(ids)} model id(s).")
                if len(unique_ids) != len(ids):
                    diagnostics.append(
                        f"/models contained {len(unique_ids)} distinct model id(s); repeated ids omitted."
                    )
                omitted = len(unique_ids) - len(display_ids)
                if omitted:
                    diagnostics.append(
                        f"Model list display omitted {omitted} distinct id(s) containing credential-like text."
                    )
                if len(display_ids) > len(model_ids):
                    diagnostics.append("Model list display limited to the first 100 distinct ids.")
        except ProviderError as exc:
            diagnostics.append(f"/models unavailable: {exc}")

        if (self.base_url, self.model, self.api_key, self.timeout_seconds) != (
            base_url, model, api_key, timeout
        ):
            # Do not send a follow-up request to newly configured settings,
            # or attribute a previously recorded list to a different endpoint.
            diagnostics.append("Provider settings changed during capability discovery; chat probe skipped.")
        elif model.strip():
            try:
                # A deliberately tiny request verifies the chat route without exposing content.
                reply = _parse_chat_reply(self._request_json(
                    "/chat/completions",
                    method="POST",
                    payload={
                        "model": model,
                        "messages": [{"role": "user", "content": "ping"}],
                        "max_tokens": 1,
                    },
                    transport=transport,
                ))
                if reply.tool_calls:
                    raise ProviderError("Bounded chat probe returned unexpected tool calls.")
                # JSON may contain isolated surrogate escapes even when the
                # transport bytes are valid UTF-8. A probe has no runtime
                # text validation after this point, so reject invalid text
                # before claiming the endpoint accepted a usable response.
                try:
                    reply.content.encode("utf-8")
                    if reply.finish_reason is not None:
                        reply.finish_reason.encode("utf-8")
                except UnicodeEncodeError:
                    raise ProviderError("Bounded chat probe returned invalid UTF-8 text.") from None
                chat_ok = True
                diagnostics.append("/chat/completions accepted a bounded probe.")
            except ProviderError as exc:
                diagnostics.append(f"/chat/completions unavailable: {exc}")
        else:
            diagnostics.append("Chat probe skipped because no model name is configured.")

        return ProviderCapabilities(
            endpoint=display_endpoint,
            models=models_ok,
            chat_completions=chat_ok,
            model_ids=model_ids,
            diagnostics=tuple(diagnostics),
        )

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> ModelReply:
        base_url, model, api_key, timeout = (
            self.base_url, self.model, self.api_key, self.timeout_seconds
        )
        transport = (base_url, api_key, timeout)
        if isinstance(model, str) and not model.strip():
            raise ProviderError("A model name is required.")
        error = model_name_error(model)
        if error is not None:
            raise ProviderError(error)
        endpoint_error = model_endpoint_error(base_url)
        if endpoint_error is not None:
            raise ProviderError(endpoint_error) from None
        timeout_error = model_timeout_error(timeout)
        if timeout_error is not None:
            raise ProviderError(timeout_error)
        # Direct callers do not necessarily go through the runtime or
        # argparse. Reject malformed containers before transport rather
        # than silently omitting falsey tool values (None, {}, or false).
        # Keep valid object contents and the existing empty-list contract.
        if not isinstance(messages, list) or any(not isinstance(message, dict) for message in messages):
            raise ProviderError("Provider messages must be a list of objects.") from None
        if not isinstance(tools, list) or any(not isinstance(tool, dict) for tool in tools):
            raise ProviderError("Provider tools must be a list of objects.") from None
        payload: dict[str, Any] = {"model": model, "messages": messages}
        if tools:
            payload.update({"tools": tools, "tool_choice": "auto"})
        # Completion and capability checks use the same existing bounded
        # transport; only the completion-specific reply policy differs.
        data = self._request_json("/chat/completions", method="POST", payload=payload, transport=transport)
        reply = _parse_chat_reply(data)
        # A known incomplete response must not become a final answer or
        # dispatch even an apparently parseable partial tool call. The
        # separately bounded capability probe intentionally uses the parser
        # without this completion requirement.
        validate_completion_finish_reason(reply.finish_reason)
        # A JSON-escaped isolated surrogate can survive decoding even when
        # the response bytes were valid UTF-8. Library callers must receive
        # the same bounded text failure as the CLI, not malformed content.
        try:
            reply.content.encode("utf-8")
        except UnicodeEncodeError:
            raise ProviderError("Provider reply content is not valid UTF-8 text.") from None
        # The direct completion API also returns the tool-call objects.
        # Check all decoded strings and keys, including extension metadata;
        # do not return a batch that cannot be represented as UTF-8. Runtime
        # validation still owns tool identity, argument shape and execution.
        try:
            json.dumps(reply.tool_calls, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except UnicodeEncodeError:
            raise ProviderError("Provider reply tool calls contain invalid UTF-8 text.") from None
        except (TypeError, ValueError, OverflowError, RecursionError):
            raise ProviderError("Provider reply tool calls could not be represented as JSON.") from None
        return reply
