"""Host-opt-in selected text observations, with synthetic local files only."""

import hashlib
import json
import os
import socket
import subprocess
import threading
import urllib.request

import pytest

from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import ToolRegistry, build_registry, build_review_registry
from pixelforge.workspace import Workspace, WorkspaceError
from pixelforge.workspace_change_review import (
    MAX_SELECTED_PATHS,
    MAX_SELECTED_TEXT_BYTES,
    SelectedWorkspaceChangeReview,
    create_selected_workspace_review_tool,
)

TOOL_NAME = "review_selected_workspace_changes"
SCHEMA = "pixelforge.selected_workspace_change_review.v1"
NOT_RUN = {
    "static_verification": "not_run",
    "build": "not_run",
    "gameplay": "not_run",
    "device_tests": "not_run",
}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*_args, **_kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)


def _registry(workspace, paths):
    registry = ToolRegistry()
    registry.register(create_selected_workspace_review_tool(workspace, paths))
    return registry


def _action(registry, action):
    return registry.execute(TOOL_NAME, json.dumps({"action": action}))


def _strict_wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")


def _observe_reads(workspace, monkeypatch):
    reads = []
    actual = workspace.read_text

    def read(path, max_bytes):
        reads.append((path, max_bytes))
        return actual(path, max_bytes=max_bytes)

    monkeypatch.setattr(workspace, "read_text", read)
    return reads


def _assert_fixed_envelope(result, phase):
    assert result["ok"] is True
    review = result["result"]
    assert set(review) == {"schema", "phase", "scope", "entries", "counts", "checks", "caveats"}
    assert review["schema"] == SCHEMA
    assert review["phase"] == phase
    assert review["scope"] == "host_selected_text_paths_only"
    assert review["checks"] == NOT_RUN
    assert review["caveats"] == [
        "sequential_observations_not_atomic",
        "observed_content_bytes_only",
        "unselected_content_not_examined",
    ]
    _strict_wire(result)
    return review


@pytest.mark.parametrize("paths", [
    [], ["file.txt"] * 17, "file.txt", None, [None], [""], ["."],
    ["../private-canary.txt"], ["/synthetic/private-canary.txt"],
    [r"src\private-canary.txt"], ["null\x00canary.txt"], ["bad-\udcff.txt"],
    ["a" * 4097], ["/".join(["a"] * 65)],
    [".env"], [".git/config"], [".pixelforge/traces.jsonl"], ["secret.pem"],
    ["file.txt", "./file.txt"], ["src//main.js", "src/main.js"],
])
def test_invalid_host_selection_rejected_before_content_reads(tmp_path, monkeypatch, paths):
    workspace = Workspace(tmp_path)
    reads = _observe_reads(workspace, monkeypatch)
    with pytest.raises(WorkspaceError) as error:
        create_selected_workspace_review_tool(workspace, paths)
    assert reads == []
    assert "private-canary" not in str(error.value)
    assert str(tmp_path) not in str(error.value)


def test_existing_symlink_selection_does_not_read_target(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path / "project")
    sibling = tmp_path / "private-canary.txt"
    sibling.write_text("fixture")
    try:
        (workspace.root / "selected.txt").symlink_to(sibling)
    except (NotImplementedError, OSError):
        pytest.skip("symbolic links unavailable")
    reads = _observe_reads(workspace, monkeypatch)
    with pytest.raises(WorkspaceError, match="permitted relative UTF-8 file paths"):
        create_selected_workspace_review_tool(workspace, ["selected.txt"])
    assert reads == []
    assert sibling.read_text() == "fixture"


def test_factory_locks_normalized_host_selection_without_reading_content(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("b.txt", "fixture b")
    workspace.write_text("src/a.txt", "fixture a")
    workspace.write_text("private-canary.txt", "not selected")
    reads = _observe_reads(workspace, monkeypatch)
    selected = ["./b.txt", "src//a.txt"]
    registry = _registry(workspace, selected)
    selected[:] = ["private-canary.txt"]
    schemas = registry.schemas()
    assert b"b.txt" not in _strict_wire(schemas)
    assert b"src/a.txt" not in _strict_wire(schemas)
    assert reads == []
    baseline = _assert_fixed_envelope(_action(registry, "capture"), "baseline")
    assert baseline["entries"] == [
        {"position": 1, "state": "observed"}, {"position": 2, "state": "observed"},
    ]
    assert reads == [("b.txt", MAX_SELECTED_TEXT_BYTES), ("src/a.txt", MAX_SELECTED_TEXT_BYTES)]


def test_selection_retains_lexical_host_path_not_transient_resolved_target(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "selected")
    workspace.write_text("other.txt", "other")
    original = workspace.resolve
    # Even a differing resolver result must not expand/change the lexical
    # user-selected scope; the real guarded reader rechecks it on use.
    monkeypatch.setattr(workspace, "resolve", lambda _path: workspace.root / "other.txt")
    review = SelectedWorkspaceChangeReview(workspace, ["selected.txt"])
    monkeypatch.setattr(workspace, "resolve", original)
    reads = _observe_reads(workspace, monkeypatch)
    review.capture()
    assert reads == [("selected.txt", MAX_SELECTED_TEXT_BYTES)]


def test_default_registries_do_not_activate_optional_review(tmp_path):
    workspace = Workspace(tmp_path)
    assert {tool["function"]["name"] for tool in build_review_registry(workspace).schemas()} == {
        "list_project_files", "read_text_file",
    }
    assert {tool["function"]["name"] for tool in build_registry(workspace).schemas()} == {
        "list_project_files", "read_text_file", "write_text_file",
        "create_phaser_game", "verify_project",
    }


def test_invalid_action_and_state_transitions_do_not_read_or_recapture(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")
    reads = _observe_reads(workspace, monkeypatch)
    registry = _registry(workspace, ["selected.txt"])
    for args in ({}, {"action": "unknown-private-canary"}, {"action": 2},
                 {"action": "capture", "paths": ["private-canary.txt"]}):
        response = registry.execute(TOOL_NAME, json.dumps(args))
        assert response["ok"] is False
        assert "private-canary" not in response["error"]
    assert _action(registry, "compare") == {
        "ok": False, "error": "Capture a baseline before comparing selected workspace files.",
    }
    assert reads == []
    assert _action(registry, "capture")["ok"] is True
    assert len(reads) == 1
    assert _action(registry, "capture") == {
        "ok": False, "error": "A baseline is already captured for this selected review.",
    }
    assert len(reads) == 1
    assert _action(registry, "compare")["ok"] is True
    assert len(reads) == 2


def test_actual_selected_change_matrix_has_only_ordinal_states(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path / "project")
    paths = [
        "private-same.txt", "private-change.txt", "private-create.txt",
        "private-remove.txt", "private-absent.txt", "private-binary.dat",
        "private-large.txt", "private-link.txt", "private-eol.txt",
    ]
    content = "private-content-canary"
    workspace.write_text(paths[0], content)
    workspace.write_text(paths[1], "abc")
    workspace.write_text(paths[3], "remove")
    (workspace.root / paths[5]).write_bytes(b"\xff\xfe")
    (workspace.root / paths[6]).write_bytes(b"x" * (MAX_SELECTED_TEXT_BYTES + 1))
    workspace.write_text(paths[7], "original")
    (workspace.root / paths[8]).write_bytes(b"a\r\nb\r\n")
    reads = _observe_reads(workspace, monkeypatch)
    registry = _registry(workspace, paths)
    baseline = _action(registry, "capture")
    evidence = _assert_fixed_envelope(baseline, "baseline")
    assert [entry["state"] for entry in evidence["entries"]] == [
        "observed", "observed", "missing", "observed", "missing",
        "not_utf8_text", "read_limit", "observed", "observed",
    ]
    assert evidence["counts"] == {
        "observed": 5, "missing": 2, "read_limit": 1, "not_utf8_text": 1, "unavailable": 0,
    }

    # Explicit local fixture changes between observations, not model actions.
    workspace.write_text(paths[1], "abd")
    workspace.write_text(paths[2], "new")
    (workspace.root / paths[3]).unlink()
    workspace.write_text(paths[6], "small")
    target = workspace.root / paths[7]
    target.unlink()
    unselected = workspace.root / "unselected.txt"
    unselected.write_text("unselected")
    try:
        target.symlink_to(unselected)
    except (NotImplementedError, OSError):
        target.mkdir()
    (workspace.root / paths[8]).write_bytes(b"a\nb\n")

    comparison = _action(registry, "compare")
    observed = _assert_fixed_envelope(comparison, "comparison")
    assert observed["entries"] == [
        {"position": 1, "baseline_state": "observed", "current_state": "observed", "change": "unchanged"},
        {"position": 2, "baseline_state": "observed", "current_state": "observed", "change": "changed"},
        {"position": 3, "baseline_state": "missing", "current_state": "observed", "change": "created"},
        {"position": 4, "baseline_state": "observed", "current_state": "missing", "change": "removed"},
        {"position": 5, "baseline_state": "missing", "current_state": "missing", "change": "absent"},
        {"position": 6, "baseline_state": "not_utf8_text", "current_state": "not_utf8_text", "change": "unverified"},
        {"position": 7, "baseline_state": "read_limit", "current_state": "observed", "change": "unverified"},
        {"position": 8, "baseline_state": "observed", "current_state": "unavailable", "change": "unverified"},
        {"position": 9, "baseline_state": "observed", "current_state": "observed", "change": "changed"},
    ]
    assert observed["counts"] == {
        "unchanged": 1, "changed": 2, "created": 1, "removed": 1, "absent": 1, "unverified": 3,
    }
    wire = _strict_wire([baseline, comparison])
    assert not any(path.encode() in wire for path in paths)
    assert content.encode() not in wire
    assert hashlib.sha256(content.encode()).hexdigest().encode() not in wire
    assert str(tmp_path).encode() not in wire
    assert reads == [(path, MAX_SELECTED_TEXT_BYTES) for path in paths] * 2


@pytest.mark.skipif(not hasattr(os, "link"), reason="hard links unavailable")
def test_hardlinked_selected_file_is_unverified_not_unchanged(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.write_text("original.txt", "fixture")
    os.link(workspace.root / "original.txt", workspace.root / "alias.txt")
    registry = _registry(workspace, ["alias.txt"])
    baseline = _assert_fixed_envelope(_action(registry, "capture"), "baseline")
    assert baseline["entries"] == [{"position": 1, "state": "unavailable"}]
    compared = _assert_fixed_envelope(_action(registry, "compare"), "comparison")
    assert compared["entries"] == [{
        "position": 1, "baseline_state": "unavailable", "current_state": "unavailable",
        "change": "unverified",
    }]


def test_exact_utf8_byte_budget_and_no_unchanged_claim_for_limited_read(tmp_path):
    workspace = Workspace(tmp_path)
    path = workspace.root / "selected.txt"
    path.write_bytes("é".encode() * (MAX_SELECTED_TEXT_BYTES // 2))
    registry = _registry(workspace, ["selected.txt"])
    baseline = _assert_fixed_envelope(_action(registry, "capture"), "baseline")
    assert baseline["entries"] == [{"position": 1, "state": "observed"}]
    with path.open("ab") as stream:
        stream.write(b"x")
    compared = _assert_fixed_envelope(_action(registry, "compare"), "comparison")
    assert compared["entries"] == [{
        "position": 1, "baseline_state": "observed", "current_state": "read_limit",
        "change": "unverified",
    }]


def test_maximum_selection_has_one_bounded_read_per_explicit_action(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    names = [f"file-{i:02}.txt" for i in range(MAX_SELECTED_PATHS)]
    for name in names:
        (workspace.root / name).write_bytes(b"x" * MAX_SELECTED_TEXT_BYTES)
    reads = _observe_reads(workspace, monkeypatch)
    registry = _registry(workspace, names)
    assert reads == []
    baseline = _assert_fixed_envelope(_action(registry, "capture"), "baseline")
    assert baseline["counts"]["observed"] == MAX_SELECTED_PATHS
    compared = _assert_fixed_envelope(_action(registry, "compare"), "comparison")
    assert compared["counts"]["unchanged"] == MAX_SELECTED_PATHS
    assert reads == [(name, MAX_SELECTED_TEXT_BYTES) for name in names] * 2


def test_repeat_comparison_does_not_silently_replace_baseline(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "before")
    review = SelectedWorkspaceChangeReview(workspace, ("selected.txt",))
    review.capture()
    workspace.write_text("selected.txt", "after")
    assert review.compare()["entries"][0]["change"] == "changed"
    workspace.write_text("selected.txt", "before")
    assert review.compare()["entries"][0]["change"] == "unchanged"


def test_empty_text_is_observed_not_missing(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.write_text("empty.txt", "")
    review = SelectedWorkspaceChangeReview(workspace, ["empty.txt"])
    assert review.capture()["entries"] == [{"position": 1, "state": "observed"}]
    (workspace.root / "empty.txt").unlink()
    assert review.compare()["entries"][0]["change"] == "removed"


def test_interrupted_capture_does_not_commit_partial_baseline(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("a.txt", "a")
    workspace.write_text("b.txt", "b")
    review = SelectedWorkspaceChangeReview(workspace, ["a.txt", "b.txt"])
    original = workspace.read_text
    reads = []

    def interrupted(path, max_bytes):
        reads.append(path)
        if path == "b.txt":
            raise KeyboardInterrupt()
        return original(path, max_bytes=max_bytes)

    monkeypatch.setattr(workspace, "read_text", interrupted)
    with pytest.raises(KeyboardInterrupt):
        review.capture()
    assert reads == ["a.txt", "b.txt"]
    with pytest.raises(WorkspaceError, match="Capture a baseline"):
        review.compare()
    assert reads == ["a.txt", "b.txt"]
    monkeypatch.setattr(workspace, "read_text", original)
    assert review.capture()["counts"]["observed"] == 2


def test_concurrent_action_fails_without_waiting_or_extra_reads(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")
    review = SelectedWorkspaceChangeReview(workspace, ["selected.txt"])
    original = workspace.read_text
    started = threading.Event()
    release = threading.Event()
    reads = []
    completed = []

    def blocked(path, max_bytes):
        reads.append(path)
        started.set()
        assert release.wait(5), "fixture release timed out"
        return original(path, max_bytes=max_bytes)

    monkeypatch.setattr(workspace, "read_text", blocked)
    worker = threading.Thread(target=lambda: completed.append(review.capture()))
    worker.start()
    try:
        assert started.wait(5), "fixture read did not start"
        with pytest.raises(WorkspaceError, match="already in progress"):
            review.compare()
        assert reads == ["selected.txt"]
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive()
    assert len(completed) == 1 and completed[0]["counts"]["observed"] == 1


def test_unexpected_reader_error_is_fixed_unavailable_not_path_echo(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")

    def fail(*_args, **_kwargs):
        raise WorkspaceError("synthetic-private-canary /private/path")

    monkeypatch.setattr(workspace, "read_text", fail)
    registry = _registry(workspace, ["selected.txt"])
    baseline = _assert_fixed_envelope(_action(registry, "capture"), "baseline")
    assert baseline["entries"] == [{"position": 1, "state": "unavailable"}]
    assert "private-canary" not in json.dumps(baseline)
    assert _assert_fixed_envelope(_action(registry, "compare"), "comparison")["counts"]["unverified"] == 1


def test_actual_scripted_model_review_remains_explicit_read_only(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path / "project")
    path = workspace.root / "private-selected-canary.txt"
    path.write_text("private-original-content-canary")
    unselected = workspace.root / "private-unselected-canary.txt"
    unselected.write_text("not selected")
    reads = _observe_reads(workspace, monkeypatch)
    registry = _registry(workspace, [path.name])
    assert reads == []

    def forbidden(*_args, **_kwargs):
        pytest.fail("Review action attempted unapproved file discovery or mutation")

    monkeypatch.setattr(workspace, "write_text", forbidden)
    monkeypatch.setattr(workspace, "list_files", forbidden)
    monkeypatch.setattr(workspace, "list_model_files", forbidden)
    monkeypatch.setattr(os, "scandir", forbidden)

    class ScriptedProvider:
        calls = 0

        def complete(self, messages, schemas):
            self.calls += 1
            wire = _strict_wire([messages, schemas])
            for private in (path.name, unselected.name, "private-original-content-canary",
                            "private-updated-content-canary", str(workspace.root)):
                assert private.encode() not in wire
            if self.calls == 1:
                args = {"action": "capture"}
            elif self.calls == 2:
                result = json.loads(messages[-1]["content"])
                assert result["result"]["entries"] == [{"position": 1, "state": "observed"}]
                args = {"action": "compare", "additional_selection": True}
            elif self.calls == 3:
                result = json.loads(messages[-1]["content"])
                assert result["ok"] is False
                assert len(reads) == 1
                # This is an explicit synthetic host fixture change between
                # requested observations, never an action of the review tool.
                path.write_text("private-updated-content-canary")
                args = {"action": "compare"}
            else:
                result = json.loads(messages[-1]["content"])
                assert result["result"]["counts"]["changed"] == 1
                return ModelReply("One selected observation changed.", [])
            return ModelReply("", [{
                "id": f"review-{self.calls}", "type": "function",
                "function": {"name": TOOL_NAME, "arguments": json.dumps(args)},
            }])

    trace = tmp_path / "host-trace.jsonl"
    provider = ScriptedProvider()
    agent = AgentRuntime(provider, registry, trace_path=trace)
    assert agent.run("Review the explicitly selected text evidence.") == "One selected observation changed."
    assert provider.calls == 4
    assert reads == [(path.name, MAX_SELECTED_TEXT_BYTES)] * 2
    assert path.read_text() == "private-updated-content-canary"
    assert unselected.read_text() == "not selected"
    events = [json.loads(line) for line in trace.read_text().splitlines()]
    assert [(event["tool"], event["ok"]) for event in events if event["event"] == "tool_result"] == [
        (TOOL_NAME, True), (TOOL_NAME, False), (TOOL_NAME, True),
    ]
    assert "private-" not in trace.read_text()


def test_metadata_only_change_does_not_imply_content_change(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")
    review = SelectedWorkspaceChangeReview(workspace, ["selected.txt"])
    review.capture()
    selected = workspace.root / "selected.txt"
    metadata = selected.stat()
    os.utime(selected, ns=(metadata.st_atime_ns, metadata.st_mtime_ns + 1_000_000_000))
    assert review.compare()["entries"][0]["change"] == "unchanged"


def test_nonregular_initial_entry_becoming_text_is_unverified_not_created(tmp_path):
    workspace = Workspace(tmp_path)
    selected = workspace.root / "selected"
    selected.mkdir()
    review = SelectedWorkspaceChangeReview(workspace, ["selected"])
    assert review.capture()["entries"] == [{"position": 1, "state": "unavailable"}]
    selected.rmdir()
    selected.write_text("fixture")
    assert review.compare()["entries"] == [{
        "position": 1, "baseline_state": "unavailable", "current_state": "observed",
        "change": "unverified",
    }]


@pytest.mark.parametrize("returned,expected", [
    (b"private-canary", "unavailable"),
    ("private-canary\udcff", "not_utf8_text"),
    ("x" * (MAX_SELECTED_TEXT_BYTES + 1), "read_limit"),
    ("é" * (MAX_SELECTED_TEXT_BYTES // 2 + 1), "read_limit"),
])
def test_malformed_reader_result_is_not_saved_as_observed(tmp_path, monkeypatch, returned, expected):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")
    review = SelectedWorkspaceChangeReview(workspace, ["selected.txt"])
    monkeypatch.setattr(workspace, "read_text", lambda *_a, **_kw: returned)
    baseline = review.capture()
    assert baseline["entries"] == [{"position": 1, "state": expected}]
    comparison = review.compare()
    assert comparison["entries"] == [{
        "position": 1, "baseline_state": expected, "current_state": expected,
        "change": "unverified",
    }]
    assert b"private-canary" not in _strict_wire([baseline, comparison])


def test_interrupted_compare_keeps_original_baseline_and_releases_action_lock(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("a.txt", "before a")
    workspace.write_text("b.txt", "before b")
    review = SelectedWorkspaceChangeReview(workspace, ["a.txt", "b.txt"])
    review.capture()
    workspace.write_text("a.txt", "after a")
    workspace.write_text("b.txt", "after b")
    original = workspace.read_text

    def interrupted(path, max_bytes):
        if path == "b.txt":
            raise KeyboardInterrupt()
        return original(path, max_bytes=max_bytes)

    monkeypatch.setattr(workspace, "read_text", interrupted)
    with pytest.raises(KeyboardInterrupt):
        review.compare()
    monkeypatch.setattr(workspace, "read_text", original)
    assert review.compare()["counts"]["changed"] == 2


def test_direct_handler_invalid_shape_fails_without_reading(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    workspace.write_text("selected.txt", "fixture")
    reads = _observe_reads(workspace, monkeypatch)
    review = SelectedWorkspaceChangeReview(workspace, ["selected.txt"])
    for malformed in (None, [], {}, {"action": "capture", "paths": []},
                      {"action": None}, {"action": "private-canary"}):
        with pytest.raises(WorkspaceError, match="Choose the selected review action") as error:
            review.handle(malformed)
        assert "private-canary" not in str(error.value)
    assert reads == []
