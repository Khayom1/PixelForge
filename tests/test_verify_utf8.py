import json
import os
import sys
from io import BytesIO, StringIO, TextIOWrapper

import pytest

from pixelforge import cli
from pixelforge.verify import verify_project
from pixelforge.verify_text import VERIFY_TEXT_LANGUAGES, render_verify_failure, render_verify_text


def _fixture(tmp_path, case):
    project = tmp_path / "synthetic-private-project"
    if case == "missing":
        return project
    project.mkdir()
    (project / "package.json").write_text(json.dumps({
        "name": "synthetic-private-name", "scripts": {"build": "synthetic-never-run"},
        "dependencies": {"phaser": "3.90.0"},
    }), encoding="utf-8")
    (project / "src").mkdir()
    (project / "src" / "main.js").write_text("// synthetic-private-content\n", encoding="utf-8")
    (project / "index.html").write_text('<script type="module" src="./src/main.js"></script>', encoding="utf-8")
    if case == "healthy":
        (project / "package-lock.json").write_text("{}", encoding="utf-8")
    return project


def _files(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


@pytest.mark.parametrize("case", ["healthy", "advisory", "missing"])
@pytest.mark.parametrize("language", VERIFY_TEXT_LANGUAGES)
def test_utf8_report_matches_existing_result_and_exit_under_ascii(
    language, case, monkeypatch, tmp_path
):
    project = _fixture(tmp_path, case)
    expected = verify_project(project).as_dict()
    snapshot = _files(tmp_path)
    raw, errors = BytesIO(), BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    stderr = TextIOWrapper(errors, encoding="ascii", errors="strict", write_through=True)
    calls = []
    original = os.getenv

    def read_only_platform(key, default=None):
        assert not key.startswith("PIXELFORGE_"), "verify must not read model settings"
        return original(key, default)

    def checked(path):
        calls.append(path)
        return verify_project(path)

    def forbidden(*a, **kw):
        raise AssertionError("static verification must not construct provider or workspace")

    monkeypatch.setattr(os, "getenv", read_only_platform)
    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "Workspace", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(cli, "AgentRuntime", forbidden)
    monkeypatch.setattr(cli, "verify_project", checked)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project), "--lang", language, "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", stdout)
        stream.setattr(sys, "stderr", stderr)
        if expected["ok"]:
            cli.main()
        else:
            with pytest.raises(SystemExit) as err:
                cli.main()
            assert err.value.code == 2
        assert sys.stdout is stdout and stdout.encoding == "ascii"
        assert sys.stderr is stderr and stderr.encoding == "ascii"
    assert raw.getvalue().decode("utf-8") == render_verify_text(expected, language) + "\n"
    assert not errors.getvalue()
    assert calls == [project] and _files(tmp_path) == snapshot


@pytest.mark.parametrize("error_type", [ValueError, RuntimeError, OSError, PermissionError])
@pytest.mark.parametrize("language", VERIFY_TEXT_LANGUAGES)
def test_utf8_exception_uses_existing_fixed_localized_error_on_stderr(
    language, error_type, monkeypatch, tmp_path
):
    raw, errors = BytesIO(), BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True)
    stderr = TextIOWrapper(errors, encoding="ascii", errors="strict", write_through=True)
    calls = []

    def stopped(path):
        calls.append(path)
        raise error_type(f"synthetic-private-error {path}")

    monkeypatch.setattr(cli, "verify_project", stopped)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path), "--language", language, "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", stdout)
        stream.setattr(sys, "stderr", stderr)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
        assert sys.stdout is stdout and stdout.encoding == "ascii"
        assert sys.stderr is stderr and stderr.encoding == "ascii"
    assert not raw.getvalue()
    assert errors.getvalue().decode("utf-8") == render_verify_failure(language) + "\n"
    assert "synthetic-private" not in errors.getvalue().decode("utf-8")
    assert calls == [tmp_path] and not list(tmp_path.iterdir())


def test_utf8_without_language_rejects_before_verify(monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("invalid flag combination must not inspect a project")

    monkeypatch.setattr(cli, "verify_project", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic", "--utf8"])
    with pytest.raises(SystemExit) as err:
        cli.main()
    assert err.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out and captured.err == "PixelForge verify: --utf8 requires --lang.\n"


@pytest.mark.parametrize("closed", [False, True])
def test_utf8_without_open_binary_stdout_rejects_before_verify(closed, monkeypatch, capsys):
    def forbidden(*a, **kw):
        raise AssertionError("no binary stream must not inspect a project")

    stdout = TextIOWrapper(BytesIO(), encoding="ascii") if closed else StringIO()
    if closed:
        stdout.close()
    monkeypatch.setattr(cli, "verify_project", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic", "--language", "tg", "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", stdout)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 2
    assert capsys.readouterr().err == (
        "PixelForge verify: --utf8 requires an open binary stdout stream; "
        "omit --utf8 for the existing text stream.\n"
    )
    if not closed:
        assert not stdout.getvalue()


class _FailedBuffer:
    closed = False

    def __init__(self, failure):
        self.failure = failure
        self.seen = b""

    def write(self, payload):
        assert isinstance(payload, bytes)
        self.seen = payload
        if self.failure == "short":
            return len(payload) - 1
        if self.failure == "write":
            raise OSError("synthetic-private-sink-error")
        return len(payload)

    def flush(self):
        if self.failure == "flush":
            raise OSError("synthetic-private-flush-error")


@pytest.mark.parametrize("failure", ["short", "write", "flush"])
@pytest.mark.parametrize("case", ["healthy", "missing"])
def test_utf8_stdout_sink_failure_does_not_claim_gate_status(failure, case, monkeypatch, tmp_path, capsys):
    project = _fixture(tmp_path, case)
    expected = verify_project(project).as_dict()
    buffer = _FailedBuffer(failure)

    class Output:
        pass

    stream = Output()
    stream.buffer = buffer
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project), "--lang", "tg", "--utf8"])
    with monkeypatch.context() as terminal:
        terminal.setattr(sys, "stdout", stream)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1  # An output failure, not a normal 0/2 check outcome.
    assert buffer.seen.decode("utf-8") == render_verify_text(expected, "tg") + "\n"
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "PixelForge verify: could not write the complete UTF-8 static verification summary to stdout.\n"
    assert "synthetic-private" not in captured.err


@pytest.mark.parametrize("failure", ["unavailable", "short", "write", "flush", "absent"])
def test_utf8_exception_stderr_failure_keeps_exit_and_no_raw_message(failure, monkeypatch):
    def stopped(path):
        raise OSError("synthetic-private-verifier-error")

    raw = BytesIO()
    stdout = TextIOWrapper(raw, encoding="ascii", write_through=True)
    text_stderr = StringIO() if failure != "absent" else None
    if failure in {"short", "write", "flush"}:
        text_stderr.buffer = _FailedBuffer(failure)
    monkeypatch.setattr(cli, "verify_project", stopped)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", "synthetic", "--lang", "tg", "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", stdout)
        stream.setattr(sys, "stderr", text_stderr)
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
    assert not raw.getvalue()
    if text_stderr is not None:
        assert text_stderr.getvalue() == (
            "PixelForge verify: static verification failed; no result was produced. "
            "Could not write the localized UTF-8 error to stderr.\n"
        )


def test_utf8_stdout_and_stderr_failure_still_exits_nonzero(monkeypatch, tmp_path):
    project = _fixture(tmp_path, "healthy")

    class Output:
        buffer = _FailedBuffer("write")

    class ErrOutput:
        def write(self, text):
            raise OSError("synthetic-private-diagnostic-sink")

    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(project), "--lang", "en", "--utf8"])
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", Output())
        stream.setattr(sys, "stderr", ErrOutput())
        with pytest.raises(SystemExit) as err:
            cli.main()
        assert err.value.code == 1
