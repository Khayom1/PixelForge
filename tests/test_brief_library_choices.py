"""Library callers receive a stable validation error rather than a broken draft."""
import pytest

from pixelforge.brief import build_game_brief
from pixelforge.brief_i18n import BRIEF_LANGUAGES


@pytest.mark.parametrize(("field", "message"), [
    ("kind", "Unknown brief kind."),
    ("controls", "Unknown control choice."),
    ("layout", "Unknown layout."),
    ("genre", "Unknown genre."),
    ("asset_source", "Unknown asset source."),
    ("profile", "Unknown design profile."),
    ("language", "Unknown brief language."),
])
@pytest.mark.parametrize("invalid", ["private-fixture", 3, False, [], {}])
def test_unsupported_library_choice_is_not_echoed(field, message, invalid):
    with pytest.raises(ValueError) as err:
        build_game_brief("A garden puzzle", **{field: invalid})
    assert str(err.value) == message


@pytest.mark.parametrize("field", ["tile_size", "palette_size"])
@pytest.mark.parametrize("invalid", [True, False, 1.5, "16", 0, 257, [], {}])
def test_numeric_choices_reject_nonintegral_or_out_of_range_values(field, invalid):
    with pytest.raises(ValueError, match="must be a whole number"):
        build_game_brief("A garden puzzle", **{field: invalid})


@pytest.mark.parametrize("invalid", [True, 16, [], {}, "0x16"])
def test_canvas_choice_requires_dimensions_as_text(invalid):
    with pytest.raises(ValueError, match="Canvas size must be WIDTHxHEIGHT"):
        build_game_brief("A garden puzzle", canvas_size=invalid)


@pytest.mark.parametrize("invalid", [None, [], {}, 12, b"garden"])
def test_request_requires_text(invalid):
    with pytest.raises(TypeError, match="Prompt must be text"):
        build_game_brief(invalid)


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_valid_library_values_keep_exact_request_and_numeric_choices(language):
    prompt = "  Бозии боғ\n"
    brief = build_game_brief(
        prompt, kind="undecided", controls="undecided", layout="auto", genre="puzzle",
        tile_size=1, palette_size=256, canvas_size="16×16",
        asset_source="original", profile="tilemap", language=language,
    )
    assert brief["request"] == prompt
    assert brief["tile_size"] == 1 and brief["palette_size"] == 256
    assert brief["canvas_size"] == {"width": 16, "height": 16}
    assert brief["defaults"] == []
    assert brief["draft"] is True
