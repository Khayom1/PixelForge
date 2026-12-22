import json
import shlex
import sys
from pathlib import PureWindowsPath

import pytest

from pixelforge import __version__
from pixelforge.cli import _project_navigation_hint, main


@pytest.fixture
def malformed_provider_settings(monkeypatch) -> None:
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "invalid-number")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "invalid-number")


def test_cli_version(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["pixelforge", "--version"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 0
    assert capsys.readouterr().out.strip() == f"pixelforge {__version__}"


def test_cli_init_creates_phaser_project(tmp_path, monkeypatch, capsys) -> None:
    output = tmp_path / "star-runner"
    monkeypatch.setattr(
        sys,
        "argv",
        ["pixelforge", "init", "--name", "Star Runner", "--output", str(output)],
    )
    main()
    assert (output / "package.json").is_file()
    assert (output / "src" / "main.js").is_file()
    assert f"Created Phaser 3 project at {output}" in capsys.readouterr().out


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX-specific navigation hint")
def test_cli_init_quotes_navigation_path(tmp_path, monkeypatch, capsys) -> None:
    output = tmp_path / "Khayom's Games" / "star-runner"
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "init", "--name", "Star Runner", "--output", str(output)]
    )

    main()

    lines = capsys.readouterr().out.splitlines()
    cd_line = next(line for line in lines if line.startswith("  cd "))
    assert shlex.split(cd_line) == ["cd", str(output.resolve())]
    assert (output / "package.json").is_file()


def test_windows_navigation_hint_does_not_assume_a_shell() -> None:
    output = PureWindowsPath("C:/Users/Khayom's Games/star-runner")
    assert _project_navigation_hint(output) == (
        "Open a terminal in the project folder shown above, then run:"
    )


def test_cli_inspect_reports_empty_workspace(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    )
    main()
    assert capsys.readouterr().out.strip() == "No project files found."


def test_cli_inspect_lists_project_files(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    (tmp_path / "main.js").write_text("console.log('ready');", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    )
    main()
    assert capsys.readouterr().out.strip() == "main.js"


def test_cli_inspect_json_lists_relative_paths_only(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "дараҷа 1.js").write_text("unused file contents", encoding="utf-8")
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "skipped.js").touch()
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path), "--json"]
    )

    main()

    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"files": ["a.txt", "src/дараҷа 1.js"]}
    assert captured.err == ""


def test_cli_inspect_json_reports_empty_array(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path), "--json"]
    )

    main()

    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"files": []}
    assert captured.err == ""


def test_cli_inspect_json_keeps_human_listing_limit(tmp_path, monkeypatch, capsys) -> None:
    for index in range(201):
        (tmp_path / f"{index:03d}.txt").touch()
    base_argv = ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", base_argv)
    main()
    human_output = capsys.readouterr().out.splitlines()

    monkeypatch.setattr(sys, "argv", [*base_argv, "--json"])
    main()

    assert len(human_output) == 200
    assert json.loads(capsys.readouterr().out) == {"files": human_output}


def test_cli_ask_uses_configured_provider(tmp_path, monkeypatch, capsys) -> None:
    class FakeProvider:
        def __init__(self, base_url, model, api_key, timeout_seconds):
            assert model == "local-test-model"

        def complete(self, messages, tools):
            from pixelforge.provider import ModelReply

            return ModelReply("Task completed.", [])

    monkeypatch.setenv("PIXELFORGE_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "local-test-model")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", FakeProvider)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "pixelforge",
            "ask",
            "--workspace",
            str(tmp_path),
            "--prompt",
            "Inspect this project.",
        ],
    )
    main()
    assert capsys.readouterr().out.strip() == "Task completed."
    assert (tmp_path / ".pixelforge" / "traces.jsonl").is_file()


def test_cli_ask_reports_missing_model_configuration(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.delenv("PIXELFORGE_MODEL", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "pixelforge",
            "ask",
            "--workspace",
            str(tmp_path),
            "--prompt",
            "Inspect this project.",
        ],
    )
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    assert "PIXELFORGE_MODEL" in capsys.readouterr().err


def test_cli_verify_emits_json(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    (tmp_path / "package.json").write_text(json.dumps({
        "name": "demo", "scripts": {"build": "vite build"},
    }), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])
    main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["project_type"] == "javascript"
    assert payload["ok"] is True


def test_cli_failed_verification_keeps_json_and_exit_code(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    missing_workspace = tmp_path / "missing"
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "verify", "--workspace", str(missing_workspace)]
    )
    with pytest.raises(SystemExit) as error:
        main()
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert error.value.code == 2
    assert payload["ok"] is False
    assert payload["checks"][0]["name"] == "workspace"
    assert captured.err == ""


@pytest.mark.parametrize(
    ("build", "expected_ok"),
    [
        pytest.param("", False, id="empty"),
        pytest.param(" \t\n", False, id="whitespace"),
        pytest.param(123, False, id="not-a-string"),
        pytest.param("  vite build  ", True, id="non-empty"),
    ],
)
def test_cli_verify_requires_nonempty_build_script(
    tmp_path, monkeypatch, capsys, build, expected_ok
) -> None:
    (tmp_path / "package.json").write_text(json.dumps({
        "name": "demo", "scripts": {"build": build},
    }), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    if expected_ok:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["ok"] is expected_ok
    build_check = next(check for check in payload["checks"] if check["name"] == "build_script")
    assert build_check["ok"] is expected_ok
    if not expected_ok:
        assert "non-empty build script" in build_check["detail"]
    assert captured.err == ""
