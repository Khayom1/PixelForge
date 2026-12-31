"""An incomplete offline JSON brief cannot be reported as successful."""
import io
import json
import sys

import pytest

from pixelforge import cli


class FailedBriefOutput(io.StringIO):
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
def test_brief_json_output_fails_without_contacting_provider(monkeypatch, capsys, failure):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Offline brief must never initialize a provider or workspace")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    prompt = "Нақшаи бозии боғро соз."
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--format", "json", "--prompt", prompt])
    stream = None if failure == "missing" else FailedBriefOutput(failure)
    if failure == "closed":
        stream.close()
    with monkeypatch.context() as patched:
        patched.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 2
    output = capsys.readouterr()
    assert output.err == (
        "PixelForge brief: could not write the complete JSON brief to stdout. "
        "No provider contacted; check your output destination.\n"
    )
    assert prompt not in output.err
    assert "fixture-private-sink" not in output.err


def test_successful_brief_json_remains_ascii_safe(monkeypatch, capsys):
    prompt = "Нақшаи бозии боғро соз."
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--format", "json", "--prompt", prompt])
    cli.main()
    output = capsys.readouterr()
    assert output.out.isascii()
    assert prompt in json.dumps(json.loads(output.out), ensure_ascii=False)
    assert output.err == ""
