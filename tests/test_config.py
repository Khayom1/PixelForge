import pytest

from pixelforge.config import Settings, check_model_setup


def test_settings_read_environment(monkeypatch) -> None:
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "http://127.0.0.1:5000/v1/")
    monkeypatch.setenv("PIXELFORGE_MODEL", "qwen-local")
    monkeypatch.setenv("PIXELFORGE_API_KEY", "")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "100")
    settings = Settings.from_env()
    assert settings.base_url == "http://127.0.0.1:5000/v1"
    assert settings.model == "qwen-local"
    assert settings.api_key is None
    assert settings.max_agent_steps == 32
    settings.validate_for_model_use()


def test_settings_require_model() -> None:
    with pytest.raises(ValueError, match="PIXELFORGE_MODEL"):
        Settings().validate_for_model_use()


def test_settings_reject_invalid_url() -> None:
    with pytest.raises(ValueError, match="HTTP"):
        Settings(base_url="file:///tmp", model="test").validate_for_model_use()


@pytest.mark.parametrize(
    "base_url",
    [
        "https://user:secret@example.com/v1",
        "https://example.com/v1?api_key=secret",
        "https://example.com/v1#fragment",
        "http://[invalid-host",
    ],
)
def test_settings_reject_unsafe_url_shapes(base_url: str) -> None:
    with pytest.raises(ValueError, match="URL"):
        Settings(base_url=base_url, model="test").validate_for_model_use()


@pytest.mark.parametrize("timeout", [0, -1, float("inf"), float("nan"), 601])
def test_settings_require_a_finite_bounded_timeout(timeout: float) -> None:
    with pytest.raises(ValueError, match="TIMEOUT"):
        Settings(model="test", timeout_seconds=timeout).validate_for_model_use()


def test_settings_reject_step_counts_outside_bounds() -> None:
    with pytest.raises(ValueError, match="MAX_STEPS"):
        Settings(model="test", max_agent_steps=33).validate_for_model_use()


@pytest.mark.parametrize("port", ["not-a-port", "65536", "-1", "0"])
def test_invalid_port_is_rejected_in_offline_setup_and_model_validation(monkeypatch, port) -> None:
    endpoint = f"http://fixture.invalid:{port}/v1"
    monkeypatch.setenv("PIXELFORGE_BASE_URL", endpoint)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    result = check_model_setup()
    assert result["ok"] is False
    checks = {check["setting"]: check for check in result["checks"]}
    assert checks["PIXELFORGE_BASE_URL"]["ok"] is False
    assert endpoint not in str(result)
    with pytest.raises(ValueError, match="PIXELFORGE_BASE_URL") as error:
        Settings(base_url=endpoint, model="fixture").validate_for_model_use()
    assert endpoint not in str(error.value)


@pytest.mark.parametrize("endpoint", [
    "https://fixture.invalid/v1", "https://fixture.invalid:443/v1",
    "http://127.0.0.1:8080/v1", "http://[::1]:65535/v1",
])
def test_valid_explicit_or_default_ports_still_accepted(endpoint) -> None:
    Settings(base_url=endpoint, model="fixture").validate_for_model_use()


@pytest.mark.parametrize(("setting", "expected"), [
    ("PIXELFORGE_TIMEOUT", "PIXELFORGE_TIMEOUT must be a number between 1 and 600 seconds."),
    ("PIXELFORGE_MAX_STEPS", "PIXELFORGE_MAX_STEPS must be an integer."),
])
def test_invalid_environment_numbers_do_not_echo_values(monkeypatch, capsys, setting, expected):
    import sys
    import traceback

    from pixelforge import cli

    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setenv(setting, "synthetic-private-setting-value")

    with pytest.raises(ValueError) as caught:
        Settings.from_env()
    assert str(caught.value) == expected
    assert "synthetic-private-setting-value" not in "".join(traceback.format_exception(caught.value))

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid settings must fail before provider construction")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", "A small pixel garden."])
    with pytest.raises(SystemExit) as exited:
        cli.main()
    assert exited.value.code == 1
    output = capsys.readouterr()
    assert not output.out and expected in output.err
    assert "synthetic-private-setting-value" not in output.err


@pytest.mark.parametrize("endpoint", [
    " https://fixture.invalid/v1",
    "https://fixture.invalid/v1 ",
    "https://fixture.invalid/v 1",
    "https://fixture.invalid/v\t1",
    "https://fixture.invalid/v\n1",
    "https://fixture.invalid/v\x7f1",
    "https://fixture.invalid/v1?",
    "https://fixture.invalid/v1#",
])
def test_unescaped_endpoint_whitespace_or_delimiters_fail_before_provider(
    monkeypatch, capsys, endpoint
):
    import sys

    from pixelforge import cli

    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", endpoint)
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    result = check_model_setup()
    assert result["ok"] is False
    checks = {check["setting"]: check for check in result["checks"]}
    assert checks["PIXELFORGE_BASE_URL"]["ok"] is False
    assert endpoint not in str(result)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid endpoint must fail before provider construction")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", "A pixel garden."])
    with pytest.raises(SystemExit) as exited:
        cli.main()
    assert exited.value.code == 1
    output = capsys.readouterr()
    assert not output.out and "PIXELFORGE_BASE_URL" in output.err
    assert "fixture.invalid" not in output.err


def test_percent_encoded_path_remains_accepted():
    Settings(base_url="https://fixture.invalid/a%20b/v1", model="fixture").validate_for_model_use()


@pytest.mark.parametrize("model", [
    " fixture-model", "fixture-model ", "fixture\tmodel",
    "fixture\nmodel", "fixture\x1bmodel", "fixture\x7fmodel",
    "fixture\x85model",
])
def test_invalid_model_identifier_fails_without_echoing_value(monkeypatch, capsys, model):
    import sys

    from pixelforge import cli

    monkeypatch.setenv("PIXELFORGE_MODEL", model)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    result = check_model_setup()
    checks = {check["setting"]: check for check in result["checks"]}
    assert not result["ok"] and not checks["PIXELFORGE_MODEL"]["ok"]
    assert "fixture" not in str(result)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid model identifier must fail before provider construction")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--prompt", "A pixel garden."])
    with pytest.raises(SystemExit) as exited:
        cli.main()
    assert exited.value.code == 1
    output = capsys.readouterr()
    assert not output.out and "PIXELFORGE_MODEL" in output.err
    assert "fixture" not in output.err


def test_model_names_preserve_internal_spaces_and_unicode():
    model = "local/model version 2:Боғ"
    settings = Settings(model=model)
    settings.validate_for_model_use()
    assert settings.model == model
    with pytest.raises(ValueError, match="PIXELFORGE_MODEL"):
        Settings(model="fixture\ud800").validate_for_model_use()


@pytest.mark.parametrize("character", ["\x80", "\x9f", "\udcff"])
def test_endpoint_rejects_non_ascii_control_and_invalid_unicode(character):
    endpoint = "https://fixture.invalid/v" + character + "1"
    with pytest.raises(ValueError, match="PIXELFORGE_BASE_URL") as error:
        Settings(base_url=endpoint, model="fixture").validate_for_model_use()
    assert "fixture.invalid" not in str(error.value)


@pytest.mark.parametrize("character", ["\x80", "\x9f"])
def test_endpoint_non_ascii_controls_are_rejected_offline_and_before_diagnose(
    character, monkeypatch, capsys,
):
    import sys

    from pixelforge import cli

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v" + character + "1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    result = check_model_setup()
    checks = {row["setting"]: row for row in result["checks"]}
    assert result["ok"] is False
    assert checks["PIXELFORGE_BASE_URL"]["ok"] is False
    assert "fixture.invalid" not in str(result)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid endpoint must not construct a provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "diagnose"])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out and "PIXELFORGE_BASE_URL" in captured.err
    assert "fixture.invalid" not in captured.err


@pytest.mark.parametrize(("field", "value", "setting"), [
    ("base_url", None, "PIXELFORGE_BASE_URL"),
    ("base_url", b"https://synthetic-private.invalid/v1", "PIXELFORGE_BASE_URL"),
    ("base_url", ["synthetic-private"], "PIXELFORGE_BASE_URL"),
    ("timeout_seconds", True, "PIXELFORGE_TIMEOUT"),
    ("timeout_seconds", "synthetic-private", "PIXELFORGE_TIMEOUT"),
    ("timeout_seconds", None, "PIXELFORGE_TIMEOUT"),
    ("timeout_seconds", 10 ** 500, "PIXELFORGE_TIMEOUT"),
    ("max_agent_steps", True, "PIXELFORGE_MAX_STEPS"),
    ("max_agent_steps", 2.5, "PIXELFORGE_MAX_STEPS"),
    ("max_agent_steps", "synthetic-private", "PIXELFORGE_MAX_STEPS"),
    ("max_agent_steps", None, "PIXELFORGE_MAX_STEPS"),
])
def test_library_invalid_setting_types_use_fixed_validation_errors(field, value, setting):
    settings = Settings(model="fixture", **{field: value})
    for validate in (settings.validate_for_model_use, settings.validate_for_capability_discovery):
        with pytest.raises(ValueError, match=setting) as error:
            validate()
        assert "synthetic-private" not in str(error.value)


@pytest.mark.parametrize("timeout", [1, 1.5, 600.0])
@pytest.mark.parametrize("steps", [1, 32])
def test_valid_library_numeric_settings_are_unchanged(timeout, steps):
    settings = Settings(model="fixture", timeout_seconds=timeout, max_agent_steps=steps)
    settings.validate_for_model_use()
    settings.validate_for_capability_discovery()
    assert settings.timeout_seconds == timeout and settings.max_agent_steps == steps
