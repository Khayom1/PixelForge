"""Benign multilingual planning acceptance fixtures, not model-quality scores."""

import io
import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge.cli import main

LANGUAGES = ("en", "tg", "ru", "uz", "tr", "es", "fr", "de", "pt")
CORPUS = json.loads(
    (Path(__file__).parent / "fixtures" / "prompt-acceptance-corpus.json").read_text(
        encoding="utf-8"
    )
)
SCENARIOS = CORPUS["scenarios"]
CASES = [
    pytest.param(scenario, language, id=f"{scenario['id']}-{language}")
    for scenario in SCENARIOS for language in LANGUAGES
]


def test_corpus_contains_three_explicit_work_types_in_all_nine_languages():
    assert CORPUS["schema_version"] == 1
    assert len(SCENARIOS) == 3
    assert {case["expected"]["kind"] for case in SCENARIOS} == {"new-game", "feature", "fix"}
    assert len({case["id"] for case in SCENARIOS}) == len(SCENARIOS)
    assert all(tuple(case["prompts"]) == LANGUAGES for case in SCENARIOS)
    prompts = [case["prompts"][locale] for case in SCENARIOS for locale in LANGUAGES]
    assert len(set(prompts)) == len(prompts) == 27
    assert all(text.strip() and "\ufffd" not in text and "\x00" not in text for text in prompts)


def explicit_flags(scenario):
    """Flags reflect the human-selected canonical options, not inferred text."""
    result = []
    for name, value in scenario["expected"].items():
        if name == "canvas_size":
            value = f"{value['width']}x{value['height']}"
        result.extend(("--" + name.replace("_", "-"), str(value)))
    return result


def forbid_network(monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("No real network connection may leave the acceptance fixture")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)


@pytest.mark.parametrize(("scenario", "language"), CASES)
def test_offline_brief_preserves_real_prompt_and_selected_machine_fields(
    scenario, language, tmp_path, monkeypatch, capsys
):
    forbid_network(monkeypatch)
    monkeypatch.chdir(tmp_path)

    def forbidden(*_args, **_kwargs):
        pytest.fail("A deterministic brief must not access a workspace or model")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    prompt = scenario["prompts"][language]
    args = ["pixelforge", "brief", "--lang", language, *explicit_flags(scenario)]

    def run(argv, stdin=None):
        if stdin is not None:
            monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin), encoding="ascii"))
        monkeypatch.setattr(sys, "argv", argv)
        main()
        out = capsys.readouterr()
        assert out.err == ""
        return out.out

    inline = run([*args, "--prompt", prompt])
    # A leading BOM is a stream marker, and all actual prompt characters remain intact.
    raw = b"\xef\xbb\xbf" + prompt.encode("utf-8")
    piped = run([*args, "--stdin"], raw)
    assert inline == piped
    draft = json.loads(inline)
    assert draft["draft"] is True and draft["request"] == prompt
    assert draft["defaults"] == []
    assert set(draft) == {
        "draft", "request", "design_steps", "acceptance_checks", "defaults", "note",
        *scenario["expected"],
    }
    for key, expected in scenario["expected"].items():
        assert draft[key] == expected
    assert [step["section"] for step in draft["design_steps"]] == scenario["sections"]
    assert all(step["decide"].strip() for step in draft["design_steps"])
    assert len(draft["acceptance_checks"]) == scenario["check_count"]
    assert all(check.strip() for check in draft["acceptance_checks"])
    markdown = run([*args, "--stdin", "--format", "markdown"], raw)
    assert f"```text\n{prompt}\n```" in markdown
    assert markdown.count("- [ ] ") == scenario["check_count"]
    assert all(f"- [ ] {check}" in markdown for check in draft["acceptance_checks"])
    assert "- [x]" not in markdown
    if language != "en":
        english = json.loads(run([
            "pixelforge", "brief", "--lang", "en", *explicit_flags(scenario), "--prompt", prompt,
        ]))
        assert english["request"] == draft["request"]
        assert english["note"] != draft["note"]
        assert english["design_steps"] != draft["design_steps"]
        assert english["acceptance_checks"] != draft["acceptance_checks"]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("scenario", "language"), CASES)
def test_review_wire_preserves_localized_prompt_without_model_or_project_edits(
    scenario, language, tmp_path, monkeypatch, capsys
):
    """Intercept the existing transport; do not test what a real provider understands."""
    forbid_network(monkeypatch)
    workspace = tmp_path / "review-example"
    workspace.mkdir()
    note = workspace / "PROJECT_NOTES.md"
    note.write_bytes(b"Ordinary synthetic notes; no game code.\n")
    before = note.read_bytes()
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://prompt-corpus-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "offline-scripted-prompt-corpus")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    prompt = scenario["prompts"][language]
    payloads = []

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://prompt-corpus-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert payload["model"] == "offline-scripted-prompt-corpus"
        assert payload["messages"][1] == {"role": "user", "content": prompt}
        assert {tool["function"]["name"] for tool in payload["tools"]} == {
            "list_project_files", "read_text_file",
        }
        payloads.append(request.data)
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted reply only."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    flags = ["pixelforge", "ask", "--read-only", "--workspace", str(workspace)]
    monkeypatch.setattr(sys, "argv", [*flags, "--prompt", prompt])
    main()
    inline = capsys.readouterr()
    monkeypatch.setattr(
        sys, "stdin", io.TextIOWrapper(io.BytesIO(prompt.encode("utf-8")), encoding="ascii")
    )
    monkeypatch.setattr(sys, "argv", [*flags, "--stdin"])
    main()
    piped = capsys.readouterr()
    assert len(payloads) == 2 and payloads[0] == payloads[1]
    assert inline.out == piped.out == "Scripted reply only.\n"
    assert inline.err == piped.err == ""
    assert list(workspace.iterdir()) == [note] and note.read_bytes() == before
