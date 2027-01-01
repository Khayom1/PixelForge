"""Bounded model/tool loop with compact JSONL tracing."""

from __future__ import annotations

import json
import os
import stat
import time
import uuid
from pathlib import Path
from typing import Any, Protocol

from pixelforge.config import valid_agent_steps
from pixelforge.prompts import build_system_message
from pixelforge.provider import ModelReply, validate_completion_finish_reason
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.tools import ToolRegistry

MAX_PROMPT_BYTES = 64 * 1024
MAX_SYSTEM_PROMPT_BYTES = 32 * 1024
MAX_MODEL_CONTENT_BYTES = 128 * 1024
MAX_TOOL_CALLS_PER_STEP = 8
MAX_TOOL_CALLS_PER_RUN = 32
MAX_TOOL_ARGUMENT_BYTES = 64 * 1024
MAX_TOOL_RESULT_BYTES = 256 * 1024
MAX_TOTAL_RESULT_BYTES = 1024 * 1024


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

    @staticmethod
    def _validate_trace_descriptor(descriptor: int) -> int:
        """Reject trace targets that could redirect or corrupt writes elsewhere."""
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise OSError("Trace target is not a regular file.")
            if metadata.st_nlink != 1:
                raise OSError("Trace target must not be hard-linked.")
        except BaseException:
            os.close(descriptor)
            raise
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
                    os.close(directory_fd)
                    directory_fd = next_fd

                descriptor = os.open(
                    absolute_path.name,
                    os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
                    | getattr(os, "O_NONBLOCK", 0),
                    0o600,
                    dir_fd=directory_fd,
                )
                return AgentRuntime._validate_trace_descriptor(descriptor)
            finally:
                os.close(directory_fd)

        # Portable fallback for platforms without descriptor-relative filesystem APIs.
        for candidate in (absolute_path.parent, *absolute_path.parent.parents):
            if candidate.is_symlink():
                raise RuntimeError("Trace path must not contain symlink components.")
        absolute_path.parent.mkdir(parents=True, exist_ok=True)
        for candidate in (absolute_path, *absolute_path.parents):
            if candidate.is_symlink():
                raise RuntimeError("Trace path must not contain symlink components.")
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NONBLOCK", 0)
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(absolute_path, flags, 0o600)
        return AgentRuntime._validate_trace_descriptor(descriptor)

    def _trace(self, event: dict[str, Any]) -> None:
        if not self.trace_path:
            return
        try:
            descriptor = self._open_trace_file(self.trace_path)
        except OSError as exc:
            raise RuntimeError(
                "Trace path is unsafe or cannot be opened."
            ) from exc
        with os.fdopen(descriptor, "a", encoding="utf-8") as stream:
            stream.write(json.dumps({"timestamp": time.time(), **event}) + "\n")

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
            raise MalformedModelReply(f"Tool arguments for {name} must be a JSON string.")
        if _utf8_size(arguments, "Model returned tool arguments that are not valid UTF-8.") > MAX_TOOL_ARGUMENT_BYTES:
            raise ValueError(f"Tool arguments for {name} exceed the 64 KiB limit.")
        return call_id, name, arguments

    def run(self, prompt: str, system_prompt: str | None = None) -> str:
        # Evidence belongs to this attempt, including early validation failures.
        if self.review_evidence is not None:
            self.review_evidence.reset()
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

        for step in range(1, max_steps + 1):
            schemas = self.tools.schemas()
            reply = self.provider.complete(messages, schemas)
            if not isinstance(reply, ModelReply):
                raise MalformedModelReply("Provider returned an invalid response object.")
            validate_completion_finish_reason(reply.finish_reason)
            if not isinstance(reply.content, str) or not isinstance(reply.tool_calls, list):
                raise MalformedModelReply("Provider returned malformed message content or tool calls.")
            if _utf8_size(reply.content, "Model response content is not valid UTF-8.") > MAX_MODEL_CONTENT_BYTES:
                raise RuntimeError("Model response content exceeded the 128 KiB safety limit.")
            # An explicit tool turn cannot complete a tool-enabled run if
            # the provider omitted every declared call.
            if schemas and reply.finish_reason == "tool_calls" and not reply.tool_calls:
                raise RuntimeError("Model reported tool calls but returned none.")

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
                if self.review_evidence is not None:
                    self.review_evidence.mark_final_reply()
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
            if len(set(call_ids)) != len(call_ids):
                raise ValueError("Model returned duplicate tool-call IDs.")

            messages.append(
                {
                    "role": "assistant",
                    "content": reply.content or None,
                    "tool_calls": reply.tool_calls,
                }
            )
            for call_id, name, arguments in validated:
                result = self.tools.execute(name, arguments)
                encoded_result = json.dumps(result, ensure_ascii=False)
                result_size = len(encoded_result.encode("utf-8"))
                remaining = MAX_TOTAL_RESULT_BYTES - total_result_bytes
                omitted = result_size > MAX_TOOL_RESULT_BYTES or result_size > remaining
                if omitted:
                    result = {
                        "ok": False,
                        "error": "Tool result omitted because the run output budget was exceeded.",
                    }
                    encoded_result = json.dumps(result)
                    result_size = len(encoded_result)
                total_result_bytes += result_size
                total_tool_calls += 1
                self._trace(
                    {
                        "run_id": run_id,
                        "step": step,
                        "event": "tool_result",
                        "tool": self.tools.trace_name(name),
                        "ok": result.get("ok", False),
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "name": name,
                        "content": encoded_result,
                    }
                )
                if self.review_evidence is not None:
                    self.review_evidence.record(name, success=result.get("ok") is True, omitted=omitted)

        raise RuntimeError(f"Agent reached the configured limit of {max_steps} steps.")
