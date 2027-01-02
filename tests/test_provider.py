import json
import urllib.error
import urllib.request

import pytest

from pixelforge.provider import (
    MAX_RESPONSE_BYTES,
    OpenAICompatibleProvider,
    ProviderError,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.payload if limit < 0 else self.payload[:limit]


def test_provider_sends_model_messages_tools_and_bearer_key(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["authorization"] = dict(request.header_items()).get("Authorization")
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data)
        return FakeResponse(json.dumps({"choices": [{"message": {
            "content": "Ready", "tool_calls": []
        }}]}).encode())

    class FakeDirectOpener:
        open = staticmethod(fake_urlopen)

    monkeypatch.setattr("urllib.request.build_opener", lambda _proxy: FakeDirectOpener())
    provider = OpenAICompatibleProvider(
        "http://localhost:8080/v1/", "local-model", "secret-token", 12
    )
    result = provider.complete([{"role": "user", "content": "hello"}], [])
    assert result.content == "Ready"
    assert captured["url"] == "http://localhost:8080/v1/chat/completions"
    assert captured["authorization"] == "Bearer secret-token"
    assert captured["payload"]["model"] == "local-model"
    assert captured["timeout"] == 12


@pytest.mark.parametrize(
    "base_url",
    [
        "http://api.example.com/v1",
        "http://192.0.2.10:8080/v1",
        "http://localhost.example/v1",
    ],
)
def test_provider_rejects_api_keys_over_remote_http(base_url) -> None:
    with pytest.raises(ValueError, match="require HTTPS"):
        OpenAICompatibleProvider(base_url, "test", "secret-token")


@pytest.mark.parametrize(
    "base_url",
    [
        "http://localhost:11434/v1",
        "http://localhost.:11434/v1",
        "http://127.0.0.1:11434/v1",
        "http://127.0.0.2:11434/v1",
        "http://[::1]:11434/v1",
    ],
)
def test_provider_allows_api_keys_over_loopback_http(base_url) -> None:
    provider = OpenAICompatibleProvider(base_url, "local-model", "local-token")
    assert provider.api_key == "local-token"


def test_provider_allows_api_keys_over_remote_https() -> None:
    provider = OpenAICompatibleProvider(
        "https://api.example.com/v1", "cloud-model", "secret-token"
    )
    assert provider.api_key == "secret-token"


def test_provider_allows_remote_http_without_api_key() -> None:
    provider = OpenAICompatibleProvider("http://api.example.com/v1", "test")
    assert provider.api_key is None


def test_provider_does_not_forward_api_key_to_redirect_target() -> None:
    request = urllib.request.Request(
        "https://api.example.com/v1/chat/completions",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    request.add_unredirected_header("Authorization", "Bearer secret-token")

    redirected = urllib.request.HTTPRedirectHandler().redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "https://attacker.example/collect",
    )

    assert redirected is not None
    assert "Authorization" not in dict(redirected.header_items())


def test_provider_parses_tool_calls(monkeypatch) -> None:
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(
        json.dumps({"choices": [{"message": {"content": None, "tool_calls": [
            {"id": "call-1", "type": "function",
             "function": {"name": "list_project_files", "arguments": "{}"}}
        ]}}]}).encode()
    ))
    result = OpenAICompatibleProvider("http://localhost/v1", "test").complete([], [])
    assert result.content == ""
    assert result.tool_calls[0]["function"]["name"] == "list_project_files"


def test_provider_surfaces_http_errors_without_response_body(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise urllib.error.HTTPError(
            "http://localhost", 401, "unauthorized", {},
            __import__("io").BytesIO(b'{"error":"bad key"}'),
        )

    monkeypatch.setattr("urllib.request.urlopen", fail)
    provider = OpenAICompatibleProvider("http://localhost/v1", "test")
    with pytest.raises(ProviderError, match="HTTP 401") as caught:
        provider.complete([], [])
    assert "bad key" not in str(caught.value)


def test_provider_rejects_oversized_response(monkeypatch) -> None:
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda *args, **kwargs: FakeResponse(b" " * (MAX_RESPONSE_BYTES + 1)),
    )
    provider = OpenAICompatibleProvider("http://localhost/v1", "test")
    with pytest.raises(ProviderError, match="5 MiB"):
        provider.complete([], [])


def test_provider_rejects_invalid_tool_call_payload(monkeypatch) -> None:
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda *args, **kwargs: FakeResponse(json.dumps({
            "choices": [{"message": {"content": "", "tool_calls": "not-a-list"}}]
        }).encode()),
    )
    provider = OpenAICompatibleProvider("http://localhost/v1", "test")
    with pytest.raises(ProviderError, match="Invalid"):
        provider.complete([], [])


def test_provider_discovers_models_and_chat_capabilities(monkeypatch) -> None:
    requests = []
    def fake_urlopen(request, timeout):
        requests.append((request.full_url, request.get_method()))
        payload = {"data": [{"id": "local-a"}, {"id": "local-b"}]} if request.full_url.endswith("/models") else {"choices": [{"message": {"content": "ok", "tool_calls": []}}]}
        return FakeResponse(json.dumps(payload).encode())
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("http://localhost:11434/v1", "local-a").discover_capabilities()
    assert result.models is True
    assert result.chat_completions is True
    assert result.model_ids == ("local-a", "local-b")
    assert requests == [("http://localhost:11434/v1/models", "GET"), ("http://localhost:11434/v1/chat/completions", "POST")]


def test_provider_diagnosis_is_bounded_when_models_endpoint_fails(monkeypatch) -> None:
    def fake_urlopen(request, timeout):
        if request.full_url.endswith("/models"):
            raise urllib.error.HTTPError(request.full_url, 404, "missing", {}, None)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "ok", "tool_calls": []}}]}).encode())
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("http://localhost/v1", "test").discover_capabilities()
    assert result.models is False
    assert result.chat_completions is True
    assert any("/models unavailable" in item for item in result.diagnostics)


@pytest.mark.parametrize(("field", "value"), [
    ("content", False), ("content", 0), ("content", []), ("content", {}),
    ("tool_calls", False), ("tool_calls", 0), ("tool_calls", ""), ("tool_calls", {}),
])
def test_provider_rejects_falsey_wrong_field_types(monkeypatch, field, value) -> None:
    calls = []
    message = {"content": "Valid text", "tool_calls": []}
    message[field] = value

    def fake_urlopen(*args, **kwargs):
        calls.append(1)
        return FakeResponse(json.dumps({"choices": [{"message": message}]}).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "test")
    with pytest.raises(ProviderError, match="Invalid Chat Completions response"):
        provider.complete([], [])
    assert calls == [1]


@pytest.mark.parametrize("message", [
    {}, {"content": None, "tool_calls": None}, {"content": "", "tool_calls": []},
])
def test_provider_preserves_missing_null_and_empty_optional_fields(monkeypatch, message) -> None:
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(
        json.dumps({"choices": [{"message": message}]}).encode()
    ))
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "test").complete([], [])
    assert result.content == "" and result.tool_calls == []


@pytest.mark.parametrize("chat_body", [
    {"error": "synthetic-private-response"},
    {"choices": []},
    {"choices": [{"message": {"content": False}}]},
    {"choices": [{"message": {"content": "", "tool_calls": {}}}]},
    {"choices": [{"message": {"content": "synthetic-private-response\ud800"}}]},
    {"choices": [{"finish_reason": "synthetic-private-response\ud800", "message": {"content": "x"}}]},
    {"choices": [{"message": {"content": None, "tool_calls": [{"id": "unexpected"}]}}]},
])
def test_capability_probe_does_not_certify_malformed_or_unrequested_tool_reply(
    monkeypatch, chat_body
) -> None:
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        body = {"data": [{"id": "model"}]} if request.full_url.endswith("/models") else chat_body
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "test").discover_capabilities()
    assert result.models is True and result.chat_completions is False
    assert len(calls) == 2
    assert any("/chat/completions unavailable:" in entry for entry in result.diagnostics)
    assert "synthetic-private-response" not in str(result.diagnostics)
    if "\\ud800" in json.dumps(chat_body):
        assert result.diagnostics[-1] == (
            "/chat/completions unavailable: Bounded chat probe returned invalid UTF-8 text."
        )


@pytest.mark.parametrize("model_data", [
    [{"id": ""}], [{"id": "   "}], [{"id": None}], [{"id": 42}], [{}],
    ["synthetic-private-response"], [None], [{"id": "valid"}, {"id": []}],
    [{"id": " synthetic-private-response"}], [{"id": "synthetic-private-response "}],
    [{"id": "synthetic-private-response\nname"}], [{"id": "synthetic-private-response\x00name"}],
    [{"id": "synthetic-private-response\ud800"}], [{"id": "synthetic-private-response" * 20}],

])
def test_capabilities_reject_malformed_model_list_entries(monkeypatch, model_data) -> None:
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request.get_method())
        body = {"data": model_data} if request.full_url.endswith("/models") else {
            "choices": [{"message": {"content": "ok"}}]
        }
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "test").discover_capabilities()
    assert result.models is False and result.model_ids == ()
    assert result.chat_completions is True
    assert result.diagnostics[0] == "/models returned a malformed model list."
    assert "synthetic-private-response" not in str(result.diagnostics)
    assert calls == ["GET", "POST"]


@pytest.mark.parametrize("count", [0, 2, 105])
def test_capability_model_list_retains_valid_ids_and_existing_bound(monkeypatch, count) -> None:
    ids = [f"local/model-{i}" for i in range(count)]
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request.get_method())
        return FakeResponse(json.dumps({"data": [{"id": item} for item in ids]}).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert result.models is True and result.model_ids == tuple(ids[:100])
    assert result.diagnostics[0] == f"/models returned {count} model id(s)."
    assert result.chat_completions is False
    assert calls == ["GET"]


@pytest.mark.parametrize("status", [401, 429, 503])
def test_http_errors_keep_status_without_remote_reason(monkeypatch, status) -> None:
    import io
    import traceback

    reason = "synthetic-private-reason\nforged diagnostic"
    body = b"synthetic-private-body"

    def fail(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, status, reason, {}, io.BytesIO(body)
        )

    monkeypatch.setattr("urllib.request.urlopen", fail)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "test")
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == f"Provider returned HTTP {status}."
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.diagnostics == (
        f"/models unavailable: Provider returned HTTP {status}.",
        f"/chat/completions unavailable: Provider returned HTTP {status}.",
    )


@pytest.mark.parametrize("reason", ["length", "content_filter"])
def test_incomplete_completion_is_not_returned_as_a_finished_reply(monkeypatch, reason):
    calls = []

    def fake(request, timeout):
        calls.append(json.loads(request.data))
        return FakeResponse(json.dumps({"choices": [{
            "finish_reason": reason,
            "message": {"content": "private partial answer", "tool_calls": [{
                "id": "partial", "type": "function",
                "function": {"name": "write_text_file", "arguments": "{}"},
            }]},
        }]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match="Provider did not complete the reply") as error:
        provider.complete([{"role": "user", "content": "A pixel garden"}], [])
    assert "private partial answer" not in str(error.value)
    assert len(calls) == 1


@pytest.mark.parametrize("text", ["x", "Салом", "花"])
def test_one_token_capability_probe_can_end_at_its_intended_length_limit(monkeypatch, text):
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        if request.full_url.endswith("/models"):
            return FakeResponse(b'{"data":[{"id":"fixture"}]}')
        assert json.loads(request.data)["max_tokens"] == 1
        return FakeResponse(json.dumps({"choices": [
            {"finish_reason": "length", "message": {"content": text}}
        ]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    capabilities = provider.discover_capabilities()
    assert capabilities.models and capabilities.chat_completions
    assert len(calls) == 2


@pytest.mark.parametrize("reason", ["stop", "tool_calls", None])
def test_complete_keeps_existing_compatible_reply_paths(monkeypatch, reason):
    def fake(request, timeout):
        return FakeResponse(json.dumps({"choices": [{
            "finish_reason": reason, "message": {"content": "Ready"},
        }]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete([{"role":"user","content":"A pixel garden"}], []).content == "Ready"


@pytest.mark.parametrize("during_read", [False, True])
def test_malformed_http_transport_returns_bounded_error_without_retries(monkeypatch, during_read):
    import http.client
    import traceback

    calls = []
    failure = (
        http.client.IncompleteRead(b"synthetic-private-body", 100)
        if during_read else http.client.BadStatusLine("synthetic-private-status")
    )

    class BrokenResponse(FakeResponse):
        def read(self, limit=-1):
            raise failure

    def fake(request, timeout):
        calls.append(request.full_url)
        if during_read:
            return BrokenResponse(b"")
        raise failure

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError) as caught:
        provider.complete([{"role": "user", "content": "A pixel garden"}], [])
    expected = "Provider returned an incomplete or malformed HTTP response."
    assert str(caught.value) == expected
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    assert calls == ["https://fixture.invalid/v1/chat/completions"]

    calls.clear()
    capabilities = provider.discover_capabilities()
    assert not capabilities.models and not capabilities.chat_completions
    assert capabilities.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


@pytest.mark.parametrize("payload", [b'{"synthetic-private-json":', b'\xffsynthetic-private-bytes'])
def test_invalid_provider_json_has_fixed_response_diagnostic(monkeypatch, payload):
    import traceback

    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(payload)

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider response was not valid UTF-8 JSON."
    with pytest.raises(ProviderError) as caught:
        provider.complete([{"role": "user", "content": "Pixel garden"}], [])
    assert str(caught.value) == expected
    assert caught.value.__suppress_context__
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_over_nested_response_is_a_bounded_provider_failure(monkeypatch):
    import traceback

    # Decoder limits vary by Python version; simulate the documented runtime
    # failure deterministically without pushing the interpreter's stack.
    body = b'{"synthetic-private-value":[]}'
    def decoder_failure(*args, **kwargs):
        raise RecursionError("synthetic-private-decoder-detail")
    monkeypatch.setattr("pixelforge.provider.json.loads", decoder_failure)
    requested = []

    def fake(request, timeout):
        requested.append(request.full_url)
        return FakeResponse(body)

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider JSON response exceeded the supported nesting depth."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    assert requested == ["https://fixture.invalid/v1/chat/completions"]

    requested.clear()
    capabilities = provider.discover_capabilities()
    assert not capabilities.models and not capabilities.chat_completions
    assert capabilities.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert requested == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_completion_and_discovery_share_the_bounded_json_transport(monkeypatch):
    from unittest.mock import patch

    reads = []
    requests = []

    class RecordedResponse(FakeResponse):
        def read(self, limit=-1):
            reads.append(limit)
            return super().read(limit)

    def fake(request, timeout):
        requests.append((request.full_url, request.get_method(), timeout, request.data))
        if request.full_url.endswith("/models"):
            return RecordedResponse(b'{"data":[{"id":"fixture"}]}')
        return RecordedResponse(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture", timeout_seconds=5)
    with patch.object(provider, "_request_json", wraps=provider._request_json) as transport:
        assert provider.complete([{"role": "user", "content": "Pixel garden"}], []).content == "Ready"
        capability = provider.discover_capabilities()
    assert capability.models and capability.chat_completions
    assert [call.args[0] for call in transport.call_args_list] == [
        "/chat/completions", "/models", "/chat/completions",
    ]
    assert reads == [MAX_RESPONSE_BYTES + 1] * 3
    assert [item[1] for item in requests] == ["POST", "GET", "POST"]
    assert [item[2] for item in requests] == [5] * 3
    assert json.loads(requests[0][3]) == {
        "model": "fixture", "messages": [{"role": "user", "content": "Pixel garden"}],
    }
    assert requests[1][3] is None
    assert json.loads(requests[2][3])["max_tokens"] == 1


@pytest.mark.parametrize("constant", [b"NaN", b"Infinity", b"-Infinity"])
def test_nonstandard_json_constants_do_not_certify_provider(monkeypatch, constant):
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        body = (
            b'{"data":[{"id":"fixture"}],"unused":'
            if request.full_url.endswith("/models")
            else b'{"choices":[{"message":{"content":"Ready"}}],"unused":'
        )
        return FakeResponse(body + constant + b"}")

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider JSON response contained a non-standard numeric constant."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert caught.value.__suppress_context__
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.model_ids == ()
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_json_constant_words_inside_strings_and_standard_numbers_are_valid(monkeypatch):
    def fake(request, timeout):
        if request.full_url.endswith("/models"):
            return FakeResponse(b'{"data":[{"id":"NaN"}],"usage":0}')
        return FakeResponse(
            b'{"choices":[{"message":{"content":"Infinity -Infinity NaN"}}],"usage":2.5}'
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete([], []).content == "Infinity -Infinity NaN"
    capabilities = provider.discover_capabilities()
    assert capabilities.models and capabilities.chat_completions
    assert capabilities.model_ids == ("NaN",)


@pytest.mark.parametrize("chat_body,models_body", [
    (b'{"choices":[{"message":{"content":"first","content":"last"}}]}',
     b'{"data":[{"id":"first","id":"last"}]}'),
    (b'{"choices":[{"message":{"content":"Ready","tool_calls":[],"tool_calls":[]}}]}',
     b'{"data":[],"data":[]}'),
    (b'{"choices":[{"message":{"content":"Ready"}}],"synthetic-private":1,"synthetic-private":2}',
     b'{"data":[],"synthetic-private":1,"synthetic-private":2}'),
])
def test_ambiguous_duplicate_json_fields_do_not_certify_provider(monkeypatch, chat_body, models_body):
    import traceback

    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(models_body if request.full_url.endswith("/models") else chat_body)

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider JSON response contained a duplicate object field."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.model_ids == ()
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_same_json_field_name_in_separate_objects_is_valid(monkeypatch):
    def fake(request, timeout):
        if request.full_url.endswith("/models"):
            return FakeResponse(b'{"data":[{"id":"one"},{"id":"two"}]}')
        return FakeResponse(
            b'{"choices":[{"message":{"content":"Ready"}},{"message":{"content":"Other"}}]}'
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete([], []).content == "Ready"
    capabilities = provider.discover_capabilities()
    assert capabilities.models and capabilities.chat_completions
    assert capabilities.model_ids == ("one", "two")


def test_decoder_value_error_is_a_bounded_response_failure_not_transport(monkeypatch):
    import traceback

    calls = []

    def fail_decoder(*args, **kwargs):
        # Model runtime numeric conversion limits deterministically; no
        # excessive number construction or changes to interpreter settings.
        raise ValueError("synthetic-private-decoder-detail")

    def response(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(b'{"unused":123}')

    monkeypatch.setattr("pixelforge.provider.json.loads", fail_decoder)
    monkeypatch.setattr(urllib.request, "urlopen", response)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider JSON response could not be decoded within supported limits."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert caught.value.__suppress_context__
    assert "synthetic-private-decoder-detail" not in "".join(traceback.format_exception(caught.value))
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.model_ids == ()
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]

    def transport_failure(request, timeout):
        raise ValueError("fixture invalid transport input")

    monkeypatch.setattr(urllib.request, "urlopen", transport_failure)
    with pytest.raises(ProviderError, match=r"^Provider request failed: ValueError\.$"):
        provider.complete([], [])


@pytest.mark.parametrize("number", [b"1e999", b"-1e999"])
def test_json_exponent_overflow_does_not_certify_provider(monkeypatch, number):
    import traceback

    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        prefix = (
            b'{"data":[{"id":"fixture"}],"synthetic-private":[ '
            if request.full_url.endswith("/models")
            else b'{"choices":[{"message":{"content":"Ready"}}],"synthetic-private":[ '
        )
        return FakeResponse(prefix + number + b"]}")

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider JSON response contained a number outside the supported finite range."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert "synthetic-private" not in "".join(traceback.format_exception(caught.value))
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions and not result.model_ids
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_finite_exponents_and_exponent_like_strings_remain_valid(monkeypatch):
    def fake(request, timeout):
        if request.full_url.endswith("/models"):
            return FakeResponse(b'{"data":[{"id":"1e999"}],"number":-1e-7}')
        return FakeResponse(b'{"choices":[{"message":{"content":"1e999"}}],"number":1e100}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete([], []).content == "1e999"
    result = provider.discover_capabilities()
    assert result.models and result.chat_completions and result.model_ids == ("1e999",)


@pytest.mark.parametrize("error_type", [urllib.error.URLError, TimeoutError, OSError, ValueError])
@pytest.mark.parametrize("during_read", [False, True])
def test_native_transport_error_traceback_retains_only_bounded_diagnostic(
    monkeypatch, error_type, during_read,
):
    import traceback

    calls = []
    marker = "synthetic-private-transport-description"

    class BrokenResponse(FakeResponse):
        def read(self, limit=-1):
            raise error_type(marker)

    def fake(request, timeout):
        calls.append((request.full_url, request.get_method()))
        if during_read:
            return BrokenResponse(b"")
        raise error_type(marker)

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider request failed: " + error_type.__name__ + "."
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == expected
    assert caught.value.__suppress_context__
    assert marker not in "".join(traceback.format_exception(caught.value))
    assert calls == [("https://fixture.invalid/v1/chat/completions", "POST")]

    calls.clear()
    result = provider.discover_capabilities()
    assert not result.models and not result.chat_completions
    assert result.model_ids == ()
    assert result.diagnostics == (
        f"/models unavailable: {expected}",
        f"/chat/completions unavailable: {expected}",
    )
    assert calls == [
        ("https://fixture.invalid/v1/models", "GET"),
        ("https://fixture.invalid/v1/chat/completions", "POST"),
    ]


@pytest.mark.parametrize("chat_body", [
    None, [], "synthetic-private-response", 7,
    {"choices": {}}, {"choices": "synthetic-private-response"},
    {"choices": [None]}, {"choices": ["synthetic-private-response"]},
    {"choices": [{"message": {"content": "Ready"}}], "error": "synthetic-private-response"},
    {"choices": [{"message": {"content": "Ready"}}], "error": {"message": "synthetic-private-response"}},
    {"choices": [{"message": {"tool_calls": [{"id": "unrequested"}]}}], "error": False},
    {"choices": [{"message": {"content": "Ready"}}], "error": ""},
])
def test_chat_envelope_requires_noncontradictory_choices(monkeypatch, chat_body):
    import traceback

    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        body = {"data": [{"id": "fixture-model"}]} if request.full_url.endswith("/models") else chat_body
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError) as caught:
        provider.complete([], [])
    assert str(caught.value) == "Invalid Chat Completions response."
    assert "synthetic-private-response" not in "".join(traceback.format_exception(caught.value))
    assert caught.value.__suppress_context__
    assert calls == ["https://fixture.invalid/v1/chat/completions"]
    calls.clear()
    result = provider.discover_capabilities()
    assert result.models and not result.chat_completions
    assert result.diagnostics == (
        "/models returned 1 model id(s).",
        "/chat/completions unavailable: Invalid Chat Completions response.",
    )
    assert calls == [
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]


def test_null_error_field_and_first_valid_choice_remain_compatible(monkeypatch):
    def fake(request, timeout):
        return FakeResponse(json.dumps({"error": None, "choices": [
            {"message": {"content": "Ready"}},
            {"message": {"content": "Other choice"}},
        ]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    reply = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture").complete([], [])
    assert reply.content == "Ready" and reply.tool_calls == []


@pytest.mark.parametrize("error_value", [
    "synthetic-private-response", {"message": "synthetic-private-response"}, [], {}, False, 0, "",
])
def test_models_error_envelope_cannot_certify_available_models(monkeypatch, error_value):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request.full_url, request.get_method()))
        assert not request.has_header("Authorization")
        body = (
            {"data": [{"id": "synthetic-private-model"}], "error": error_value}
            if request.full_url.endswith("/models")
            else {"choices": [{"message": {"content": "Ready"}}]}
        )
        return FakeResponse(json.dumps(body).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture").discover_capabilities()
    assert not result.models and result.model_ids == ()
    assert result.chat_completions
    assert result.diagnostics == (
        "/models returned an error envelope.",
        "/chat/completions accepted a bounded probe.",
    )
    assert "synthetic-private" not in repr(result)
    assert requests == [
        ("https://fixture.invalid/v1/models", "GET"),
        ("https://fixture.invalid/v1/chat/completions", "POST"),
    ]


def test_models_null_error_remains_compatible(monkeypatch):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request.full_url)
        return FakeResponse(json.dumps({
            "data": [{"id": "fixture-model"}], "error": None,
        }).encode("utf-8"))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert result.models and result.model_ids == ("fixture-model",)
    assert not result.chat_completions
    assert requests == ["https://fixture.invalid/v1/models"]


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -float("inf"), {"fixture": object()},
                                     {("synthetic-private-field",): "value"}])
def test_non_json_request_payload_is_rejected_before_transport(monkeypatch, invalid):
    import traceback

    def unexpected(*_args, **_kwargs):
        pytest.fail("invalid caller payload must not reach transport")

    monkeypatch.setattr("urllib.request.urlopen", unexpected)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match=r"^Provider request payload is not supported JSON\.$") as error:
        provider.complete([{"role": "user", "content": invalid}], [])
    assert error.value.__suppress_context__
    display = "".join(traceback.format_exception(type(error.value), error.value, error.value.__traceback__))
    assert "synthetic-private-field" not in display


def test_circular_request_payload_is_rejected_without_transport(monkeypatch):
    def unexpected(*_args, **_kwargs):
        pytest.fail("circular caller payload must not reach transport")

    monkeypatch.setattr("urllib.request.urlopen", unexpected)
    circular = []
    circular.append(circular)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match=r"^Provider request payload is not supported JSON\.$"):
        provider.complete([{"role": "user", "content": circular}], [])


def test_finite_request_payload_remains_exact(monkeypatch):
    requests = []
    messages = [{"role": "user", "content": "Боғ 🌱", "fixture": [1.25, 0, None, True]}]

    def fake_urlopen(request, timeout):
        requests.append(json.loads(request.data))
        return FakeResponse(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    reply = provider.complete(messages, [])
    assert reply.content == "Ready"
    assert requests == [{"model": "fixture", "messages": messages}]


@pytest.mark.parametrize("base_url", [
    None, 123, "synthetic-private-endpoint", "https://[invalid",
    "https://fixture.invalid/v1?", "https://fixture.invalid/v1#",
    "https://fixture.invalid/space here", "https://fixture.invalid/a%XX",
    "https://fixture.invalid/боғ", "https://fixture.invalid/a[bad]",
    "https://fixture.invalid/v1\\bad", "https://fixture.invalid:99999/v1",
])
def test_invalid_endpoint_matches_setup_before_any_transport(monkeypatch, base_url):
    import traceback

    from pixelforge.config import Settings, model_endpoint_error

    def forbidden(*_args, **_kwargs):
        pytest.fail("Malformed endpoint must not construct or send a request")

    monkeypatch.setattr("urllib.request.Request", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    expected = model_endpoint_error(base_url)
    assert expected
    with pytest.raises(ValueError) as setup:
        Settings(base_url=base_url, model="fixture").validate_for_model_use()
    assert str(setup.value) == expected
    for model in ("fixture", ""):
        provider = OpenAICompatibleProvider(base_url, model)
        with pytest.raises(ProviderError) as discovery:
            provider.discover_capabilities()
        assert str(discovery.value) == expected
        if model:
            with pytest.raises(ProviderError) as error:
                provider.complete([], [])
            assert str(error.value) == expected
            assert error.value.__suppress_context__
            if isinstance(base_url, str):
                assert base_url not in "".join(traceback.format_exception(error.value))
    with pytest.raises(ValueError) as keyed:
        OpenAICompatibleProvider(base_url, "fixture", "synthetic-key")
    assert str(keyed.value) == expected


def test_request_construction_native_error_is_not_exposed(monkeypatch):
    import traceback

    def malformed(*_args, **_kwargs):
        raise TypeError("synthetic-private-native-detail")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Malformed request must not reach urlopen")

    monkeypatch.setattr("urllib.request.Request", malformed)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match="Check the endpoint configuration") as error:
        provider.complete([], [])
    assert "synthetic-private-native-detail" not in "".join(traceback.format_exception(error.value))

def test_discoverable_unicode_ids_are_selectable_without_rewriting(monkeypatch):
    from pixelforge.config import Settings

    ids = ["боғ", "庭園/local", "نموذج محلي", "a" * 200]
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(
            json.dumps({"data": [{"id": name} for name in ids]}).encode()
        )
    )
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert result.models is True and result.model_ids == tuple(ids)
    assert result.chat_completions is False
    for name in result.model_ids:
        settings = Settings(base_url="https://fixture.invalid/v1", model=name)
        settings.validate_for_model_use()
        assert settings.model == name


@pytest.mark.parametrize("count", [3, 103])
def test_diagnose_model_list_uses_exact_distinct_ids_before_display_cap(
    monkeypatch, capsys, count
):
    import sys

    from pixelforge.cli import main

    ids = ["Garden", "garden", "боғ"] + [f"fixture/model-{i}" for i in range(count - 3)]
    listed = [ids[0]] * 110 + ids[1:] + [ids[-1], ids[0]]
    calls = []

    def mock(request, timeout):
        calls.append((request.get_method(), request.full_url))
        assert request.data is None
        return FakeResponse(json.dumps({"data": [{"id": item} for item in listed]}).encode())

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "diagnose"])
    monkeypatch.setattr(urllib.request, "urlopen", mock)
    main()
    captured = capsys.readouterr()
    assert not captured.err
    report = json.loads(captured.out)
    expected = [
        f"/models returned {len(listed)} model id(s).",
        f"/models contained {count} distinct model id(s); repeated ids omitted.",
    ]
    if count > 100:
        expected.append("Model list display limited to the first 100 distinct ids.")
    expected.append("Chat probe skipped because no model name is configured.")
    assert report == {
        "endpoint": "https://fixture.invalid/v1", "models": True,
        "chat_completions": False, "model_ids": ids[:100], "diagnostics": expected,
    }
    assert calls == [("GET", "https://fixture.invalid/v1/models")]


def test_malformed_entry_after_duplicate_display_cap_is_still_rejected(monkeypatch):
    ids = [{"id": f"fixture/model-{i}"} for i in range(110)]
    ids += [{"id": "fixture/model-0"}, {"id": " private"}]
    monkeypatch.setattr(urllib.request, "urlopen", lambda *args, **kwargs:
                        FakeResponse(json.dumps({"data": ids}).encode()))
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert not result.models and result.model_ids == ()
    assert result.diagnostics[0] == "/models returned a malformed model list."


@pytest.mark.parametrize("model", [" synthetic-private", "synthetic-private ",
                                  "synthetic\x00private", "x" * 201, " ", None, 12, "\ud800"])
def test_direct_provider_rejects_invalid_explicit_names_before_any_transport(monkeypatch, model):
    from pixelforge.config import model_name_error

    def forbidden(*args, **kwargs):
        pytest.fail("Malformed model selection must not construct or send a provider request")

    monkeypatch.setattr(urllib.request, "Request", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", model)
    with pytest.raises(ProviderError) as discovery:
        provider.discover_capabilities()
    assert str(discovery.value) == model_name_error(model)
    with pytest.raises(ProviderError) as completion:
        provider.complete([], [])
    assert str(completion.value) == (
        "A model name is required." if model == " " else model_name_error(model)
    )
    assert "synthetic-private" not in str(discovery.value) + str(completion.value)


def test_direct_provider_empty_name_only_permits_listing(monkeypatch):
    calls = []

    def mock(request, timeout):
        calls.append(request.get_method())
        return FakeResponse(b'{"data":[{"id":"fixture-model"}]}')

    monkeypatch.setattr(urllib.request, "urlopen", mock)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "")
    with pytest.raises(ProviderError, match="A model name is required"):
        provider.complete([], [])
    assert calls == []
    result = provider.discover_capabilities()
    assert result.models and result.model_ids == ("fixture-model",)
    assert not result.chat_completions and calls == ["GET"]


@pytest.mark.parametrize("timeout", [False, True, None, "synthetic-private", 0, 0.999,
                                    600.001, float("nan"), float("inf"), -float("inf"),
                                    10 ** 500])
def test_direct_provider_timeout_matches_local_setup_without_transport(monkeypatch, timeout):
    from pixelforge.config import Settings, model_timeout_error

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid timeout must not construct or send a request")

    monkeypatch.setattr(urllib.request, "Request", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    expected = model_timeout_error(timeout)
    assert expected == "PIXELFORGE_TIMEOUT must be between 1 and 600 seconds."
    with pytest.raises(ValueError) as settings:
        Settings(model="fixture", timeout_seconds=timeout).validate_for_model_use()
    assert str(settings.value) == expected
    for model in ("fixture", ""):
        provider = OpenAICompatibleProvider("https://fixture.invalid/v1", model,
                                            timeout_seconds=timeout)
        with pytest.raises(ProviderError) as discovery:
            provider.discover_capabilities()
        assert str(discovery.value) == expected
        if model:
            with pytest.raises(ProviderError) as completion:
                provider.complete([], [])
            assert str(completion.value) == expected
        assert "synthetic-private" not in str(discovery.value)


@pytest.mark.parametrize("timeout", [1, 1.5, 600.0])
def test_valid_direct_provider_timeout_is_not_rounded_or_rewritten(monkeypatch, timeout):
    calls = []

    def mock(request, timeout):
        calls.append(timeout)
        if request.get_method() == "GET":
            return FakeResponse(b'{"data":[{"id":"fixture"}]}')
        return FakeResponse(b'{"choices":[{"message":{"content":"fixture reply"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", mock)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture",
                                        timeout_seconds=timeout)
    assert provider.discover_capabilities().chat_completions
    assert provider.complete([], []).content == "fixture reply"
    assert calls == [timeout, timeout, timeout]


def test_completion_rejects_invalid_unicode_finish_metadata(monkeypatch):
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(json.dumps({"choices": [{
            "finish_reason": "private-fixture\ud800",
            "message": {"content": "private partial answer"},
        }]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match="finish metadata is not valid UTF-8") as failure:
        provider.complete([], [])
    assert "private" not in str(failure.value)
    assert len(calls) == 1


@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
@pytest.mark.parametrize("with_call", [False, True])
def test_direct_completion_rejects_invalid_reply_content(monkeypatch, codepoint, with_call):
    calls = []
    message = {"content": "private-fixture" + chr(codepoint)}
    if with_call:
        message["tool_calls"] = [{"id": "fixture", "type": "function",
                                  "function": {"name": "list_project_files", "arguments": "{}"}}]

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(json.dumps({"choices": [{"message": message}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match="Provider reply content is not valid UTF-8 text") as failure:
        provider.complete([], [])
    assert str(failure.value) == "Provider reply content is not valid UTF-8 text."
    assert failure.value.__suppress_context__
    assert len(calls) == 1


def test_direct_completion_preserves_valid_multilingual_surrogate_pair(monkeypatch):
    content = "Нақшаи боғ 日本語 🌳"
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": content}}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete([], []).content == content
    assert len(calls) == 1


@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
@pytest.mark.parametrize("field", ["content", "nested_key", "tool_description"])
def test_direct_provider_rejects_invalid_request_unicode_before_transport(monkeypatch, codepoint, field):
    def unexpected(*_args, **_kwargs):
        pytest.fail("malformed caller text must not reach transport")

    monkeypatch.setattr(urllib.request, "urlopen", unexpected)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    invalid = "private-fixture" + chr(codepoint)
    messages = [{"role": "user", "content": "ordinary request"}]
    tools = [{"type": "function", "function": {"name": "fixture", "description": "ordinary tool"}}]
    if field == "content":
        messages[0]["content"] = invalid
    elif field == "nested_key":
        messages[0]["fixture"] = {invalid: "ordinary value"}
    else:
        tools[0]["function"]["description"] = invalid
    with pytest.raises(ProviderError, match=r"^Provider request payload is not valid UTF-8 text\.$") as failure:
        provider.complete(messages, tools)
    assert "private" not in str(failure.value)
    assert failure.value.__suppress_context__


def test_direct_provider_utf8_wire_retains_multilingual_messages_and_tools(monkeypatch):
    requests = []
    messages = [{"role": "user", "content": "Боғ 日本語 🌳"}]
    tools = [{"type": "function", "function": {"name": "fixture", "description": "Маълумот"}}]

    def fake(request, timeout):
        requests.append(request.data)
        return FakeResponse(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete(messages, tools).content == "Ready"
    assert len(requests) == 1
    assert json.loads(requests[0].decode("utf-8")) == {
        "model": "fixture", "messages": messages, "tools": tools, "tool_choice": "auto",
    }
    assert "Боғ 日本語 🌳".encode() in requests[0]


@pytest.mark.parametrize("field", ["id", "type", "name", "arguments", "extension_key", "extension_value"])
@pytest.mark.parametrize("codepoint", [0xD800, 0xDFFF])
def test_direct_completion_rejects_invalid_unicode_anywhere_in_tool_batch(monkeypatch, field, codepoint):
    invalid = "private-fixture" + chr(codepoint)
    first = {"id": "valid", "type": "function", "function": {
        "name": "list_project_files", "arguments": "{}",
    }}
    second = {"id": "second", "type": "function", "function": {
        "name": "read_text_file", "arguments": "{}",
    }}
    if field in ("id", "type"):
        second[field] = invalid
    elif field in ("name", "arguments"):
        second["function"][field] = invalid
    elif field == "extension_key":
        second["metadata"] = {invalid: True}
    else:
        second["metadata"] = {"nested": [invalid]}
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(json.dumps({"choices": [{"message": {
            "content": "", "tool_calls": [first, second],
        }}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match="tool calls contain invalid UTF-8 text") as failure:
        provider.complete([], [])
    assert str(failure.value) == "Provider reply tool calls contain invalid UTF-8 text."
    assert failure.value.__suppress_context__
    assert len(calls) == 1


def test_direct_completion_preserves_valid_multilingual_tool_batch(monkeypatch):
    batch = [{"id": "боғ", "type": "function", "function": {
        "name": "read_text_file", "arguments": '{"path":"боғ 日本語 🌳.txt"}',
    }, "metadata": {"日本語": ["🌳"]}}]
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        return FakeResponse(json.dumps({"choices": [{"message": {
            "content": "Нақша", "tool_calls": batch,
        }}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    reply = provider.complete([], [])
    assert reply.content == "Нақша"
    assert reply.tool_calls == batch
    assert len(calls) == 1


@pytest.mark.parametrize("invalid", [
    {1: "fixture"}, {1: "fixture", "1": "synthetic-private-field"},
    {None: "fixture", "null": "synthetic-private-field"},
    {True: "fixture", "true": "synthetic-private-field"},
    {2.5: "fixture", "2.5": "synthetic-private-field"},
    {"nested": [{0: "fixture"}]},
])
@pytest.mark.parametrize("location", ["message", "tool"])
def test_request_rejects_non_text_keys_before_transport(monkeypatch, invalid, location):
    import traceback

    def forbidden(*_args, **_kwargs):
        pytest.fail("Ambiguous caller object must not reach transport")

    monkeypatch.setattr(urllib.request, "Request", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    messages = [{"role": "user", "content": "A pixel garden"}]
    tools = [{"type": "function", "function": {"name": "fixture"}}]
    if location == "message":
        messages[0]["metadata"] = invalid
    else:
        tools[0]["function"]["parameters"] = {"type": "object", "properties": invalid}
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError, match=r"^Provider request payload is not supported JSON\.$") as error:
        provider.complete(messages, tools)
    assert error.value.__suppress_context__
    display = "".join(traceback.format_exception(error.value))
    assert "synthetic-private-field" not in display


def test_request_preserves_numeric_looking_and_multilingual_string_keys(monkeypatch):
    calls = []
    fields = {"1": "Боғ", "null": "🌱", "true": {"日本語": ["value", 2]}}
    messages = [{"role": "user", "content": "A pixel garden", "metadata": fields}]
    tools = [{"type": "function", "function": {"name": "fixture",
                                              "parameters": {"type": "object", "properties": fields}}}]

    def fake(request, timeout):
        calls.append(json.loads(request.data))
        return FakeResponse(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    assert provider.complete(messages, tools).content == "Ready"
    assert calls == [{"model": "fixture", "messages": messages, "tools": tools, "tool_choice": "auto"}]


@pytest.mark.parametrize("invalid", [None, False, True, 0, "", "private-fixture", {}, (),
                                      ({"role": "user"},), [None], ["private-fixture"], [1], [False],
                                      [{"role": "user"}, []]])
@pytest.mark.parametrize("field", ["messages", "tools"])
def test_direct_completion_container_validation_before_transport(monkeypatch, invalid, field):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Malformed completion container must not construct or send a request")

    monkeypatch.setattr(urllib.request, "Request", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    messages = [{"role": "user", "content": "Garden"}]
    tools = []
    if field == "messages":
        messages = invalid
    else:
        tools = invalid
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError) as error:
        provider.complete(messages, tools)
    assert str(error.value) == f"Provider {field} must be a list of objects."
    assert "private-fixture" not in str(error.value)


def test_direct_completion_valid_container_keeps_payload_and_optional_tool_omission(monkeypatch):
    calls = []
    messages = [{"role": "user", "content": "Боғ", "metadata": {"future": [1, True]}}]
    tools = [{"type": "function", "function": {"name": "fixture"}}]

    def fake(request, timeout):
        calls.append(json.loads(request.data))
        return FakeResponse(b'{"choices":[{"message":{"content":"Ready"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    for valid_messages, valid_tools in [([], []), (messages, []), (messages, tools)]:
        assert provider.complete(valid_messages, valid_tools).content == "Ready"
    assert calls == [
        {"model": "fixture", "messages": []},
        {"model": "fixture", "messages": messages},
        {"model": "fixture", "messages": messages, "tools": tools, "tool_choice": "auto"},
    ]


@pytest.mark.parametrize("status,expected", [
    (401, "Provider returned HTTP 401."),
    (429, "Provider returned HTTP 429."),
    (503, "Provider returned HTTP 503."),
    ("synthetic-private-code", "Provider returned an invalid HTTP error status."),
    (None, "Provider returned an invalid HTTP error status."),
    (True, "Provider returned an invalid HTTP error status."),
    (999, "Provider returned an invalid HTTP error status."),
])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_http_error_closes_response_without_reading_or_exposing_native_details(
    monkeypatch, status, expected, cleanup_fails,
):
    import io
    import traceback
    from unittest.mock import Mock

    stream = io.BytesIO(b"synthetic-private-body")
    error = urllib.error.HTTPError(
        "https://fixture.invalid/v1", status, "synthetic-private-reason", {}, stream,
    )
    error.close = (Mock(side_effect=OSError("synthetic-private-cleanup"))
                   if cleanup_fails else Mock(wraps=error.close))
    error.read = Mock()
    fetch = Mock(side_effect=error)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    with pytest.raises(ProviderError) as caught:
        provider.complete([{"role": "user", "content": "Garden"}], [])
    assert str(caught.value) == expected
    assert "synthetic-private-" not in "".join(traceback.format_exception(caught.value))
    error.close.assert_called_once_with()
    error.read.assert_not_called()
    assert fetch.call_count == 1
    if cleanup_fails:
        assert stream.tell() == 0
        stream.close()
    else:
        assert stream.closed


@pytest.mark.parametrize("framing", ["exact", "connection-close", "truncated", "oversized"])
def test_real_http_response_bounded_read_checks_declared_length(monkeypatch, framing):
    import http.client
    import io
    import traceback

    requests = []
    responses = []

    class OfflineSocket:
        def __init__(self, wire):
            self.wire = wire

        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(self.wire)

    def fake(request, timeout):
        requests.append(request.full_url)
        payload = (
            b'{"data":[{"id":"fixture"}]}'
            if request.full_url.endswith("/models") else
            b'{"choices":[{"message":{"content":"synthetic-private-body"}}]}'
        )
        if framing == "oversized":
            payload += b" " * MAX_RESPONSE_BYTES
        header = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
        if framing != "connection-close":
            declared = len(payload) + (19 if framing == "truncated" else 0)
            header += b"Content-Length: " + str(declared).encode("ascii") + b"\r\n"
        response = http.client.HTTPResponse(OfflineSocket(header + b"\r\n" + payload))
        response.begin()
        responses.append(response)
        return response

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if framing in {"truncated", "oversized"}:
        expected = (
            "Provider returned an incomplete or malformed HTTP response."
            if framing == "truncated" else
            "Provider response exceeded the 5 MiB safety limit."
        )
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden puzzle"}], [])
        assert str(caught.value) == expected
        assert "synthetic-private-body" not in "".join(traceback.format_exception(caught.value))
        capabilities = provider.discover_capabilities()
        assert not capabilities.models and not capabilities.chat_completions
        assert capabilities.diagnostics == (
            f"/models unavailable: {expected}",
            f"/chat/completions unavailable: {expected}",
        )
    else:
        assert provider.complete([{"role": "user", "content": "Garden puzzle"}], []).content == (
            "synthetic-private-body"
        )
        capabilities = provider.discover_capabilities()
        assert capabilities.models and capabilities.chat_completions
        assert capabilities.model_ids == ("fixture",)
    assert requests == [
        "https://fixture.invalid/v1/chat/completions",
        "https://fixture.invalid/v1/models",
        "https://fixture.invalid/v1/chat/completions",
    ]
    assert all(response.isclosed() for response in responses)


@pytest.mark.parametrize("status", [200, 201, 206])
def test_partial_http_success_does_not_certify_provider_reply(monkeypatch, status):
    import http.client
    import io
    import traceback
    from unittest.mock import Mock

    responses = []

    class OfflineSocket:
        def __init__(self, wire):
            self.wire = wire

        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(self.wire)

    def fake(request, timeout):
        payload = (
            b'{"data":[{"id":"fixture"}]}'
            if request.full_url.endswith("/models") else
            b'{"choices":[{"message":{"content":"synthetic-private-body"}}]}'
        )
        header = (
            f"HTTP/1.1 {status} Fixture\r\nConnection: close\r\n"
            f"Content-Length: {len(payload)}\r\n"
        )
        if status == 206:
            header += f"Content-Range: bytes 0-{len(payload)-1}/{len(payload)+20}\r\n"
        response = http.client.HTTPResponse(OfflineSocket(header.encode() + b"\r\n" + payload))
        response.begin()
        response.read = Mock(wraps=response.read)
        responses.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if status == 206:
        expected = "Provider returned an incomplete or malformed HTTP response."
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == expected
        assert "synthetic-private-body" not in "".join(traceback.format_exception(caught.value))
        cap = provider.discover_capabilities()
        assert not cap.models and not cap.chat_completions
        assert cap.diagnostics == (
            f"/models unavailable: {expected}",
            f"/chat/completions unavailable: {expected}",
        )
        for response in responses:
            response.read.assert_not_called()
    else:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "synthetic-private-body"
        cap = provider.discover_capabilities()
        assert cap.models and cap.chat_completions and cap.model_ids == ("fixture",)
        for response in responses:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    assert fetch.call_count == 3
    assert all(response.isclosed() for response in responses)


@pytest.mark.parametrize("framing", ["single", "duplicate-equal", "combined-equal", "conflict", "negative", "nondecimal",
                                     "combined-short", "combined-long", "chunked-with-length"])
def test_explicit_http_length_is_unambiguous_before_accepting_json(monkeypatch, framing):
    import http.client
    import io
    import traceback
    from unittest.mock import Mock

    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    size = len(body)
    headers = {
        "single": [str(size)],
        "duplicate-equal": [str(size), str(size)],
        "combined-equal": [f"{size}, {size}"],
        "conflict": [str(size), str(size + 1)],
        "negative": ["-1"],
        "nondecimal": ["synthetic-private-length"],
        "combined-short": [f"{size+1}, {size+1}"],
        "combined-long": [f"{size-1}, {size-1}"],
        "chunked-with-length": [str(size)],
    }[framing]
    wire = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
    for value in headers:
        wire += b"Content-Length: " + value.encode() + b"\r\n"
    if framing == "chunked-with-length":
        wire += b"Transfer-Encoding: chunked\r\n\r\n" + f"{size:x}\r\n".encode() + body + b"\r\n0\r\n\r\n"
    else:
        wire += b"\r\n" + body

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if framing in {"single", "duplicate-equal", "combined-equal"}:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider returned an incomplete or malformed HTTP response."
        assert "synthetic-private-length" not in "".join(traceback.format_exception(caught.value))
    fetch.assert_called_once()
    assert response.isclosed()


@pytest.mark.parametrize("encoding,valid", [
    ([], True), (["chunked"], True), (["CHUNKED"], True),
    (["gzip"], False), (["identity"], False), (["gzip, chunked"], False),
    (["chunked, gzip"], False), (["chunked", "chunked"], False),
    (["chunked", "gzip"], False), ([""], False), (["synthetic-private-coding"], False),
])
def test_transfer_coding_is_supported_before_accepting_provider_json(monkeypatch, encoding, valid):
    import http.client
    import io
    import traceback
    from unittest.mock import Mock

    body = b'{"choices":[{"message":{"content":"fixture-ready"}}]}'
    wire = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
    for value in encoding:
        wire += b"Transfer-Encoding: " + value.encode() + b"\r\n"
    wire += b"\r\n"
    # Supply correct chunk framing when urllib recognizes the first header.
    # For an unsupported coding, a readable JSON body must not imply success.
    if encoding and encoding[0].lower() == "chunked":
        wire += f"{len(body):x}\r\n".encode() + body + b"\r\n0\r\n\r\n"
    else:
        wire += body

    class OfflineSocket:
        def makefile(self, *_args, **_kwargs):
            return io.BytesIO(wire)

    response = http.client.HTTPResponse(OfflineSocket())
    response.begin()
    response.read = Mock(wraps=response.read)
    fetch = Mock(return_value=response)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if valid:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    else:
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(caught.value) == "Provider returned an incomplete or malformed HTTP response."
        assert "synthetic-private-coding" not in "".join(traceback.format_exception(caught.value))
        response.read.assert_not_called()
    fetch.assert_called_once()
    assert response.isclosed()


@pytest.mark.parametrize("status", [101, 199, 200, 201, 204, 205, 206, 301, 401, 429, 503, 599,
                                    600, True, "200", "private-marker", None])
def test_explicit_returned_http_status_cannot_certify_failed_response(monkeypatch, status):
    from unittest.mock import Mock

    requests = []

    def fake(request, timeout):
        payload = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models") else
                   b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        response = FakeResponse(payload)
        response.status = status
        response.read = Mock(wraps=response.read)
        requests.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if status in (200, 201):
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
        caps = provider.discover_capabilities()
        assert caps.models and caps.chat_completions
        for response in requests:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    else:
        expected = ("Provider returned an incomplete or malformed HTTP response."
                    if type(status) is not int or not 100 <= status <= 599 or status in (204, 205, 206)
                    else f"Provider returned HTTP {status}.")
        with pytest.raises(ProviderError) as error:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(error.value) == expected
        caps = provider.discover_capabilities()
        assert not caps.models and not caps.chat_completions
        assert caps.diagnostics == (f"/models unavailable: {expected}", f"/chat/completions unavailable: {expected}")
        for response in requests:
            response.read.assert_not_called()
    assert fetch.call_count == 3


@pytest.mark.parametrize("malformed", [None, "", "private synthetic reply", 1, True, {}, [], bytearray(b"{}")])
def test_provider_nonbytes_body_fails_with_fixed_diagnostic(monkeypatch, malformed):
    from unittest.mock import Mock

    requests = []

    def fake(request, timeout):
        response = FakeResponse(b"")
        response.status = 200
        response.read = Mock(return_value=malformed)
        requests.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    expected = "Provider response was not valid UTF-8 JSON."
    with pytest.raises(ProviderError) as caught:
        provider.complete([{"role": "user", "content": "Garden"}], [])
    assert str(caught.value) == expected
    capabilities = provider.discover_capabilities()
    assert not capabilities.models and not capabilities.chat_completions
    assert capabilities.diagnostics == (
        f"/models unavailable: {expected}", f"/chat/completions unavailable: {expected}",
    )
    for response in requests:
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
    assert fetch.call_count == 3


@pytest.mark.parametrize("coding,valid", [
    ([], True), (["identity"], True), (["IDENTITY"], True),
    (["gzip"], False), (["br"], False), (["deflate"], False),
    (["identity, gzip"], False), (["identity", "identity"], False),
    ([""], False), (["private-coding"], False),
])
def test_explicit_unsupported_content_coding_cannot_certify_json(monkeypatch, coding, valid):
    import http.client
    import io
    from unittest.mock import Mock

    responses = []

    def fake(request, timeout):
        body = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
                else b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        wire = b"HTTP/1.1 200 OK\r\nConnection: close\r\n"
        wire += f"Content-Length: {len(body)}\r\n".encode()
        for value in coding:
            wire += b"Content-Encoding: " + value.encode() + b"\r\n"

        class OfflineSocket:
            def makefile(self, *_args, **_kwargs):
                return io.BytesIO(wire + b"\r\n" + body)

        response = http.client.HTTPResponse(OfflineSocket())
        response.begin()
        response.read = Mock(wraps=response.read)
        responses.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if valid:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises(ProviderError) as exc:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(exc.value) == "Provider returned an incomplete or malformed HTTP response."
    capabilities = provider.discover_capabilities()
    assert (capabilities.models, capabilities.chat_completions) == (valid, valid)
    for response in responses:
        if valid:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
        else:
            response.read.assert_not_called()
        assert response.isclosed()
    assert fetch.call_count == 3


@pytest.mark.parametrize("declared,valid", [
    (str(MAX_RESPONSE_BYTES), True),
    (str(MAX_RESPONSE_BYTES + 1), False),
    ("0" * 30 + str(MAX_RESPONSE_BYTES + 1), False),
    ("9" * 40, False),
])
def test_oversized_declared_http_length_stops_before_body_read(monkeypatch, declared, valid):
    import http.client
    import io
    from unittest.mock import Mock

    responses = []

    def fake(request, timeout):
        body = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
                else b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        if valid:
            body += b" " * (MAX_RESPONSE_BYTES - len(body))
        wire = (b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "
                + declared.encode("ascii") + b"\r\n\r\n" + body)

        class OfflineSocket:
            def makefile(self, *_args, **_kwargs):
                return io.BytesIO(wire)

        response = http.client.HTTPResponse(OfflineSocket())
        response.begin()
        response.read = Mock(wraps=response.read)
        responses.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if valid:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises(ProviderError, match="5 MiB safety limit"):
            provider.complete([{"role": "user", "content": "Garden"}], [])
    caps = provider.discover_capabilities()
    assert (caps.models, caps.chat_completions) == (valid, valid)
    if not valid:
        assert all("5 MiB safety limit" in diagnostic for diagnostic in caps.diagnostics)
    for response in responses:
        if valid:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
        else:
            response.read.assert_not_called()
        assert response.isclosed()
    assert fetch.call_count == 3


@pytest.mark.parametrize("ranges,valid", [
    ([], True),
    (["bytes 0-10/200"], False),
    (["bytes 0-52/53"], False),
    (["bytes */200"], False),
    ([""], False),
    (["synthetic-private-range"], False),
    (["bytes 0-10/200", "bytes 0-10/200"], False),
])
def test_content_range_metadata_cannot_certify_full_json_under_200(monkeypatch, ranges, valid):
    import http.client
    import io
    from unittest.mock import Mock

    responses = []

    def fake(request, timeout):
        body = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
                else b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        wire = f"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {len(body)}\r\n".encode()
        for value in ranges:
            wire += b"Content-Range: " + value.encode("ascii") + b"\r\n"

        class OfflineSocket:
            def makefile(self, *_args, **_kwargs):
                return io.BytesIO(wire + b"\r\n" + body)

        response = http.client.HTTPResponse(OfflineSocket())
        response.begin()
        response.read = Mock(wraps=response.read)
        responses.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if valid:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises(ProviderError) as exc:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(exc.value) == "Provider returned an incomplete or malformed HTTP response."
    capabilities = provider.discover_capabilities()
    assert (capabilities.models, capabilities.chat_completions) == (valid, valid)
    for response in responses:
        if valid:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
        else:
            response.read.assert_not_called()
        assert response.isclosed()
    assert "synthetic-private-range" not in str(capabilities.diagnostics)
    assert fetch.call_count == 3


@pytest.mark.parametrize("media,valid", [
    ([], True),
    (["application/json"], True),
    (["application/json; charset=utf-8"], True),
    (["text/plain"], True),
    (["text/event-stream"], False),
    (["Text/Event-Stream; charset=utf-8"], False),
    (["multipart/byteranges; boundary=synthetic-private-media"], False),
    (["application/json", "text/event-stream"], False),
    (["text/event-stream", "application/json"], False),
])
def test_explicit_streaming_or_multipart_metadata_cannot_certify_full_json(monkeypatch, media, valid):
    import http.client
    import io
    from unittest.mock import Mock

    responses = []

    def fake(request, timeout):
        body = (b'{"data":[{"id":"fixture"}]}' if request.full_url.endswith("/models")
                else b'{"choices":[{"message":{"content":"fixture-ready"}}]}')
        wire = f"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: {len(body)}\r\n".encode()
        for value in media:
            wire += b"Content-Type: " + value.encode("ascii") + b"\r\n"

        class OfflineSocket:
            def makefile(self, *_args, **_kwargs):
                return io.BytesIO(wire + b"\r\n" + body)

        response = http.client.HTTPResponse(OfflineSocket())
        response.begin()
        response.read = Mock(wraps=response.read)
        responses.append(response)
        return response

    fetch = Mock(side_effect=fake)
    monkeypatch.setattr(urllib.request, "urlopen", fetch)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    if valid:
        assert provider.complete([{"role": "user", "content": "Garden"}], []).content == "fixture-ready"
    else:
        with pytest.raises(ProviderError) as exc:
            provider.complete([{"role": "user", "content": "Garden"}], [])
        assert str(exc.value) == "Provider returned an incomplete or malformed HTTP response."
    capabilities = provider.discover_capabilities()
    assert (capabilities.models, capabilities.chat_completions) == (valid, valid)
    for response in responses:
        if valid:
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
        else:
            response.read.assert_not_called()
        assert response.isclosed()
    assert "synthetic-private-media" not in str(capabilities.diagnostics)
    assert fetch.call_count == 3
