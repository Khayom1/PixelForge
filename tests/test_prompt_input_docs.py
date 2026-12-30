"""The documented local input errors are independent of model transport."""
import inspect
import sys
from pathlib import Path

import pytest

from pixelforge import cli
from pixelforge.runtime import validate_user_prompt


@pytest.mark.parametrize(("prompt", "message"), [
    ("ordinary\x00request", "Prompt contains NUL characters. Save the source as UTF-8 plain text."),
    ("ordinary\ud800request", "Prompt is not valid UTF-8 text."),
])
def test_local_input_error_before_setup(monkeypatch, capsys, prompt, message):
    doc = (Path(__file__).resolve().parents[1] / "docs/AGENT_WORKFLOW.md").read_text("utf-8")
    assert f"`{message}`" in doc
    assert "provider rejection" in doc

    def forbidden(*args, **kwargs):
        pytest.fail("Input validation must precede provider or project setup.")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr("urllib.request.urlopen", forbidden)
    # Planning already enforces this contract; recent shared validation
    # additionally covers both ask modes when the implementation is installed.
    commands = [["plan", "--prompt", prompt]]
    source = inspect.getsource(validate_user_prompt)
    if message in source:
        commands.extend([
            ["ask", "--workspace", "./unused", "--prompt", prompt],
            ["ask", "--read-only", "--workspace", "./unused", "--prompt", prompt],
        ])
    for command in commands:
        monkeypatch.setattr(sys, "argv", ["pixelforge", *command])
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 1
        result = capsys.readouterr()
        assert result.out == ""
        if message in source or "NUL characters" in message:
            assert result.err == f"PixelForge error: {message}\n"
        else:
            # An old planning route can still report the native encoding error.
            assert result.err.startswith("PixelForge error: ")
            assert "surrogates not allowed" in result.err or message in result.err
