"""JSON brief output must not silently certify a partial or failed write."""
import io
import json
import sys

import pytest

from pixelforge import cli


class FailedBriefOutput(io.StringIO):
    def __init__(self, failure):
        super().__init__()
        self.failure = failure

    def write(self, text):
        if self.failure == "short":
            return super().write(text[:1])
        if self.failure == "write":
            raise OSError("fixture-private-sink")
        return super().write(text)

    def flush(self):
        if self.failure == "flush":
            raise OSError("fixture-private-sink")
        return super().flush()


@pytest.mark.parametrize("failure", ["short", "write", "flush", "missing", "closed"])
def test_brief_json_failure_is_fixed_no_provider(monkeypatch, capsys, failure):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Offline brief must not initialize a provider or workspace")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    prompt = "Боғи пикселӣ: ★"
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", prompt])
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


def test_complete_json_brief_remains_exact_ascii(monkeypatch, capsys):
    prompt = "Боғи пикселӣ: ★"
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", prompt])
    cli.main()
    output = capsys.readouterr()
    assert output.out.isascii()
    assert json.loads(output.out)["request"] == prompt
    assert output.err == ""
