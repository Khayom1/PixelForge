import json
import os
import subprocess
import sys
from io import BytesIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.command_guide import GUIDE_LANGUAGES
from pixelforge.verify import verify_project
from pixelforge.verify_text import VERIFY_TEXT_LANGUAGES, render_verify_text

_TITLES = {
    "en": "static project verification",
    "tg": "санҷиши статикии лоиҳа",
    "ru": "статическая проверка проекта",
    "uz": "loyihaning statik tekshiruvi",
    "tr": "statik proje doğrulaması",
    "es": "verificación estática del proyecto",
    "fr": "vérification statique du projet",
    "de": "statische Projektprüfung",
    "pt": "verificação estática do projeto",
    "it": "verifica statica del progetto",
    "id": "verifikasi statis proyek",
    "az": "layihənin statik yoxlanışı",
    "zh": "项目静态验证",
    "hi": "प्रोजेक्ट का स्थैतिक सत्यापन",
    "ja": "プロジェクトの静的検証",
}
_LABELS = {
    "en": ("PASS", "FAIL", "ADVISORY"),
    "tg": ("ГУЗАШТ", "НАГУЗАШТ", "ТАВСИЯ"),
    "ru": ("ПРОЙДЕНО", "НЕ ПРОЙДЕНО", "РЕКОМЕНДАЦИЯ"),
    "uz": ("O‘TDI", "O‘TMADI", "TAVSIYA"),
    "tr": ("GEÇTİ", "KALDI", "ÖNERİ"),
    "es": ("CORRECTO", "FALLO", "RECOMENDACIÓN"),
    "fr": ("RÉUSSI", "ÉCHEC", "RECOMMANDATION"),
    "de": ("BESTANDEN", "FEHLER", "EMPFEHLUNG"),
    "pt": ("APROVADO", "FALHA", "RECOMENDAÇÃO"),
    "it": ("SUPERATO", "NON SUPERATO", "RACCOMANDAZIONE"),
    "id": ("LULUS", "GAGAL", "REKOMENDASI"),
    "az": ("KEÇDİ", "KEÇMƏDİ", "TÖVSİYƏ"),
    "zh": ("通过", "未通过", "建议"),
    "hi": ("पास", "विफल", "सलाह"),
    "ja": ("合格", "不合格", "推奨事項"),
}
_CASES = ("healthy", "advisory", "blocked", "unknown", "invalid-json", "javascript")


def _project(root, case):
    project = root / "synthetic-private-project"
    if case == "unknown":
        return project
    project.mkdir()
    if case == "invalid-json":
        (project / "package.json").write_text('{"broken": synthetic-private-value}', encoding="utf-8")
        return project
    manifest = {"name": "synthetic-private-name", "scripts": {"build": "synthetic-never-run"}}
    if case != "javascript":
        manifest["dependencies"] = {"phaser": "3.90.0"}
        (project / "index.html").write_text(
            '<script type="module" src="./src/'
            + ('synthetic-private-module.js' if case == 'blocked' else 'main.js') + '"></script>',
            encoding="utf-8",
        )
    if case == "blocked":
        manifest["scripts"]["build"] = " "
    (project / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    (project / "src").mkdir()
    (project / "src" / "main.js").write_text("// synthetic-private-content\n", encoding="utf-8")
    if case not in {"advisory", "blocked"}:
        (project / "package-lock.json").write_text("{}", encoding="utf-8")
    return project


def _snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_supported_languages():
    assert VERIFY_TEXT_LANGUAGES == GUIDE_LANGUAGES == tuple(_TITLES)


@pytest.mark.parametrize("case", _CASES)
@pytest.mark.parametrize("language", VERIFY_TEXT_LANGUAGES)
def test_verify_localized_status_uses_existing_checks(language, case, monkeypatch, tmp_path, capsys):
    project = _project(tmp_path, case)
    before = _snapshot(tmp_path)
    expected = verify_project(project).as_dict()
    calls = []
    original = os.getenv

    def no_model_settings(key, default=None):
        assert not key.startswith("PIXELFORGE_"), "verify must not read model settings"
        return original(key, default)

    def verify_once(path):
        calls.append(path)
        return verify_project(path)

    def forbidden(*args, **kwargs):
        raise AssertionError("static verification must not start a workspace or model runtime")

    monkeypatch.setattr(cli, "verify_project", verify_once)
    monkeypatch.setattr(os, "getenv", no_model_settings)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "AgentRuntime", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project), "--lang", language])
    if expected["ok"]:
        cli.main()
    else:
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == render_verify_text(expected, language) + "\n"
    assert captured.err == ""
    assert calls == [project]
    assert _TITLES[language] in captured.out.splitlines()[0]
    assert "--lang" in captured.out and "JSON" in captured.out
    assert "synthetic-private" not in captured.out and str(tmp_path) not in captured.out
    assert all(name not in captured.out for name in ("package.json", "index.html", "main.js", "package-lock.json"))
    pass_label, fail_label, advisory_label = _LABELS[language]
    status_lines = [line for line in captured.out.splitlines() if line.startswith("  [")]
    assert len(status_lines) == len(expected["checks"])
    # The advisory lockfile does not change the gate or count as blocking.
    counts = (sum(check["ok"] is True for check in expected["checks"]),
              sum(not check["ok"] and check["name"] != "lockfile" for check in expected["checks"]),
              sum(not check["ok"] and check["name"] == "lockfile" for check in expected["checks"]))
    assert tuple(sum(line.startswith(f"  [{label}] ") for line in status_lines)
                 for label in (pass_label, fail_label, advisory_label)) == counts
    if case == "advisory":
        assert expected["ok"] and counts[1:] == (0, 1)
    if case == "blocked":
        assert not expected["ok"] and counts[1:] == (2, 1)
        assert any("synthetic-private-module" in check["detail"] for check in expected["checks"])
    if case in {"unknown", "invalid-json"}:
        assert len(status_lines) == 1 and counts == (0, 1, 0)
    assert _snapshot(tmp_path) == before


@pytest.mark.parametrize("case", _CASES)
def test_verify_default_json_matches_exact_result(case, monkeypatch, tmp_path, capsys):
    project = _project(tmp_path, case)
    expected = verify_project(project).as_dict()
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project)])
    if expected["ok"]:
        cli.main()
    else:
        with pytest.raises(SystemExit) as error:
            cli.main()
        assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == json.dumps(expected, indent=2) + "\n"
    assert captured.err == ""


@pytest.mark.parametrize("language", VERIFY_TEXT_LANGUAGES)
def test_only_recognized_categories_and_recorded_outcome_are_used(language):
    names = ("workspace", "file_count", "package_json", "package_json_size", "dependency_maps",
             "phaser_dependency", "package_name", "build_script", "entrypoint", "lockfile", "html_entry")
    result = {"ok": False, "project_type": "synthetic-private-type", "checks": [
        {"name": name, "ok": False, "detail": "synthetic-private-detail"} for name in names
    ] + [{"name": "synthetic-private-check", "ok": True, "detail": "synthetic-private-text"},
         {"name": "workspace", "ok": "synthetic-private-bool"}],
        "diagnostics": ["synthetic-private-diagnostic"], "path": "synthetic-private-path"}
    text = render_verify_text(result, language)
    assert "synthetic-private" not in text
    _, fail_label, advisory_label = _LABELS[language]
    status_lines = [line for line in text.splitlines() if line.startswith("  [")]
    assert len(status_lines) == 11 and len(set(status_lines)) == 11
    assert sum(line.startswith(f"  [{fail_label}] ") for line in status_lines) == 10
    assert sum(line.startswith(f"  [{advisory_label}] ") for line in status_lines) == 1
    # Preserve top-level status rather than inferring it from visible rows.
    passed = render_verify_text({**result, "ok": True}, language)
    assert text.splitlines()[1] != passed.splitlines()[1]
    assert text.splitlines()[2:] == passed.splitlines()[2:]


@pytest.mark.parametrize("args", [["--lang", "unsupported"], ["--lang"], ["--workspace", ""]])
def test_invalid_options_stop_before_verify(args, monkeypatch, capsys):
    def forbidden(*a, **k):
        raise AssertionError("invalid options must not inspect project")

    monkeypatch.setattr(cli, "verify_project", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic", *args])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    assert not capsys.readouterr().out


def test_ascii_terminal_failure_explains_json_fallback(monkeypatch, tmp_path, capsys):
    project = _project(tmp_path, "healthy")
    stream = TextIOWrapper(BytesIO(), encoding="ascii", write_through=True)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project), "--language", "tg"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    assert not stream.buffer.getvalue()
    assert capsys.readouterr().err == "PixelForge verify: use a UTF-8 terminal or omit --lang for JSON.\n"
