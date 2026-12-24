"""Structural checks: no supported language may silently fall back to English."""

from string import Formatter

from pixelforge.brief_i18n import _CATALOGS, BRIEF_LANGUAGES


def test_all_brief_catalogs_have_identical_keys_and_number_placeholders():
    expected_languages = {
        "en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az",
        "zh", "hi", "ja",
    }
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


def test_new_brief_languages_have_distinct_titles_and_all_profile_labels():
    expected = {
        "it": ("Piano di sviluppo del gioco PixelForge", "Animazione degli sprite",
               "Mappa di tile", "Flusso e ciclo di vita delle scene", "Input e accessibilità",
               "Inquadratura della camera e ridimensionamento della pixel art"),
        "id": ("Draf pengembangan permainan PixelForge", "Animasi sprite",
               "Peta tile", "Alur dan siklus hidup scene", "Masukan dan aksesibilitas",
               "Pembingkaian kamera dan penskalaan pixel art"),
        "az": ("PixelForge oyun hazırlanması üçün plan", "Sprayt animasiyası",
               "Tayl xəritəsi", "Səhnə axını və həyat dövrü", "Giriş və əlçatanlıq",
               "Kamera kadrı və piksel təsvirinin miqyaslanması"),
    }
    keys = (
        "md.title", "profile.sprite-animation.label", "profile.tilemap.label",
        "profile.scene-flow.label", "profile.input-accessibility.label",
        "profile.camera-scaling.label",
    )
    for language, text in expected.items():
        assert tuple(_CATALOGS[language][key] for key in keys) == text
        assert len(_CATALOGS[language]) == len(_CATALOGS["en"])
