"""Actual runtime ownership and local trace fault recovery, synthetic providers only."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import traceback

import pytest

from pixelforge.cli import main as cli_main
from pixelforge.config import Settings
from pixelforge.provider import ModelReply
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime

PRIVATE = "SYNTHETIC_TRACE_PRIVATE_CANARY_713"


@pytest.fixture(autouse=True)
def no_external_operations(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Runtime fixture attempted external operation")
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)


class Registry:
    def __init__(self):
        self.actions = []
        self.schema_requests = 0

    def schemas(self):
        self.schema_requests += 1
        return [{"type": "function", "function": {"name": "list_project_files"}}]

    def execute(self, name, arguments):
        self.actions.append((name, arguments))
        return {"ok": True, "result": {"fixture": True}}

    def trace_name(self, name):
        return "list_project_files" if name == "list_project_files" else "unknown_tool"


def tool_reply(identifier="one"):
    return ModelReply("", [{"id": identifier, "function": {
        "name": "list_project_files", "arguments": "{}",
    }}])


class Script:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def complete(self, messages, tools):
        self.requests.append(messages)
        assert self.replies, "Unexpected model request"
        action = self.replies.pop(0)
        return action() if callable(action) else action


def evidence_counts(evidence, *, count=1, final=False):
    expected = ReviewEvidence()
    for _ in range(count):
        expected.record("list_project_files", success=True, omitted=False)
    if final:
        expected.mark_final_reply()
    assert evidence.as_dict() == expected.as_dict()


def assert_busy(action):
    with pytest.raises(RuntimeError, match="An agent attempt is already active") as caught:
        action()
    assert type(caught.value).__name__ == "AgentAttemptInProgress"
    assert PRIVATE not in str(caught.value)


@pytest.mark.parametrize("nested_prompt", [" ", "Nested attempt"])
def test_same_runtime_reentry_does_not_reset_prior_result_or_request_model(nested_prompt):
    evidence, registry = ReviewEvidence(), Registry()

    def second():
        evidence_counts(evidence)
        assert_busy(lambda: agent.run(nested_prompt))
        evidence_counts(evidence)
        return ModelReply("Outer final", [])

    provider = Script(tool_reply(), second, ModelReply("Fresh final", []))
    agent = AgentRuntime(provider, registry, review_evidence=evidence)
    assert agent.run("Outer") == "Outer final"
    assert len(provider.requests) == 2 and len(registry.actions) == 1
    evidence_counts(evidence, final=True)
    assert agent.run("Fresh") == "Fresh final"
    evidence_counts(evidence, count=0, final=True)
    assert len(provider.requests) == 3 and len(registry.actions) == 1


def test_same_runtime_busy_without_review_evidence():
    registry = Registry()

    def first():
        assert_busy(lambda: agent.run("Nested"))
        return ModelReply("Outer", [])

    provider = Script(first, ModelReply("Fresh", []))
    agent = AgentRuntime(provider, registry)
    assert agent.run("Primary") == "Outer"
    assert len(provider.requests) == 1
    assert agent.run("After") == "Fresh"
    assert len(provider.requests) == 2


def test_shared_evidence_overlap_during_real_threaded_attempt():
    evidence, registry, other_registry = ReviewEvidence(), Registry(), Registry()
    active, release = threading.Event(), threading.Event()
    outcomes = []

    def finish():
        active.set()
        assert release.wait(5), "Worker never released"
        return ModelReply("Outer final", [])

    provider = Script(tool_reply(), finish)
    outer = AgentRuntime(provider, registry, review_evidence=evidence)
    another_provider = Script(ModelReply("Later final", []))
    other = AgentRuntime(another_provider, other_registry, review_evidence=evidence)

    def run():
        try:
            outcomes.append(outer.run("First"))
        except BaseException as error:  # noqa: BLE001 - propagate thread result to test
            outcomes.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    try:
        assert active.wait(5)
        evidence_counts(evidence)
        assert_busy(lambda: other.run("Second"))
        assert not another_provider.requests and other_registry.schema_requests == 0
        evidence_counts(evidence)
    finally:
        release.set()
        thread.join(5)
    assert not thread.is_alive() and outcomes == ["Outer final"]
    evidence_counts(evidence, final=True)
    assert other.run("Later") == "Later final"
    evidence_counts(evidence, count=0, final=True)


def test_same_runtime_busy_from_another_thread_even_before_first_result():
    entered, release = threading.Event(), threading.Event()
    results = []

    def first():
        entered.set()
        assert release.wait(5)
        return ModelReply("First", [])

    provider = Script(first, ModelReply("Next", []))
    agent = AgentRuntime(provider, Registry())

    def run():
        try:
            results.append(agent.run("Primary"))
        except BaseException as error:  # noqa: BLE001 - propagate thread result to test
            results.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    try:
        assert entered.wait(5)
        assert_busy(lambda: agent.run("Overlapping"))
    finally:
        release.set()
        thread.join(5)
    assert not thread.is_alive() and results == ["First"]
    assert agent.run("After") == "Next"


@pytest.mark.parametrize("operation", ["reset", "record", "mark_final_reply"])
def test_public_mutator_cannot_modify_an_actively_owned_review(operation):
    evidence = ReviewEvidence()

    def finish():
        evidence_counts(evidence)
        if operation == "record":
            action = lambda: evidence.record("list_project_files", success=True, omitted=False)
        else:
            action = getattr(evidence, operation)
        assert_busy(action)
        evidence_counts(evidence)
        return ModelReply("Final", [])

    runtime = AgentRuntime(Script(tool_reply(), finish), Registry(), review_evidence=evidence)
    assert runtime.run("Primary") == "Final"
    evidence_counts(evidence, final=True)
    evidence.reset()
    evidence_counts(evidence, count=0)


def test_swapping_runtime_evidence_during_provider_callback_does_not_redirect_attempt():
    original, replacement = ReviewEvidence(), ReviewEvidence()
    replacement.mark_final_reply()

    def first():
        agent.review_evidence = replacement
        return tool_reply()

    provider = Script(first, ModelReply("First final", []), ModelReply("Second final", []))
    agent = AgentRuntime(provider, Registry(), review_evidence=original)
    assert agent.run("First") == "First final"
    evidence_counts(original, final=True)
    evidence_counts(replacement, count=0, final=True)
    assert agent.run("Second") == "Second final"
    evidence_counts(original, final=True)
    evidence_counts(replacement, count=0, final=True)


@pytest.mark.parametrize("exception", [ValueError("fixture"), KeyboardInterrupt(), SystemExit(7)])
def test_attempt_ownership_released_after_provider_failure_or_interruption(exception):
    evidence, registry = ReviewEvidence(), Registry()

    def fail():
        raise exception

    provider = Script(tool_reply(), fail, ModelReply("Recovered", []))
    agent = AgentRuntime(provider, registry, review_evidence=evidence)
    with pytest.raises(type(exception)):
        agent.run("Failing")
    evidence_counts(evidence)
    assert len(registry.actions) == 1
    assert agent.run("Explicit new attempt") == "Recovered"
    evidence_counts(evidence, count=0, final=True)
    assert len(registry.actions) == 1


def assert_trace_error(action, code):
    with pytest.raises(RuntimeError) as caught:
        action()
    assert type(caught.value).__name__ == "TraceFailure"
    assert caught.value.code == code
    displayed = "".join(traceback.format_exception(caught.value))
    assert PRIVATE not in str(caught.value) and PRIVATE not in displayed
    return caught.value


class TraceSinkFault:
    """Inject the same native write/close outcome into original or new trace path."""

    def __init__(self, monkeypatch, path, *, mode, target="tool_result"):
        self.path, self.mode, self.target = path, mode, target
        self.events, self.closed_fds, self.faulted = [], [], False
        original_write, original_fdopen, original_close = os.write, os.fdopen, os.close
        self.original_close = original_close
        owner = self
        faulted_descriptors = set()

        def same_trace_fd(fd):
            try:
                lhs, rhs = os.fstat(fd), path.stat()
                return (lhs.st_dev, lhs.st_ino) == (rhs.st_dev, rhs.st_ino)
            except OSError:
                return False

        def is_target(data):
            text = data.decode("utf-8") if isinstance(data, bytes) else data
            record = json.loads(text)
            owner.events.append(record["event"])
            return record["event"] == target and not owner.faulted

        def raw_write(fd, data):
            if not same_trace_fd(fd) or not is_target(data):
                return original_write(fd, data)
            owner.faulted = True
            faulted_descriptors.add(fd)
            if mode == "short":
                return original_write(fd, data[:11])
            if mode == "error":
                raise OSError(PRIVATE)
            if mode == "interrupt_close_error":
                raise KeyboardInterrupt
            return original_write(fd, data)

        def raw_close(fd):
            original_close(fd)
            if fd in faulted_descriptors:
                faulted_descriptors.remove(fd)
                owner.closed_fds.append(fd)
                if mode in ("close_error", "interrupt_close_error"):
                    raise OSError(PRIVATE)

        class OriginalBufferedStream:
            def __init__(self, stream):
                self.stream = stream
                self.failed_record = False
                self.fd = stream.fileno()

            def __enter__(self):
                return self

            def __exit__(self, kind, error, tb):
                self.stream.close()
                if self.failed_record:
                    owner.closed_fds.append(self.fd)
                    if mode in ("close_error", "interrupt_close_error"):
                        raise OSError(PRIVATE)

            def write(self, data):
                if not is_target(data):
                    return self.stream.write(data)
                owner.faulted = self.failed_record = True
                if mode == "short":
                    return self.stream.write(data[:11])
                if mode == "error":
                    raise OSError(PRIVATE)
                if mode == "interrupt_close_error":
                    raise KeyboardInterrupt
                return self.stream.write(data)

        monkeypatch.setattr(os, "write", raw_write)
        monkeypatch.setattr(os, "close", raw_close)
        def buffered_open(*args, **kwargs):
            stream = original_fdopen(*args, **kwargs)
            return OriginalBufferedStream(stream) if same_trace_fd(stream.fileno()) else stream

        monkeypatch.setattr(os, "fdopen", buffered_open)


@pytest.mark.parametrize("mode,code", [
    ("short", "trace_write_failed"), ("error", "trace_write_failed"),
    ("close_error", "trace_close_failed"),
])
def test_trace_failed_after_action_preserves_prepared_result_and_no_automatic_retry(tmp_path, monkeypatch, mode, code):
    evidence, registry = ReviewEvidence(), Registry()
    path = tmp_path / "trace.jsonl"
    provider = Script(tool_reply(), ModelReply("A later final", []))
    agent = AgentRuntime(provider, registry, trace_path=path, review_evidence=evidence)
    with monkeypatch.context() as faults:
        fault = TraceSinkFault(faults, path, mode=mode)
        assert_trace_error(lambda: agent.run("Tool proposal"), code)
        assert fault.events == ["model_response", "tool_result"]
        assert len(fault.closed_fds) == 1
    assert len(provider.requests) == 1 and len(registry.actions) == 1
    evidence_counts(evidence)
    data = path.read_bytes()
    rows = data.splitlines(keepends=True)
    assert json.loads(rows[0])["event"] == "model_response"
    if mode == "short":
        assert len(rows) == 2 and not rows[1].endswith(b"\n")
    elif mode == "error":
        assert len(rows) == 1
    else:
        assert len(rows) == 2 and json.loads(rows[1])["event"] == "tool_result"
    # A new attempt is caller-selected; do not repair/append the failed record.
    agent.trace_path = tmp_path / "new-trace.jsonl"
    assert agent.run("Explicit fresh request") == "A later final"
    assert path.read_bytes() == data and len(registry.actions) == 1
    evidence_counts(evidence, count=0, final=True)


def test_trace_write_interrupt_is_not_replaced_by_close_error(tmp_path, monkeypatch):
    path = tmp_path / "trace.jsonl"
    evidence, registry = ReviewEvidence(), Registry()
    provider = Script(tool_reply(), ModelReply("Recovered", []))
    agent = AgentRuntime(provider, registry, trace_path=path, review_evidence=evidence)
    with monkeypatch.context() as faults:
        fault = TraceSinkFault(faults, path, mode="interrupt_close_error")
        with pytest.raises(KeyboardInterrupt):
            agent.run("Primary")
        assert len(fault.closed_fds) == 1
    evidence_counts(evidence)
    assert len(registry.actions) == 1
    agent.trace_path = tmp_path / "recovery.jsonl"
    assert agent.run("New request") == "Recovered"
    evidence_counts(evidence, count=0, final=True)


def test_trace_open_is_fixed_and_does_not_chain_private_oserror(tmp_path, monkeypatch):
    provider, registry = Script(tool_reply()), Registry()
    agent = AgentRuntime(provider, registry, trace_path=tmp_path / "trace.jsonl")

    def fail(path):
        raise OSError(PRIVATE)

    monkeypatch.setattr(agent, "_open_trace_file", fail)
    assert_trace_error(lambda: agent.run("Primary"), "trace_open_failed")
    assert not registry.actions and len(provider.requests) == 1


def test_trace_encode_failure_does_not_create_path(tmp_path):
    path = tmp_path / "not-created" / "trace.jsonl"
    agent = AgentRuntime(Script(), Registry(), trace_path=path)
    assert_trace_error(lambda: agent._trace({"event": object()}), "trace_encode_failed")
    assert not path.parent.exists()


def test_trace_final_model_sink_failure_does_not_mark_final_reply(tmp_path, monkeypatch):
    evidence, registry = ReviewEvidence(), Registry()
    path = tmp_path / "trace.jsonl"
    agent = AgentRuntime(Script(ModelReply("Finished", [])), registry, trace_path=path, review_evidence=evidence)
    with monkeypatch.context() as faults:
        fault = TraceSinkFault(faults, path, mode="short", target="model_response")
        assert_trace_error(lambda: agent.run("Request"), "trace_write_failed")
        assert fault.events == ["model_response"] and len(fault.closed_fds) == 1
    evidence_counts(evidence, count=0)
    assert not registry.actions


@pytest.mark.skipif(not (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
                         and os.open in os.supports_dir_fd and os.mkdir in os.supports_dir_fd),
                    reason="descriptor relative open unsupported")
@pytest.mark.parametrize("stage", ["final_parent_close", "intermediate_parent_close", "validation_interrupt"])
def test_native_trace_open_transfers_or_reclaims_each_owned_descriptor(tmp_path, monkeypatch, stage):
    path = tmp_path / "directory" / "trace.jsonl"
    path.parent.mkdir()
    opened, closed = {}, []
    original_open, original_close, original_fstat = os.open, os.close, os.fstat
    faulted = False

    def observed_open(file, flags, *args, **kwargs):
        fd = original_open(file, flags, *args, **kwargs)
        opened[fd] = str(file)
        return fd

    def observed_close(fd):
        nonlocal faulted
        label = opened.pop(fd, None)
        original_close(fd)
        closed.append(label)
        target = (
            stage == "final_parent_close" and label == "directory"
            or stage == "intermediate_parent_close" and label == tmp_path.parent.name
            or stage == "validation_interrupt" and label == "trace.jsonl"
        )
        if target and not faulted:
            faulted = True
            raise OSError(PRIVATE)

    def observed_fstat(fd):
        if stage == "validation_interrupt" and opened.get(fd) == "trace.jsonl":
            raise KeyboardInterrupt
        return original_fstat(fd)

    agent = AgentRuntime(Script(ModelReply("Final", [])), Registry(), trace_path=path)
    try:
        with monkeypatch.context() as faults:
            faults.setattr(os, "open", observed_open)
            faults.setattr(os, "supports_dir_fd", os.supports_dir_fd | {observed_open})
            faults.setattr(os, "close", observed_close)
            faults.setattr(os, "fstat", observed_fstat)
            if stage == "validation_interrupt":
                with pytest.raises(KeyboardInterrupt):
                    agent.run("Request")
            else:
                with pytest.raises(RuntimeError) as caught:
                    agent.run("Request")
        assert faulted
        assert not opened, f"Remaining open trace descriptors: {list(opened.values())}"
        if stage != "validation_interrupt":
            assert type(caught.value).__name__ == "TraceFailure"
            assert caught.value.code == "trace_open_failed"
    finally:
        for fd in tuple(opened):
            original_close(fd)


def test_successful_trace_records_legacy_jsonl_and_read_only_evidence(tmp_path):
    path = tmp_path / "trace.jsonl"
    evidence, registry = ReviewEvidence(), Registry()
    provider = Script(tool_reply(), ModelReply("Final", []), ModelReply("Second final", []))
    agent = AgentRuntime(provider, registry, trace_path=path, review_evidence=evidence)
    assert agent.run("Primary") == "Final"
    evidence_counts(evidence, final=True)
    data = path.read_bytes()
    rows = [json.loads(line) for line in data.splitlines()]
    assert data.endswith(b"\n") and len(rows) == 3
    assert [row["event"] for row in rows] == ["model_response", "tool_result", "model_response"]
    assert [row["step"] for row in rows] == [1, 1, 2]
    assert len({row["run_id"] for row in rows}) == 1
    assert set(rows[1]) == {"timestamp", "run_id", "step", "event", "tool", "ok"}
    assert rows[1]["tool"] == "list_project_files" and rows[1]["ok"] is True
    assert agent.run("Second") == "Second final"
    assert path.read_bytes().startswith(data)
    evidence_counts(evidence, count=0, final=True)
    assert len(registry.actions) == 1


def test_actual_cli_trace_write_failure_is_fixed_and_completed_fixture_write_is_preserved(tmp_path, monkeypatch, capsys):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    path = workspace / ".pixelforge" / "traces.jsonl"
    provider = Script(ModelReply("", [
        {"id": "write-first", "function": {"name": "write_text_file", "arguments": json.dumps({
            "path": "first.txt", "content": "completed synthetic fixture",
        })}},
        {"id": "write-second", "function": {"name": "write_text_file", "arguments": json.dumps({
            "path": "second.txt", "content": "must not execute",
        })}},
    ]))
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", lambda: Settings(
        base_url="http://127.0.0.1:55443/v1", model="synthetic", max_agent_steps=2,
    ))
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", lambda *args, **kwargs: provider)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "ask", "--workspace", str(workspace), "--prompt", "Synthetic request"])
    with monkeypatch.context() as faults:
        fault = TraceSinkFault(faults, path, mode="error")
        with pytest.raises(SystemExit) as caught:
            cli_main()
        assert caught.value.code == 1
        assert fault.events == ["model_response", "tool_result"]
        assert len(fault.closed_fds) == 1
    output = capsys.readouterr()
    assert not output.out
    assert "Trace record could not be written completely" in output.err
    assert PRIVATE not in output.err and str(workspace) not in output.err
    assert (workspace / "first.txt").read_text() == "completed synthetic fixture"
    assert not (workspace / "second.txt").exists()
    assert len(provider.requests) == 1


def test_trace_sink_open_before_tool_dispatch_aborts_entire_batch(tmp_path, monkeypatch):
    path = tmp_path / "trace.jsonl"
    evidence, registry = ReviewEvidence(), Registry()
    agent = AgentRuntime(Script(tool_reply()), registry, trace_path=path, review_evidence=evidence)
    with monkeypatch.context() as faults:
        fault = TraceSinkFault(faults, path, mode="error", target="model_response")
        assert_trace_error(lambda: agent.run("Primary"), "trace_write_failed")
        assert fault.events == ["model_response"] and len(fault.closed_fds) == 1
    assert not registry.actions
    evidence_counts(evidence, count=0)


def test_trace_does_not_depend_on_buffered_stream_construction(tmp_path, monkeypatch):
    path = tmp_path / "trace.jsonl"
    agent = AgentRuntime(Script(ModelReply("Final", [])), Registry(), trace_path=path)
    owned = []
    original = agent._open_trace_file
    original_close = os.close

    def opened(chosen):
        fd = original(chosen)
        owned.append(fd)
        return fd

    def closed(fd):
        original_close(fd)
        if fd in owned:
            owned.remove(fd)

    def unavailable(*args, **kwargs):
        raise OSError(PRIVATE)

    try:
        with monkeypatch.context() as faults:
            faults.setattr(agent, "_open_trace_file", opened)
            faults.setattr(os, "fdopen", unavailable)
            faults.setattr(os, "close", closed)
            try:
                outcome = agent.run("Request")
            except OSError:
                assert not owned, "Buffered stream failure leaked its trace descriptor"
                raise
            assert outcome == "Final"
        assert not owned
        assert json.loads(path.read_bytes())["event"] == "model_response"
    finally:
        for fd in owned:
            original_close(fd)


@pytest.mark.parametrize("during", ["provider", "trace_open"])
def test_two_distinct_runtime_evidence_objects_do_not_share_an_attempt_lock(tmp_path, monkeypatch, during):
    first, second = ReviewEvidence(), ReviewEvidence()
    inner = AgentRuntime(Script(ModelReply("Independent", [])), Registry(), review_evidence=second)

    def independent():
        assert inner.run("Independent") == "Independent"
        return ModelReply("Outer", [])

    outer = AgentRuntime(Script(independent if during == "provider" else ModelReply("Outer", [])),
                         Registry(), review_evidence=first, trace_path=tmp_path / "trace.jsonl" if during == "trace_open" else None)
    if during == "trace_open":
        old = outer._open_trace_file

        def open_trace(chosen):
            independent()
            return old(chosen)

        monkeypatch.setattr(outer, "_open_trace_file", open_trace)
    assert outer.run("Outer") == "Outer"
    evidence_counts(first, count=0, final=True)
    evidence_counts(second, count=0, final=True)


def test_snapshot_during_active_attempt_is_detached_and_stale_mutation_has_no_effect():
    evidence = ReviewEvidence()

    def finish():
        snapshot = evidence.as_dict()
        snapshot["reply_status"] = "final_reply_received"
        snapshot["tool_results"]["list_project_files"]["success"] = 999
        evidence_counts(evidence)
        return ModelReply("Final", [])

    agent = AgentRuntime(Script(tool_reply(), finish), Registry(), review_evidence=evidence)
    assert agent.run("Primary") == "Final"
    evidence_counts(evidence, final=True)


def test_interrupt_after_claim_releases_only_own_lease(monkeypatch):
    evidence = ReviewEvidence()
    real = evidence._begin_attempt
    provider = Script(ModelReply("First actual request", []))
    agent = AgentRuntime(provider, Registry(), review_evidence=evidence)

    def claim_and_interrupt(owner):
        real(owner)
        raise KeyboardInterrupt

    with monkeypatch.context() as faults:
        faults.setattr(evidence, "_begin_attempt", claim_and_interrupt)
        with pytest.raises(KeyboardInterrupt):
            agent.run("Cancelled before request")
    assert not provider.requests
    evidence_counts(evidence, count=0)
    assert agent.run("Now explicitly retry admission") == "First actual request"
    evidence_counts(evidence, count=0, final=True)


def test_portable_trace_open_releases_descriptor_after_validation_interruption(tmp_path, monkeypatch):
    path = tmp_path / "trace.jsonl"
    original_open, original_close, original_fstat = os.open, os.close, os.fstat
    owned = set()

    def opened(chosen, flags, *args, **kwargs):
        fd = original_open(chosen, flags, *args, **kwargs)
        if str(chosen) == str(path):
            owned.add(fd)
        return fd

    def fstat(fd):
        if fd in owned:
            raise KeyboardInterrupt
        return original_fstat(fd)

    def close(fd):
        original_close(fd)
        if fd in owned:
            owned.remove(fd)
            raise OSError(PRIVATE)

    agent = AgentRuntime(Script(ModelReply("Final", [])), Registry(), trace_path=path)
    try:
        with monkeypatch.context() as faults:
            faults.setattr(os, "supports_dir_fd", set())
            faults.setattr(os, "open", opened)
            faults.setattr(os, "fstat", fstat)
            faults.setattr(os, "close", close)
            with pytest.raises(KeyboardInterrupt):
                agent.run("Request")
        assert not owned
        assert path.exists() and path.read_bytes() == b""
    finally:
        for fd in owned:
            original_close(fd)
