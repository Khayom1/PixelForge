"""Full offline catalogs and actual local CLI routes; no model-language claims."""

import io
import json
import re
import socket
import subprocess
import sys
import urllib.request
from itertools import product

import pytest

from pixelforge.brief import BRIEF_CONTROLS, BRIEF_KINDS, BRIEF_PROFILES
from pixelforge.brief_i18n import _CATALOGS, BRIEF_LANGUAGES, brief_text
from pixelforge.cli import main

NEW = {
    "zh": (
        "PixelForge 游戏开发简报",
        "尚未决定",
        ("精灵动画", "图块地图", "场景流程与生命周期", "输入与无障碍", "相机取景与像素画缩放"),
        "制作像素风格的花园谜题。\n让规则保持未决定。",
        r"[\u3400-\u9fff]",
    ),
    "hi": (
        "PixelForge गेम विकास संक्षेप",
        "अभी तय नहीं",
        ("स्प्राइट ऐनिमेशन", "टाइल मानचित्र", "सीन का प्रवाह और जीवनचक्र", "इनपुट और सुलभता",
         "कैमरा फ़्रेमिंग और पिक्सेल आर्ट स्केलिंग"),
        "बगीचे की एक छोटी पिक्सेल पहेली बनाएं।\nनियम अभी तय नहीं हैं।",
        r"[\u0900-\u097f]",
    ),
    "ja": (
        "PixelForge ゲーム開発ブリーフ",
        "未決定",
        ("スプライトアニメーション", "タイルマップ", "シーンの流れとライフサイクル", "入力とアクセシビリティ",
         "カメラのフレーミングとピクセルアートの拡大縮小"),
        "小さな庭のピクセルパズルを作る。\nルールは未決定のまま。",
        r"[\u3040-\u30ff\u3400-\u9fff]",
    ),
}


@pytest.mark.parametrize("language", NEW)
def test_catalog_is_complete_and_uses_the_expected_script(language):
    title, undecided, profiles, _, script = NEW[language]
    catalog = _CATALOGS[language]
    assert tuple(BRIEF_LANGUAGES[-3:]) == tuple(NEW)
    assert len(catalog) == 141 and set(catalog) == set(_CATALOGS["en"])
    assert all(re.search(script, value) for value in catalog.values())
    assert all(value != _CATALOGS["en"][key] for key, value in catalog.items())
    assert catalog["md.title"] == title
    assert catalog["label.kind.undecided"] == catalog["label.controls.undecided"] == undecided
    assert tuple(catalog[f"profile.{profile}.label"] for profile in BRIEF_PROFILES) == profiles


@pytest.fixture
def offline_cli(monkeypatch, capsys, tmp_path):
    def forbidden(*_args, **_kwargs):
        pytest.fail("An offline brief cannot initialize a model or access/execute a project")

    monkeypatch.chdir(tmp_path)
    for name in (
        "pixelforge.cli.Workspace", "pixelforge.cli.Settings.from_env",
        "pixelforge.cli.OpenAICompatibleProvider", "pixelforge.cli.build_registry",
    ):
        monkeypatch.setattr(name, forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)

    def run(prompt, *args, via_stdin=False):
        if via_stdin:
            monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(
                io.BytesIO(b"\xef\xbb\xbf" + prompt.encode("utf-8")), encoding="ascii",
            ))
            source = ["--stdin"]
        else:
            source = ["--prompt", prompt]
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", *args, *source])
        main()
        result = capsys.readouterr()
        assert not result.err and not list(tmp_path.iterdir())
        return result.out

    return run


@pytest.mark.parametrize("language", NEW)
def test_full_new_locale_matrix_matches_canonical_english_fields(language, offline_cli):
    title, undecided, _, prompt, _ = NEW[language]
    # All 96 combinations per language, including neutral/mixed choices and
    # each planning profile. Rotate explicitly selected layout and genre.
    for index, (kind, controls, profile) in enumerate(product(
        BRIEF_KINDS, BRIEF_CONTROLS, (None, *BRIEF_PROFILES),
    )):
        layout = ("portrait", "landscape", "auto")[index % 3]
        genre = ("platformer", "top-down", "puzzle")[index % 3]
        flags = [
            "--kind", kind, "--controls", controls,
            "--layout", layout, "--genre", genre, "--tile-size", "16",
            "--canvas-size", "12x35", "--palette-size", "12",
        ] + (["--profile", profile] if profile else [])
        raw = offline_cli(prompt, "--lang", language, *flags)
        assert raw == offline_cli(prompt, "--language", language, *flags, via_stdin=True)
        brief = json.loads(raw)
        english = json.loads(offline_cli(prompt, "--lang", "en", *flags))
        human = {"design_steps", "acceptance_checks", "defaults", "note"}
        assert {k: v for k, v in brief.items() if k not in human} == {
            k: v for k, v in english.items() if k not in human
        }
        assert brief["request"] == prompt and brief["defaults"] == []
        assert brief["canvas_size"] == {"width": 12, "height": 35}
        assert [s["section"] for s in brief["design_steps"]] == [
            s["section"] for s in english["design_steps"]
        ]
        assert brief["design_steps"] != english["design_steps"]
        assert len(brief["acceptance_checks"]) == (10 if profile else 8)
        assert all(a != b for a, b in zip(
            brief["acceptance_checks"], english["acceptance_checks"], strict=True,
        ))
        md = offline_cli(prompt, "--lang", language, "--format", "markdown", *flags, via_stdin=True)
        assert md.startswith("# " + title)
        assert prompt in md and md.count("- [ ] ") == len(brief["acceptance_checks"])
        assert all(f"- [ ] {check}" in md for check in brief["acceptance_checks"])
        assert "- [x]" not in md and brief_text(language, "md.defaults") not in md
        if kind == "undecided" or controls == "undecided":
            assert undecided in md
        canvas = next(step["decide"] for step in brief["design_steps"]
                      if step["section"] == "logical-canvas")
        assert brief_text(language, "canvas.small_tile") in canvas
        assert brief_text(language, "canvas.partial_question") in canvas
    default = json.loads(offline_cli(prompt, "--lang", language))
    assert (default["kind"], default["controls"]) == ("feature", "both")
    assert default["defaults"] == [brief_text(language, "default.kind"),
                                   brief_text(language, "default.controls")]
    assert set(default) == {"draft", "request", "kind", "controls", "design_steps",
                            "acceptance_checks", "defaults", "note"}
