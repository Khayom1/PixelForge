"""An incomplete preview must not be mistaken for the actual request messages."""
import io
import json
import sys

import pytest

from pixelforge import cli


class FailedPreviewOutput(io.StringIO):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode

    def write(self, text):
        if self.mode == "short":
            return super().write(text[:1])
        if self.mode == "write":
            raise OSError("fixture-private-sink")
        return super().write(text)

    def flush(self):
        if self.mode == "flush":
            raise OSError("fixture-private-sink")
        return super().flush()


@pytest.mark.parametrize("failure", ["short", "write", "flush", "missing", "closed"])
def test_preview_output_failure_is_fixed_and_does_not_contact_provider(monkeypatch, capsys, failure):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Preview must never initialize a provider or workspace")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    prompt = "Нақшаи бозии боғро соз."
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--preview", "--prompt", prompt])
    stream = None if failure == "missing" else FailedPreviewOutput(failure)
    if failure == "closed":
        stream.close()
    with monkeypatch.context() as patched:
        patched.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 2
    output = capsys.readouterr()
    assert output.err == ("PixelForge plan preview: could not write the complete request messages to stdout. "
                          "No provider contacted; check your output destination.\n")
    assert prompt not in output.err
    assert "fixture-private-sink" not in output.err


def test_complete_preview_remains_ascii_safe_exact_request(monkeypatch, capsys):
    prompt = "Нақшаи бозии боғро соз."
    monkeypatch.setattr(sys, "argv", ["pixelforge", "plan", "--preview", "--prompt", prompt])
    cli.main()
    output = capsys.readouterr()
    assert output.out.isascii()
    assert json.loads(output.out)[1] == {"role": "user", "content": prompt}
    assert "no provider contacted" in output.err
