"""Bounded model/tool loop with compact JSONL tracing."""

from __future__ import annotations

import json
import math
import os
import stat
import time
import uuid
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Any, ClassVar, Protocol

from pixelforge.config import valid_agent_steps
from pixelforge.prompts import build_system_message
from pixelforge.provider import ModelReply, validate_completion_finish_reason
from pixelforge.review_evidence import AgentAttemptInProgress, ReviewEvidence
from pixelforge.tools import ToolRegistry

MAX_PROMPT_BYTES = 64 * 1024
MAX_SYSTEM_PROMPT_BYTES = 32 * 1024
MAX_MODEL_CONTENT_BYTES = 128 * 1024
MAX_TOOL_CALLS_PER_STEP = 8
MAX_TOOL_CALLS_PER_RUN = 32
MAX_TOOL_ARGUMENT_BYTES = 64 * 1024
MAX_TOOL_RESULT_BYTES = 256 * 1024
MAX_TOTAL_RESULT_BYTES = 1024 * 1024
MAX_TOOL_RESULT_DEPTH = 64
MAX_TOOL_RESULT_INTEGER_BITS = 16384

_INVALID_RESULT = "Tool operation returned an invalid result."
_EXECUTION_FAILED = "Tool operation could not be completed safely."
_OMITTED_RESULT = "Tool result omitted because the run output budget was exceeded."
_FALLBACK_BYTES = max(
    len(json.dumps({"ok": False, "error": message}).encode("utf-8"))
    for message in (_INVALID_RESULT, _EXECUTION_FAILED, _OMITTED_RESULT)
)


class _InvalidToolResult(ValueError):
    pass


class _ToolResultTooLarge(ValueError):
    pass


def _error_result(message: str) -> tuple[str, int, bool]:
    encoded = json.dumps({"ok": False, "error": message})
    return encoded, len(encoded.encode("utf-8")), False


def _validate_tool_result(result: Any, limit: int) -> bool:
    """Check the outer envelope and bound work before strict JSON encoding.

    The registry validates built-in tool results too. This guard owns the
    runtime's separate protocol boundary, including injected registries.
    Count a lower bound on serialized bytes and repeated references so a
    large or shared value cannot require unbounded encoding.
    """
    if type(result) is not dict or len(result) != 2:
        raise _InvalidToolResult
    if any(type(key) is not str for key in result):
        raise _InvalidToolResult
    success = result.get("ok")
    if type(success) is not bool:
        raise _InvalidToolResult
    if success:
        if "result" not in result or type(result["result"]) is not dict:
            raise _InvalidToolResult
    elif "error" not in result or type(result["error"]) is not str or not result["error"]:
        raise _InvalidToolResult

    remaining = limit
    ancestors: set[int] = set()

    def charge(size: int) -> None:
        nonlocal remaining
        remaining -= size
        if remaining < 0:
            raise _ToolResultTooLarge

    def visit(value: Any, depth: int) -> None:
        if depth > MAX_TOOL_RESULT_DEPTH:
            raise _InvalidToolResult
        kind = type(value)
        if kind is str:
            if len(value) + 2 > remaining:
                raise _ToolResultTooLarge
            charge(len(value.encode("utf-8")) + 2)
        elif kind is int:
            if value.bit_length() > MAX_TOOL_RESULT_INTEGER_BITS:
                raise _InvalidToolResult
            charge(1)
        elif kind is float:
            if not math.isfinite(value):
                raise _InvalidToolResult
            charge(1)
        elif value is None or kind is bool:
            charge(1)
        elif kind in (dict, list, tuple):
            charge(2)
            identity = id(value)
            if identity in ancestors:
                raise _InvalidToolResult
            ancestors.add(identity)
            try:
                if kind is dict:
                    for key, child in value.items():
                        if type(key) is not str:
                            raise _InvalidToolResult
                        visit(key, depth + 1)
                        visit(child, depth + 1)
                else:
                    for child in value:
                        visit(child, depth + 1)
            finally:
                ancestors.remove(identity)
        else:
            raise _InvalidToolResult

    # Count the handler payload root at depth one, not the outer result envelope.
    visit(result, 0)
    return success


def _encode_tool_result(result: Any, limit: int) -> tuple[str, int, bool]:
    success = _validate_tool_result(result, limit)
    chunks = []
    size = 0
    for chunk in json.JSONEncoder(ensure_ascii=False, allow_nan=False).iterencode(result):
        size += len(chunk.encode("utf-8"))
        if size > limit:
            raise _ToolResultTooLarge
        chunks.append(chunk)
    return "".join(chunks), size, success


def _utf8_size(text: str, message: str) -> int:
    """Measure valid UTF-8 without including malformed string data in errors."""
    try:
        return len(text.encode("utf-8"))
    except UnicodeEncodeError:
        raise ValueError(message) from None


def validate_user_prompt(prompt: str) -> None:
    """Validate request text before starting an agent run or creating a workspace."""
    if not isinstance(prompt, str):
        raise TypeError("Prompt must be text.")
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if "\x00" in prompt:
        raise ValueError("Prompt contains NUL characters. Save the source as UTF-8 plain text.")
    if _utf8_size(prompt, "Prompt is not valid UTF-8 text.") > MAX_PROMPT_BYTES:
        raise ValueError("Prompt exceeds the 64 KiB limit.")


class MalformedModelReply(TypeError):
    """Received model metadata has the wrong shape, not a tool execution error."""


class TraceFailure(RuntimeError):
    """Fixed trace failure, without a path or underlying exception message."""

    _MESSAGES: ClassVar[dict[str, str]] = {
        "trace_encode_failed": "Trace record could not be prepared safely.",
        "trace_open_failed": "Trace path is unsafe or cannot be opened.",
        "trace_write_failed": "Trace record could not be written completely.",
        "trace_close_failed": "Trace descriptor could not be closed safely.",
    }

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(self._MESSAGES[code])


def _discard_trace_descriptor(descriptor: int) -> None:
    """Release an owned descriptor once, without replacing a primary failure.

    Do not retry close after failure: it may already have released this number.
    """
    try:
        os.close(descriptor)
    except OSError:
        pass


class Provider(Protocol):
    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> ModelReply: ...


class AgentRuntime:
    def __init__(
        self,
        provider: Provider,
        tools: ToolRegistry,
        max_steps: int = 8,
        trace_path: str | Path | None = None,
        review_evidence: ReviewEvidence | None = None,
    ) -> None:
        if not valid_agent_steps(max_steps):
            raise ValueError("max_steps must be between 1 and 32.")
        self.provider = provider
        self.tools = tools
        self.max_steps = max_steps
        self.trace_path = Path(trace_path) if trace_path else None
        self.review_evidence = review_evidence
        self._attempt_lock = Lock()

    @staticmethod
    def _validate_trace_descriptor(descriptor: int) -> int:
        """Reject trace targets that could redirect or corrupt writes elsewhere."""
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise OSError("Trace target is not a regular file.")
        if metadata.st_nlink != 1:
            raise OSError("Trace target must not be hard-linked.")
        return descriptor

    @staticmethod
    def _open_trace_file(path: Path) -> int:
        """Open a regular, single-link trace file without following symlinks."""
        absolute_path = Path(os.path.abspath(path))
        if not absolute_path.name:
            raise RuntimeError("Trace path must identify a file.")

        if (
            hasattr(os, "O_NOFOLLOW")
            and hasattr(os, "O_DIRECTORY")
            and os.open in os.supports_dir_fd
            and os.mkdir in os.supports_dir_fd
        ):
            directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            directory_fd = os.open(absolute_path.anchor, directory_flags)
            trace_fd: int | None = None
            try:
                for part in absolute_path.parent.parts[1:]:
                    try:
                        next_fd = os.open(part, directory_flags, dir_fd=directory_fd)
                    except FileNotFoundError:
                        try:
                            os.mkdir(part, 0o700, dir_fd=directory_fd)
                        except FileExistsError:
                            pass
                        next_fd = os.open(part, directory_flags, dir_fd=directory_fd)
                    previous_fd, directory_fd = directory_fd, next_fd
                    os.close(previous_fd)

                trace_fd = os.open(
                    absolute_path.name,
                    os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
                    | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0),
                    0o600,
                    dir_fd=directory_fd,
                )
                AgentRuntime._validate_trace_descriptor(trace_fd)
            except BaseException:
                if trace_fd is not None:
                    _discard_trace_descriptor(trace_fd)
                _discard_trace_descriptor(directory_fd)
                raise
            try:
                os.close(directory_fd)
            except BaseException:
                # The trace was validated, but ownership has not reached the
                # caller yet. Do not leave it behind if parent cleanup fails.
                if trace_fd is not None:
                    _discard_trace_descriptor(trace_fd)
                raise
            assert trace_fd is not None
            return trace_fd

        # Portable fallback for platforms without descriptor-relative filesystem APIs.
        for candidate in (absolute_path.parent, *absolute_path.parent.parents):
            if candidate.is_symlink():
                raise RuntimeError("Trace path must not contain symlink components.")
        absolute_path.parent.mkdir(parents=True, exist_ok=True)
        for candidate in (absolute_path, *absolute_path.parents):
            if candidate.is_symlink():
                raise RuntimeError("Trace path must not contain symlink components.")
        flags = (
            os.O_WRONLY | os.O_CREAT | os.O_APPEND
            | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        )
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(absolute_path, flags, 0o600)
        try:
            return AgentRuntime._validate_trace_descriptor(descriptor)
        except BaseException:
            _discard_trace_descriptor(descriptor)
            raise

    def _trace(self, event: dict[str, Any]) -> None:
        if not self.trace_path:
            return
        try:
            encoded = (json.dumps({"timestamp": time.time(), **event}, allow_nan=False) + "\n").encode("utf-8")
        except (TypeError, ValueError, UnicodeError, OverflowError, RecursionError, OSError):
            raise TraceFailure("trace_encode_failed") from None
        try:
            descriptor = self._open_trace_file(self.trace_path)
        except (OSError, TypeError, ValueError, RuntimeError):
            raise TraceFailure("trace_open_failed") from None
        try:
            # One append request per complete record. A short write is not
            # complete, and may already have left a partial record. Do not
            # retry or append a guessed remainder after a failed operation.
            if os.write(descriptor, encoded) != len(encoded):
                raise TraceFailure("trace_write_failed")
        except OSError:
            _discard_trace_descriptor(descriptor)
            raise TraceFailure("trace_write_failed") from None
        except BaseException:
            _discard_trace_descriptor(descriptor)
            raise
        try:
            os.close(descriptor)
        except OSError:
            raise TraceFailure("trace_close_failed") from None

    @staticmethod
    def _validated_call(call: dict[str, Any]) -> tuple[str, str, str]:
        if not isinstance(call, dict):
            raise MalformedModelReply("Model returned a tool call that is not an object.")
        # Some compatible local providers omit the legacy type field. If
        # supplied, it must describe a function call, not another tool kind.
        if "type" in call and call["type"] != "function":
            raise ValueError("Model returned an unsupported tool call type.")
        call_id = call.get("id")
        function = call.get("function")
        if not isinstance(call_id, str):
            raise MalformedModelReply("Model returned a tool call ID that is not text.")
        _utf8_size(call_id, "Model returned a tool call ID that is not valid UTF-8.")
        if not call_id or len(call_id) > 128:
            raise ValueError("Model returned a tool call with an invalid ID.")
        if not isinstance(function, dict):
            raise MalformedModelReply("Model returned a tool call function that is not an object.")
        name = function.get("name")
        arguments = function.get("arguments", "{}")
        if not isinstance(name, str):
            raise MalformedModelReply("Model returned a tool name that is not text.")
        _utf8_size(name, "Model returned a tool name that is not valid UTF-8.")
        if not name or len(name) > 128:
            raise ValueError("Model returned a tool call with an invalid name.")
        if not isinstance(arguments, str):
            raise MalformedModelReply("Tool arguments must be a JSON string.")
        if _utf8_size(arguments, "Model returned tool arguments that are not valid UTF-8.") > MAX_TOOL_ARGUMENT_BYTES:
            raise ValueError("Tool arguments exceed the 64 KiB limit.")
        return call_id, name, arguments

    def run(self, prompt: str, system_prompt: str | None = None) -> str:
        # Reject overlap before validation, evidence reset, provider, or trace.
        owner = object()
        evidence: ReviewEvidence | None = None
        if not self._attempt_lock.acquire(blocking=False):
            raise AgentAttemptInProgress
        try:
            evidence = self.review_evidence
            if evidence is not None:
                evidence._begin_attempt(owner)
            return self._run_owned(prompt, system_prompt, evidence, owner)
        finally:
            try:
                if evidence is not None:
                    # A rejected shared-evidence claim owns nothing. The
                    # identity check keeps the existing owner's state intact.
                    evidence._end_attempt(owner)
            finally:
                self._attempt_lock.release()

    def _run_owned(
        self, prompt: str, system_prompt: str | None,
        evidence: ReviewEvidence | None, owner: object,
    ) -> str:
        max_steps = self.max_steps
        if not valid_agent_steps(max_steps):
            raise ValueError("max_steps must be between 1 and 32.")
        validate_user_prompt(prompt)
        if system_prompt is not None and not isinstance(system_prompt, str):
            raise TypeError("System prompt must be text.")
        if (
            system_prompt is not None
            and _utf8_size(system_prompt, "System prompt must be valid UTF-8 text.") > MAX_SYSTEM_PROMPT_BYTES
        ):
            raise ValueError("System prompt exceeds the 32 KiB limit.")

        run_id = uuid.uuid4().hex
        messages = [
            {"role": "system", "content": system_prompt} if system_prompt else build_system_message(),
            {"role": "user", "content": prompt},
        ]
        total_tool_calls = 0
        total_result_bytes = 0
        seen_call_ids: set[str] = set()

        for step in range(1, max_steps + 1):
            schemas = self.tools.schemas()
            # Providers may mutate their request; the runtime owns its history.
            reply = self.provider.complete(deepcopy(messages), schemas)
            if not isinstance(reply, ModelReply):
                raise MalformedModelReply("Provider returned an invalid response object.")
            validate_completion_finish_reason(reply.finish_reason)
            if not isinstance(reply.content, str) or not isinstance(reply.tool_calls, list):
                raise MalformedModelReply("Provider returned malformed message content or tool calls.")
            if _utf8_size(reply.content, "Model response content is not valid UTF-8.") > MAX_MODEL_CONTENT_BYTES:
                raise RuntimeError("Model response content exceeded the 128 KiB safety limit.")
            # An explicit tool turn cannot complete a tool-enabled run if
            # the provider omitted every declared call.
            if (
                schemas and reply.finish_reason in ("tool_calls", "function_call")
                and not reply.tool_calls
            ):
                raise RuntimeError("Model reported tool calls but returned none.")
            if reply.finish_reason == "stop" and reply.tool_calls:
                raise RuntimeError("Model reported a final stop but also returned tool calls.")

            self._trace(
                {
                    "run_id": run_id,
                    "step": step,
                    "event": "model_response",
                    "tool_call_count": len(reply.tool_calls),
                }
            )
            if not reply.tool_calls:
                if not reply.content.strip():
                    raise RuntimeError("Model returned neither a final answer nor a tool call.")
                if evidence is not None:
                    evidence._mark_final_attempt(owner)
                return reply.content
            if len(reply.tool_calls) > MAX_TOOL_CALLS_PER_STEP:
                raise RuntimeError(
                    f"Model requested {len(reply.tool_calls)} tools in one step; "
                    f"limit is {MAX_TOOL_CALLS_PER_STEP}."
                )
            if total_tool_calls + len(reply.tool_calls) > MAX_TOOL_CALLS_PER_RUN:
                raise RuntimeError(
                    f"Agent reached the total tool-call limit of {MAX_TOOL_CALLS_PER_RUN}."
                )

            validated = [self._validated_call(call) for call in reply.tool_calls]
            call_ids = [call_id for call_id, _, _ in validated]
            if len(set(call_ids)) != len(call_ids) or seen_call_ids.intersection(call_ids):
                raise ValueError("Model returned duplicate tool-call IDs.")
            # Admit a complete batch before any action. Reserve a fixed
            # correlation result for each call even if every tool body fails
            # serialization or exceeds its remaining per-run byte budget.
            if (
                MAX_TOOL_RESULT_BYTES < _FALLBACK_BYTES
                or MAX_TOTAL_RESULT_BYTES - total_result_bytes < len(validated) * _FALLBACK_BYTES
            ):
                raise RuntimeError("Agent reached the run output budget before starting a tool batch.")
            seen_call_ids.update(call_ids)

            messages.append(
                {
                    "role": "assistant",
                    "content": reply.content or None,
                    "tool_calls": [
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {"name": name, "arguments": arguments},
                        }
                        for call_id, name, arguments in validated
                    ],
                }
            )
            for position, (call_id, name, arguments) in enumerate(validated):
                limit = min(
                    MAX_TOOL_RESULT_BYTES,
                    MAX_TOTAL_RESULT_BYTES - total_result_bytes
                    - (len(validated) - position - 1) * _FALLBACK_BYTES,
                )
                omitted = False
                try:
                    result = self.tools.execute(name, arguments)
                except Exception:  # noqa: BLE001 - injected tool execution boundary
                    # A tool might have acted before failing; no automatic
                    # retry or rollback is implied by this safe envelope.
                    # Interrupts and other BaseExceptions still propagate.
                    encoded_result, result_size, success = _error_result(_EXECUTION_FAILED)
                else:
                    try:
                        encoded_result, result_size, success = _encode_tool_result(result, limit)
                    except _ToolResultTooLarge:
                        omitted = True
                        encoded_result, result_size, success = _error_result(_OMITTED_RESULT)
                    except (TypeError, ValueError, OverflowError, RecursionError):
                        encoded_result, result_size, success = _error_result(_INVALID_RESULT)
                total_result_bytes += result_size
                total_tool_calls += 1
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "name": name,
                        "content": encoded_result,
                    }
                )
                if evidence is not None:
                    evidence._record_attempt(owner, name, success=success, omitted=omitted)
                self._trace(
                    {
                        "run_id": run_id,
                        "step": step,
                        "event": "tool_result",
                        "tool": self.tools.trace_name(name),
                        "ok": success,
                    }
                )

        raise RuntimeError(f"Agent reached the configured limit of {max_steps} steps.")
