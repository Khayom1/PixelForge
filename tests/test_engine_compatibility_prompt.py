"""The game agent must not mix APIs from different engine versions.

Phaser's official 4.3 changelog documents version-specific AI skills:
https://phaser.io/download/release/v4.3.0/changelog
These fixtures check the actual prompt and allowed tool/result wire, not
a real model's knowledge of Phaser or the correctness of generated code.
"""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge.cli import main
from pixelforge.prompts import REVIEW_SYSTEM_PROMPT, SYSTEM_PROMPT
from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES

PITCH = (
    "  Plan a fix for the puzzle's touch restart action. "
    "Keep the existing engine, art and scoring; do not edit yet.\n"
)


@pytest.mark.parametrize("review", [False, True], ids=["edit", "review"])
@pytest.mark.parametrize(
    "declared",
    ["^3.90.0", "^4.3.0", None],
    ids=["phaser-3-range", "phaser-4-range", "unknown-version"],
)
def test_ask_passes_engine_compatibility_rules_and_allowed_manifest_context(
    tmp_path, monkeypatch, capsys, review, declared
):
    project = tmp_path / "puzzle"
    project.mkdir()
    manifest = {"name": "fixture", "dependencies": {}}
    if declared is not None:
        manifest["dependencies"]["phaser"] = declared
    original = json.dumps(manifest, indent=2) + "\n"
    package = project / "package.json"
    package.write_text(original, encoding="utf-8")

    def unexpected(*_args, **_kwargs):
        pytest.fail("Engine compatibility fixtures must not call a network or write project files")

    monkeypatch.setattr(socket.socket, "connect", unexpected)
    monkeypatch.setattr(socket.socket, "connect_ex", unexpected)
    monkeypatch.setattr(socket, "getaddrinfo", unexpected)
    monkeypatch.setattr("pixelforge.workspace.Workspace.write_text", unexpected)
    monkeypatch.setattr("pixelforge.tools.create_phaser_game", unexpected)
    monkeypatch.setattr("pixelforge.tools.verify_project", unexpected)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://engine-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "scripted-engine-model")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "2")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    args = ["pixelforge", "ask", "--workspace", str(project), "--prompt", PITCH]
    if review:
        args.append("--read-only")
    monkeypatch.setattr(sys, "argv", args)

    calls = [
        {"id": "list", "type": "function", "function": {
            "name": "list_project_files", "arguments": "{}",
        }},
        {"id": "manifest", "type": "function", "function": {
            "name": "read_text_file", "arguments": '{"path":"package.json"}',
        }},
    ]
    expected_names = ["list_project_files", "read_text_file"]
    if not review:
        expected_names.extend(["write_text_file", "verify_project", "create_phaser_game"])
    payloads = []

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://engine-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        payload = json.loads(request.data)
        assert [tool["function"]["name"] for tool in payload["tools"]] == expected_names
        assert payload["model"] == "scripted-engine-model"
        rules = REVIEW_SYSTEM_PROMPT if review else SYSTEM_PROMPT
        assert payload["messages"][:2] == [
            {"role": "system", "content": rules}, {"role": "user", "content": PITCH},
        ]
        assert "## Engine-version compatibility" in rules
        for guidance in (
            "only if relevant and within the selected workspace",
            "package.json",
            "declared version or range",
            "not proof of the exact installed version",
            "missing or ambiguous",
            "Phaser 3 and Phaser 4 APIs",
            "do not silently migrate",
            "do not install dependencies",
            "newest release is not the project's version",
        ):
            assert guidance in rules
        assert PITCH.strip() not in rules
        assert len(rules.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES

        payloads.append(payload)
        if len(payloads) == 1:
            # The system prompt has no guessed version or automatic project map.
            if declared:
                assert declared not in payload["messages"][0]["content"]
            reply = {"tool_calls": calls}
        else:
            assert len(payloads) == 2
            assert payload["messages"][2]["tool_calls"] == calls
            results = {
                item["tool_call_id"]: json.loads(item["content"])
                for item in payload["messages"][3:]
            }
            assert results == {
                "list": {"ok": True, "result": {"files": ["package.json"]}},
                "manifest": {"ok": True, "result": {"path": "package.json", "content": original}},
            }
            reply = {"content": "Scripted plan; installed engine version was not confirmed."}
        return io.BytesIO(json.dumps({"choices": [{"message": reply}]}).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    main()

    assert len(payloads) == 2
    assert payloads[0]["tools"] == payloads[1]["tools"]
    captured = capsys.readouterr()
    assert captured.err == "" and captured.out == "Scripted plan; installed engine version was not confirmed.\n"
    assert package.read_text(encoding="utf-8") == original
    trace = project / ".pixelforge" / "traces.jsonl"
    expected_paths = ["package.json"] if review else [
        ".pixelforge", ".pixelforge/traces.jsonl", "package.json",
    ]
    assert trace.exists() == (not review)
    assert sorted(p.relative_to(project).as_posix() for p in project.rglob("*")) == expected_paths
