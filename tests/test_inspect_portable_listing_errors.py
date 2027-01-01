"""Portable file listings must not silently omit an unreadable subtree."""

import errno
import json
import os
import sys
from pathlib import Path

import pytest

from pixelforge.cli import main
from pixelforge.workspace import Workspace


@pytest.fixture
def portable_project(tmp_path, monkeypatch):
    project = tmp_path / "synthetic-private-project"
    project.mkdir()
    (project / "visible.txt").touch()
    assets = project / "assets"
    assets.mkdir()
    (assets / "texture.txt").touch()
    ignored = project / "node_modules"
    ignored.mkdir()
    (ignored / "ignored.txt").touch()
    monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: False))
    return project


@pytest.mark.parametrize("as_json", (False, True))
@pytest.mark.parametrize("error_number", (errno.EACCES, errno.EIO))
@pytest.mark.parametrize("failed_directory", (".", "assets"))
def test_portable_inspect_nontransient_scan_error_has_no_partial_output(
    as_json, error_number, failed_directory, portable_project, monkeypatch, capsys
):
    project = portable_project
    denied = project / failed_directory
    scan = os.scandir

    def fail_scandir(path):
        if not isinstance(path, int) and Path(path) == denied:
            raise OSError(error_number, "synthetic-private-diagnostic", str(denied))
        return scan(path)

    argv = ["pixelforge", "inspect", "--workspace", str(project)]
    if as_json:
        argv.append("--json")
    monkeypatch.setattr(sys, "argv", argv)
    main()
    captured = capsys.readouterr()
    expected = ["visible.txt", "assets/texture.txt"]
    assert captured.err == ""
    assert captured.out == (
        json.dumps({"files": expected}, indent=2) + "\n" if as_json else "\n".join(expected) + "\n"
    )

    monkeypatch.setattr(os, "scandir", fail_scandir)
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "PixelForge error: Project files could not be listed safely.\n"


@pytest.mark.parametrize("error_number", (errno.ENOENT, errno.ENOTDIR, errno.ELOOP))
def test_portable_inspect_keeps_transient_entry_skip(
    error_number, portable_project, monkeypatch, capsys
):
    project = portable_project
    scan = os.scandir

    def transient_entry(path):
        if not isinstance(path, int) and Path(path) == project / "assets":
            raise OSError(error_number, "synthetic-private-diagnostic", str(path))
        return scan(path)

    monkeypatch.setattr(os, "scandir", transient_entry)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "inspect", "--workspace", str(project), "--json"])
    main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out) == {"files": ["visible.txt"]}


def test_portable_inspect_still_prunes_ignored_dependencies(portable_project, monkeypatch, capsys):
    project = portable_project
    scan = os.scandir

    def skip_dependency_dir(path):
        if not isinstance(path, int) and Path(path) == project / "node_modules":
            pytest.fail("Portable listing entered an intentionally skipped dependency directory")
        return scan(path)

    monkeypatch.setattr(os, "scandir", skip_dependency_dir)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "inspect", "--workspace", str(project), "--json"])
    main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out) == {"files": ["visible.txt", "assets/texture.txt"]}
