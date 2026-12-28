"""Check literal dialogue planning examples through the offline CLI."""
import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("prompt", [
    ("In an existing pixel-art town game, opening a shopkeeper conversation again sometimes applies the same choice twice. "
     "Plan a conversation-node and choice-state fix. Preserve the dialogue text, available choices and endings; do not add a story branch."),
    ("Дар бозии пикселии шаҳрак баъди дубора кушодани суҳбат бо фурӯшанда баъзан як интихоб ду бор иҷро мешавад. "
     "Нақшаи ислоҳи ҳолати суҳбатро деҳ. Матн, интихобҳо ва анҷоми мавҷударо нигоҳ дор; шохаи нави ҳикоя илова накун."),
])
def test_dialogue_preview_keeps_request_literal(prompt, monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/DIALOGUE_PLANNING.md").read_text(encoding="utf-8")
    assert f'pixelforge plan --preview --prompt "{prompt}"' in guide
    assert guide.count("- [ ]") == 4 and "- [x]" not in guide
    assert "(docs/DIALOGUE_PLANNING.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(DIALOGUE_PLANNING.md)" in (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Preview must not access the model or a project.")

    monkeypatch.chdir(tmp_path)
    for name in ("Workspace", "OpenAICompatibleProvider"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--preview", "--prompt", prompt])
    cli.main()
    output = capsys.readouterr()
    messages = json.loads(output.out)
    assert len(messages) == 2
    assert messages[1] == {"role": "user", "content": prompt}
    assert "no provider contacted" in output.err
    assert not list(tmp_path.iterdir())
