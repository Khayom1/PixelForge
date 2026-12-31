"""Offline contract for the three additional explicit direction marks."""
import inspect
import os
from pathlib import Path

import pytest

from pixelforge.planning import generate_game_plan
from pixelforge.provider import ModelReply, ProviderError

PROMPT = "Plan an original pixel garden puzzle."


def test_guide_distinguishes_direction_marks_from_language():
    doc = (Path(__file__).resolve().parents[1] / "docs/AGENT_WORKFLOW.md").read_text("utf-8")
    section = " ".join(doc.split("A supporting revision additionally rejects", 1)[1]
                       .split("Carry only the decisions", 1)[0].split())
    for phrase in ("U+061C (Arabic Letter Mark)", "U+200E (Left-to-Right Mark)",
                   "U+200F (Right-to-Left Mark)", "no part of the rejected reply is displayed",
                   "shaping joiners U+200C/U+200D remain valid",
                   "Earlier builds may accept the three additional direction marks",
                   "no automatic retry or new provider call is made",
                   "preserve source text in JSON"):
        assert phrase in section


@pytest.mark.parametrize("point", [0x061C, 0x200E, 0x200F, 0x200C, 0x200D])
def test_version_aware_direction_mark_examples(point):
    modern = "ord(character) in (0x061C, 0x200E, 0x200F)" in inspect.getsource(generate_game_plan)
    if "PIXELFORGE_PLAN_DIRECTION_EXPECT" in os.environ:
        assert modern == (os.environ["PIXELFORGE_PLAN_DIRECTION_EXPECT"] == "1")
    reply = "خُطَّة 2 / synthetic " + chr(point) + " local fixture"

    class Scripted:
        calls = 0

        def complete(self, messages, tools):
            self.calls += 1
            assert tools == []
            assert messages[-1] == {"role": "user", "content": PROMPT}
            return ModelReply(reply, [])

    provider = Scripted()
    if modern and point in (0x061C, 0x200E, 0x200F):
        with pytest.raises(ProviderError, match="unsafe terminal control characters") as caught:
            generate_game_plan(provider, PROMPT)
        assert "local fixture" not in str(caught.value) and chr(point) not in str(caught.value)
    else:
        assert generate_game_plan(provider, PROMPT) == reply
    assert provider.calls == 1
