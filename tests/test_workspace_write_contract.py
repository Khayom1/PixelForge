"""Local text write preservation and fixed-error regression fixtures."""

import os

import pytest

from pixelforge.tools import build_registry
from pixelforge.workspace import Workspace, WorkspaceError


@pytest.fixture(params=["descriptor", "portable"])
def workspace(request, tmp_path, monkeypatch):
    if request.param == "descriptor":
        if not Workspace._supports_descriptor_paths():
            pytest.skip("descriptor-relative paths unavailable")
    else:
        monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: False))
        monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: False))
    return Workspace(tmp_path)


def test_internal_temporary_write_paths_are_not_model_files(workspace):
    hidden = workspace.root / ".pixelforge-write-incomplete"
    hidden.write_text("synthetic incomplete bytes", encoding="utf-8")
    workspace.write_text("ordinary.txt", "valid")
    registry = build_registry(workspace)
    assert workspace.list_files() == ["ordinary.txt"]
    assert registry.execute("read_text_file", '{"path":".pixelforge-write-incomplete"}')["ok"] is False
    assert registry.execute("write_text_file", '{"path":".pixelforge-write-incomplete","content":"new"}')["ok"] is False
    assert hidden.read_text(encoding="utf-8") == "synthetic incomplete bytes"


@pytest.mark.skipif(not hasattr(os, "link"), reason="hard links unavailable")
def test_existing_linked_target_is_not_silently_replaced(workspace):
    original = workspace.root / "original.txt"
    original.write_text("keep", encoding="utf-8")
    alias = workspace.root / "alias.txt"
    os.link(original, alias)
    with pytest.raises(WorkspaceError, match="Hard-linked"):
        workspace.write_text("alias.txt", "changed")
    assert original.read_text() == alias.read_text() == "keep"
    assert os.path.samefile(original, alias)


def test_invalid_utf8_content_leaves_old_file_unchanged(workspace):
    workspace.write_text("notes.txt", "original")
    with pytest.raises(WorkspaceError, match="^Only UTF-8 text content is supported.$"):
        workspace.write_text("notes.txt", "\ud800")
    assert (workspace.root / "notes.txt").read_text() == "original"


def test_atomic_write_fsync_failure_preserves_original_and_hides_native_details(workspace, monkeypatch):
    workspace.write_text("notes.txt", "original")

    def fail(_fd):
        raise OSError(5, "private-native-canary", "/synthetic/local/file")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(WorkspaceError, match="^Could not write project file.$"):
        workspace.write_text("notes.txt", "replacement")
    assert (workspace.root / "notes.txt").read_text() == "original"
    assert sorted(p.name for p in workspace.root.iterdir()) == ["notes.txt"]


def test_short_write_preserves_original_and_cleans_temp(workspace, monkeypatch):
    workspace.write_text("notes.txt", "original")

    class ShortWriter:
        def __init__(self, actual):
            self.actual = actual
            self.name = getattr(actual, "name", None)
        def __enter__(self):
            self.actual.__enter__()
            return self
        def __exit__(self, *args):
            return self.actual.__exit__(*args)
        def write(self, data):
            return self.actual.write(data[:1])
        def flush(self):
            return self.actual.flush()
        def fileno(self):
            return self.actual.fileno()

    if workspace._supports_descriptor_paths():
        real = os.fdopen
        monkeypatch.setattr(os, "fdopen", lambda *a, **kw: ShortWriter(real(*a, **kw)))
    else:
        import tempfile
        real = tempfile.NamedTemporaryFile
        monkeypatch.setattr(tempfile, "NamedTemporaryFile", lambda *a, **kw: ShortWriter(real(*a, **kw)))
    with pytest.raises(WorkspaceError, match="^Could not write complete project file.$"):
        workspace.write_text("notes.txt", "replacement")
    assert (workspace.root / "notes.txt").read_text() == "original"
    assert sorted(p.name for p in workspace.root.iterdir()) == ["notes.txt"]


def test_valid_empty_and_unicode_replacement_remain_supported(workspace):
    assert workspace.write_text("src/notes.txt", "Салом 🌲") == "src/notes.txt"
    assert workspace.read_text("src/notes.txt") == "Салом 🌲"
    assert workspace.write_text("src/notes.txt", "") == "src/notes.txt"
    assert (workspace.root / "src/notes.txt").read_bytes() == b""
    assert workspace.list_files() == ["src/notes.txt"]


def test_symlink_loop_has_fixed_tool_error_without_native_path(workspace):
    loop = workspace.root / "loop.txt"
    try:
        loop.symlink_to(loop.name)
    except (NotImplementedError, OSError):
        pytest.skip("symbolic links unavailable")
    registry = build_registry(workspace)
    result = registry.execute("write_text_file", '{"path":"loop.txt","content":"new"}')
    assert result["ok"] is False
    assert result["error"] in {"Path cannot be resolved safely.", "Symlinks are not allowed."}
    assert loop.is_symlink()


@pytest.mark.parametrize("limit", [None, False, -1, 1.5, "8"])
def test_invalid_direct_write_budget_refused_before_io(workspace, limit):
    with pytest.raises(WorkspaceError, match="^max_bytes must be a non-negative integer.$"):
        workspace.write_text("notes.txt", "fixture", max_bytes=limit)
    assert not (workspace.root / "notes.txt").exists()


def test_direct_utf8_budget_counts_bytes_and_supports_exact_limit(workspace):
    assert workspace.write_text("notes.txt", "é🌲", max_bytes=6) == "notes.txt"
    with pytest.raises(WorkspaceError, match="write limit"):
        workspace.write_text("notes.txt", "é🌲x", max_bytes=6)
    assert (workspace.root / "notes.txt").read_text(encoding="utf-8") == "é🌲"


def test_failed_temp_cleanup_is_fixed_and_never_reports_success(workspace, monkeypatch):
    workspace.write_text("notes.txt", "original")
    original_unlink = os.unlink
    descriptor_ids = []
    open_parent = workspace._open_parent_directory

    def record(*args, **kwargs):
        descriptor, filename = open_parent(*args, **kwargs)
        descriptor_ids.append(descriptor)
        return descriptor, filename

    def fail_fsync(_fd):
        raise OSError(5, "synthetic-fsync-canary")

    def fail_unlink(path, *args, **kwargs):
        if ".pixelforge-write-" in str(path):
            raise OSError(5, "synthetic-cleanup-canary", "/synthetic/private/path")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr(workspace, "_open_parent_directory", record)
    monkeypatch.setattr(os, "fsync", fail_fsync)
    monkeypatch.setattr(os, "unlink", fail_unlink)
    with pytest.raises(WorkspaceError, match="^Could not clean up incomplete project file.$"):
        workspace.write_text("notes.txt", "replacement")
    assert (workspace.root / "notes.txt").read_text() == "original"
    for descriptor in descriptor_ids:
        with pytest.raises(OSError):
            os.fstat(descriptor)
    leftovers = list(workspace.root.glob(".pixelforge-write-*"))
    assert len(leftovers) == 1
    assert workspace.list_files() == ["notes.txt"]
    original_unlink(leftovers[0])


def test_failed_directory_creation_returns_fixed_error(workspace, monkeypatch):
    def fail(*_args, **_kwargs):
        raise OSError(5, "synthetic-prepare-canary", "/synthetic/private/path")

    if workspace._supports_descriptor_paths():
        monkeypatch.setattr(workspace, "_open_parent_directory", fail)
    else:
        from pathlib import Path

        monkeypatch.setattr(Path, "mkdir", fail)
    with pytest.raises(WorkspaceError, match="^Could not prepare output directory.$"):
        workspace.write_text("nested/notes.txt", "new")
    assert not (workspace.root / "nested").exists()


def test_atomic_replace_failure_preserves_destination(workspace, monkeypatch):
    workspace.write_text("notes.txt", "original")
    descriptor = workspace._supports_descriptor_paths()

    def fail(*_args, **_kwargs):
        raise OSError(5, "synthetic-replacement-canary", "/synthetic/private/path")

    # Replacing the stdlib function changes capability detection by identity.
    monkeypatch.setattr(workspace, "_supports_descriptor_paths", lambda: descriptor)
    monkeypatch.setattr(os, "rename" if descriptor else "replace", fail)
    with pytest.raises(WorkspaceError, match="^Could not write project file.$"):
        workspace.write_text("notes.txt", "replacement")
    assert (workspace.root / "notes.txt").read_text() == "original"
    assert sorted(p.name for p in workspace.root.iterdir()) == ["notes.txt"]


def test_failed_descriptor_stream_open_does_not_leak_owned_fd(tmp_path, monkeypatch):
    if not Workspace._supports_descriptor_paths():
        pytest.skip("descriptor-relative paths unavailable")
    workspace = Workspace(tmp_path)
    opened = []

    def fail(fd, *_args, **_kwargs):
        opened.append(fd)
        raise OSError(5, "synthetic-stream-canary")

    monkeypatch.setattr(os, "fdopen", fail)
    with pytest.raises(WorkspaceError, match="^Could not write project file.$"):
        workspace.write_text("notes.txt", "new")
    assert len(opened) == 1
    with pytest.raises(OSError):
        os.fstat(opened[0])
    assert list(workspace.root.iterdir()) == []
