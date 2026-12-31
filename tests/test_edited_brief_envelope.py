"""An edited draft cannot silently lose its planning-only identity."""
import copy

import pytest

from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES


@pytest.mark.parametrize("wrong", [None, [], "synthetic private object", 42, True])
def test_non_object_is_a_fixed_error(wrong):
    with pytest.raises(ValueError, match=r"^Brief must be a draft object\.$"):
        format_brief_markdown(wrong)


@pytest.mark.parametrize("marker", [False, None, 0, 1, "true", "private-marker", [], {}])
def test_draft_marker_must_be_literal_true(marker):
    draft = build_game_brief("Garden puzzle")
    draft["draft"] = marker
    before = copy.deepcopy(draft)
    with pytest.raises(ValueError, match=r"^Brief must be a draft object\.$"):
        format_brief_markdown(draft)
    assert draft == before


@pytest.mark.parametrize(("field", "error", "message"), [
    ("draft", ValueError, r"^Brief must be a draft object\.$"),
    ("request", TypeError, r"^Prompt must be text\.$"),
])
def test_missing_envelope_fields_have_fixed_diagnostics(field, error, message):
    draft = build_game_brief("Garden puzzle")
    del draft[field]
    before = copy.deepcopy(draft)
    with pytest.raises(error, match=message):
        format_brief_markdown(draft)
    assert draft == before


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_valid_draft_stays_editable_without_rewriting(language):
    draft = build_game_brief("Garden puzzle", language=language)
    draft["request"] = "Боғ / 中文"
    before = copy.deepcopy(draft)
    assert "Боғ / 中文" in format_brief_markdown(draft, language=language)
    assert draft == before
