"""Offline CLI listing retains exact filenames on legacy output streams."""
import io
import json
import sys

import pytest

from pixelforge import cli


@pytest.mark.parametrize("errors", ["strict", "replace", "ignore", "backslashreplace"])
def test_inspect_escapes_only_unrepresentable_names_without_losing_rows(
    tmp_path, monkeypatch, capsys, errors
):
    names = ["a.txt", "дараҷа 1.js", "庭園.json"]
    for name in names:
        (tmp_path / name).write_text("ordinary fixture", encoding="utf-8")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Inspect must not initialize model configuration or a provider")

    monkeypatch.setattr(cli.Settings, "from_env", forbidden)
    monkeypatch.setattr(cli, "OpenAICompatibleProvider", forbidden)
    args = ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    for flags in ([], ["--json"]):
        monkeypatch.setattr(sys, "argv", [*args, *flags])
        binary = io.BytesIO()
        stream = io.TextIOWrapper(binary, encoding="ascii", errors=errors, write_through=True)
        with monkeypatch.context() as patched:
            patched.setattr(sys, "stdout", stream)
            cli.main()
            assert sys.stdout is stream
            output = binary.getvalue().decode("ascii")
        if flags:
            assert json.loads(output) == {"files": sorted(names)}
        else:
            lines = output.splitlines()
            assert len(lines) == len(names)
            assert [lines[0], *[json.loads(line) for line in lines[1:]]] == sorted(names)
    assert capsys.readouterr().err == ""
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(names)
