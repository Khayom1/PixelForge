from __future__ import annotations

import json
import sys

import pytest

from pixelforge.cli import main


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity"])
def test_verify_rejects_bare_non_json_number(tmp_path, monkeypatch, capsys, number):
    package = tmp_path / "package.json"
    content = (
        '{"name":"local-demo","scripts":{"build":"vite build"},'
        '"gameTuning":{"spawnRates":[1,' + number + ']}}'
    ).encode("utf-8")
    package.write_bytes(content)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("export {};", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.err == ""
    assert json.loads(captured.out)["checks"] == [{
        "name": "package_json", "ok": False,
        "detail": f"package.json contains {number}, which is not a JSON number. Use a finite number or null.",
    }]
    assert package.read_bytes() == content


def test_verify_accepts_same_tokens_when_quoted_and_regular_numbers(tmp_path, monkeypatch, capsys):
    (tmp_path / "package.json").write_text(
        '{"name":"local-demo","scripts":{"build":"vite build"},'
        '"gameTuning":{"labels":["NaN","Infinity","-Infinity"],"spawnRates":[1,-0.5,2e-3,null]}}',
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("export {};", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()

    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out)["ok"] is True
