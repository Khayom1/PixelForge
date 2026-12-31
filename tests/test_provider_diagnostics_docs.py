"""Check the documented capability result against mock-only provider data."""
import io
import json
import re
from pathlib import Path

from pixelforge.provider import OpenAICompatibleProvider

ROOT = Path(__file__).resolve().parents[1]


def test_diagnostic_example_matches_mock_provider_and_no_chat_probe(monkeypatch):
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    example = json.loads(re.search(r"```json\n([\s\S]+?)\n```", doc).group(1))
    calls = []

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, request.get_method()))
        return io.BytesIO(b'{"data":[{"id":"local-example"}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
    assert {
        "endpoint": result.endpoint,
        "models": result.models,
        "chat_completions": result.chat_completions,
        "model_ids": list(result.model_ids),
        "diagnostics": list(result.diagnostics),
    } == example
    assert calls == [("https://fixture.invalid/v1/models", "GET")]


def test_document_preserves_scope_and_separates_offline_from_provider_requests():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/PROVIDER_DIAGNOSTICS.md" in readme
    assert "may incur charges" in doc
    assert "100 recorded IDs" in doc
    assert "Older revisions may accept a list with invalid entries" in doc
    assert "No tool calls are executed" in doc
    assert "`plan --preview`" in doc and "without contacting the provider" in doc
    assert "Neither\nsuccessful check proves" in doc


def test_setup_recovery_examples_remain_offline(monkeypatch, capsys):
    import sys

    import pytest

    from pixelforge import cli

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    section = doc.split("## Recover from invalid local settings without a request")[1]
    section = section.split("## Read the existing JSON fields")[0]
    assert "invalid settings\nstop before provider construction" in section
    assert "empty model name fails the\noffline readiness check" in section
    assert "chat probe remains skipped" in section
    commands = re.search(r"```sh\n([\s\S]+?)\n```", section).group(1).splitlines()
    assert commands == ["pixelforge check-config", "pixelforge check-config --lang tg"]

    def forbidden(*args, **kwargs):
        pytest.fail("offline setup must not construct or contact a provider or inspect a workspace")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1?synthetic-private")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "nan")
    monkeypatch.setenv("PIXELFORGE_MODEL", "")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-never-read")
    for command in commands:
        monkeypatch.setattr(sys, "argv", command.split())
        with pytest.raises(SystemExit) as exited:
            cli.main()
        assert exited.value.code == 2
        result = capsys.readouterr()
        assert not result.err
        assert "synthetic-" not in result.out
        for key in ("PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MODEL"):
            assert key in result.out
        if "--lang" not in command:
            data = json.loads(result.out)
            assert data["ok"] is False
            assert {row["setting"] for row in data["checks"] if not row["ok"]} == {
                "PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MODEL",
            }
        else:
            assert "танзимоти маҳаллии модел" in result.out

def test_documented_encoded_endpoint_path_can_be_checked_offline(monkeypatch, capsys):
    import sys
    from urllib.parse import unquote, urlsplit

    from pixelforge import cli

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    section = doc.split("### When the base URL contains a non-ASCII path")[1].split("## Read")[0]
    urls = re.findall(r"^\| `(https://fixture\.invalid/[^`]+)` \|", section, re.MULTILINE)
    assert len(urls) == 2
    raw, encoded = map(urlsplit, urls)
    assert not raw.path.isascii() and encoded.path.isascii()
    assert unquote(encoded.path) == raw.path
    assert raw.netloc == encoded.netloc and raw.scheme == encoded.scheme
    assert "does not silently rewrite" in section
    assert "Do not run a provider command just to verify syntax" in section

    def forbidden(*args, **kwargs):
        raise AssertionError("offline config check must not contact the provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", urls[1])
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config"])
    cli.main()
    result = capsys.readouterr()
    assert not result.err
    assert json.loads(result.out)["ok"] is True
    assert "fixture.invalid" not in result.out and "synthetic-model" not in result.out


def test_documentation_distinguishes_bounded_probe_and_model_completion(monkeypatch):
    from pixelforge.provider import OpenAICompatibleProvider

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("## A bounded probe is not a finished model reply")[1].split("## Example")[0]
    for phrase in (
        "at most one token",
        "finish_reason",
        "`length`",
        "`content_filter`",
        "executing a partial tool call",
        "automatically retry",
        "not automatically rolled back",
        "may incur charges",
    ):
        assert phrase in section
    calls = []

    def fake(request, timeout):
        calls.append(request.full_url)
        if request.full_url.endswith("/models"):
            return io.BytesIO(b'{"data":[{"id":"fixture"}]}')
        assert json.loads(request.data)["max_tokens"] == 1
        return io.BytesIO(b'{"choices":[{"finish_reason":"length","message":{"content":"x"}}]}')

    monkeypatch.setattr("urllib.request.urlopen", fake)
    provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
    result = provider.discover_capabilities()
    assert result.models and result.chat_completions
    assert len(calls) == 2


def test_documented_percent_escape_validation_is_syntax_only():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("An ASCII path can still contain malformed percent escapes.")[1]
    section = section.split("**Check again locally:**")[0]
    for term in (
        "`%HH`", "`%25`", "`%`", "`%2`", "`%GG`",
        "rather than guessing or double-encoding existing escapes",
        "validates escape syntax only",
        "normalize or rewrite encoded bytes",
        "valid UTF-8 or accepted by the provider",
        "Older revisions may accept",
    ):
        assert term in section

def test_documentation_separates_transport_response_and_protocol_failures():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("## Distinguish transport failures from unreadable responses")[1]
    section = section.split("## Example")[0]
    for diagnostic in (
        "Provider returned HTTP 503.",
        "Provider returned an incomplete or malformed HTTP response.",
        "Provider response was not valid UTF-8 JSON.",
        "Invalid Chat Completions response.",
    ):
        assert f"`{diagnostic}`" in section
    assert "failed completion does not return a partial" in section
    assert "checks may fail independently" in section
    assert "withhold raw response text" in section
    assert "pixelforge check-config` (offline)" in section
    assert "explicit provider request may incur charges" in section


def test_documented_fixed_transport_and_invalid_shape_errors_reach_cli_without_raw_details(
    monkeypatch, capsys,
):
    import sys
    import urllib.error

    import pytest

    from pixelforge import cli

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("### Read a failed completion without exposing provider details")[1].split(
        "## Example")[0]
    for phrase in (
        "ordinary displayed Python traceback",
        "debugger inspection or custom logging",
        "non-null top-level `error`",
        "Older revisions may handle these shapes differently",
        "nonempty `choices` array",
    ):
        assert phrase in section

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    calls = []

    def forbidden(*args, **kwargs):
        pytest.fail("Planning does not create a workspace")

    monkeypatch.setattr(cli, "Workspace", forbidden)
    for fail_transport, expected in (
        (True, "Provider request failed: URLError."),
        (False, "Invalid Chat Completions response."),
    ):
        calls.clear()

        def fake(request, timeout, fail_transport=fail_transport):
            calls.append((request.full_url, request.get_method()))
            if fail_transport:
                raise urllib.error.URLError("synthetic-private-message")
            return io.BytesIO(b'{"choices":[],"detail":"synthetic-private-message"}')

        monkeypatch.setattr("urllib.request.urlopen", fake)
        monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", "A garden puzzle"])
        with pytest.raises(SystemExit) as exited:
            cli.main()
        assert exited.value.code == 1
        result = capsys.readouterr()
        assert result.out == ""
        assert result.err == "PixelForge error: " + expected + "\n"
        assert "synthetic-private-message" not in result.err
        assert calls == [("https://fixture.invalid/v1/chat/completions", "POST")]


def test_documented_pretransport_errors_are_distinct_from_provider_response(monkeypatch):
    import inspect

    import pytest

    from pixelforge.provider import ProviderError

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("### Distinguish a local request error from a provider response")[1].split(
        "### Read a failed completion")[0]
    payload_error = "Provider request payload is not supported JSON."
    construct_error = "Provider request could not be constructed. Check the endpoint configuration."
    for message in (payload_error, construct_error):
        assert f"`{message}`" in section
    assert "before the transport opens the request" in section
    assert "not\nHTTP status codes" in section
    assert "automatic retry is issued" in section

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid request cannot reach transport")

    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    source = inspect.getsource(OpenAICompatibleProvider._request_json)
    # The documentation lane supports older revisions; the integrated
    # candidate also runs these fixtures with the actual newer adapter.
    if payload_error in source:
        provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
        with pytest.raises(ProviderError) as caught:
            provider.complete([{"role": "user", "content": float("nan")}], [])
        assert str(caught.value) == payload_error
    if construct_error in source:
        # Validate this layer using a syntactically valid endpoint and a
        # mocked constructor fault. Invalid endpoint syntax is now rejected
        # earlier by the shared local setup rules.
        def malformed_request(*args, **kwargs):
            raise TypeError("synthetic-private-constructor-detail")

        monkeypatch.setattr("urllib.request.Request", malformed_request)
        provider = OpenAICompatibleProvider("https://fixture.invalid/v1", "fixture")
        with pytest.raises(ProviderError) as caught:
            provider.complete([], [])
        assert str(caught.value) == construct_error
        assert "synthetic-private" not in str(caught.value)


def test_localized_setup_recovery_never_echoes_values(monkeypatch, capsys):
    import sys

    import pytest

    from pixelforge import cli, config_text

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text(encoding="utf-8")
    assert "15 supported setup-report languages" in doc
    assert "only a generic setting error" in doc
    assert "Both formats omit the configured values" in doc

    def forbidden(*args, **kwargs):
        pytest.fail("Offline recovery guidance must not contact a provider or create a workspace")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    monkeypatch.setenv("PIXELFORGE_MODEL", " synthetic-private-model")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1?synthetic-private-query")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-private-key")
    for language in ("en", "tg", "ru"):
        monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", language])
        with pytest.raises(SystemExit) as exited:
            cli.main()
        assert exited.value.code == 2
        result = capsys.readouterr()
        assert result.err == ""
        assert "synthetic-private" not in result.out and "fixture.invalid" not in result.out
        for field, catalog_name in (("PIXELFORGE_MODEL", "_MODEL_TEXT_BAD"),
                                    ("PIXELFORGE_BASE_URL", "_ENDPOINT_URL_BAD")):
            line = next(row for row in result.out.splitlines() if row.startswith(f"  {field} "))
            catalog = getattr(config_text, catalog_name, None)
            if catalog is not None:
                assert line.endswith(catalog[language])


def test_numeric_limits_guide_matches_offline_config_command(monkeypatch, capsys):
    import sys

    import pytest

    from pixelforge import cli, config_text

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("### Set the numeric limits locally")[1].split("Do not replace an invalid setting")[0]
    for phrase in ("finite number of seconds from 1 to 600", "fractional values such as `2.5`",
                   "unit suffix such as `60s`", "`NaN`", "`inf`",
                   "integer limit per agent run", "`0` becomes", "`99` becomes 32",
                   "not a promise", "newer human-readable reports explicitly call it a maximum"):
        assert phrase in section

    def forbidden(*args, **kwargs):
        pytest.fail("Offline limit guidance must not contact a provider or create a workspace")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-private-key")
    for timeout, steps, ok, effective in (("2.5", "99", True, 32), ("1", "0", True, 1),
                                          ("60s", "8", False, 8), ("NaN", "8", False, 8),
                                          ("inf", "8", False, 8)):
        monkeypatch.setenv("PIXELFORGE_TIMEOUT", timeout)
        monkeypatch.setenv("PIXELFORGE_MAX_STEPS", steps)
        monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config"])
        if ok:
            cli.main()
        else:
            with pytest.raises(SystemExit) as stopped:
                cli.main()
            assert stopped.value.code == 2
        output = capsys.readouterr()
        assert output.err == ""
        report = json.loads(output.out)
        assert report["ok"] is ok
        statuses = {row["setting"]: row for row in report["checks"]}
        assert str(effective) in statuses["PIXELFORGE_MAX_STEPS"]["detail"]
        assert statuses["PIXELFORGE_TIMEOUT"]["ok"] is ok
        for lang in ("en", "tg", "ru"):
            monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", lang])
            if ok:
                cli.main()
            else:
                with pytest.raises(SystemExit) as stopped:
                    cli.main()
                assert stopped.value.code == 2
            output = capsys.readouterr()
            assert output.out == config_text.render_config_text(report, lang) + "\n"
            assert output.err == ""
            assert "synthetic-private" not in output.out and "fixture.invalid" not in output.out


def test_duplicate_model_list_guide_matches_mocked_recorded_ids(monkeypatch):
    import inspect

    from pixelforge.config import Settings

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("### Understand repeated IDs and the display limit", 1)[1]
    section = section.split("The chat check is independent.", 1)[0]
    for phrase in (
        "first 100 distinct", "original order and spelling",
        "Case and Unicode are preserved exactly", "111 rows and two distinct IDs",
        "older revisions may display 100 copies", "does not establish\nthat a model is unavailable",
        "malformed entry anywhere", "without another provider request",
    ):
        assert phrase in section
    newer = "unique_ids" in inspect.getsource(OpenAICompatibleProvider.discover_capabilities)
    model_ids = ["local-a"] * 110 + ["local-b"]
    cases = [
        (model_ids, ["local-a", "local-b"]),
        (["Garden"] * 101 + ["garden", "боғ"] + [f"local-{i}" for i in range(102)],
         ["Garden", "garden", "боғ"] + [f"local-{i}" for i in range(97)]),
    ]
    for listed, expected in cases:
        calls = []

        def mock(request, timeout, calls=calls, listed=listed):
            calls.append((request.get_method(), request.full_url))
            return io.BytesIO(json.dumps({"data": [{"id": item} for item in listed]}).encode())

        monkeypatch.setattr("urllib.request.urlopen", mock)
        report = OpenAICompatibleProvider("https://fixture.invalid/v1", "").discover_capabilities()
        assert report.models and not report.chat_completions
        assert list(report.model_ids) == (expected if newer else listed[:100])
        assert report.diagnostics[0] == f"/models returned {len(listed)} model id(s)."
        if newer:
            assert "repeated ids omitted" in report.diagnostics[1]
            assert any("display limited" in item for item in report.diagnostics) == (len(set(listed)) > 100)
        assert calls == [("GET", "https://fixture.invalid/v1/models")]
        for selected in report.model_ids:
            settings = Settings(base_url="https://fixture.invalid/v1", model=selected)
            settings.validate_for_model_use()
            assert settings.model == selected
        assert calls == [("GET", "https://fixture.invalid/v1/models")]


def test_tool_type_recovery_guide_is_explicit_about_batch_scope():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("## Recover from an unsupported tool-call type", 1)[1].split(
        "## Example from synthetic data", 1)[0]
    for clause in (
        "Model returned an unsupported tool call type.",
        "type other than `function`", "An omitted type remains",
        "before executing any call in that batch",
        "Earlier completed steps are not automatically rolled back",
        "Do not enable a new tool, weaken workspace restrictions",
        "Older revisions may handle an unexpected type differently",
        "without certifying a live model or endpoint",
    ):
        assert clause in " ".join(section.split())


def test_documented_tool_type_error_matches_mock_ask(monkeypatch, capsys, tmp_path):
    import inspect
    import socket
    import sys

    import pytest

    from pixelforge import cli
    from pixelforge.runtime import AgentRuntime

    if "Model returned an unsupported tool call type." not in inspect.getsource(AgentRuntime._validated_call):
        pytest.skip("The guide describes the newer runtime; verified again after integration.")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    calls = []
    payload = {"choices": [{"message": {"content": "", "tool_calls": [
        {"id": "valid", "type": "function", "function": {
            "name": "write_text_file", "arguments": '{"path":"fixture.txt","content":"must not run"}'}},
        {"id": "invalid", "type": "private-fixture", "function": {
            "name": "list_project_files", "arguments": "{}"}},
    ]}}]}

    def forbidden(*_args, **_kwargs):
        pytest.fail("Synthetic documentation test must not use the network")

    def scripted(request, timeout):
        calls.append((request.get_method(), request.full_url))
        assert not request.has_header("Authorization")
        return io.BytesIO(json.dumps(payload).encode("utf-8"))

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", scripted)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "2")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "ask", "--workspace", str(workspace),
                                     "--prompt", "Inspect this synthetic project."])
    with pytest.raises(SystemExit) as stopped:
        cli.main()
    assert stopped.value.code == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert result.err == "PixelForge error: Model returned an unsupported tool call type.\n"
    assert not (workspace / "fixture.txt").exists()
    assert calls == [("POST", "https://fixture.invalid/v1/chat/completions")]


def test_invalid_unicode_recovery_guide_distinguishes_request_and_provider_batch():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = " ".join(doc.split("## Recover from invalid Unicode in agent requests or replies", 1)[1]
                       .split("## Example from synthetic data", 1)[0].split())
    for phrase in (
        "isolated Unicode surrogate encoded as a JSON escape",
        "Prompt is not valid UTF-8 text.",
        "System prompt must be valid UTF-8 text.",
        "Model response content is not valid UTF-8.",
        "Model returned a tool call ID that is not valid UTF-8.",
        "Model returned a tool name that is not valid UTF-8.",
        "Model returned tool arguments that are not valid UTF-8.",
        "before any tool is executed, but earlier completed steps are not rolled back",
        "Older revisions",
        "Do not paste the full reply or API key",
        "this does not certify a live endpoint",
    ):
        assert phrase in section


def test_documented_invalid_unicode_reply_rejects_batch_offline(monkeypatch, capsys, tmp_path):
    import inspect
    import socket
    import sys

    import pytest

    from pixelforge import cli, runtime

    if "_utf8_size" not in inspect.getsource(runtime.AgentRuntime):
        pytest.skip("New runtime-specific guide; verify after integration.")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "2")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    def forbidden(*_args, **_kwargs):
        pytest.fail("Synthetic fixture must not use the network")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    invalid = "private-fixture" + chr(0xD800)
    direct_diagnostic = "Provider reply content is not valid UTF-8 text."
    content_diagnostic = (direct_diagnostic
                          if direct_diagnostic in inspect.getsource(OpenAICompatibleProvider.complete)
                          else "Model response content is not valid UTF-8.")
    batch_diagnostic = "Provider reply tool calls contain invalid UTF-8 text."
    earlier_batch_guard = batch_diagnostic in inspect.getsource(OpenAICompatibleProvider.complete)
    for field, diagnostic in (
        ("content", content_diagnostic),
        ("id", "Model returned a tool call ID that is not valid UTF-8."),
        ("name", "Model returned a tool name that is not valid UTF-8."),
        ("arguments", "Model returned tool arguments that are not valid UTF-8."),
    ):
        if field != "content" and earlier_batch_guard:
            diagnostic = batch_diagnostic
        workspace = tmp_path / field
        workspace.mkdir()
        calls = []
        second = {"id": "next", "type": "function", "function": {
            "name": "list_project_files", "arguments": "{}"}}
        if field == "id":
            second["id"] = invalid
        elif field in ("name", "arguments"):
            second["function"][field] = invalid
        payload = {"choices": [{"message": {
            "content": invalid if field == "content" else "",
            "tool_calls": [
                {"id": "valid", "type": "function", "function": {
                    "name": "write_text_file",
                    "arguments": '{"path":"fixture.txt","content":"must not run"}',
                }},
                second,
            ],
        }}]}

        def scripted(request, timeout, calls=calls, payload=payload):
            calls.append((request.get_method(), request.full_url))
            assert not request.has_header("Authorization")
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        monkeypatch.setattr("urllib.request.urlopen", scripted)
        monkeypatch.setattr(sys, "argv", ["pixelforge", "ask", "--workspace", str(workspace),
                                         "--prompt", "Inspect this synthetic project."])
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 1
        result = capsys.readouterr()
        assert result.out == ""
        assert result.err == "PixelForge error: " + diagnostic + "\n"
        assert not (workspace / "fixture.txt").exists()
        assert calls == [("POST", "https://fixture.invalid/v1/chat/completions")]


def test_invalid_unicode_probe_diagnostic_keeps_model_list_independent(monkeypatch, capsys):
    import inspect
    import socket
    import sys

    import pytest

    from pixelforge import cli

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    diagnostic = "Bounded chat probe returned invalid UTF-8 text."
    for phrase in (
        "/chat/completions unavailable: " + diagnostic,
        "content or finish reason",
        "The model-list result remains independent",
        "Older revisions may report that this malformed\nprobe succeeded.",
        "Valid non-English text",
        "no tools run and no request is automatically repeated",
        "potentially billable",
    ):
        assert phrase in doc
    newer = diagnostic in inspect.getsource(OpenAICompatibleProvider.discover_capabilities)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)

    def forbidden(*_args, **_kwargs):
        pytest.fail("Synthetic fixture must not use the network")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    invalid = "private-fixture" + chr(0xD800)
    for content, reason in ((invalid, "length"), ("x", invalid), ("Салом", "length")):
        calls = []

        def scripted(request, timeout, calls=calls, content=content, reason=reason):
            calls.append((request.get_method(), request.full_url))
            assert not request.has_header("Authorization")
            if request.full_url.endswith("/models"):
                return io.BytesIO(b'{"data":[{"id":"fixture-model"}]}')
            assert json.loads(request.data)["max_tokens"] == 1
            return io.BytesIO(json.dumps({"choices": [
                {"finish_reason": reason, "message": {"content": content}},
            ]}).encode("utf-8"))

        monkeypatch.setattr("urllib.request.urlopen", scripted)
        monkeypatch.setattr(sys, "argv", ["pixelforge", "diagnose"])
        cli.main()
        output = capsys.readouterr()
        result = json.loads(output.out)
        assert result["models"] is True
        assert result["model_ids"] == ["fixture-model"]
        assert result["chat_completions"] is (not newer or content != invalid and reason != invalid)
        if newer and (content == invalid or reason == invalid):
            assert result["diagnostics"][-1] == "/chat/completions unavailable: " + diagnostic
        assert output.err == "" and "private-fixture" not in output.out
        assert calls == [
            ("GET", "https://fixture.invalid/v1/models"),
            ("POST", "https://fixture.invalid/v1/chat/completions"),
        ]


def test_documented_direct_completion_validation_stops_partial_replies(tmp_path):
    import inspect

    import pytest

    from pixelforge.planning import generate_game_plan
    from pixelforge.provider import ModelReply, ProviderError
    from pixelforge.runtime import AgentRuntime
    from pixelforge.tools import build_registry
    from pixelforge.workspace import Workspace

    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("Newer revisions share the completion check", 1)[1]
    section = section.split("## Distinguish transport failures", 1)[0]
    for phrase in (
        "direct agent runtime and text-only planner",
        "with `length` or `content_filter` cannot bypass",
        "before a final\nanswer or any tool call is accepted",
        "Provider completion finish metadata is not valid UTF-8.",
        "Provider returned malformed completion finish metadata.",
        "Older direct-provider integrations",
        "No new requests, tool permissions or rollback",
    ):
        assert phrase in section
    if "validate_completion_finish_reason" not in inspect.getsource(AgentRuntime.run):
        pytest.skip("Direct-provider completion check is verified after integration.")
    for reason, expected in (
        ("length", "output length limit reached."),
        ("content_filter", "content was filtered."),
        ("private-fixture" + chr(0xD800), "finish metadata is not valid UTF-8."),
        (False, "malformed completion finish metadata."),
    ):
        for mode in ("plan", "agent"):
            workspace = Workspace(tmp_path / (mode + "-" + str(len(list(tmp_path.iterdir())))))

            class Scripted:
                calls = 0

                def __init__(self, selected_mode, selected_reason):
                    self.mode = selected_mode
                    self.reason = selected_reason

                def complete(self, messages, tools):
                    self.calls += 1
                    return ModelReply("private unfinished answer", [{
                        "id": "attempt", "type": "function", "function": {
                            "name": "write_text_file",
                            "arguments": '{"path":"not-created.txt","content":"fixture"}',
                        },
                    }] if self.mode == "agent" else [], self.reason)

            provider = Scripted(mode, reason)
            with pytest.raises(ProviderError) as failure:
                if mode == "agent":
                    AgentRuntime(provider, build_registry(workspace)).run("Inspect a fixture.")
                else:
                    generate_game_plan(provider, "Plan a fixture game.")
            assert expected in str(failure.value)
            assert "private" not in str(failure.value)
            assert provider.calls == 1
            assert not (workspace.root / "not-created.txt").exists()
