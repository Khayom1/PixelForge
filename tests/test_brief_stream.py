"""Short binary reads must not truncate a prompt or weaken its byte limit."""
import io
import json
import sys

import pytest

from pixelforge.brief import read_brief_input
from pixelforge.cli import main
from pixelforge.runtime import MAX_PROMPT_BYTES


class ShortReads(io.BytesIO):
    def __init__(self, data: bytes, block_size: int = 1):
        super().__init__(data)
        self.block_size = block_size

    def read(self, size=-1):
        assert size == MAX_PROMPT_BYTES + 1 - self.tell()
        return super().read(min(size, self.block_size))


def test_short_reads_preserve_utf8_bom_and_exact_text():
    text = "  Саҳна: ★\r\nKeep \ufeff marker.\n"
    assert read_brief_input(ShortReads(b"\xef\xbb\xbf" + text.encode())) == text


@pytest.mark.parametrize("length", [MAX_PROMPT_BYTES, MAX_PROMPT_BYTES + 1])
def test_bound_applies_to_all_chunks(length):
    stream = ShortReads(b"a" * length, 521)
    if length == MAX_PROMPT_BYTES:
        assert read_brief_input(stream) == "a" * length
    else:
        with pytest.raises(ValueError, match="64 KiB"):
            read_brief_input(stream)
    assert stream.tell() == length


@pytest.mark.parametrize("failure", ["io", "would-block", "invalid-utf8"])
def test_late_failure_does_not_return_partial_request(failure):
    class FailingStream(ShortReads):
        def read(self, size=-1):
            if self.tell():
                if failure == "io":
                    raise OSError("private native failure")
                if failure == "would-block":
                    return None
            return super().read(size)

    stream = FailingStream(b"a\xff" if failure == "invalid-utf8" else b"ab")
    expected = "UTF-8" if failure == "invalid-utf8" else "Could not read prompt"
    with pytest.raises(ValueError, match=expected) as stopped:
        read_brief_input(stream)
    assert "private" not in str(stopped.value)


def test_cli_brief_short_reads_match_inline(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    text = "Муаммо: collect stars.\n"
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(ShortReads(text.encode())))
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin"])
    main()
    captured = capsys.readouterr()
    assert not captured.err
    assert json.loads(captured.out)["request"] == text
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("mode,flags,exit_code", [
    ("brief", [], 2),
    ("plan", ["--preview"], 1),
    ("plan", [], 1),
    ("ask", ["--workspace", "missing-game"], 1),
    ("ask", ["--workspace", "missing-game", "--read-only"], 1),
])
@pytest.mark.parametrize("failure", ["closed", "text-only", "late-closed"])
def test_unavailable_stdin_is_a_bounded_error_before_setup(
    monkeypatch, capsys, tmp_path, mode, flags, exit_code, failure,
):
    monkeypatch.chdir(tmp_path)
    if failure == "text-only":
        stream = io.StringIO("unavailable binary input")
    elif failure == "closed":
        stream = io.TextIOWrapper(io.BytesIO(b"draft"))
        stream.close()
    else:
        class LateClosed(ShortReads):
            def read(self, size=-1):
                if self.tell():
                    raise ValueError("private stream detail")
                return super().read(size)
        stream = io.TextIOWrapper(LateClosed(b"ab"))
    monkeypatch.setattr(sys, "stdin", stream)
    monkeypatch.setattr(sys, "argv", ["pixelforge", mode, "--stdin", *flags])

    def unexpected(*_args, **_kwargs):
        pytest.fail("Unavailable input must not initialize model or workspace")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", unexpected)
    monkeypatch.setattr("pixelforge.cli.Workspace", unexpected)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", unexpected)
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == exit_code
    captured = capsys.readouterr()
    assert captured.out == ""
    prefix = "PixelForge brief:" if mode == "brief" else "PixelForge error:"
    diagnostic = ("Could not read prompt input from stdin." if failure == "late-closed"
                  else "Use an open UTF-8 binary stdin stream, or use --prompt.")
    assert captured.err == f"{prefix} {diagnostic}\n"
    assert not list(tmp_path.iterdir())
