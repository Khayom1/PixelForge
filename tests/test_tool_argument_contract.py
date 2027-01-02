"""Offline model-action admission tests with no live provider or generated-code execution."""

import json
import socket
import subprocess
import urllib.request

import pytest

from pixelforge.provider import ModelReply
from pixelforge.runtime import MAX_TOOL_ARGUMENT_BYTES, AgentRuntime
from pixelforge.tools import Tool, ToolRegistry, build_registry, build_review_registry
from pixelforge.workspace import Workspace


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*_args, **_kwargs):
        pytest.fail("Unexpected external operation")

    monkeypatch.setattr(socket, "socket", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(urllib.request, "urlopen", denied)
    monkeypatch.setattr(subprocess, "Popen", denied)


@pytest.mark.parametrize("raw", [
    '{"path":"notes.txt","path":"other.txt","content":"changed"}',
    '{"path":"notes.txt","p\\u0061th":"other.txt","content":"changed"}',
    '{"path":"notes.txt","content":"changed","unlisted_canary":true}',
    '{"path":"notes.txt","content":"changed","x":{"a":1,"a":2}}',
    '{"path":"notes.txt","content":"changed","x":NaN}',
    '{"path":"notes.txt","content":"changed","x":Infinity}',
    '{"path":"notes.txt","content":"changed","x":-Infinity}',
    '{"path":"notes.txt","content":"changed","x":1e999}',
    '{"path":"notes.txt","content":"changed","x":"\\ud800"}',
    '{"path":"notes.txt","content":"changed","\\ud800":true}',
    '{"path":"notes.txt","content":"\ud800"}',
    '{"path":"notes.txt","content":"\\ud800"}',
    '{"path":"notes.txt","content":"changed","x":' + "[" * 1200 + "0" + "]" * 1200 + '}',
    '{"path":"notes.txt","content":"changed","x":' + "[" * 70 + "0" + "]" * 70 + '}',
    '{"path":"notes.txt","content":"changed"',
    '[]', 'null', 'true', '1',
    b'{"path":"notes.txt","content":"changed"}', None,
])
def test_invalid_write_never_dispatches_or_mutates(tmp_path, monkeypatch, raw):
    workspace = Workspace(tmp_path)
    path = tmp_path / "notes.txt"
    path.write_text("original", encoding="utf-8")
    writes = []
    write = workspace.write_text

    def record(*args):
        writes.append(args)
        return write(*args)

    monkeypatch.setattr(workspace, "write_text", record)
    result = build_registry(workspace).execute("write_text_file", raw)
    assert result["ok"] is False
    assert isinstance(result["error"], str)
    assert "unlisted_canary" not in result["error"]
    assert writes == []
    assert path.read_text(encoding="utf-8") == "original"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["notes.txt"]


def test_declared_required_and_type_checked_before_custom_handler():
    calls = []
    registry = ToolRegistry()
    registry.register(Tool(
        "capture", "Synthetic fixture",
        {"type": "object", "properties": {"text": {"type": "string"}},
         "required": ["text"], "additionalProperties": False},
        lambda args: calls.append(args) or {"accepted": True},
    ))
    for raw in ('{}', '{"text":null}', '{"text":4}', '{"text":true}', '{"text":[]}'):
        assert registry.execute("capture", raw)["ok"] is False
    assert calls == []
    assert registry.execute("capture", '{"text":""}') == {
        "ok": True, "result": {"accepted": True},
    }
    assert calls == [{"text": ""}]


def test_read_only_and_no_argument_schemas_are_enforced(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    calls = []
    monkeypatch.setattr(workspace, "list_model_files",
                        lambda _directory: calls.append("list") or ([], False))
    monkeypatch.setattr(workspace, "read_text", lambda path: calls.append(path) or "hello")
    registry = build_review_registry(workspace)
    assert registry.execute("list_project_files", '{"extra":true}')["ok"] is False
    assert registry.execute("read_text_file", '{"path":"note.txt","extra":0}')["ok"] is False
    assert calls == []
    assert registry.execute("list_project_files", "")["ok"] is True
    assert registry.execute("read_text_file", '{"path":"note.txt"}')["ok"] is True
    assert calls == ["list", "note.txt"]


def test_registered_and_advertised_schema_are_detached():
    calls = []
    schema = {
        "type": "object", "properties": {"text": {"type": "string"}},
        "required": ["text"], "additionalProperties": False,
    }
    tool = Tool("capture", "Fixture", schema, lambda args: calls.append(args) or {})
    registry = ToolRegistry()
    registry.register(tool)
    tool.schema()["function"]["parameters"]["required"].clear()
    schema["properties"]["extra"] = {"type": "string"}
    schema["additionalProperties"] = True
    advertised = registry.schemas()[0]["function"]["parameters"]
    advertised["required"].clear()
    advertised["properties"]["text"]["type"] = "number"
    advertised["additionalProperties"] = True
    assert registry.schemas()[0]["function"]["parameters"] == {
        "type": "object", "properties": {"text": {"type": "string"}},
        "required": ["text"], "additionalProperties": False,
    }
    for raw in ('{}', '{"text":2}', '{"text":"ok","extra":"no"}'):
        assert registry.execute("capture", raw)["ok"] is False
    assert registry.execute("capture", '{"text":"ok"}')["ok"] is True
    assert calls == [{"text": "ok"}]


def test_tool_argument_utf8_byte_limit_matches_runtime(tmp_path):
    registry = build_registry(Workspace(tmp_path))
    # Keep exactly one same-size ordinary multibyte fixture. No model use.
    prefix = '{"path":"notes.txt","content":"'
    suffix = '"}'
    fixed = len((prefix + suffix).encode())
    content = "é" * ((MAX_TOOL_ARGUMENT_BYTES - fixed) // 2)
    content += "x" * (MAX_TOOL_ARGUMENT_BYTES - fixed - len(content.encode()))
    raw = prefix + content + suffix
    assert len(raw.encode()) == MAX_TOOL_ARGUMENT_BYTES
    assert registry.execute("write_text_file", raw)["ok"] is True
    path = tmp_path / "notes.txt"
    assert path.read_text(encoding="utf-8") == content
    larger = prefix + content + "x" + suffix
    result = registry.execute("write_text_file", larger)
    assert result == {"ok": False, "error": "Tool arguments exceed the 64 KiB limit."}
    assert path.read_text(encoding="utf-8") == content


def test_invalid_direct_tool_names_have_fixed_bounded_error(tmp_path):
    registry = build_registry(Workspace(tmp_path))
    for name in (None, [], "", "unexpected-" * 200, "\ud800"):
        assert registry.execute(name, "{}") == {
            "ok": False, "error": "Tool name is invalid.",
        }
    assert registry.execute("unregistered_fixture", "{}") == {
        "ok": False, "error": "Unknown tool: unregistered_fixture",
    }


def test_native_io_errors_do_not_send_synthetic_details_to_model(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)
    def fail(*_args):
        raise OSError(5, "private-native-canary", "/synthetic/local/private.txt")
    monkeypatch.setattr(workspace, "write_text", fail)
    result = build_registry(workspace).execute(
        "write_text_file", '{"path":"notes.txt","content":"fixture"}',
    )
    assert result == {"ok": False, "error": "Tool operation could not be completed safely."}


def test_scripted_runtime_recovers_after_invalid_action(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("original", encoding="utf-8")

    class Scripted:
        def __init__(self):
            self.calls = 0
            self.results = []

        def complete(self, messages, tools):
            self.calls += 1
            # A provider's mutation must not modify internal registry policy.
            write = next(item for item in tools if item["function"]["name"] == "write_text_file")
            write["function"]["parameters"]["additionalProperties"] = True
            if self.calls > 1:
                self.results.append(json.loads(messages[-1]["content"]))
            if self.calls == 1:
                assert (tmp_path / "notes.txt").read_text() == "original"
                arguments = '{"path":"notes.txt","content":"invalid","extra":true}'
            elif self.calls == 2:
                assert (tmp_path / "notes.txt").read_text() == "original"
                arguments = '{"path":"notes.txt","content":"recovered"}'
            else:
                assert (tmp_path / "notes.txt").read_text() == "recovered"
                return ModelReply("Fixture complete.", [])
            return ModelReply("", [{
                "id": f"step-{self.calls}", "type": "function",
                "function": {"name": "write_text_file", "arguments": arguments},
            }])

    provider = Scripted()
    trace = tmp_path / "trace.jsonl"
    runtime = AgentRuntime(provider, build_registry(workspace), trace_path=trace)
    assert runtime.run("Update the selected fixture note.") == "Fixture complete."
    assert provider.calls == 3
    assert provider.results[0]["ok"] is False
    assert provider.results[1] == {"ok": True, "result": {"written": "notes.txt"}}
    assert (tmp_path / "notes.txt").read_text() == "recovered"
    events = [json.loads(line) for line in trace.read_text().splitlines()]
    tool_events = [event for event in events if event["event"] == "tool_result"]
    assert [(event["tool"], event["ok"]) for event in tool_events] == [
        ("write_text_file", False), ("write_text_file", True),
    ]
    trace_text = trace.read_text()
    assert not any(marker in trace_text for marker in ("recovered", "invalid", "notes.txt"))


def test_primitive_types_and_finite_nested_values_in_declared_fixture():
    calls = []
    registry = ToolRegistry()
    schema = {
        "type": "object",
        "properties": {
            "count": {"type": "integer"}, "amount": {"type": "number"},
            "active": {"type": "boolean"}, "group": {"type": "object"},
            "items": {"type": "array"}, "note": {"type": "null"},
        },
        "additionalProperties": False,
    }
    registry.register(Tool("capture", "Fixture", schema, lambda args: calls.append(args) or {}))
    valid = {"count": 2, "amount": 0.5, "active": True,
             "group": {"text": "🌲"}, "items": [1, {"key": "ok"}], "note": None}
    for name, value in (("count", True), ("amount", False), ("active", 1),
                        ("group", []), ("items", {}), ("note", "")):
        invalid = {**valid, name: value}
        assert registry.execute("capture", json.dumps(invalid))["ok"] is False
    assert calls == []
    assert registry.execute("capture", json.dumps(valid)) == {"ok": True, "result": {}}
    assert calls == [valid]


def test_valid_unicode_pair_from_escaped_json_is_written(tmp_path):
    registry = build_registry(Workspace(tmp_path))
    content = "Салом 🌲\n"
    result = registry.execute(
        "write_text_file", json.dumps({"path": "notes.txt", "content": content}),
    )
    assert result == {"ok": True, "result": {"written": "notes.txt"}}
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == content
