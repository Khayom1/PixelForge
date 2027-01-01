"""Edited draft containers must remain renderable planning evidence."""
import copy

import pytest

from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES


@pytest.mark.parametrize(("field", "value", "message"), [
    ("note", None, "Brief note must be nonempty UTF-8 text."),
    ("note", " ", "Brief note must be nonempty UTF-8 text."),
    ("note", "private\ud800", "Brief note must be nonempty UTF-8 text."),
    ("design_steps", {}, "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", "private", "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [None], "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [{"section": "private-marker", "decide": "Decide"}],
     "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [{"section": [], "decide": "Decide"}],
     "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [{"section": "mechanic"}],
     "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [{"section": "mechanic", "decide": 7}],
     "Brief design steps must be a list of valid section and decision objects."),
    ("design_steps", [{"section": "mechanic", "decide": "private\x00"}],
     "Brief design steps must be a list of valid section and decision objects."),
    ("acceptance_checks", "private", "Brief acceptance checks must be a list of nonempty UTF-8 text."),
    ("acceptance_checks", [False], "Brief acceptance checks must be a list of nonempty UTF-8 text."),
    ("acceptance_checks", ["private\ud800"], "Brief acceptance checks must be a list of nonempty UTF-8 text."),
    ("defaults", None, "Brief defaults must be a list of nonempty UTF-8 text."),
    ("defaults", [" "], "Brief defaults must be a list of nonempty UTF-8 text."),
])
def test_edited_structure_fixed_errors(field, value, message):
    draft = build_game_brief("Garden puzzle")
    draft[field] = value
    original = copy.deepcopy(draft)
    with pytest.raises(ValueError) as error:
        format_brief_markdown(draft)
    assert str(error.value) == message
    assert draft == original


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
def test_valid_edits_and_empty_lists_preserve_original(language):
    draft = build_game_brief("Garden puzzle", language=language)
    draft["design_steps"] = [{"section": "mechanic", "decide": "Боғ / 中文 / العربية"}]
    draft["acceptance_checks"] = ["Check the **garden**."]
    draft["defaults"] = []
    original = copy.deepcopy(draft)
    result = format_brief_markdown(draft, language=language)
    assert "Боғ / 中文 / العربية" in result
    assert "Check the **garden**." in result
    assert draft == original


@pytest.mark.parametrize("field", ["note", "decision", "acceptance", "defaults"])
def test_edited_prose_controls_are_visible_not_terminal_commands(field):
    draft = build_game_brief("Garden puzzle")
    prose = "Боғ **note**\r\n\x1b[2J\u202e\u0085\u200f العربية\u200d"
    if field == "note":
        draft["note"] = prose
    elif field == "decision":
        draft["design_steps"][0]["decide"] = prose
    elif field == "acceptance":
        draft["acceptance_checks"][0] = prose
    else:
        draft["defaults"] = [prose]
    original = copy.deepcopy(draft)
    result = format_brief_markdown(draft)
    assert "Боғ **note**\n\\u001b[2J\\u202e\\u0085\\u200f العربية\u200d" in result
    for control in ("\x1b", "\u202e", "\u0085", "\u200f", "\r"):
        assert control not in result
    assert draft == original


@pytest.mark.parametrize("language", BRIEF_LANGUAGES)
@pytest.mark.parametrize("edited,expected", [
    ("Check **garden**.\nAdd notes.", "Check **garden**.\nAdd notes."),
    ("Check.\n- [x] Verify", "Check.\n\\- [x] Verify"),
    ("Check.\n\n- [ ] Verify", "Check.\n\n\\- [ ] Verify"),
    ("Check.\r\n* [X] Verify", "Check.\n\\* [X] Verify"),
    ("Check.\n+ [ ] Verify", "Check.\n\\+ [ ] Verify"),
    ("Check.\n1. [x] Verify", "Check.\n1\\. [x] Verify"),
    ("Check.\n2) [x] Verify", "Check.\n2\\) [x] Verify"),
    ("Check.\n> - [x] Verify", "Check.\n\\> \\- [x] Verify"),
    ("- [x] Verify", "\\- [x] Verify"),
    ("Check.\n```text\n- [x] Example\n```", "Check.\n```text\n- [x] Example\n```"),
])
def test_edited_acceptance_task_markers_do_not_certify_completion(language, edited, expected):
    draft = build_game_brief("Garden puzzle", language=language)
    draft["acceptance_checks"] = [edited]
    original = copy.deepcopy(draft)
    markdown = format_brief_markdown(draft, language=language)
    assert f"- [ ] {expected}\n" in markdown
    assert draft == original
