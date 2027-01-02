"""A completed scaffold must survive a failed trace without replaying a tool batch."""

import json
import os

import pytest

from pixelforge import scaffold_publish
from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime, TraceFailure
from pixelforge.tools import build_registry
from pixelforge.verify import verify_project
from pixelforge.workspace import Workspace, WorkspaceError

_FILES = {"package.json", "index.html", "src/main.js", "src/style.css", "README.md"}


def _tool(identifier, name, arguments):
    return {
        "id": identifier,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


class _SyntheticProvider:
    def __init__(self):
        self.calls = 0

    def complete(self, messages, tools):
        self.calls += 1
        assert self.calls == 1, "Unexpected model followup or replay."
        return ModelReply(
            "",
            [
                _tool("create", "create_phaser_game", {
                    "name": "Synthetic starter", "directory": "starter",
                }),
                _tool("later", "write_text_file", {
                    "path": "later.txt", "content": "must not execute",
                }),
            ],
            "tool_calls",
        )


@pytest.mark.parametrize(
    ("variant", "failure_code"),
    [("short-write", "trace_write_failed"), ("close-error", "trace_close_failed")],
)
def test_scaffold_commit_survives_trace_failure_without_replay(
    tmp_path, monkeypatch, variant, failure_code,
):
    workspace = Workspace(tmp_path, create=False)
    try:
        scaffold_publish._load_noreplace(workspace)
    except WorkspaceError:
        pytest.skip("Native guarded Linux no-replace unavailable")

    trace = tmp_path / ".pixelforge" / "traces.jsonl"
    provider = _SyntheticProvider()
    runtime = AgentRuntime(provider, build_registry(workspace), trace_path=trace)
    real_write, real_close = os.write, os.close
    failed_fd = None
    writes = []

    def write(fd, payload):
        nonlocal failed_fd
        if trace.exists() and os.path.samestat(os.fstat(fd), trace.stat()):
            event = json.loads(payload)["event"]
            writes.append(event)
            if event == "tool_result":
                if variant == "short-write":
                    return real_write(fd, payload[:9])
                failed_fd = fd
        return real_write(fd, payload)

    def close(fd):
        nonlocal failed_fd
        if fd == failed_fd:
            failed_fd = None
            real_close(fd)
            raise OSError("synthetic private close details")
        return real_close(fd)

    with monkeypatch.context() as fixture:
        fixture.setattr(os, "write", write)
        fixture.setattr(os, "close", close)
        with pytest.raises(TraceFailure) as error:
            runtime.run("Synthetic no-network fixture")

    assert error.value.code == failure_code
    assert "synthetic private" not in str(error.value)
    assert writes == ["model_response", "tool_result"]
    assert provider.calls == 1
    assert not (tmp_path / "later.txt").exists()
    assert not list(tmp_path.glob(".pixelforge-write-scaffold-*"))
    scaffold = tmp_path / "starter"
    assert {
        p.relative_to(scaffold).as_posix() for p in scaffold.rglob("*") if p.is_file()
    } == _FILES
    assert verify_project(scaffold).as_dict()["ok"]
