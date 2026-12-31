"""A caller-edited request has the same bounded text contract as a new brief."""
import copy

import pytest

from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES
from pixelforge.runtime import MAX_PROMPT_BYTES


@pytest.mark.parametrize(("edited_request", "error", "message"), [
    (None, TypeError, "Prompt must be text."),
    (b"synthetic", TypeError, "Prompt must be text."),
    ("  \t\r\n", ValueError, "Prompt cannot be empty."),
    ("synthetic\x00marker", ValueError, "Prompt contains NUL characters."),
    ("synthetic\ud800", ValueError, "Prompt is not valid UTF-8 text."),
    ("я" * (MAX_PROMPT_BYTES // 2) + "x", ValueError, "Prompt exceeds the 64 KiB limit."),
])
def test_renderer_validates_caller_edited_request_before_rendering(edited_request, error, message):
    draft = build_game_brief("A garden puzzle")
    draft["request"] = edited_request
    before = copy.deepcopy(draft)
    with pytest.raises(error) as stopped:
        format_brief_markdown(draft)
    assert str(stopped.value).startswith(message)
    assert draft == before
    assert "synthetic" not in str(stopped.value)


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_renderer_retains_valid_edit_without_rebuilding_draft(language):
    draft = build_game_brief("A garden puzzle", language=language)
    edited = "  Бозии нав / 中文 / العربية\r\n`\x1b[2J\u200f\n"
    draft["request"] = edited
    before = copy.deepcopy(draft)
    shown = format_brief_markdown(draft, language=language)
    assert "  Бозии нав / 中文 / العربية\n`\\u001b[2J\\u200f\n" in shown
    assert draft == before


def test_exact_multibyte_limit_is_still_editable():
    draft = build_game_brief("A garden puzzle")
    draft["request"] = "я" * (MAX_PROMPT_BYTES // 2)
    assert len(draft["request"].encode("utf-8")) == MAX_PROMPT_BYTES
    assert draft["request"] in format_brief_markdown(draft)
