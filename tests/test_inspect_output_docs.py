"""The documented bounded-listing output recovery is offline and version-aware."""
import inspect
import io
import json
import os
import sys
from pathlib import Path

import pytest

from pixelforge import cli

ROOT = Path(__file__).resolve().parents[1]


class ShortOutput(io.StringIO):
    def write(self, text):
        return super().write(text[:2])


@pytest.mark.parametrize("flags", [[], ["--json"]])
def test_listing_output_recovery_distinguishes_cap_and_short_write(flags, tmp_path, monkeypatch, capsys):
    readme = (ROOT / "README.md").read_text("utf-8")
    guide = (ROOT / "docs/UTF8_OUTPUT.md").read_text("utf-8")
    section = " ".join(guide.split("## Offline file listing output", 1)[1]
                       .split("## Model reply output", 1)[0].split())
    assert "(docs/UTF8_OUTPUT.md#offline-file-listing-output)" in readme
    for clause in ("deliberately capped listing may succeed with a warning on stderr",
                   "A short write, flush failure or unavailable stdout",
                   "exit 2 with", "may not detect a short write",
                   "Never use a partial JSON file as a complete list",
                   "No model request or project edit is required"):
        assert clause in section
    supported = "could not write the complete project listing to stdout" in inspect.getsource(cli.main)
    if "PIXELFORGE_INSPECT_DOCS_EXPECT" in os.environ:
        assert supported == (os.environ["PIXELFORGE_INSPECT_DOCS_EXPECT"] == "1")

    def forbidden(*args, **kwargs):
        pytest.fail("An inspect command must not start a model request")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    (tmp_path / "fixture.txt").write_text("preserved", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path), *flags])
    short = ShortOutput()
    with monkeypatch.context() as patched:
        patched.setattr(sys, "stdout", short)
        if supported:
            with pytest.raises(SystemExit) as stopped:
                cli.main()
            assert stopped.value.code == 2
        else:
            cli.main()
    out = capsys.readouterr()
    if supported:
        assert "could not write the complete project listing to stdout" in out.err
    else:
        assert not out.err
    assert short.getvalue() != (json.dumps({"files": ["fixture.txt"]}, indent=2) + "\n" if flags else "fixture.txt\n")
    cli.main()
    complete = capsys.readouterr()
    assert not complete.err
    if flags:
        assert json.loads(complete.out) == {"files": ["fixture.txt"]}
    else:
        assert complete.out == "fixture.txt\n"
    assert (tmp_path / "fixture.txt").read_text(encoding="utf-8") == "preserved"
