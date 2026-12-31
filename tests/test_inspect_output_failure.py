"""An incomplete offline project listing cannot be reported as success."""
import io
import sys

import pytest

from pixelforge import cli


class FailingOutput(io.StringIO):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode

    def write(self, value):
        if self.mode == "short":
            return super().write(value[:2])
        if self.mode == "write":
            raise OSError("synthetic-private-sink")
        return super().write(value)

    def flush(self):
        if self.mode == "flush":
            raise OSError("synthetic-private-sink")
        return super().flush()


@pytest.mark.parametrize("flags", [[], ["--json"]])
@pytest.mark.parametrize("failure", ["short", "write", "flush", "missing", "closed"])
def test_inspect_output_failure_is_path_free_and_nonzero(tmp_path, monkeypatch, capsys, flags, failure):
    (tmp_path / "fixture.txt").write_text("preserved", encoding="utf-8")

    def forbidden(*args, **kwargs):
        pytest.fail("Inspect must not initialize provider or model settings")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path), *flags])
    stream = None if failure == "missing" else FailingOutput(failure)
    if failure == "closed":
        stream.close()
    with monkeypatch.context() as patched:
        patched.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 2
    result = capsys.readouterr()
    assert result.err == "PixelForge inspect: could not write the complete project listing to stdout. Check your output destination.\n"
    assert "synthetic-private-sink" not in result.err
    assert str(tmp_path) not in result.err
    assert (tmp_path / "fixture.txt").read_text(encoding="utf-8") == "preserved"
