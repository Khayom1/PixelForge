"""Reject unencoded URL paths locally; model names and encoded paths are unaffected."""
import sys
from urllib.parse import quote

import pytest

from pixelforge import cli
from pixelforge.config import Settings, check_model_setup
from pixelforge.config_text import CONFIG_TEXT_LANGUAGES, render_config_text


@pytest.mark.parametrize("segment", ["боғ", "庭園", "café", "🌿"])
def test_unicode_path_is_rejected_offline_and_before_model_use(
    segment, monkeypatch, capsys,
):
    url = "https://fixture.invalid/" + segment + "/v1"
    monkeypatch.setenv("PIXELFORGE_BASE_URL", url)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    report = check_model_setup()
    row = next(row for row in report["checks"] if row["setting"] == "PIXELFORGE_BASE_URL")
    assert not report["ok"] and not row["ok"]
    assert "percent-encoded UTF-8" in row["detail"]
    assert "fixture.invalid" not in str(report) and segment not in str(report)
    with pytest.raises(ValueError, match="percent-encoded UTF-8"):
        Settings(base_url=url, model="fixture").validate_for_model_use()
    with pytest.raises(ValueError, match="percent-encoded UTF-8"):
        Settings(base_url=url).validate_for_capability_discovery()

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid path must stop before provider setup")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for arguments in (["plan", "--prompt", "A pixel garden."], ["diagnose"]):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *arguments])
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 1
        output = capsys.readouterr()
        assert output.out == "" and "percent-encoded UTF-8" in output.err
        assert "fixture.invalid" not in output.err and segment not in output.err
    Settings(base_url="https://fixture.invalid/" + quote(segment) + "/v1",
             model="боғ").validate_for_model_use()


def test_unencoded_path_guidance_is_localized_without_revealing_the_path(monkeypatch):
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://fixture.invalid/боғ/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    report = check_model_setup()
    for language in CONFIG_TEXT_LANGUAGES:
        expected = render_config_text({"ok": False, "checks": []}, language)
        fallback = next(line.split(" - ", 1)[1] for line in expected.splitlines()
                        if line.startswith("  PIXELFORGE_BASE_URL"))
        text = render_config_text(report, language)
        row = next(line for line in text.splitlines() if line.startswith("  PIXELFORGE_BASE_URL"))
        assert fallback not in row
        assert "UTF-8" in row
        assert "fixture.invalid" not in text and "боғ" not in text


@pytest.mark.parametrize("segment", ["garden%", "garden%2", "garden%GG", "garden%2G", "garden%%20"])
def test_malformed_percent_escape_fails_local_setup_and_model_preflight(
    segment, monkeypatch, capsys,
):
    url = "https://fixture.invalid/" + segment + "/v1"
    monkeypatch.setenv("PIXELFORGE_BASE_URL", url)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    report = check_model_setup()
    row = next(row for row in report["checks"] if row["setting"] == "PIXELFORGE_BASE_URL")
    assert not report["ok"] and row["ok"] is False
    assert "percent escapes" in row["detail"]
    assert url not in str(report) and segment not in str(report)
    for language in CONFIG_TEXT_LANGUAGES:
        text = render_config_text(report, language)
        assert "%HH" in text
        assert url not in text and segment not in text

    def forbidden(*args, **kwargs):
        pytest.fail("Malformed percent escapes must not initialize a provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for arguments in (["plan", "--prompt", "A pixel garden."], ["diagnose"]):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *arguments])
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 1
        output = capsys.readouterr()
        assert not output.out and "percent escapes" in output.err
        assert url not in output.err and segment not in output.err


@pytest.mark.parametrize("path", ["a%20b", "%25", "%D0%B1", "%e5%ba%ad", "a%2Fb"])
def test_well_formed_percent_escapes_are_accepted_without_rewriting(path):
    url = "https://fixture.invalid/" + path + "/v1"
    settings = Settings(base_url=url, model="fixture")
    settings.validate_for_model_use()
    settings.validate_for_capability_discovery()
    assert settings.base_url == url

@pytest.mark.parametrize("url", [
    r"https://fixture.invalid\v1",
    r"https://fixture.invalid/a\b/v1",
])
def test_raw_backslash_is_not_a_valid_endpoint_separator(url, monkeypatch, capsys):
    monkeypatch.setenv("PIXELFORGE_BASE_URL", url)
    monkeypatch.setenv("PIXELFORGE_MODEL", "fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "10")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "8")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    report = check_model_setup()
    assert report["ok"] is False
    endpoint = next(row for row in report["checks"] if row["setting"] == "PIXELFORGE_BASE_URL")
    assert endpoint["ok"] is False
    from pixelforge.config_text import _ENDPOINT_SEPARATOR_BAD

    assert endpoint["detail"] == (
        "PIXELFORGE_BASE_URL must use forward slashes (/) for URL separators, not raw backslashes."
    )
    assert set(_ENDPOINT_SEPARATOR_BAD) == set(CONFIG_TEXT_LANGUAGES)
    assert "fixture.invalid" not in str(report)
    for language in CONFIG_TEXT_LANGUAGES:
        rendered = render_config_text(report, language)
        assert "fixture.invalid" not in rendered
        row = next(line for line in rendered.splitlines() if line.startswith("  PIXELFORGE_BASE_URL "))
        assert row.endswith(_ENDPOINT_SEPARATOR_BAD[language])
        assert "(/)" in row

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid URI separators must not initialize a provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for arguments in (["plan", "--prompt", "A pixel garden."], ["diagnose"]):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *arguments])
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 1
        output = capsys.readouterr()
        assert not output.out and "forward slashes (/)" in output.err
        assert "fixture.invalid" not in output.err

@pytest.mark.parametrize("character", ['<', '>', '"', '{', '}', '[', ']', '|', '^', chr(96)])
def test_invalid_ascii_path_character_fails_before_provider_without_rewriting(character, monkeypatch, capsys):
    from pixelforge.config_text import _ENDPOINT_PATH_CHAR_BAD

    url = "https://fixture.invalid/marker" + character + "/v1"
    for key, value in {
        "PIXELFORGE_BASE_URL": url, "PIXELFORGE_MODEL": "fixture",
        "PIXELFORGE_TIMEOUT": "10", "PIXELFORGE_MAX_STEPS": "8",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    report = check_model_setup()
    assert not report["ok"]
    expected = "PIXELFORGE_BASE_URL path contains characters that must be percent-encoded."
    row = next(row for row in report["checks"] if row["setting"] == "PIXELFORGE_BASE_URL")
    assert row["detail"] == expected and row["ok"] is False
    assert set(_ENDPOINT_PATH_CHAR_BAD) == set(CONFIG_TEXT_LANGUAGES)
    for language in CONFIG_TEXT_LANGUAGES:
        output = render_config_text(report, language)
        assert _ENDPOINT_PATH_CHAR_BAD[language] in output and "%HH" in output
        assert "fixture.invalid" not in output and "marker" not in output

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid path characters must not initialize a model provider")

    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    for arguments in (["plan", "--prompt", "A pixel garden."], ["diagnose"]):
        monkeypatch.setattr(sys, "argv", ["pixelforge", *arguments])
        with pytest.raises(SystemExit) as failure:
            cli.main()
        assert failure.value.code == 1
        stdout = capsys.readouterr()
        assert not stdout.out and expected in stdout.err and "fixture.invalid" not in stdout.err
    encoded = "https://fixture.invalid/marker" + quote(character, safe="") + "/v1"
    settings = Settings(base_url=encoded, model="fixture")
    settings.validate_for_model_use()
    settings.validate_for_capability_discovery()
    assert settings.base_url == encoded


def test_valid_uri_segment_punctuation_remains_opaque_and_unchanged():
    path = "a-._~!$&'()*+,;=:@/b%5B"
    endpoint = "https://fixture.invalid/" + path
    settings = Settings(base_url=endpoint, model="fixture")
    settings.validate_for_model_use()
    settings.validate_for_capability_discovery()
    assert settings.base_url == endpoint
