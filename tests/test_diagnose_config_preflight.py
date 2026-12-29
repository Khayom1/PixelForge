"""Validate the existing capability diagnostic before any configured endpoint use."""
import json
import sys

import pytest

from pixelforge import cli
from pixelforge.provider import ProviderCapabilities


@pytest.fixture
def synthetic_settings(monkeypatch):
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "diagnose"])


@pytest.mark.parametrize(("key", "value"), [
    ("PIXELFORGE_BASE_URL", "https://private-fixture.invalid/v1?"),
    ("PIXELFORGE_BASE_URL", "https://private-fixture.invalid/v 1"),
    ("PIXELFORGE_BASE_URL", "https://private-fixture:marker@fixture.invalid/v1"),
    ("PIXELFORGE_MODEL", " private-fixture"),
    ("PIXELFORGE_TIMEOUT", "nan"),
    ("PIXELFORGE_TIMEOUT", "0"),
])
def test_diagnose_rejects_invalid_local_settings_before_provider(
    key, value, monkeypatch, capsys, synthetic_settings,
):
    monkeypatch.setenv(key, value)

    def forbidden(*args, **kwargs):
        pytest.fail("invalid local settings must not construct a provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == "" and key in captured.err
    assert "private-fixture" not in captured.err


@pytest.mark.parametrize("model", ["", "fixture-model"])
def test_diagnose_preserves_optional_model_and_existing_report(
    model, monkeypatch, capsys, synthetic_settings,
):
    monkeypatch.setenv("PIXELFORGE_MODEL", model)
    providers = []

    class Stub:
        def __init__(self, endpoint, configured_model, key, timeout):
            providers.append((endpoint, configured_model, key, timeout))

        def discover_capabilities(self):
            return ProviderCapabilities(
                endpoint="https://fixture.invalid/v1", models=True, chat_completions=bool(model),
                model_ids=("fixture-model",), diagnostics=("Mock capability result.",),
            )

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", Stub)
    cli.main()
    assert providers == [("https://fixture.invalid/v1", model, None, 10.0)]
    captured = capsys.readouterr()
    assert not captured.err
    assert json.loads(captured.out) == {
        "endpoint": "https://fixture.invalid/v1", "models": True,
        "chat_completions": bool(model), "model_ids": ["fixture-model"],
        "diagnostics": ["Mock capability result."],
    }
