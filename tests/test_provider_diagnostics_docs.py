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
