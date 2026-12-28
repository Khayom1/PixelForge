"""Invalid model configuration cannot create a project or contact a provider."""

import sys

import pytest

from pixelforge import cli


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("PIXELFORGE_MODEL", ""),
        ("PIXELFORGE_BASE_URL", "http://fixture.invalid:bad/v1"),
        ("PIXELFORGE_TIMEOUT", "601"),
    ],
)
def test_invalid_setup_precedes_workspace_creation(setting, value, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture-model")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "http://fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setenv(setting, value)

    def forbidden(*_args, **_kwargs):
        pytest.fail("Invalid settings must not initialize the provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(tmp_path / "new-project"),
        "--prompt", "Plan a small pixel-art garden puzzle.",
    ])
    with pytest.raises(SystemExit) as error:
        cli.main()
    captured = capsys.readouterr()
    assert error.value.code == 1
    assert setting in captured.err and not captured.out
    assert list(tmp_path.iterdir()) == []
