"""Local model-facing result validity and recovery; no live provider."""

import json
import os
import socket
import subprocess
import urllib.request

import pytest

from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import Tool, ToolRegistry, build_registry, build_review_registry
from pixelforge.workspace import Workspace, WorkspaceError


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*_args, **_kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)


def _registry(handler):
    registry = ToolRegistry()
    registry.register(Tool(
        "fixture", "Local test fixture",
        {"type": "object", "properties": {}, "additionalProperties": False},
        handler,
    ))
    return registry


def _strict_wire(result):
    """The model receives valid UTF-8 JSON even on a failed action."""
    return json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8")


def _cycle():
    value = {}
    value["loop"] = value
    return value


def _deep():
    value = "fixture"
    for _ in range(70):
        value = [value]
    return {"nested": value}


@pytest.mark.parametrize("result", [
    lambda: None,
    list,
    lambda: "not-object",
    lambda: {"not_json": object()},
    lambda: {"raw_bytes": b"private-canary"},
    lambda: {"n": float("nan")},
    lambda: {"n": float("inf")},
    lambda: {"n": -float("inf")},
    lambda: {"n": 1 << 20_000},
    lambda: {"bad": "\udcff"},
    lambda: {"\udcff": "synthetic"},
    lambda: {1: "one", "1": "ambiguous"},
    _cycle,
    _deep,
    lambda: {"text": "x" * (1024 * 1024 + 1)},
    lambda: {"items": [0] * (256 * 1024 + 1)},
])
def test_invalid_handler_result_becomes_fixed_machine_failure(result):
    calls = []

    def handler(_args):
        calls.append("handled")
        return result()

    registry = _registry(handler)
    actual = registry.execute("fixture", "{}")
    assert actual == {"ok": False, "error": "Tool operation returned an invalid result."}
    assert b"private-canary" not in _strict_wire(actual)
    assert calls == ["handled"]


def test_valid_project_result_keeps_exact_values_and_json_compatibility():
    shared = {"x": ["ok", 2]}
    result = {
        "text": "Салом 🌲", "empty": "", "items": [1, True, None, -2.25],
        "tuple": ("legacy", 4), "left": shared, "right": shared,
    }
    actual = _registry(lambda _args: result).execute("fixture", "{}")
    assert actual == {"ok": True, "result": result}
    assert json.loads(_strict_wire(actual))["result"]["tuple"] == ["legacy", 4]


@pytest.mark.parametrize("message", ["private-canary\udcff", "private-canary" * 10_000])
def test_unusable_handler_error_text_becomes_machine_safe(message):
    def fail(_args):
        raise WorkspaceError(message)

    result = _registry(fail).execute("fixture", "{}")
    assert result == {"ok": False, "error": "Tool operation could not be completed safely."}
    assert b"private-canary" not in _strict_wire(result)


def test_valid_fixed_handler_error_is_preserved():
    def fail(_args):
        raise WorkspaceError("Existing local project error.")

    result = _registry(fail).execute("fixture", "{}")
    assert result == {"ok": False, "error": "Existing local project error."}
    _strict_wire(result)


def _opaque_filename(workspace):
    if os.name != "posix":
        pytest.skip("POSIX invalid-byte filenames unavailable")
    opaque = os.fsencode(workspace.root) + b"/opaque-fixture-\xff.txt"
    try:
        fd = os.open(opaque, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except (OSError, UnicodeError):
        pytest.skip("filesystem does not permit invalid-byte names")
    with os.fdopen(fd, "wb") as stream:
        stream.write(b"synthetic")
    return opaque


@pytest.mark.parametrize("builder", [build_registry, build_review_registry])
@pytest.mark.parametrize("portable", [False, True])
def test_actual_opaque_filename_fails_model_listing_without_false_empty(
    tmp_path, monkeypatch, builder, portable,
):
    workspace = Workspace(tmp_path)
    workspace.write_text("known.txt", "valid")
    _opaque_filename(workspace)
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: False))
    elif not Workspace._supports_descriptor_listing():
        pytest.skip("descriptor listing unavailable")
    # Keep the operator-oriented local enumeration truthful and unchanged.
    names = workspace.list_files()
    assert "known.txt" in names and any("opaque-fixture-" in name for name in names)
    registry = builder(workspace)
    result = registry.execute("list_project_files", "{}")
    assert result == {
        "ok": False,
        "error": "Project listing contains a filename that is not valid UTF-8 text.",
    }
    assert b"opaque-fixture-" not in _strict_wire(result)
    assert registry.execute("read_text_file", '{"path":"known.txt"}') == {
        "ok": True, "result": {"path": "known.txt", "content": "valid"},
    }


def test_actual_model_runtime_recovers_from_opaque_listing(tmp_path):
    workspace = Workspace(tmp_path)
    workspace.write_text("known.txt", "valid")
    opaque = _opaque_filename(workspace)

    class Provider:
        def __init__(self):
            self.calls = 0
            self.results = []

        def complete(self, messages, _schemas):
            self.calls += 1
            # Emulate provider JSON serialization, including all prior messages.
            wire = json.dumps(messages, ensure_ascii=False, allow_nan=False).encode("utf-8")
            assert b"opaque-fixture-" not in wire
            if self.calls > 1:
                self.results.append(json.loads(messages[-1]["content"]))
            if self.calls == 1:
                name, raw = "list_project_files", "{}"
            elif self.calls == 2:
                name, raw = "read_text_file", '{"path":"known.txt"}'
            else:
                return ModelReply("The explicitly known note was read.", [])
            return ModelReply("", [{
                "id": f"local-{self.calls}", "type": "function",
                "function": {"name": name, "arguments": raw},
            }])

    provider = Provider()
    runtime = AgentRuntime(provider, build_review_registry(workspace))
    assert runtime.run("Read the selected fixture.") == "The explicitly known note was read."
    assert provider.calls == 3
    assert provider.results == [
        {"ok": False, "error": "Project listing contains a filename that is not valid UTF-8 text."},
        {"ok": True, "result": {"path": "known.txt", "content": "valid"}},
    ]
    assert os.path.exists(opaque)
    assert (tmp_path / "known.txt").read_text() == "valid"


def test_valid_list_and_read_outputs_remain_exact_for_utf8_project(tmp_path):
    workspace = Workspace(tmp_path)
    names = ["a.txt", "тоҷикӣ.txt", "🌲.txt"]
    for name in names:
        workspace.write_text(name, "Салом")
    for builder in (build_registry, build_review_registry):
        registry = builder(workspace)
        listed = registry.execute("list_project_files", "{}")
        assert listed == {"ok": True, "result": {"files": sorted(names)}}
        assert json.loads(_strict_wire(listed)) == listed
        for name in names:
            read = registry.execute("read_text_file", json.dumps({"path": name}))
            assert read == {"ok": True, "result": {"path": name, "content": "Салом"}}
            assert json.loads(_strict_wire(read)) == read


def test_validator_exact_text_boundary_and_existing_runtime_output_budget():
    # The shape guard counts both keys and values; it is separate from the
    # runtime's smaller serialized-byte budget.
    remaining = 1024 * 1024 - len("text")
    exact = {"text": "é" * remaining}
    assert _registry(lambda _args: exact).execute("fixture", "{}")["ok"] is True
    larger = {"text": "é" * (remaining + 1)}
    assert _registry(lambda _args: larger).execute("fixture", "{}") == {
        "ok": False, "error": "Tool operation returned an invalid result.",
    }
    # The previously supported result size near the runtime limit must pass
    # registry validation unchanged; the runtime owns the omission decision.
    regular = {"text": "x" * (256 * 1024)}
    assert _registry(lambda _args: regular).execute("fixture", "{}") == {
        "ok": True, "result": regular,
    }


def test_validator_exact_node_boundary_and_shared_reference_growth():
    # Root, key and list each count as one node.
    exact_count = 256 * 1024 - 3
    exact = {"items": [None] * exact_count}
    assert _registry(lambda _args: exact).execute("fixture", "{}")["ok"] is True
    larger = {"items": [None] * (exact_count + 1)}
    assert _registry(lambda _args: larger).execute("fixture", "{}")["ok"] is False
    # Repeated references are valid when not cyclic, but count per serialized
    # occurrence rather than only once; compact DAGs cannot evade the bound.
    nested = []
    for _ in range(19):
        nested = [nested, nested]
    assert _registry(lambda _args: {"items": nested}).execute("fixture", "{}")["ok"] is False


def test_validator_exact_nesting_boundary():
    value = None
    for _ in range(62):
        value = [value]
    # root dictionary depth 1 + 62 levels + final scalar at depth 64.
    assert _registry(lambda _args: {"value": value}).execute("fixture", "{}")["ok"] is True
    assert _registry(lambda _args: {"value": [value]}).execute("fixture", "{}")["ok"] is False


def test_configured_integer_decimal_limit_is_respected():
    import sys

    if not hasattr(sys, "set_int_max_str_digits"):
        pytest.skip("integer conversion limit unavailable")
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        result = _registry(lambda _args: {"number": 10**700}).execute("fixture", "{}")
        assert result == {"ok": False, "error": "Tool operation returned an invalid result."}
        _strict_wire(result)
    finally:
        sys.set_int_max_str_digits(previous)


def test_valid_error_text_at_exact_utf8_limit_and_multibyte_overflow():
    exact = "é" * 2048

    def error(message):
        def fail(_args):
            raise WorkspaceError(message)
        return _registry(fail).execute("fixture", "{}")

    assert error(exact) == {"ok": False, "error": exact}
    assert error(exact + "x") == {"ok": False, "error": "Tool operation could not be completed safely."}


def test_exception_rendering_failure_uses_fixed_error():
    class UnusableError(ValueError):
        def __str__(self):
            raise TypeError("synthetic rendering failure")

    def fail(_args):
        raise UnusableError()

    result = _registry(fail).execute("fixture", "{}")
    assert result == {"ok": False, "error": "Tool operation could not be completed safely."}
    _strict_wire(result)


def test_result_rejection_does_not_retry_or_claim_rollback(tmp_path):
    calls = []
    workspace = Workspace(tmp_path)

    def already_completed(_args):
        calls.append("write")
        workspace.write_text("completed.txt", "fixture")
        return {"bad": float("nan")}

    result = _registry(already_completed).execute("fixture", "{}")
    assert result == {"ok": False, "error": "Tool operation returned an invalid result."}
    assert calls == ["write"]
    assert (tmp_path / "completed.txt").read_text() == "fixture"


@pytest.mark.parametrize("portable", [False, True])
def test_non_utf8_filename_in_excluded_private_directory_does_not_escape(
    tmp_path, monkeypatch, portable,
):
    workspace = Workspace(tmp_path)
    workspace.write_text("known.txt", "valid")
    hidden = Workspace(tmp_path / ".pixelforge")
    _opaque_filename(hidden)
    if portable:
        monkeypatch.setattr(Workspace, "_supports_descriptor_listing", staticmethod(lambda: False))
    elif not Workspace._supports_descriptor_listing():
        pytest.skip("descriptor listing unavailable")
    result = build_review_registry(workspace).execute("list_project_files", "{}")
    assert result == {"ok": True, "result": {"files": ["known.txt"]}}
    assert b"opaque-fixture" not in _strict_wire(result)
