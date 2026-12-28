"""Check literal inventory planning examples through the offline CLI."""
import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("prompt", [
    ("In an existing pixel-art garden puzzle, collecting a seed with two simultaneous taps sometimes adds it twice. "
     "Plan an exactly-once inventory change. Preserve the existing inventory capacity and retry rules; leave unspecified quantities open."),
    ("Дар муаммои пикселии боғ ду ламси ҳамзамон баъзан як тухмиро ду бор илова мекунад. "
     "Нақшаи ислоҳеро пешниҳод кун ки танҳо як бор тағйир диҳад. Қоидаҳои мавҷудаи ҷой ва бозоғозиро нигоҳ дор."),
])
def test_inventory_preview_keeps_request_literal(prompt, monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/INVENTORY_PLANNING.md").read_text(encoding="utf-8")
    assert f'pixelforge plan --preview --prompt "{prompt}"' in guide
    assert guide.count("- [ ]") == 4 and "- [x]" not in guide
    assert "(docs/INVENTORY_PLANNING.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(INVENTORY_PLANNING.md)" in (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")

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
