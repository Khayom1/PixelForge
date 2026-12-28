"""Model commands report late reply write failures without a second request."""
import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge import cli


class FailingSink(io.StringIO):
    def __init__(self, failure):
        super().__init__()
        self.failure = failure

    def write(self, text):
        if self.failure == "write":
            raise OSError("private-fixture-destination")
        if self.failure == "short":
            return super().write(text[:3])
        return super().write(text)

    def flush(self):
        if self.failure == "flush":
            raise OSError("private-fixture-destination")
        return super().flush()


@pytest.mark.parametrize("command", ["plan", "ask", "review"])
@pytest.mark.parametrize("failure", ["write", "short", "flush"])
def test_late_output_failure_is_explicit_and_never_retries(command, failure, tmp_path, monkeypatch, capsys):
    def forbidden(*_args, **_kwargs):
        pytest.fail("No actual model or network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://reply-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-reply")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    source = workspace / "notes.txt"
    source.write_text("Fixture", encoding="utf-8")
    requests = []

    def scripted(request, *, timeout):
        assert timeout == 5
        assert request.full_url == "https://reply-fixture.invalid/v1/chat/completions"
        assert not request.has_header("Authorization")
        requests.append(json.loads(request.data))
        return io.BytesIO(b'{"choices":[{"message":{"content":"Scripted reply"}}]}')

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    args = ["pixelforge", "plan" if command == "plan" else "ask", "--prompt", "Plan a garden puzzle."]
    if command != "plan":
        args += ["--workspace", str(workspace)]
    if command == "review":
        args += ["--read-only"]
    monkeypatch.setattr(sys, "argv", args)
    sink = FailingSink(failure)
    with monkeypatch.context() as streams:
        streams.setattr(sys, "stdout", sink)
        with pytest.raises(SystemExit) as stopped:
            cli.main()
        assert stopped.value.code == 2
        assert sys.stdout is sink
    assert len(requests) == 1
    stderr = capsys.readouterr().err
    assert "could not write the complete reply to stdout" in stderr
    assert "model request may already have completed" in stderr
    if command == "plan":
        assert "check your output destination before making another request" in stderr
    else:
        assert "check the workspace before retrying" in stderr
    assert "private-fixture-destination" not in stderr
    assert source.read_text(encoding="utf-8") == "Fixture"
    if command != "ask":
        assert not (workspace / ".pixelforge").exists()
