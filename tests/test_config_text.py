import json
import os
import sys
from io import BytesIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.command_guide import GUIDE_LANGUAGES
from pixelforge.config import check_model_setup
from pixelforge.config_text import CONFIG_TEXT_LANGUAGES, render_config_text

_TITLES = {
    "en": "local model settings",
    "tg": "танзимоти маҳаллии модел",
    "ru": "локальные настройки модели",
    "uz": "mahalliy model sozlamalari",
    "tr": "yerel model ayarları",
    "es": "ajustes locales del modelo",
    "fr": "réglages locaux du modèle",
    "de": "lokale Modelleinstellungen",
    "pt": "definições locais do modelo",
    "it": "impostazioni locali del modello",
    "id": "pengaturan model lokal",
    "az": "yerli model sazlamaları",
    "zh": "本地模型设置",
    "hi": "स्थानीय मॉडल सेटिंग",
    "ja": "ローカルモデル設定",
}
_NOTES = {
    "en": "The provider was not contacted; credentials and model availability were not checked.",
    "tg": "Бо провайдер тамос гирифта нашуд; калидҳои дастрасӣ ва дастрас будани модел санҷида нашуданд.",
    "ru": "Обращения к провайдеру не было; учётные данные и доступность модели не проверялись.",
    "uz": "Provayderga murojaat qilinmadi; hisob ma’lumotlari va model mavjudligi tekshirilmadi.",
    "tr": "Sağlayıcıya bağlanılmadı; kimlik bilgileri ve modelin kullanılabilirliği denetlenmedi.",
    "es": "No se contactó con el proveedor; no se comprobaron credenciales ni disponibilidad del modelo.",
    "fr": "Le fournisseur n’a pas été contacté ; les identifiants et la disponibilité du modèle n’ont pas été vérifiés.",
    "de": "Der Anbieter wurde nicht kontaktiert; Zugangsdaten und Modellverfügbarkeit wurden nicht geprüft.",
    "pt": "O fornecedor não foi contactado; as credenciais e a disponibilidade do modelo não foram verificadas.",
    "it": "Il fornitore non è stato contattato; le credenziali e la disponibilità del modello non sono state verificate.",
    "id": "Penyedia tidak dihubungi; kredensial dan ketersediaan model tidak diperiksa.",
    "az": "Təchizatçı ilə əlaqə saxlanılmadı; giriş məlumatları və modelin əlçatanlığı yoxlanılmadı.",
    "zh": "未联系提供商；未验证凭据及模型可用性。",
    "hi": "प्रदाता से संपर्क नहीं किया गया; क्रेडेंशियल और मॉडल की उपलब्धता की जाँच नहीं की गई।",
    "ja": "プロバイダーへの接続は行っていません。認証情報やモデルの利用可否は確認していません。",
}
_SETTINGS = ("PIXELFORGE_BASE_URL", "PIXELFORGE_MODEL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS")
_CASES = {
    "valid-default": {"PIXELFORGE_MODEL": "synthetic-model-marker"},
    "clamped-high": {"PIXELFORGE_MODEL": "synthetic-model-marker",
                     "PIXELFORGE_BASE_URL": "http://synthetic-host.invalid/v1",
                     "PIXELFORGE_TIMEOUT": "2.5", "PIXELFORGE_MAX_STEPS": "99"},
    "clamped-low": {"PIXELFORGE_MODEL": "synthetic-model-marker",
                    "PIXELFORGE_BASE_URL": "http://synthetic-host.invalid/v1",
                    "PIXELFORGE_TIMEOUT": "1", "PIXELFORGE_MAX_STEPS": "-7"},
    "invalid-all": {"PIXELFORGE_MODEL": "", "PIXELFORGE_BASE_URL": "synthetic-invalid-url",
                    "PIXELFORGE_TIMEOUT": "synthetic-invalid-timeout",
                    "PIXELFORGE_MAX_STEPS": "synthetic-invalid-steps"},
    "malformed-text": {"PIXELFORGE_MODEL": " synthetic-model-marker",
                       "PIXELFORGE_BASE_URL": "https://synthetic-host.invalid/v1?"},
    "mixed": {"PIXELFORGE_MODEL": "synthetic-model-marker", "PIXELFORGE_TIMEOUT": "601",
              "PIXELFORGE_MAX_STEPS": "5"},
}


def _fixture(monkeypatch, case):
    for setting in _SETTINGS:
        monkeypatch.delenv(setting, raising=False)
    for setting, value in _CASES[case].items():
        monkeypatch.setenv(setting, value)
    monkeypatch.setenv("PIXELFORGE_API_KEY", "synthetic-never-read-marker")


def test_languages_match_guide():
    assert CONFIG_TEXT_LANGUAGES == GUIDE_LANGUAGES == tuple(_TITLES)


@pytest.mark.parametrize("case", _CASES)
@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_readable_status_uses_only_existing_setup_result(language, case, monkeypatch, tmp_path, capsys):
    _fixture(monkeypatch, case)
    monkeypatch.chdir(tmp_path)
    expected = check_model_setup()
    reads = []
    original = os.getenv

    def read_only_known(key, default=None):
        if key.startswith("PIXELFORGE_"):
            assert key in _SETTINGS, "must not read credentials or additional config"
            reads.append(key)
        return original(key, default)

    def forbidden(*args, **kwargs):
        raise AssertionError("offline config status must not use workspace or provider")

    monkeypatch.setattr(os, "getenv", read_only_known)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli, "AgentRuntime", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--lang", language])
    if expected["ok"]:
        cli.main()
    else:
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 2
    captured = capsys.readouterr()
    assert not captured.err
    assert captured.out == render_config_text(expected, language) + "\n"
    assert _TITLES[language] in captured.out.splitlines()[0]
    assert captured.out.rstrip().endswith(_NOTES[language])
    assert set(reads) == set(_SETTINGS) and len(reads) == len(_SETTINGS)
    check_lines = [line for line in captured.out.splitlines() if line.startswith("  PIXELFORGE_")]
    assert [line.split()[0] for line in check_lines] == [row["setting"] for row in expected["checks"]]
    # Every recognized detail for these ordinary fixtures is translated; no fallback.
    empty = render_config_text({"ok": False, "checks": []}, language)
    fallback = next(line.split(" - ", 1)[1] for line in empty.splitlines() if line.startswith("  "))
    assert fallback not in captured.out
    assert "synthetic-" not in captured.out
    if case in {"valid-default", "clamped-high", "clamped-low", "mixed"}:
        steps = {"valid-default": 8, "clamped-high": 32, "clamped-low": 1, "mixed": 5}[case]
        assert f" {steps} " in check_lines[-1]
    if case == "invalid-all":
        assert "32" not in check_lines[-1]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("case", _CASES)
def test_default_json_exact_existing_projection(case, monkeypatch, capsys):
    _fixture(monkeypatch, case)
    result = check_model_setup()
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config"])
    if result["ok"]:
        cli.main()
    else:
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == json.dumps(result, indent=2) + "\n"
    assert captured.err == ""


@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_unknown_fields_and_details_are_never_echoed(language):
    sample = {"ok": True, "checks": [
        {"setting": "PIXELFORGE_MODEL", "ok": True, "detail": "synthetic-private-value"},
        {"setting": "synthetic-private-setting", "ok": True, "detail": "A model name is configured."},
        {"setting": "PIXELFORGE_TIMEOUT", "ok": True, "detail": "A model name is configured."},
        {"setting": "PIXELFORGE_MAX_STEPS", "ok": True,
         "detail": "PixelForge will use 99999999 agent steps (the supported range is 1–32)."},
    ], "note": "synthetic-private-note", "value": "synthetic-private-value"}
    result = render_config_text(sample, language)
    assert "synthetic-private" not in result and "99999999" not in result
    assert "A model name is configured." not in result
    assert result.endswith(_NOTES[language])
    assert len([line for line in result.splitlines() if line.startswith("  PIXELFORGE_")]) == 4


_STEP_LIMIT_CUES = {
    "en": "up to", "tg": "то", "ru": "до", "uz": "ko‘pi bilan", "tr": "en fazla",
    "es": "hasta", "fr": "jusqu’à", "de": "bis zu", "pt": "até", "it": "fino a",
    "id": "hingga", "az": "ən çox", "zh": "最多允许", "hi": "अधिकतम", "ja": "最大",
}


@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_canonical_step_counts_are_recognized(language):
    for count in range(1, 33):
        sample = {"ok": True, "checks": [{"setting": "PIXELFORGE_MAX_STEPS", "ok": True,
                  "detail": f"PixelForge will use {count} agent steps (the supported range is 1–32)."}]}
        text = render_config_text(sample, language)
        line = next(line for line in text.splitlines() if line.startswith("  PIXELFORGE_MAX_STEPS"))
        assert f" {count} " in line
        assert f"{_STEP_LIMIT_CUES[language]} {count} " in line


@pytest.mark.parametrize("args", [["--lang", "unsupported"], ["--lang"], ["--workspace", "example"]])
def test_invalid_language_or_args_do_not_read_settings(args, monkeypatch, capsys):
    def forbidden(*a, **k):
        raise AssertionError("invalid options must not read setup")

    monkeypatch.setattr(cli, "check_model_setup", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", *args])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    assert not capsys.readouterr().out


def test_non_utf8_terminal_gives_actionable_error(monkeypatch, capsys):
    _fixture(monkeypatch, "valid-default")
    stream = TextIOWrapper(BytesIO(), encoding="ascii", write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config", "--language", "tg"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    assert not stream.buffer.getvalue()
    assert capsys.readouterr().err == (
        "PixelForge check-config: use a UTF-8 terminal or omit --lang for JSON.\n"
    )

@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
@pytest.mark.parametrize("value", [" private-example", "private-example ", "private-\t-example"])
def test_invalid_model_text_has_specific_localized_guidance(language, value, monkeypatch):
    from pixelforge.config_text import _MODEL_TEXT_BAD

    _fixture(monkeypatch, "valid-default")
    monkeypatch.setenv("PIXELFORGE_MODEL", value)
    result = check_model_setup()
    assert not result["ok"]
    assert result["checks"][0]["detail"] == (
        "PIXELFORGE_MODEL must not contain leading or trailing whitespace or invalid control text."
    )
    rendered = render_config_text(result, language)
    model_line = next(line for line in rendered.splitlines() if line.startswith("  PIXELFORGE_MODEL "))
    assert model_line.endswith(_MODEL_TEXT_BAD[language])
    assert "private-example" not in rendered and "private-" not in rendered
    assert set(_MODEL_TEXT_BAD) == set(CONFIG_TEXT_LANGUAGES)


@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
@pytest.mark.parametrize("value", [
    "http://private-example.invalid/a b",
    "http://private-example.invalid/a\t",
    "http://private-example.invalid/v1?",
    "http://private-example.invalid/v1#",
])
def test_invalid_endpoint_has_complete_localized_guidance(language, value, monkeypatch):
    from pixelforge.config_text import _ENDPOINT_URL_BAD

    _fixture(monkeypatch, "valid-default")
    monkeypatch.setenv("PIXELFORGE_BASE_URL", value)
    result = check_model_setup()
    assert not result["ok"]
    endpoint = next(row for row in result["checks"] if row["setting"] == "PIXELFORGE_BASE_URL")
    assert endpoint["detail"] == (
        "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials, "
        "raw whitespace, control characters, query or fragment."
    )
    rendered = render_config_text(result, language)
    row = next(line for line in rendered.splitlines() if line.startswith("  PIXELFORGE_BASE_URL "))
    assert row.endswith(_ENDPOINT_URL_BAD[language])
    assert "private-example" not in rendered
    assert set(_ENDPOINT_URL_BAD) == set(CONFIG_TEXT_LANGUAGES)


@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
@pytest.mark.parametrize("value", ["60s", "NaN", "inf", "0.9", "600.1"])
def test_invalid_timeout_guidance_uses_finite_numeric_example(language, value, monkeypatch):
    _fixture(monkeypatch, "valid-default")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", value)
    result = check_model_setup()
    assert not result["ok"]
    timeout = next(row for row in result["checks"] if row["setting"] == "PIXELFORGE_TIMEOUT")
    assert timeout == {"setting": "PIXELFORGE_TIMEOUT", "ok": False,
                       "detail": "PIXELFORGE_TIMEOUT must be between 1 and 600 seconds."}
    rendered = render_config_text(result, language)
    line = next(line for line in rendered.splitlines() if line.startswith("  PIXELFORGE_TIMEOUT "))
    assert "1" in line and "600" in line and "2.5" in line
    assert value not in line
    # The numeric example is valid and never requires a provider request.
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "2.5")
    assert check_model_setup()["ok"]

@pytest.mark.parametrize("language", CONFIG_TEXT_LANGUAGES)
def test_incomplete_duplicate_and_conflicting_setup_projections_are_neutral(language, monkeypatch):
    _fixture(monkeypatch, "valid-default")
    result = check_model_setup()
    normal = render_config_text(result, language).splitlines()
    _fixture(monkeypatch, "invalid-all")
    failed = render_config_text(check_model_setup(), language).splitlines()
    checks = result["checks"]
    scenarios = (
        {"ok": True, "checks": checks[:-1]},
        {"ok": True, "checks": [*checks, checks[0]]},
        {"ok": False, "checks": checks},
        {"ok": True, "checks": [{**checks[0], "detail": "synthetic-private-value"}, *checks[1:]]},
        {"ok": 1, "checks": checks},
        {"ok": True, "checks": [*checks, {"setting": "synthetic-private-value",
                                          "ok": False, "detail": "synthetic-private-value"}]},
        {"ok": True, "checks": [*checks, None]},
        {"ok": True, "checks": [*checks, "synthetic-private-value"]},
    )
    summaries = set()
    for scenario in scenarios:
        text = render_config_text(scenario, language)
        lines = text.splitlines()
        summaries.add(lines[1])
        assert lines[1] not in {normal[1], failed[1]}
        assert "synthetic-private-value" not in text
        assert lines[-1] == _NOTES[language]
    assert len(summaries) == 1
    duplicate = render_config_text(scenarios[1], language).splitlines()[3]
    missing = render_config_text({"ok": True, "checks": []}, language).splitlines()[3]
    unknown_detail = render_config_text(scenarios[3], language).splitlines()[3]
    assert duplicate == missing == unknown_detail
