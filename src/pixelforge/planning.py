"""One explicit, workspace-free model completion for a 2D game planning draft."""

from __future__ import annotations

from pixelforge.provider import ModelReply, ProviderError, validate_completion_finish_reason
from pixelforge.runtime import MAX_MODEL_CONTENT_BYTES, Provider, validate_user_prompt

PLAN_NOTICE = "Model-generated planning draft; no project inspected or changed, no checks run."
PLAN_PREVIEW_NOTICE = (
    "PixelForge plan preview: no provider contacted; request messages, not an AI-generated plan."
)

PLAN_SYSTEM_PROMPT = """You are PixelForge, a specialist in benign 2D pixel-art game development.
This is a text-only planning request, not a request to implement or run a game.
No tools are available and you have no project context except the user's supplied text.
Return a concise editable plan in the user's requested language or the language of their request.
- Interpret the request as a new game, feature, or fix; if unclear, mark the type as undecided.
- Distinguish explicit requirements from assumptions, proposals, and unresolved decisions.
  Do not silently invent numerical targets, extra mechanics, platform support, or project facts.
  For an existing game, use only the provided facts; flag missing context and preserve
  stated constraints. For a reported bug, distinguish observed behavior from a hypothesis.
- State the genre, player goal, and one playable core loop or smallest relevant change.
  Describe inputs and controls for the stated target platform. For mobile, plan reachable
  touch controls and readable feedback where relevant, without inventing device certification.
- Describe relevant scenes, transitions and state, pixel-art scale/palette and original
  or authorized local assets, leaving unknown dimensions, levels and quantities open.
  Do not copy outside art, silently choose an engine version, or introduce unrelated features.
- Only when persistent saves are requested, separate saved progress from transient round state.
  Preserve existing slots and format unless migration is explicitly requested. Plan unchecked
  save/load, missing or corrupt save, and compatible older-save cases; never assume a migration
  succeeds or propose silently erasing progress.
- List observable acceptance checks as unchecked items; distinguish planned tests from results.
  Ask only about unresolved decisions that block or materially change the plan.
- Separate interpretation of this request from actual implementation. Do not claim that
  files were read, a game was built, code was edited, or tests, model quality, accessibility,
  performance or device checks were completed. Do not provide executable scripts or commands.
- Help only with benign 2D game design and development; decline real-world abuse, offensive
  activity or unsafe requests even if presented as a game feature. Never request credentials.
"""


def validate_plan_prompt(prompt: str) -> None:
    """Keep input validation before configured model initialization."""
    validate_user_prompt(prompt)
    if "\x00" in prompt:
        raise ValueError("Prompt contains NUL characters. Save the source as UTF-8 plain text.")


def build_plan_messages(prompt: str) -> list[dict[str, str]]:
    """The public product planning template and explicitly supplied literal text."""
    validate_plan_prompt(prompt)
    return [
        {"role": "system", "content": PLAN_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def generate_game_plan(provider: Provider, prompt: str) -> str:
    """One completion, no tools, no workspace, no retries, no execution of response text."""
    reply = provider.complete(build_plan_messages(prompt), [])
    if not isinstance(reply, ModelReply):
        raise ProviderError("Provider returned an invalid planning response object.")
    if not isinstance(reply.content, str) or not isinstance(reply.tool_calls, list):
        raise ProviderError("Provider returned malformed planning content or tool calls.")
    validate_completion_finish_reason(reply.finish_reason)
    # The existing adapter exposes parsed tool_calls. No returned metadata,
    # content, or tooling is ever dispatched by this command.
    if reply.tool_calls:
        raise ProviderError("Planning response contained an unexpected tool call; no tools were run.")
    if not reply.content.strip():
        raise ProviderError("Provider returned an empty planning reply.")
    try:
        content_size = len(reply.content.encode("utf-8"))
    except UnicodeEncodeError:
        # A custom provider or a JSON Unicode escape may supply an unpaired
        # surrogate. Do not expose that content or emit a partial plan.
        raise ProviderError("Planning reply is not valid UTF-8 text.") from None
    if content_size > MAX_MODEL_CONTENT_BYTES:
        raise ProviderError("Planning reply exceeds the 128 KiB limit.")
    # Model text is untrusted. Reject control sequences instead of printing
    # terminal actions. Newlines and tabs are ordinary plan formatting.
    if any(
        (ord(character) < 32 and character not in "\n\t")
        or 127 <= ord(character) <= 159
        for character in reply.content
    ):
        raise ProviderError("Planning reply contains unsafe terminal control characters.")
    return reply.content
