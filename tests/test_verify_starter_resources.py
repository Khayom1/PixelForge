"""Offline checks for the generated Phaser starter's local stylesheet import."""

import json
import sys
from pathlib import Path

import pytest

from pixelforge.cli import main


@pytest.fixture
def generated_starter(tmp_path, monkeypatch, capsys):
    output = tmp_path / "star-runner"
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "invalid-number")
    monkeypatch.setattr(
        sys, "argv",
        ["pixelforge", "init", "--name", "Star Runner", "--output", str(output)],
    )
    main()
    capsys.readouterr()
    return output


def _symlink(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError):
        pytest.skip("Test requires filesystem symlink support.")


def _verify(output, monkeypatch, capsys, expected_ok):
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(output)])
    if expected_ok:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    result = json.loads(captured.out)
    assert result["ok"] is expected_ok
    assert result["project_type"] == "phaser"
    entry = next(item for item in result["checks"] if item["name"] == "entrypoint")
    assert entry["ok"] is expected_ok
    return entry


@pytest.mark.parametrize(
    ("stylesheet", "expected_ok"),
    [
        ("regular", True),
        ("empty", True),
        ("missing", False),
        ("directory", False),
        ("file-symlink", True),
        ("missing-symlink", False),
        ("directory-symlink", False),
    ],
)
def test_cli_verify_checks_generated_starter_stylesheet(
    generated_starter, monkeypatch, capsys, stylesheet, expected_ok
):
    src = generated_starter / "src"
    css = src / "style.css"
    if stylesheet != "regular":
        css.unlink()
    if stylesheet == "empty":
        # An empty stylesheet still satisfies a side-effect-only import.
        css.touch()
    elif stylesheet == "directory":
        css.mkdir()
    elif stylesheet.endswith("-symlink"):
        target = src / "style-target.css"
        if stylesheet == "file-symlink":
            target.write_text("body {}", encoding="utf-8")
        elif stylesheet == "directory-symlink":
            target.mkdir()
        _symlink(css, target)

    entry = _verify(generated_starter, monkeypatch, capsys, expected_ok)
    if expected_ok:
        assert entry["detail"] == "src/main.js exists."
    else:
        assert "src/style.css" in entry["detail"]

    if stylesheet == "missing":
        assert not css.exists()
    elif stylesheet == "empty":
        assert css.read_bytes() == b""
    elif stylesheet.endswith("-symlink"):
        assert css.is_symlink()


@pytest.mark.parametrize("encoding", ["crlf", "bom", "bom-crlf"])
def test_cli_verify_recognizes_starter_newline_variants(
    generated_starter, monkeypatch, capsys, encoding
):
    src = generated_starter / "src"
    entry = src / "main.js"
    content = entry.read_bytes().replace(b"\r\n", b"\n")
    if "crlf" in encoding:
        content = content.replace(b"\n", b"\r\n")
    if "bom" in encoding:
        content = b"\xef\xbb\xbf" + content
    entry.write_bytes(content)
    (src / "style.css").unlink()
    assert "src/style.css" in _verify(generated_starter, monkeypatch, capsys, False)["detail"]


@pytest.mark.parametrize(
    "custom_js",
    [
        "export {};",
        "import Phaser from 'phaser';\nexport {};\n",
        "/*\nimport Phaser from 'phaser';\nimport './style.css';\n*/\nexport {};",
    ],
)
def test_cli_verify_does_not_require_starter_css_for_custom_entrypoints(
    generated_starter, monkeypatch, capsys, custom_js
):
    src = generated_starter / "src"
    (src / "style.css").unlink()
    (src / "main.js").write_text(custom_js, encoding="utf-8")
    assert _verify(generated_starter, monkeypatch, capsys, True)["detail"] == "src/main.js exists."


def test_cli_verify_does_not_read_symlinked_entrypoint_contents(
    generated_starter, monkeypatch, capsys
):
    src = generated_starter / "src"
    target = src / "actual-main.js"
    entry = src / "main.js"
    entry.rename(target)
    _symlink(entry, target)
    (src / "style.css").unlink()
    # Retain the existing entrypoint check and avoid inspecting arbitrary link targets.
    assert _verify(generated_starter, monkeypatch, capsys, True)["detail"] == "src/main.js exists."


def test_cli_verify_starter_stylesheet_failure_keeps_localized_entrypoint(
    generated_starter, monkeypatch, capsys
):
    (generated_starter / "src" / "style.css").unlink()
    monkeypatch.setattr(
        sys, "argv",
        ["pixelforge", "verify", "--workspace", str(generated_starter), "--lang", "en"],
    )
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    assert "Game entry point" in captured.out
    assert "FAIL" in next(line for line in captured.out.splitlines() if "Game entry point" in line)
    assert "src/style.css" not in captured.out
