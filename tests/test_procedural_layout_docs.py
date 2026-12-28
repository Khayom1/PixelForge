"""Check literal procedural planning examples through the offline CLI."""
import json
import socket
import sys
import urllib.request
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("prompt", [
    ("Some randomly generated garden puzzles have no legal route to the flower. "
     "Plan a reproducible fix using the same seed, generation inputs and version. "
     "Preserve the authored tutorial and current retry rule; leave unspecified limits open."),
    ("Дар баъзе сатҳҳои тасодуфии муаммои боғ роҳи иҷозатдодашуда то гул вуҷуд надорад. "
     "Нақшаи ислоҳи такроршавандаро бо ҳамон seed, арзишҳои тавлид ва нусха пешниҳод кун. "
     "Сатҳи омӯзишӣ ва қоидаи бозоғозиро нигоҳ дор."),
])
def test_procedural_preview_keeps_request_literal(prompt, monkeypatch, capsys, tmp_path):
    guide = (ROOT / "docs/PROCEDURAL_LAYOUT_PLANNING.md").read_text(encoding="utf-8")
    assert f'pixelforge plan --preview --prompt "{prompt}"' in guide
    assert guide.count("- [ ]") == 4 and "- [x]" not in guide
    assert "(docs/PROCEDURAL_LAYOUT_PLANNING.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "(PROCEDURAL_LAYOUT_PLANNING.md)" in (ROOT / "docs/AGENT_WORKFLOW.md").read_text(encoding="utf-8")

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
