import sys
from io import BytesIO, TextIOWrapper
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.verify import verify_project
from pixelforge.verify_text import VERIFY_TEXT_LANGUAGES, render_verify_failure

_MARKERS = {
    "en": "Static verification could not finish; no result was produced.",
    "tg": "Санҷиши статикӣ ба анҷом нарасид; натиҷа ҳосил нашуд.",
    "ru": "Статическую проверку не удалось завершить; результат не получен.",
    "uz": "Statik tekshiruv tugamadi; natija olinmadi.",
    "tr": "Statik doğrulama tamamlanamadı; sonuç üretilemedi.",
    "es": "No se pudo terminar la verificación estática; no se obtuvo ningún resultado.",
    "fr": "La vérification statique n’a pas pu se terminer ; aucun résultat n’a été produit.",
    "de": "Die statische Prüfung konnte nicht abgeschlossen werden; es wurde kein Ergebnis erzeugt.",
    "pt": "Não foi possível concluir a verificação estática; não foi produzido qualquer resultado.",
    "it": "Non è stato possibile completare la verifica statica; non è stato prodotto alcun risultato.",
    "id": "Verifikasi statis tidak dapat diselesaikan; tidak ada hasil pemeriksaan.",
    "az": "Statik yoxlamanı tamamlamaq mümkün olmadı; nəticə əldə edilmədi.",
    "zh": "静态验证未能完成；未生成结果。",
    "hi": "स्थैतिक सत्यापन पूरा नहीं हो सका; कोई परिणाम तैयार नहीं हुआ।",
    "ja": "静的検証を完了できませんでした。結果は生成されていません。",
}
_EXISTING_ERRORS = (ValueError, RuntimeError, OSError, PermissionError)


def test_every_supported_locale_has_an_explicit_failure_message():
    assert tuple(_MARKERS) == VERIFY_TEXT_LANGUAGES
    messages = [render_verify_failure(lang) for lang in VERIFY_TEXT_LANGUAGES]
    assert len(set(messages)) == len(VERIFY_TEXT_LANGUAGES)
    for lang, message in zip(VERIFY_TEXT_LANGUAGES, messages, strict=True):
        assert message.startswith("PixelForge: " + _MARKERS[lang])
        assert "\n" not in message


@pytest.mark.parametrize("error_type", _EXISTING_ERRORS)
@pytest.mark.parametrize("language", VERIFY_TEXT_LANGUAGES)
def test_localized_exception_redacts_existing_diagnostic_and_preserves_exit(
    error_type, language, monkeypatch, tmp_path, capsys
):
    private = tmp_path / "synthetic-private-workspace"
    raw = f"synthetic-private-error {private}\nsynthetic-another-line"
    calls = []

    def stopped(path):
        calls.append(path)
        raise error_type(raw)

    def forbidden(*a, **kw):
        raise AssertionError("exception presentation must not construct provider or workspace")

    monkeypatch.setattr(cli, "verify_project", stopped)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "AgentRuntime", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(private), "--lang", language])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == render_verify_failure(language) + "\n"
    assert _MARKERS[language] in captured.err
    assert "synthetic-private" not in captured.err and "synthetic-another-line" not in captured.err
    assert str(tmp_path) not in captured.err
    assert calls == [private] and not list(tmp_path.iterdir())


@pytest.mark.parametrize("error_type", _EXISTING_ERRORS)
def test_default_exception_keeps_legacy_stderr_and_exit(error_type, monkeypatch, capsys):
    raw = "synthetic-original-detail\nsynthetic-continuation"

    def stopped(path):
        raise error_type(raw)

    monkeypatch.setattr(cli, "verify_project", stopped)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"PixelForge error: {raw}\n"


def test_actual_local_resolution_failure_is_redacted(monkeypatch, tmp_path, capsys):
    loop = tmp_path / "synthetic-private-loop"
    try:
        loop.symlink_to(loop.name)
    except (OSError, NotImplementedError):
        pytest.skip("This platform cannot create a disposable symlink fixture.")
    # Python versions differ in whether non-strict resolve raises on a loop.
    try:
        verify_project(loop)
    except (ValueError, RuntimeError, OSError) as original:
        raw = str(original)
    else:
        pytest.skip("This platform reports the loop as an ordinary unavailable project.")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(loop), "--language", "tg"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 1
    report = capsys.readouterr()
    assert report.out == "" and report.err == render_verify_failure("tg") + "\n"
    assert raw not in report.err and str(loop) not in report.err
    assert loop.is_symlink() and loop.readlink() == Path(loop.name)


@pytest.mark.parametrize("errors", ["strict", "backslashreplace"])
def test_legacy_ascii_stderr_preserves_failure_with_readable_fallback(errors, monkeypatch, capsys):
    raw = BytesIO()
    stderr = TextIOWrapper(raw, encoding="ascii", errors=errors, write_through=True)

    def stopped(path):
        raise OSError("synthetic-private-error")

    monkeypatch.setattr(cli, "verify_project", stopped)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic", "--lang", "tg"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stderr", stderr)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
    assert capsys.readouterr().out == ""
    assert raw.getvalue() == (
        b"PixelForge verify: static verification failed; no result was produced. "
        b"Use a UTF-8 terminal for a localized error.\n"
    )
