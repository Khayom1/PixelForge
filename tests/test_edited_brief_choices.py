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


@pytest.mark.parametrize(("field", "message"), [
    ("tile_size", "Tile size must be a whole number between 1 and 256 pixels."),
    ("palette_size", "Palette size must be a whole number between 1 and 256 opaque colors."),
])
@pytest.mark.parametrize("invalid", [None, True, False, 1.5, "16", 0, 257, [], {}, "private-fixture"])
def test_edited_numeric_choices_reject_invalid_values(field, message, invalid):
    draft = build_game_brief("A garden puzzle")
    draft[field] = invalid
    original = copy.deepcopy(draft)
    with pytest.raises(ValueError) as error:
        format_brief_markdown(draft)
    assert str(error.value) == message
    assert draft == original


@pytest.mark.parametrize("invalid", [
    None, {}, [], "16x16", True, 16, {"width": 16}, {"height": 16},
    {"width": 0, "height": 16}, {"width": 16, "height": 4097},
    {"width": True, "height": 16}, {"width": 16, "height": False},
    {"width": 16.5, "height": 16}, {"width": "private-fixture", "height": 16},
])
def test_edited_canvas_requires_bounded_integral_dimensions(invalid):
    draft = build_game_brief("A garden puzzle")
    draft["canvas_size"] = invalid
    original = copy.deepcopy(draft)
    with pytest.raises(ValueError) as error:
        format_brief_markdown(draft)
    assert str(error.value) == "Canvas size must contain width and height of 1-4096 logical pixels each."
    assert draft == original


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
@pytest.mark.parametrize(("tile", "palette", "width", "height"), [(1, 256, 1, 4096), (256, 1, 4096, 1)])
def test_valid_numeric_boundaries_render_without_rewriting_draft(language, tile, palette, width, height):
    draft = build_game_brief(
        "Боғ", tile_size=tile, palette_size=palette, canvas_size=f"{width}x{height}",
        language=language,
    )
    original = copy.deepcopy(draft)
    output = format_brief_markdown(draft, language=language)
    assert f"{tile} x {tile} px" in output
    assert f"{width} x {height} px" in output
    assert draft == original
