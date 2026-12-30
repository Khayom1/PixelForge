"""Offline contract check for planning reply UTF-8 recovery."""
import inspect
from pathlib import Path

import pytest

from pixelforge.planning import generate_game_plan
from pixelforge.provider import ModelReply, ProviderError

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "Plan an original 2D flower puzzle."


def test_planning_unicode_guide_describes_local_contract():
    doc = (ROOT / "docs/PROVIDER_DIAGNOSTICS.md").read_text("utf-8")
    section = doc.split("Even a syntactically valid JSON reply", 1)[1]
    normalized = " ".join(section.split())
    for phrase in (
        "Planning reply is not valid UTF-8 text.",
        "including a direct custom provider reply",
        "isolated high or low surrogate escapes",
        "without exposing the invalid text, presenting a partial plan, or making another request",
        "Older revisions may instead raise a generic encoding exception",
        "not a live model",
        "no project files or tools are involved",
    ):
        assert phrase in normalized


@pytest.mark.parametrize("content", ["synthetic high\ud800", "synthetic low\udfff"])
def test_version_aware_planning_rejects_unpaired_surrogate(content):
    supported = "Planning reply is not valid UTF-8 text." in inspect.getsource(generate_game_plan)

    class Scripted:
        calls = 0

        def complete(self, messages, tools):
            self.calls += 1
            assert tools == []
            assert messages[-1] == {"role": "user", "content": PROMPT}
            return ModelReply(content, [])

    provider = Scripted()
    if supported:
        with pytest.raises(ProviderError, match="Planning reply is not valid UTF-8 text") as failure:
            generate_game_plan(provider, PROMPT)
        assert "synthetic" not in str(failure.value)
    else:
        with pytest.raises(UnicodeEncodeError):
            generate_game_plan(provider, PROMPT)
    assert provider.calls == 1
