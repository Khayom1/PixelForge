"""Structural checks: no supported language may silently fall back to English."""

from string import Formatter

from pixelforge.brief_i18n import _CATALOGS, BRIEF_LANGUAGES


def test_all_brief_catalogs_have_identical_keys_and_number_placeholders():
    expected_languages = {"en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt"}
    assert set(BRIEF_LANGUAGES) == expected_languages
    formatter = Formatter()

    def placeholders(message):
        return sorted(name for _, name, _, _ in formatter.parse(message) if name is not None)

    source = _CATALOGS["en"]
    for catalog in _CATALOGS.values():
        assert catalog.keys() == source.keys()
        assert all(
            message.strip() and placeholders(message) == placeholders(source[key])
            for key, message in catalog.items()
        )
