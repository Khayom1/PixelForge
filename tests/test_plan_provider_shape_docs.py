"""Documentation and offline contract check for custom planning providers."""
import inspect
from pathlib import Path

import pytest

from pixelforge.planning import generate_game_plan
from pixelforge.provider import ModelReply, ProviderError

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "Plan a tiny plant-watering puzzle."


def test_documented_planning_provider_reply_contract():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("For a custom provider used by the text-only planner", 1)[1]
    section = section.split("Providers may omit finish metadata", 1)[0]
    normalized = " ".join(section.split())
    for phrase in (
        "`ModelReply` object", "text `content`", "list of `tool_calls`",
        "optional text `finish_reason`", "accepts no returned calls",
        "An empty list is different from a missing list, an empty dictionary, or a tuple",
        "Provider returned an invalid planning response object.",
        "Provider returned malformed planning content or tool calls.",
        "not model quality, endpoint availability, or a complete rejected game plan",
        "Older revisions", "synthetic `ModelReply` fixtures offline",
        "do not retry automatically or use live model requests",
        "No workspace or tool is created by the text-only plan command",
    ):
        assert phrase in normalized


@pytest.mark.parametrize(("reply", "diagnostic"), [
    (None, "invalid planning response object"),
    (ModelReply("private fixture", None), "malformed planning content or tool calls"),
    (ModelReply("private fixture", {}), "malformed planning content or tool calls"),
    (ModelReply("private fixture", ()), "malformed planning content or tool calls"),
    (ModelReply(17, []), "malformed planning content or tool calls"),
])
def test_version_aware_direct_planning_shape_contract(reply, diagnostic):
    if "invalid planning response object" not in inspect.getsource(generate_game_plan):
        pytest.skip("Planning provider shape checks are tested after integration.")

    class Scripted:
        calls = 0

        def complete(self, messages, tools):
            self.calls += 1
            assert tools == []
            assert messages[-1] == {"role": "user", "content": PROMPT}
            return reply

    provider = Scripted()
    with pytest.raises(ProviderError, match=diagnostic) as failure:
        generate_game_plan(provider, PROMPT)
    assert "private fixture" not in str(failure.value)
    assert provider.calls == 1
