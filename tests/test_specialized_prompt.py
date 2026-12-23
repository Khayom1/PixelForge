"""Check the system/user messages actually serialized by the `ask` entry point."""

import io
import json
import socket
import sys
import urllib.request

from pixelforge.cli import main
from pixelforge.prompts import SYSTEM_PROMPT
from pixelforge.runtime import MAX_SYSTEM_PROMPT_BYTES


def test_ask_sends_game_brief_rules_separately_from_the_original_pitch(
    tmp_path, monkeypatch, capsys
):
    workspace = tmp_path / "pitch-fixture"
    workspace.mkdir()
    pitch = "  Барои бозии 2D дар бораи парвариши гулҳо нақша навис. Кодро тағйир надеҳ.\n"
    requests = []

    def never_network(*_args, **_kwargs):
        raise AssertionError("The prompt serialization fixture must never use the network")

    def scripted_urlopen(request, *, timeout):
        assert request.full_url == "https://prompt-fixture.invalid/v1/chat/completions"
        assert request.get_method() == "POST" and timeout == 5
        assert not request.has_header("Authorization")
        requests.append(json.loads(request.data))
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted response."}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted_urlopen)
    monkeypatch.setattr(socket.socket, "connect", never_network)
    monkeypatch.setattr(socket.socket, "connect_ex", never_network)
    monkeypatch.setattr(socket, "getaddrinfo", never_network)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://prompt-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "offline-pixel-fixture")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", [
        "pixelforge", "ask", "--workspace", str(workspace), "--prompt", pitch,
    ])

    main()

    assert len(requests) == 1 and requests[0]["model"] == "offline-pixel-fixture"
    messages = requests[0]["messages"]
    assert messages == [
        {"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": pitch},
    ]
    assert pitch.strip() not in SYSTEM_PROMPT
    assert len(SYSTEM_PROMPT.encode("utf-8")) <= MAX_SYSTEM_PROMPT_BYTES
    for concept in (
        "pixel-art", "genre", "mechanics", "controls", "scenes", "assets",
        "acceptance checks", "assumptions", "benign", "registered tools",
    ):
        assert concept in SYSTEM_PROMPT.lower()
    assert "get_project_summary" not in SYSTEM_PROMPT
    assert "read_project_notes" not in SYSTEM_PROMPT
    available = {tool["function"]["name"] for tool in requests[0]["tools"]}
    for name in (
        "list_project_files", "read_text_file", "write_text_file", "verify_project",
        "create_phaser_game",
    ):
        assert name in SYSTEM_PROMPT and name in available
    output = capsys.readouterr()
    assert output.out.strip() == "Scripted response."
    assert output.err == ""
    assert [p.name for p in workspace.iterdir()] == [".pixelforge"]
