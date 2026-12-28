"""No model request or workspace setup when the reply stream is already unavailable."""
import io
import sys

import pytest

from pixelforge import cli


@pytest.mark.parametrize("command", ["plan", "ask", "review"])
@pytest.mark.parametrize("missing", [True, False], ids=["missing", "closed"])
def test_model_commands_reject_unavailable_output_before_setup(
    command, missing, tmp_path, monkeypatch, capsys
):
    workspace = tmp_path / "new-project"

    def forbidden(*_args, **_kwargs):
        pytest.fail("An unavailable reply stream must stop before model or workspace setup")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    args = ["pixelforge", "plan" if command == "plan" else "ask",
            "--prompt", "Plan a garden puzzle."]
    if command != "plan":
        args += ["--workspace", str(workspace)]
    if command == "review":
        args += ["--read-only", "--review-evidence"]
    monkeypatch.setattr(sys, "argv", args)
    output = None if missing else io.StringIO()
    if output is not None:
        output.close()
    with monkeypatch.context() as streams:
        streams.setattr(sys, "stdout", output)
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 2
        assert sys.stdout is output
    assert "open stdout" in capsys.readouterr().err
    assert not workspace.exists()
