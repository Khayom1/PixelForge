"""An ordinary cleanup failure cannot swallow an interrupted scaffold operation."""

import json
import os

import pytest

from pixelforge import scaffold_publish
from pixelforge.provider import ModelReply
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_registry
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
        if self.calls > 1:
            return ModelReply("unexpected synthetic continuation", [], "stop")
        return ModelReply(
            "",
            [
                _tool("create", "create_phaser_game", {
                    "name": "Synthetic starter", "directory": "starter",
                }),
                _tool("later", "write_text_file", {
                    "path": "later.txt", "content": "must not run after interrupt",
                }),
            ],
            "tool_calls",
        )


@pytest.mark.parametrize("exception_type", [KeyboardInterrupt, SystemExit])
@pytest.mark.parametrize("phase", ["stage-file", "committed"])
def test_scaffold_interrupt_survives_cleanup_close_error(
    tmp_path, monkeypatch, exception_type, phase,
):
    workspace = Workspace(tmp_path, create=False)
    try:
        native = scaffold_publish._load_noreplace(workspace)
    except WorkspaceError:
        pytest.skip("Native guarded Linux no-replace unavailable")

    target = tmp_path / "starter"
    interrupted_metadata = None
    failures = 0
    real_close, real_fsync = os.close, os.fsync
    interrupted_once = False
    interruption = exception_type("synthetic user stop")

    def interrupt_after_commit(root_fd, source, destination):
        nonlocal interrupted_metadata
        native(root_fd, source, destination)
        interrupted_metadata = (target / "src").stat()
        raise interruption

    def interrupt_in_write(fd):
        nonlocal interrupted_metadata, interrupted_once
        if interrupted_once:
            return real_fsync(fd)
        interrupted_once = True
        interrupted_metadata = os.fstat(fd)
        raise interruption

    def close(fd):
        nonlocal interrupted_metadata, failures
        if interrupted_metadata is not None and os.path.samestat(os.fstat(fd), interrupted_metadata):
            failures += 1
            interrupted_metadata = None
            real_close(fd)
            raise OSError("synthetic cleanup close error")
        return real_close(fd)

    provider = _SyntheticProvider()
    runtime = AgentRuntime(provider, build_registry(workspace))

    with monkeypatch.context() as fixture:
        if phase == "committed":
            fixture.setattr(
                scaffold_publish, "_load_noreplace", lambda _workspace: interrupt_after_commit,
            )
        else:
            fixture.setattr(os, "fsync", interrupt_in_write)
        fixture.setattr(os, "close", close)
        with pytest.raises(exception_type) as error:
            runtime.run("Synthetic no-network fixture")

    assert error.value is interruption
    assert failures == 1
    assert provider.calls == 1
    assert not (tmp_path / "later.txt").exists()
    if phase == "committed":
        assert {
            p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()
        } == _FILES
        assert any("Inspect locally before retrying." in note for note in error.value.__notes__)
    else:
        assert not target.exists()
        assert len(list(tmp_path.glob(".pixelforge-write-scaffold-*"))) == 1
        assert any("No project was published." in note for note in error.value.__notes__)
