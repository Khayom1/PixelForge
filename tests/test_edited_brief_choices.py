"""Canonical edited brief choices must not become catalog lookups for arbitrary values."""
import copy

import pytest

from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES


@pytest.mark.parametrize(("field", "message"), [
    ("kind", "Unknown brief kind."),
    ("controls", "Unknown control choice."),
    ("layout", "Unknown layout."),
    ("genre", "Unknown genre."),
    ("asset_source", "Unknown asset source."),
    ("profile", "Unknown design profile."),
])
@pytest.mark.parametrize("invalid", [None, "", "synthetic-private-choice", [], {}, False, 3])
def test_edited_canonical_choices_have_fixed_diagnostics(field, message, invalid):
    draft = build_game_brief("A garden puzzle")
    draft[field] = invalid
    before = copy.deepcopy(draft)
    with pytest.raises(ValueError) as error:
        format_brief_markdown(draft)
    assert str(error.value) == message
    assert draft == before


@pytest.mark.parametrize(("field", "message"), [
    ("kind", "Unknown brief kind."),
    ("controls", "Unknown control choice."),
])
def test_missing_required_edited_choice_is_not_silently_defaulted(field, message):
    draft = build_game_brief("A garden puzzle")
    del draft[field]
    with pytest.raises(ValueError) as error:
        format_brief_markdown(draft)
    assert str(error.value) == message


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_supported_canonical_choices_retain_exact_draft(language):
    draft = build_game_brief(
        "Боғ", kind="new-game", controls="touch", layout="portrait",
        genre="puzzle", asset_source="original", profile="sprite-animation", language=language,
    )
    original = copy.deepcopy(draft)
    output = format_brief_markdown(draft, language=language)
    assert "Боғ" in output
    assert draft == original
