"""Incomplete directory scans cannot support a passing static verification."""

import errno
import json
import os
import sys
from pathlib import Path

import pytest

from pixelforge.cli import main
from pixelforge.verify_text import VERIFY_TEXT_LANGUAGES, render_verify_text

_FAILURE = {
    "ok": False,
    "project_type": "unknown",
    "checks": [{
        "name": "file_count",
        "ok": False,
        "detail": "Could not count all project files.",
    }],
    "diagnostics": ["Verification stopped before deeper inspection."],
}


@pytest.mark.parametrize("language", (None, *VERIFY_TEXT_LANGUAGES))
@pytest.mark.parametrize("folder", (".", "assets"))
def test_verify_incomplete_file_count_is_not_a_pass(folder, language, tmp_path, monkeypatch, capsys):
    project = tmp_path / "synthetic-private-root"
    project.mkdir()
    (project / "package.json").write_text(
        '{"name":"demo","scripts":{"build":"never-run"}}', encoding="utf-8"
    )
    (project / "src").mkdir()
    (project / "src" / "main.js").write_text("export {};\n", encoding="utf-8")
    (project / "package-lock.json").write_text("{}", encoding="utf-8")
    (project / "assets").mkdir()
    (project / "assets" / "texture.txt").touch()
    denied = project / folder
    original = os.scandir

    def fail_scan(path):
        if not isinstance(path, int) and Path(path) == denied:
            raise PermissionError(errno.EACCES, "synthetic-private-reason", str(denied))
        return original(path)

    argv = ["pixelforge", "verify", "--workspace", str(project)]
    if language is not None:
        argv += ["--lang", language]
    monkeypatch.setattr(sys, "argv", argv)

    # Healthy positive control with the identical project and arguments.
    main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out

    # Keep the real walker; inject only the directory enumeration failure.
    monkeypatch.setattr(os, "scandir", fail_scan)
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    assert "synthetic-private" not in captured.out
    if language is None:
        assert json.loads(captured.out) == _FAILURE
    else:
        assert captured.out == render_verify_text(_FAILURE, language) + "\n"
