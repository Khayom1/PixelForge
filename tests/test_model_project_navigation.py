"""Bounded, read-only model navigation over actual local project fixtures."""

import json
import os
import socket
import subprocess
import urllib.request

import pytest

from pixelforge import workspace as workspace_module
from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_registry, build_review_registry
from pixelforge.workspace import Workspace

SCAN_LIMIT_ERROR = "Project listing scan limit reached. Choose a narrower directory."
DEPTH_LIMIT_ERROR = "Project listing depth limit reached. Choose a narrower directory."
SELECTED_DIRECTORY_ERROR = "Listing directory does not exist or is not an ordinary directory."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*_args, **_kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)


@pytest.fixture(params=["descriptor", "portable"])
def project(request, tmp_path, monkeypatch):
    if request.param == "descriptor":
        if not Workspace._supports_descriptor_listing() or os.scandir not in os.supports_fd:
            pytest.skip("bounded descriptor listing unavailable")
    else:
        monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: False))
    return Workspace(tmp_path / "project")


def test_exact_legacy_limit_and_proven_truncation(project):
    for i in range(200):
        (project.root / f"file-{i:03}.txt").touch()
    registry = build_review_registry(project)
    expected = [f"file-{i:03}.txt" for i in range(200)]
    assert registry.execute("list_project_files", "{}") == {
        "ok": True, "result": {"files": expected},
    }
    (project.root / "file-200.txt").touch()
    assert registry.execute("list_project_files", "{}") == {
        "ok": True, "result": {"files": expected, "truncated": True},
    }
    # Operator path is unchanged; it still returns the requested lookahead.
    assert project.list_files(limit=201) == [*expected, "file-200.txt"]


def test_explicit_directory_returns_workspace_relative_names_and_legacy_order(project):
    for name in ("root-z.txt", "root-a.txt", "src/main.js", "src/ui/panel.js",
                 "assets/tiles.txt", "src/dist/hidden.js"):
        project.write_text(name, "fixture")
    expected_root = project.list_files()
    for builder in (build_registry, build_review_registry):
        registry = builder(project)
        assert registry.execute("list_project_files", "{}") == {
            "ok": True, "result": {"files": expected_root},
        }
        assert registry.execute("list_project_files", '{"directory":"."}') == {
            "ok": True, "result": {"files": expected_root},
        }
        focused = registry.execute("list_project_files", '{"directory":"src"}')
        assert focused == {
            "ok": True, "result": {"files": ["src/main.js", "src/ui/panel.js"]},
        }
        assert registry.execute("read_text_file", '{"path":"src/ui/panel.js"}') == {
            "ok": True, "result": {"path": "src/ui/panel.js", "content": "fixture"},
        }


@pytest.mark.parametrize("requested", [
    "../outside", "/synthetic-private-path", r"src\..\outside", "",
    ".git", ".pixelforge", "node_modules", "dist", "src/.pixelforge-stage-hidden",
    "ordinary.txt", "missing",
])
def test_unsafe_or_unavailable_scope_fails_without_mutation(project, requested):
    for directory in (".git", ".pixelforge", "node_modules", "dist", "src/.pixelforge-stage-hidden"):
        (project.root / directory).mkdir(parents=True)
        (project.root / directory / "synthetic-private.txt").write_text("fixture")
    project.write_text("ordinary.txt", "ordinary")
    registry = build_review_registry(project)
    response = registry.execute("list_project_files", json.dumps({"directory": requested}))
    assert response["ok"] is False
    assert "synthetic-private" not in response["error"]
    assert "undeclared fields" not in response["error"]
    assert (project.root / "ordinary.txt").read_text() == "ordinary"


def test_empty_existing_scope_is_success_but_missing_scope_is_not(project):
    (project.root / "empty").mkdir()
    registry = build_review_registry(project)
    assert registry.execute("list_project_files", '{"directory":"empty"}') == {
        "ok": True, "result": {"files": []},
    }
    assert registry.execute("list_project_files", '{"directory":"missing"}') == {
        "ok": False, "error": SELECTED_DIRECTORY_ERROR,
    }


def test_scan_bound_is_fixed_failure_not_partial_success(project, monkeypatch):
    project.write_text("visible.txt", "fixture")
    project.write_text("src/main.js", "fixture")
    for name in (".git", "node_modules", "dist"):
        (project.root / name).mkdir()
    monkeypatch.setattr(workspace_module, "MODEL_LIST_SCAN_LIMIT", 3, raising=False)
    registry = build_review_registry(project)
    assert registry.execute("list_project_files", "{}") == {
        "ok": False, "error": SCAN_LIMIT_ERROR,
    }
    assert registry.execute("list_project_files", '{"directory":"src"}') == {
        "ok": True, "result": {"files": ["src/main.js"]},
    }


def test_scan_stops_after_lookahead_and_closes_iterator(project, monkeypatch):
    for index in range(9):
        (project.root / f"file-{index}.txt").touch()
    monkeypatch.setattr(workspace_module, "MODEL_LIST_SCAN_LIMIT", 4, raising=False)
    descriptor = project._supports_descriptor_listing()
    original = os.scandir
    counts = {"visited": 0, "closed": 0}

    class Counting:
        def __init__(self, entries):
            self.entries = entries

        def __enter__(self):
            self.entries.__enter__()
            return self

        def __exit__(self, *args):
            counts["closed"] += 1
            return self.entries.__exit__(*args)

        def __iter__(self):
            return self

        def __next__(self):
            item = next(self.entries)
            counts["visited"] += 1
            return item

        def close(self):
            counts["closed"] += 1
            self.entries.close()

    monkeypatch.setattr(Workspace, "_supports_descriptor_scan", staticmethod(lambda: descriptor),
                        raising=False)
    monkeypatch.setattr(os, "scandir", lambda directory: Counting(original(directory)))
    response = build_review_registry(project).execute("list_project_files", "{}")
    assert response == {"ok": False, "error": SCAN_LIMIT_ERROR}
    assert counts == {"visited": 5, "closed": 1}


def test_actual_default_scan_boundary(project):
    for index in range(4096):
        (project.root / f"file-{index:04}.txt").touch()
    registry = build_review_registry(project)
    response = registry.execute("list_project_files", "{}")
    assert response["ok"] is True
    assert response["result"]["truncated"] is True
    assert len(response["result"]["files"]) == 200
    (project.root / "extra.txt").touch()
    assert registry.execute("list_project_files", "{}") == {
        "ok": False, "error": SCAN_LIMIT_ERROR,
    }


def test_depth_bound_reports_failure_and_closes_directories(project, monkeypatch):
    # Keep the fixture small while exercising a real nested directory chain.
    monkeypatch.setattr(workspace_module, "MODEL_LIST_DEPTH_LIMIT", 3, raising=False)
    project.write_text("a/b/c/file.txt", "fixture")
    registry = build_review_registry(project)
    assert registry.execute("list_project_files", "{}") == {
        "ok": True, "result": {"files": ["a/b/c/file.txt"]},
    }
    (project.root / "a/b/c/d").mkdir()
    assert registry.execute("list_project_files", "{}") == {
        "ok": False, "error": DEPTH_LIMIT_ERROR,
    }


def test_static_symlink_scope_never_lists_outside(project, tmp_path):
    outside = tmp_path / "synthetic-sibling"
    outside.mkdir()
    (outside / "private-canary.txt").write_text("synthetic")
    try:
        (project.root / "link").symlink_to(outside, target_is_directory=True)
    except (NotImplementedError, OSError):
        pytest.skip("symbolic links unavailable")
    project.write_text("known.txt", "fixture")
    registry = build_review_registry(project)
    assert registry.execute("list_project_files", "{}") == {
        "ok": True, "result": {"files": ["known.txt"]},
    }
    response = registry.execute("list_project_files", '{"directory":"link"}')
    assert response["ok"] is False
    assert "private-canary" not in json.dumps(response)
    assert "undeclared fields" not in response["error"]


@pytest.mark.skipif(not Workspace._supports_descriptor_listing() or os.scandir not in os.supports_fd,
                    reason="descriptor scan unavailable")
@pytest.mark.parametrize("requested", [{}, {"directory": "nested"}])
def test_descriptor_directory_swap_never_redirects_model_listing(tmp_path, monkeypatch, requested):
    workspace = Workspace(tmp_path / "workspace")
    nested = workspace.root / "nested"
    nested.mkdir()
    (nested / "original.txt").write_text("fixture")
    sibling = tmp_path / "synthetic-sibling"
    sibling.mkdir()
    (sibling / "private-canary.txt").write_text("fixture")
    workspace.write_text("root.txt", "fixture")
    backup = workspace.root / "nested-original"
    original_open = os.open
    replaced = False

    def replace_before_open(path, flags, mode=0o777, *, dir_fd=None):
        nonlocal replaced
        if path == "nested" and dir_fd is not None and not replaced:
            nested.rename(backup)
            nested.symlink_to(sibling, target_is_directory=True)
            replaced = True
        if dir_fd is None:
            return original_open(path, flags, mode)
        return original_open(path, flags, mode, dir_fd=dir_fd)

    monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: True))
    monkeypatch.setattr(os, "open", replace_before_open)
    try:
        result = build_review_registry(workspace).execute("list_project_files", json.dumps(requested))
        assert replaced
        assert "private-canary" not in json.dumps(result)
        if requested:
            assert result == {"ok": False, "error": SELECTED_DIRECTORY_ERROR}
        else:
            assert result == {"ok": True, "result": {"files": ["root.txt"]}}
    finally:
        if nested.is_symlink():
            nested.unlink()
        if backup.exists():
            backup.rename(nested)
    assert (sibling / "private-canary.txt").read_text() == "fixture"


def test_actual_scripted_agent_narrows_truncated_listing(tmp_path):
    workspace = Workspace(tmp_path)
    for index in range(201):
        (workspace.root / f"file-{index:03}.txt").touch()
    workspace.write_text("src/main.js", "synthetic code")
    original = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))

    class Provider:
        def __init__(self):
            self.calls = 0

        def complete(self, messages, schemas):
            self.calls += 1
            listing = next(tool["function"] for tool in schemas
                           if tool["function"]["name"] == "list_project_files")
            assert listing["parameters"]["properties"]["directory"] == {"type": "string"}
            if self.calls == 1:
                action = ("list_project_files", {})
            elif self.calls == 2:
                root = json.loads(messages[-1]["content"])
                assert root["ok"] and root["result"]["truncated"] is True
                assert len(root["result"]["files"]) == 200
                action = ("list_project_files", {"directory": "src"})
            elif self.calls == 3:
                assert json.loads(messages[-1]["content"]) == {
                    "ok": True, "result": {"files": ["src/main.js"]},
                }
                action = ("read_text_file", {"path": "src/main.js"})
            else:
                assert json.loads(messages[-1]["content"]) == {
                    "ok": True, "result": {"path": "src/main.js", "content": "synthetic code"},
                }
                return ModelReply("Read selected source.", [])
            name, parameters = action
            return ModelReply("", [{
                "id": f"local-{self.calls}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(parameters)},
            }])

    provider = Provider()
    agent = AgentRuntime(provider, build_review_registry(workspace))
    assert agent.run("Inspect the selected source folder.") == "Read selected source."
    assert provider.calls == 4
    assert sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*")) == original


def _fd_count():
    if not os.path.isdir("/proc/self/fd"):
        return None
    return len(os.listdir("/proc/self/fd"))


def test_real_default_depth_boundary_and_narrower_scope_recovery(project):
    parts = ["d"] * 64
    filename = "/".join([*parts, "leaf.txt"])
    project.write_text(filename, "fixture")
    registry = build_review_registry(project)
    before = _fd_count()
    assert registry.execute("list_project_files", "{}") == {
        "ok": True, "result": {"files": [filename]},
    }
    assert _fd_count() == before
    (project.root / "/".join([*parts, "extra"])).mkdir()
    assert registry.execute("list_project_files", "{}") == {
        "ok": False, "error": DEPTH_LIMIT_ERROR,
    }
    assert _fd_count() == before
    # The descendant limit is relative to the selected narrower scope.
    assert registry.execute("list_project_files", '{"directory":"d"}') == {
        "ok": True, "result": {"files": [filename]},
    }
    assert _fd_count() == before


def test_scope_path_limits_fail_before_traversal(project):
    registry = build_review_registry(project)
    oversized = registry.execute("list_project_files", json.dumps({"directory": "é" * 2049}))
    assert oversized == {"ok": False, "error": "Listing directory exceeds the path limit."}
    too_deep = registry.execute("list_project_files", json.dumps({"directory": "/".join(["a"] * 65)}))
    assert too_deep == {"ok": False, "error": "Listing directory exceeds the path depth limit."}


def test_scan_io_failure_does_not_return_accumulated_partial_names(project, monkeypatch):
    project.write_text("root.txt", "fixture")
    project.write_text("nested/leaf.txt", "fixture")
    nested = project.root / "nested"
    nested_id = nested.stat().st_ino, nested.stat().st_dev
    original = os.scandir
    descriptor = project._supports_descriptor_listing()

    def fail_nested(target):
        if isinstance(target, int):
            metadata = os.fstat(target)
            is_nested = (metadata.st_ino, metadata.st_dev) == nested_id
        else:
            is_nested = target == nested
        if is_nested:
            raise PermissionError(13, "synthetic-private-error", "/synthetic/private/path")
        return original(target)

    monkeypatch.setattr(Workspace, "_supports_descriptor_scan", staticmethod(lambda: descriptor))
    monkeypatch.setattr(os, "scandir", fail_nested)
    before = _fd_count()
    result = build_review_registry(project).execute("list_project_files", "{}")
    assert result == {"ok": False, "error": "Project files could not be listed safely."}
    assert _fd_count() == before


def test_available_descriptor_policy_must_not_silently_downgrade(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    # Emulate the capability gap independently of the host platform.
    monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: True))
    monkeypatch.setattr(Workspace, "_supports_descriptor_scan", staticmethod(lambda: False))

    def not_permitted(*_args):
        pytest.fail("Unexpected weaker traversal")

    monkeypatch.setattr(Workspace, "_portable_model_directory", not_permitted)
    result = build_review_registry(workspace).execute("list_project_files", "{}")
    assert result == {
        "ok": False, "error": "Bounded project listing is unavailable on this platform.",
    }


@pytest.mark.skipif(os.name != "posix", reason="invalid-byte filename fixture unavailable")
def test_invalid_utf8_filename_outside_window_is_not_sent_as_data(project):
    for index in range(200):
        (project.root / f"file-{index:03}.txt").touch()
    outside_window = os.fsencode(project.root) + b"/zzz-opaque-\xff.txt"
    in_window = os.fsencode(project.root) + b"/aaa-opaque-\xff.txt"
    try:
        fd = os.open(outside_window, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        pytest.skip("filesystem does not permit invalid-byte names")
    os.close(fd)
    registry = build_review_registry(project)
    result = registry.execute("list_project_files", "{}")
    assert result == {
        "ok": True,
        "result": {"files": [f"file-{i:03}.txt" for i in range(200)], "truncated": True},
    }
    os.rename(outside_window, in_window)
    failure = registry.execute("list_project_files", "{}")
    assert failure == {
        "ok": False,
        "error": "Project listing contains a filename that is not valid UTF-8 text.",
    }
    assert b"opaque" not in json.dumps(failure, ensure_ascii=False).encode("utf-8")
