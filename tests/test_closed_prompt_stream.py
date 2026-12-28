"""Unavailable explicitly selected stdin must not leak private stream exceptions."""
import io
import sys

import pytest

from pixelforge.cli import main


class BrokenStream:
    def isatty(self):
        raise ValueError("synthetic-private-stream-marker")


@pytest.mark.parametrize("command", ["brief", "plan", "preview", "ask"])
@pytest.mark.parametrize("kind", ["closed", "broken"])
def test_unavailable_input_reports_fixed_guidance_before_setup(command, kind, tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("Unavailable prompt stream must not cause model or workspace setup")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    if kind == "closed":
        stream = io.TextIOWrapper(io.BytesIO(b"synthetic-private-prompt"))
        stream.close()
    else:
        stream = BrokenStream()
    monkeypatch.setattr(sys, "stdin", stream)
    flags = {
        "brief": ["brief"], "plan": ["plan"], "preview": ["plan", "--preview"],
        "ask": ["ask", "--workspace", str(tmp_path / "missing")],
    }[command]
    monkeypatch.setattr(sys, "argv", ["pixelforge", *flags, "--stdin"])
    with pytest.raises(SystemExit) as stopped:
        main()
    result = capsys.readouterr()
    assert stopped.value.code != 0 and result.out == ""
    diagnostic = "Use an open UTF-8 binary stdin stream" if kind == "closed" else "Could not read prompt input from stdin."
    assert diagnostic in result.err
    assert "synthetic-private" not in result.err
    assert not list(tmp_path.iterdir())
