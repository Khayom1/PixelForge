import json
import os
import shlex
import sys
from io import BytesIO, TextIOWrapper
from pathlib import Path, PureWindowsPath

import pytest

from pixelforge import __version__
from pixelforge.cli import _project_navigation_hint, main
from pixelforge.runtime import MAX_PROMPT_BYTES
from pixelforge.verify import MAX_FILE_COUNT, MAX_HTML_BYTES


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


@pytest.mark.parametrize("basename", ["Invalid Name", "UPPERCASE", "-leading-hyphen"])
def test_cli_init_validates_basename_before_creating_parents(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, basename
) -> None:
    parent = tmp_path / "new parent" / "nested"
    output = parent / basename
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "init", "--name", "Star Runner", "--output", str(output)]
    )

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    assert error.value.code == 1
    assert captured.out == ""
    assert "directory must use lowercase letters, numbers, and hyphens" in captured.err
    assert not (tmp_path / "new parent").exists()


@pytest.mark.parametrize(
    ("title", "message"),
    [
        ("  ", "name must be a non-empty string"),
        ("a" * 65, "name must contain 1 to 64 printable characters"),
        ("Star\nRunner", "name must contain 1 to 64 printable characters"),
    ],
    ids=["blank", "too-long", "embedded-control"],
)
def test_cli_init_rejects_invalid_title_without_creating_parents(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, title, message
) -> None:
    parent = tmp_path / "not-created"
    output = parent / "nested" / "star-runner"
    monkeypatch.setattr(sys, "argv", ["pixelforge", "init", "--name", title, "--output", str(output)])

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    assert error.value.code == 1
    assert captured.out == ""
    assert message in captured.err
    assert not parent.exists()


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


def test_cli_init_reports_success_with_an_ascii_output_stream(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    output = tmp_path / "Бозиҳо" / "star-runner"
    raw = BytesIO()
    stream = TextIOWrapper(raw, encoding="ascii", write_through=True)
    with monkeypatch.context() as terminal:
        terminal.setattr(
            sys, "argv", ["pixelforge", "init", "--name", "Star Runner", "--output", str(output)]
        )
        terminal.setattr(sys, "stdout", stream)
        main()

    lines = raw.getvalue().decode("ascii").splitlines()
    display_path = str(output).encode("ascii", errors="backslashreplace").decode("ascii")
    assert f"Created Phaser 3 project at {display_path}" in lines
    assert "  Open a terminal in the generated project folder, then run:" in lines
    assert not any(line.lstrip().startswith("cd ") for line in lines)
    assert (output / "src/main.js").is_file()
    assert capsys.readouterr().err == ""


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


@pytest.mark.parametrize("json_flag", [[], ["--json"]], ids=["human", "json"])
@pytest.mark.parametrize("workspace_kind", ["missing", "file"])
def test_cli_inspect_requires_existing_directory_without_writes(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, json_flag, workspace_kind
) -> None:
    if workspace_kind == "file":
        workspace = tmp_path / "not-a-directory.txt"
        workspace.write_text("keep intact", encoding="utf-8")
    else:
        workspace = tmp_path / "typo" / "game"
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(workspace), *json_flag]
    )

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    assert error.value.code == 1
    assert captured.out == ""
    assert captured.err.strip() == "PixelForge error: Choose an existing workspace directory."
    if workspace_kind == "file":
        assert workspace.read_text(encoding="utf-8") == "keep intact"
    else:
        assert not workspace.parent.exists()


@pytest.mark.parametrize(
    ("command", "flags"),
    [
        pytest.param("inspect", [], id="inspect-text"),
        pytest.param("inspect", ["--json"], id="inspect-json"),
        pytest.param("verify", [], id="verify"),
    ],
)
def test_cli_offline_workspace_requires_explicit_current_directory(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, command, flags
) -> None:
    (tmp_path / "package.json").write_text(
        '{"name": "test-game", "scripts": {"build": "vite build"}}',
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("export {};", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["pixelforge", command, "--workspace", "", *flags])

    with pytest.raises(SystemExit) as error:
        main()

    rejected = capsys.readouterr()
    assert error.value.code == 2
    assert rejected.out == ""
    assert "argument --workspace: expected a non-empty path" in rejected.err

    monkeypatch.setattr(sys, "argv", ["pixelforge", command, "--workspace", ".", *flags])
    main()

    accepted = capsys.readouterr()
    assert accepted.err == ""
    if command == "verify":
        assert json.loads(accepted.out)["ok"]
    elif flags:
        assert json.loads(accepted.out) == {"files": ["package.json", "src/main.js"]}
    else:
        assert accepted.out.splitlines() == ["package.json", "src/main.js"]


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


@pytest.mark.skipif(sys.platform == "win32", reason="Windows forbids control characters in filenames")
def test_cli_inspect_displays_each_file_on_one_line_without_changing_json(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    names = ["notes\nchapter 2.js", "notes\tchapter 3.js", "notes\u2028chapter 4.js", "дарё.js"]
    for name in names:
        (tmp_path / name).touch()

    args = ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", args)
    main()
    human = capsys.readouterr()

    monkeypatch.setattr(sys, "argv", [*args, "--json"])
    main()
    machine = capsys.readouterr()

    ordered = sorted(names)
    assert human.err == machine.err == ""
    lines = human.out.splitlines()
    assert len(lines) == len(ordered)
    assert [line if line == "дарё.js" else json.loads(line) for line in lines] == ordered
    assert json.loads(machine.out) == {"files": ordered}
    assert sorted(path.name for path in tmp_path.iterdir()) == ordered


def test_cli_inspect_json_reports_empty_array(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "inspect", "--workspace", str(tmp_path), "--json"]
    )

    main()

    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"files": []}
    assert captured.err == ""


@pytest.mark.parametrize("visible_count", [200, 201], ids=["exact-limit", "truncated"])
def test_cli_inspect_reports_when_the_visible_listing_is_truncated(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, visible_count
) -> None:
    for index in range(visible_count):
        (tmp_path / f"{index:03d}.txt").touch()
    ignored = tmp_path / "node_modules"
    ignored.mkdir()
    (ignored / "ignored.js").touch()
    (tmp_path / ".env").touch()
    base_argv = ["pixelforge", "inspect", "--workspace", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", base_argv)
    main()
    human = capsys.readouterr()

    monkeypatch.setattr(sys, "argv", [*base_argv, "--json"])
    main()
    machine = capsys.readouterr()

    paths = [f"{index:03d}.txt" for index in range(200)]
    assert human.out.splitlines() == paths
    assert json.loads(machine.out) == {"files": paths}
    assert human.err == machine.err
    if visible_count == 200:
        assert human.err == ""
    else:
        assert "first 200 project files" in human.err
        assert "subfolder" in human.err
        assert len(human.err.splitlines()) == 1


@pytest.mark.parametrize("valid", [True, False], ids=["local-ready", "multiple-errors"])
def test_cli_check_config_reports_setup_without_accessing_a_provider(
    tmp_path, monkeypatch, capsys, valid
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PIXELFORGE_MODEL", "example-local-model" if valid else "")
    monkeypatch.setenv(
        "PIXELFORGE_BASE_URL", "http://127.0.0.1:12345/v1/" if valid else "not-a-url"
    )
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "2.5" if valid else "not-a-number")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "70" if valid else "not-an-integer")

    def unexpected(*args, **kwargs):
        pytest.fail("An offline setup check must not construct a provider or read credentials.")

    getenv = os.getenv

    def public_setting_only(key, default=None):
        if key == "PIXELFORGE_API_KEY":
            unexpected()
        return getenv(key, default)

    monkeypatch.setattr("pixelforge.config.os.getenv", public_setting_only)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", unexpected)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", unexpected)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "check-config"])

    if valid:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2

    captured = capsys.readouterr()
    assert captured.err == ""
    result = json.loads(captured.out)
    assert result["ok"] is valid
    assert "not contacted" in result["note"]
    checks = {item["setting"]: item for item in result["checks"]}
    assert checks.keys() == {
        "PIXELFORGE_MODEL", "PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT",
        "PIXELFORGE_MAX_STEPS",
    }
    assert all(value["ok"] is valid for value in checks.values())
    if valid:
        assert "use 32" in checks["PIXELFORGE_MAX_STEPS"]["detail"]
    assert all(value not in captured.out for value in (
        "example-local-model", "127.0.0.1", "not-a-url", "not-a-number", "not-an-integer",
    ))
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("flags", "kind", "controls", "section"),
    [
        ([], "feature", "both", "compatibility"),
        (["--kind", "new-game", "--controls", "touch"], "new-game", "touch", "core-loop"),
        (["--kind", "fix", "--controls", "keyboard"], "fix", "keyboard", "player-observation"),
    ],
)
def test_cli_brief_drafts_a_read_only_pixel_art_plan(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, flags, kind, controls, section
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "Бозии ҷаҳиш соз: collect stars on one screen."

    def forbidden(*args, **kwargs):
        pytest.fail("The offline brief must not use model settings, a workspace or a provider.")

    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)
    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", request, *flags])

    main()

    captured = capsys.readouterr()
    assert captured.err == ""
    output = json.loads(captured.out)
    assert output["draft"] is True
    assert (output["request"], output["kind"], output["controls"]) == (request, kind, controls)
    assert section in {item["section"] for item in output["design_steps"]}
    assert len(output["acceptance_checks"]) >= 3
    assert bool(output["defaults"]) is (not flags)
    assert not list(tmp_path.iterdir())


def test_cli_brief_can_export_an_editable_markdown_checklist(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "# Бозии ситораҳо\n````draft\n[design note](https://example.invalid/game)\n````"
    args = ["pixelforge", "brief", "--prompt", request, "--kind", "new-game", "--controls", "touch"]

    def forbidden(*args, **kwargs):
        pytest.fail("Brief export must not construct a workspace or a provider.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    default = capsys.readouterr()
    draft = json.loads(default.out)

    monkeypatch.setattr(sys, "argv", [*args, "--format", "markdown"])
    main()
    markdown = capsys.readouterr()

    assert default.err == markdown.err == ""
    assert markdown.out.startswith("# PixelForge game-development brief")
    assert f"`````text\n{request}\n`````\n" in markdown.out
    assert "- **Work type:** New game" in markdown.out and "- **Controls:** Touch" in markdown.out
    assert all(item["decide"] in markdown.out for item in draft["design_steps"])
    assert all(f"- [ ] {check}" in markdown.out for check in draft["acceptance_checks"])
    assert "## Defaults to review" not in markdown.out
    assert not list(tmp_path.iterdir())

    monkeypatch.setattr(sys, "argv", [*args, "--format", "json"])
    main()
    assert capsys.readouterr().out == default.out


@pytest.mark.parametrize("prompt", [" \t", "a" * (64 * 1024 + 1)], ids=["blank", "oversized"])
def test_cli_brief_rejects_invalid_prompt_without_writes(tmp_path, monkeypatch, capsys, prompt):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", prompt])

    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "Prompt " in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("format", ["json", "markdown"])
@pytest.mark.parametrize(
    "data",
    [
        pytest.param("Build a pixel art maze.".encode("utf-16-le"), id="utf16-without-signature"),
        pytest.param(b"Level 1\x00\nCollect stars.", id="nul-character"),
    ],
)
def test_cli_brief_rejects_non_text_nulls_in_both_formats(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, data, format
) -> None:
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("A rejected brief must not inspect a workspace or instantiate a model.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "stdin", TextIOWrapper(BytesIO(data), encoding="ascii"))
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin", "--format", format])

    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "NUL" in captured.err and "UTF-8" in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("exact_limit", [False, True], ids=["editor-export", "full-byte-limit"])
def test_cli_brief_stdin_understands_a_utf8_encoding_marker(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, exact_limit
) -> None:
    monkeypatch.chdir(tmp_path)
    prefix = "Саҳна:\r\npixel art\ufeff note".encode()
    marker = b"\xef\xbb\xbf"
    raw = marker + prefix
    if exact_limit:
        raw = raw.ljust(MAX_PROMPT_BYTES, b"x")
    expected = raw[len(marker):].decode("utf-8")

    monkeypatch.setattr(sys, "stdin", TextIOWrapper(BytesIO(raw), encoding="ascii"))
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin"])
    main()
    piped = capsys.readouterr()

    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", expected])
    main()
    inline = capsys.readouterr()

    assert piped.err == inline.err == ""
    assert piped.out == inline.out
    assert json.loads(piped.out)["request"] == expected
    assert not list(tmp_path.iterdir())


def test_cli_brief_stdin_preserves_a_multiline_utf8_prompt_at_the_byte_limit(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    monkeypatch.chdir(tmp_path)
    prefix = "Ором\nScene: collect stars.\r\n".encode()
    raw = prefix.ljust(MAX_PROMPT_BYTES, b"a")

    class BoundedBytes(BytesIO):
        def read(self, size=-1):
            assert size == MAX_PROMPT_BYTES + 1 - self.tell()
            return super().read(size)

    stdin = TextIOWrapper(BoundedBytes(raw), encoding="ascii")
    monkeypatch.setattr(sys, "stdin", stdin)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin"])

    main()
    piped = capsys.readouterr()

    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", raw.decode("utf-8")])
    main()
    inline = capsys.readouterr()

    assert piped.err == inline.err == ""
    assert piped.out == inline.out
    assert json.loads(piped.out)["request"] == raw.decode("utf-8")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("data", "error"),
    [
        pytest.param(b"a" * (MAX_PROMPT_BYTES + 1), "64 KiB", id="oversized"),
        pytest.param(
            b"\xef\xbb\xbf" + b"a" * (MAX_PROMPT_BYTES - 2),
            "64 KiB", id="oversized-with-bom",
        ),
        pytest.param(b"\xef\xbb\xbf", "cannot be empty", id="encoding-marker-only"),
        pytest.param(b"invalid utf-8: \xff", "UTF-8", id="invalid-encoding"),
        pytest.param(b" \n\t", "cannot be empty", id="blank"),
    ],
)
def test_cli_brief_stdin_rejects_bad_input_without_a_partial_draft(
    tmp_path, monkeypatch, capsys, data, error
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", TextIOWrapper(BytesIO(data), encoding="ascii"))
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin"])

    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert error in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("flags", "message"),
    [((), "terminal"), (("--prompt", "Jump"), "not allowed")],
    ids=["terminal-is-not-read", "mutually-exclusive"],
)
def test_cli_brief_does_not_read_terminal_input(
    monkeypatch, capsys, flags, message
) -> None:
    class Terminal:
        @staticmethod
        def isatty():
            return True

        @property
        def buffer(self):
            pytest.fail("A terminal or conflicting input must never be read.")

    monkeypatch.setattr(sys, "stdin", Terminal())
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--stdin", *flags])
    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert message in captured.err


@pytest.mark.parametrize(
    ("layout", "label", "check_text"),
    [
        ("portrait", "Portrait", "portrait"),
        ("landscape", "Landscape", "landscape"),
        ("auto", "Auto (portrait and landscape)", "switch between portrait and landscape"),
    ],
)
def test_cli_brief_adds_an_explicit_layout_to_both_formats(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, layout, label, check_text
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "Make one pixel-art room where the player navigates to an exit."
    args = ["pixelforge", "brief", "--prompt", request, "--controls", "keyboard"]

    def forbidden(*args, **kwargs):
        pytest.fail("Layout selection must not inspect the game or call a model.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    baseline = json.loads(capsys.readouterr().out)
    assert "layout" not in baseline

    monkeypatch.setattr(sys, "argv", [*args, "--layout", layout])
    main()
    actual = capsys.readouterr()
    draft = json.loads(actual.out)
    assert actual.err == ""
    assert draft["layout"] == layout
    assert draft["request"] == baseline["request"] == request
    assert draft["controls"] == baseline["controls"] == "keyboard"
    assert draft["defaults"] == baseline["defaults"]
    assert draft["design_steps"][:-1] == baseline["design_steps"]
    assert draft["design_steps"][-1]["section"] == "viewport"
    assert draft["acceptance_checks"][:-1] == baseline["acceptance_checks"]
    check = draft["acceptance_checks"][-1]
    assert check_text in check.lower()

    monkeypatch.setattr(sys, "argv", [*args, "--layout", layout, "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert f"- **Layout:** {label}" in markdown.out
    assert f"- [ ] {check}" in markdown.out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("kind", "size"), [("new-game", 16), ("feature", 24)])
def test_cli_brief_can_declare_a_tile_grid_without_fixing_sprite_dimensions(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, kind, size
) -> None:
    monkeypatch.chdir(tmp_path)
    prompt = "Build a pixel-art cave. Think about 32px tiles."
    args = [
        "pixelforge", "brief", "--prompt", prompt, "--kind", kind,
        "--controls", "touch", "--layout", "portrait",
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("Tile-size planning must not inspect a project or run a model.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    baseline = json.loads(capsys.readouterr().out)
    assert "tile_size" not in baseline

    monkeypatch.setattr(sys, "argv", [*args, "--tile-size", str(size)])
    main()
    draft = json.loads(capsys.readouterr().out)
    assert draft["request"] == prompt
    assert draft["tile_size"] == size
    assert draft["layout"] == "portrait"
    assert draft["acceptance_checks"][:-1] == baseline["acceptance_checks"]
    decision = next(item["decide"] for item in draft["design_steps"] if item["section"] == "tile-grid")
    assert f"{size} x {size}" in decision and "sprite" in decision.lower()
    assert f"{size} x {size}" in draft["acceptance_checks"][-1]
    if kind == "feature":
        assert "existing" in decision.lower()

    monkeypatch.setattr(sys, "argv", [*args, "--tile-size", str(size), "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert f"- **Tile size:** {size} x {size} px" in markdown.out
    assert f"- [ ] {draft['acceptance_checks'][-1]}" in markdown.out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("number", ["0", "-1", "257", "16.5"])
def test_cli_brief_rejects_invalid_tile_sizes(tmp_path, monkeypatch, capsys, number) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "brief", "--prompt", "Maze", "--tile-size", number],
    )

    with pytest.raises(SystemExit) as stopped:
        main()

    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "tile size" in captured.err.lower() or "--tile-size" in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("genre", "kind", "label", "expected"),
    [
        ("platformer", "new-game", "Platformer", "landing"),
        ("top-down", "feature", "Top-down", "boundaries"),
        ("puzzle", "fix", "Puzzle", "valid actions"),
    ],
)
def test_cli_brief_adds_genre_guidance_only_when_selected(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, genre, kind, label, expected
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "Keep the requested 2D pixel-art scope. Do not add unrelated controls."
    args = [
        "pixelforge", "brief", "--prompt", request, "--kind", kind,
        "--controls", "touch", "--layout", "portrait", "--tile-size", "16",
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("Genre selection must remain local and must not inspect a game.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    baseline = json.loads(capsys.readouterr().out)
    assert "genre" not in baseline

    monkeypatch.setattr(sys, "argv", [*args, "--genre", genre])
    main()
    captured = capsys.readouterr()
    draft = json.loads(captured.out)
    assert captured.err == ""
    assert draft["genre"] == genre
    unchanged = ("request", "controls", "layout", "tile_size", "defaults")
    assert all(draft[key] == baseline[key] for key in unchanged)
    assert draft["design_steps"][:-1] == baseline["design_steps"]
    assert draft["acceptance_checks"][:-1] == baseline["acceptance_checks"]
    genre_step = draft["design_steps"][-1]
    assert genre_step["section"] == "genre"
    assert expected in genre_step["decide"].lower()
    assert "if relevant" in genre_step["decide"]
    assert "in scope" in draft["acceptance_checks"][-1]

    monkeypatch.setattr(sys, "argv", [*args, "--genre", genre, "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert f"- **Genre:** {label}" in markdown.out
    assert f"- [ ] {draft['acceptance_checks'][-1]}" in markdown.out
    assert not list(tmp_path.iterdir())


def test_cli_brief_rejects_an_unknown_genre(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", "Game", "--genre", "none"])
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "--genre" in captured.err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("canvas", "width", "height", "layout", "review"),
    [
        ("320x180", 320, 180, "portrait", True),
        ("320X180", 320, 180, "landscape", False),
        ("160 × 256", 160, 256, "auto", False),
    ],
)
def test_cli_brief_records_logical_canvas_size_without_replacing_layout(
    tmp_path, monkeypatch, capsys, malformed_provider_settings,
    canvas, width, height, layout, review,
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "Sketch a pixel-art cave; device resolution will be decided later."
    args = [
        "pixelforge", "brief", "--prompt", request, "--kind", "new-game",
        "--controls", "touch", "--tile-size", "16", "--layout", layout,
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("Drawing a brief must not inspect a game or run a model.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    baseline = json.loads(capsys.readouterr().out)
    assert "canvas_size" not in baseline

    monkeypatch.setattr(sys, "argv", [*args, "--canvas-size", canvas])
    main()
    captured = capsys.readouterr()
    draft = json.loads(captured.out)
    assert captured.err == ""
    assert draft["canvas_size"] == {"width": width, "height": height}
    unchanged = ("request", "layout", "tile_size", "controls", "defaults")
    assert all(draft[key] == baseline[key] for key in unchanged)
    assert draft["design_steps"][:-1] == baseline["design_steps"]
    assert draft["acceptance_checks"][:-1] == baseline["acceptance_checks"]
    step = draft["design_steps"][-1]
    assert step["section"] == "logical-canvas"
    assert f"{width} x {height}" in step["decide"]
    assert ("Review the aspect" in step["decide"]) is review
    assert "device" in step["decide"]
    assert "pixel" in draft["acceptance_checks"][-1]

    monkeypatch.setattr(sys, "argv", [*args, "--canvas-size", canvas, "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert f"- **Logical canvas:** {width} x {height} px" in markdown.out
    assert f"- [ ] {draft['acceptance_checks'][-1]}" in markdown.out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("canvas", ["0x180", "320x0", "4097x180", "320x", "-1x200", "12.5x18"])
def test_cli_brief_rejects_invalid_canvas_dimensions(tmp_path, monkeypatch, capsys, canvas) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "brief", "--prompt", "Cave", "--canvas-size", canvas],
    )
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "canvas" in captured.err.lower()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("canvas", "tile", "remainders", "smaller"),
    [
        ("320x192", 16, None, False),
        ("320x180", 16, (0, 4), False),
        ("317x181", 16, (13, 5), False),
        ("16x32", 32, (16, 0), True),
    ],
)
def test_cli_brief_reviews_partial_grid_framing_without_overriding_dimensions(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, canvas, tile, remainders, smaller
) -> None:
    monkeypatch.chdir(tmp_path)
    req = "Sketch a scrolling pixel-art cave; partial tiles may be intended."
    args = [
        "pixelforge", "brief", "--prompt", req, "--kind", "new-game", "--layout", "portrait",
        "--tile-size", str(tile), "--canvas-size", canvas,
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("Checking brief dimensions must not inspect a project or run a model.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    captured = capsys.readouterr()
    assert captured.err == ""
    draft = json.loads(captured.out)
    width, height = map(int, canvas.split("x"))
    assert draft["request"] == req
    assert draft["tile_size"] == tile
    assert draft["canvas_size"] == {"width": width, "height": height}
    assert draft["layout"] == "portrait"
    decision = draft["design_steps"][-1]["decide"]
    assert ("Review the aspect" in decision) is (width > height)
    assert ("Review tile-grid framing" in decision) is (remainders is not None)
    if remainders is not None:
        horizontal, vertical = remainders
        assert f"{horizontal} px horizontal" in decision
        assert f"{vertical} px vertical" in decision
        assert "Are partial edge tiles intentional" in decision
    assert ("smaller than one tile" in decision) is smaller

    monkeypatch.setattr(sys, "argv", [*args, "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert decision in markdown.out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("kind", "size"), [("new-game", 16), ("feature", 32), ("fix", 8)])
def test_cli_brief_records_a_palette_budget_as_a_planning_constraint(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, kind, size
) -> None:
    monkeypatch.chdir(tmp_path)
    request = "Plan a pixel-art cave. Preserve unrelated artwork."
    args = [
        "pixelforge", "brief", "--prompt", request, "--kind", kind,
        "--tile-size", "16", "--canvas-size", "320x180",
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("Palette planning must not inspect a project or invoke a provider.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr(sys, "argv", args)
    main()
    baseline = json.loads(capsys.readouterr().out)
    assert "palette_size" not in baseline

    monkeypatch.setattr(sys, "argv", [*args, "--palette-size", str(size)])
    main()
    output = capsys.readouterr()
    draft = json.loads(output.out)
    assert output.err == ""
    assert draft["palette_size"] == size
    assert draft["request"] == request
    assert draft["design_steps"][:-1] == baseline["design_steps"]
    assert draft["acceptance_checks"][:-1] == baseline["acceptance_checks"]
    step = draft["design_steps"][-1]
    assert step["section"] == "palette-budget"
    assert f"up to {size} opaque colors" in step["decide"]
    if kind != "new-game":
        assert "existing palette" in step["decide"]
        assert "unrelated artwork" in step["decide"]
    assert str(size) in draft["acceptance_checks"][-1]
    assert "transparency" in draft["acceptance_checks"][-1]

    monkeypatch.setattr(sys, "argv", [*args, "--palette-size", str(size), "--format", "markdown"])
    main()
    markdown = capsys.readouterr()
    assert markdown.err == ""
    assert f"- **Palette budget:** Up to {size} opaque colors" in markdown.out
    assert f"- [ ] {draft['acceptance_checks'][-1]}" in markdown.out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("value", ["0", "-1", "257", "16.5"])
def test_cli_brief_rejects_invalid_palette_sizes(tmp_path, monkeypatch, capsys, value) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "brief", "--prompt", "Cave", "--palette-size", value],
    )
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "palette" in captured.err.lower()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "language", ["tg", "ru", "uz", "tr", "es", "fr", "de", "pt", "it", "id", "az"],
)
def test_cli_brief_localizes_all_human_draft_content_without_mutating_machine_fields(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, language
) -> None:
    from pixelforge.brief_i18n import brief_text

    monkeypatch.chdir(tmp_path)
    # The user's prompt is literal text, not translation input.
    request = "Бозии пикселӣ — preserve this exact wording.\n" + chr(96) * 4

    def forbidden(*args, **kwargs):
        pytest.fail("Localization must not create a workspace or instantiate a provider.")

    monkeypatch.setattr("pixelforge.cli.Workspace", forbidden)
    monkeypatch.setattr("pixelforge.cli.OpenAICompatibleProvider", forbidden)
    monkeypatch.setattr("pixelforge.cli.Settings.from_env", forbidden)

    def run(*flags):
        monkeypatch.setattr(sys, "argv", ["pixelforge", "brief", "--prompt", request, *flags])
        main()
        captured = capsys.readouterr()
        assert captured.err == ""
        return captured.out

    def machine_fields(draft):
        return {
            key: value for key, value in draft.items()
            if key not in {"design_steps", "acceptance_checks", "defaults", "note"}
        }

    cases = (
        (),
        ("--kind", "new-game", "--controls", "keyboard", "--layout", "portrait",
         "--genre", "platformer", "--tile-size", "16", "--canvas-size", "320x180",
         "--palette-size", "16"),
        ("--kind", "feature", "--controls", "touch", "--layout", "landscape",
         "--genre", "top-down", "--tile-size", "32", "--canvas-size", "16x32",
         "--palette-size", "32"),
        ("--kind", "fix", "--controls", "both", "--layout", "auto",
         "--genre", "puzzle", "--tile-size", "16", "--canvas-size", "320x192"),
    )
    for flags in cases:
        english = json.loads(run(*flags))
        localized = json.loads(run(*flags, "--language", language))
        assert localized.keys() == english.keys()
        assert localized["request"] == request
        assert machine_fields(localized) == machine_fields(english)
        assert [item["section"] for item in localized["design_steps"]] == [
            item["section"] for item in english["design_steps"]
        ]
        assert len(localized["acceptance_checks"]) == len(english["acceptance_checks"])
        assert len(localized["defaults"]) == len(english["defaults"])
        assert localized["note"] != english["note"]
        assert all(
            a["decide"] != b["decide"]
            for a, b in zip(localized["design_steps"], english["design_steps"], strict=True)
        )
        assert all(
            a != b for a, b in zip(localized["acceptance_checks"], english["acceptance_checks"], strict=True)
        )
        assert all(a != b for a, b in zip(localized["defaults"], english["defaults"], strict=True))

        markdown = run(*flags, "--lang", language, "--format", "markdown")
        assert markdown.startswith("# " + brief_text(language, "md.title"))
        assert request in markdown
        assert f"## {brief_text(language, 'md.request')}" in markdown
        assert f"## {brief_text(language, 'md.design')}" in markdown
        assert f"## {brief_text(language, 'md.acceptance')}" in markdown
        assert all(f"- [ ] {check}" in markdown for check in localized["acceptance_checks"])
        assert all(item["decide"] in markdown for item in localized["design_steps"])
        assert localized["note"] in markdown

    assert run("--language", "en") == run()
    assert run("--language", "en", "--format", "markdown") == run("--format", "markdown")
    assert not list(tmp_path.iterdir())


def test_cli_brief_unknown_language_is_rejected_without_a_draft(monkeypatch, capsys):
    monkeypatch.setattr(
        sys, "argv", ["pixelforge", "brief", "--prompt", "Cave", "--language", "unknown"],
    )
    with pytest.raises(SystemExit) as stopped:
        main()
    captured = capsys.readouterr()
    assert stopped.value.code == 2
    assert not captured.out
    assert "--language" in captured.err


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


def test_cli_verify_accepts_exact_file_limit_and_rejects_one_more(
    tmp_path, monkeypatch, capsys
) -> None:
    manifest = tmp_path / "package.json"
    manifest.write_text('{"name":"small-game","scripts":{"build":"vite build"}}', encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "main.js").write_text("export {};", encoding="utf-8")
    data = tmp_path / "data"
    data.mkdir()
    for i in range(MAX_FILE_COUNT - 2):
        (data / f"{i}.txt").touch()
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()
    accepted = capsys.readouterr()
    assert accepted.err == ""
    assert json.loads(accepted.out)["ok"] is True

    (data / "one-more.txt").touch()
    with pytest.raises(SystemExit) as error:
        main()
    rejected = capsys.readouterr()
    result = json.loads(rejected.out)
    assert not rejected.err
    assert error.value.code == 2
    assert result["ok"] is False
    assert result["checks"] == [{
        "name": "file_count",
        "ok": False,
        "detail": f"Project exceeds {MAX_FILE_COUNT} files.",
    }]


def test_cli_verify_excludes_installed_dependencies_before_enumerating(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"small-game","scripts":{"build":"vite build"}}', encoding="utf-8"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("export {};", encoding="utf-8")
    # Some npm layouts also contain a dependency tree in a nested workspace.
    dependency_dirs = [tmp_path / "node_modules", tmp_path / "other" / "node_modules"]
    for directory in dependency_dirs:
        directory.mkdir(parents=True)
        for index in range(4):
            (directory / f"dependency-{index}.js").touch()

    scan = os.scandir

    def scandir_without_installed_dependencies(path):
        if not isinstance(path, int) and Path(path) in dependency_dirs:
            pytest.fail("Verification entered an installed dependency tree")
        return scan(path)

    monkeypatch.setattr(os, "scandir", scandir_without_installed_dependencies)
    monkeypatch.setattr("pixelforge.verify.MAX_FILE_COUNT", 2)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()

    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out)["ok"] is True

    # Similar names are not exempt from the project-file limit.
    ordinary = tmp_path / "node_modules-notes"
    ordinary.mkdir()
    (ordinary / "readme.txt").touch()
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert json.loads(capsys.readouterr().out)["checks"][0]["name"] == "file_count"


def test_cli_verify_stops_asking_for_entries_once_over_file_limit(
    tmp_path, monkeypatch, capsys
) -> None:
    real_file = tmp_path / "countable.txt"
    real_file.touch()

    def entries(root):
        assert root == tmp_path
        for _ in range(4):
            yield real_file
        pytest.fail("Verification kept enumerating after seeing the fourth file")

    monkeypatch.setattr("pixelforge.verify.MAX_FILE_COUNT", 3)
    monkeypatch.setattr("pixelforge.verify._project_files", entries)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out)["checks"] == [{
        "name": "file_count", "ok": False, "detail": "Project exceeds 3 files."
    }]


def test_cli_verify_accepts_utf8_bom_in_phaser_manifest(
    tmp_path, monkeypatch, capsys, malformed_provider_settings
) -> None:
    manifest = (
        '\ufeff{"name":"star-runner","description":"Ситора",'
        '"dependencies":{"phaser":"^3.90.0"},"scripts":{"build":"vite build"}}'
    ).encode("utf-8")
    package = tmp_path / "package.json"
    package.write_bytes(manifest)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("export {};", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<script type="module" src="/src/main.js"></script>', encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()

    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert (result["ok"], result["project_type"], captured.err) == (True, "phaser", "")
    assert package.read_bytes() == manifest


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
    ("data", "expected_type", "expected_detail"),
    [
        pytest.param(None, "unknown", "package.json is missing.", id="missing"),
        pytest.param(
            b'{\r\n  "name": "example",\r\n  not-a-key\r\n}',
            "javascript",
            "package.json has invalid JSON at line 3, column 3.",
            id="json-syntax",
        ),
        pytest.param(
            b'{"name": "\xff"}', "javascript", "package.json is not valid UTF-8.",
            id="encoding",
        ),
        pytest.param(
            b'\xef\xbb\xbf{\n  invalid\n}', "javascript",
            "package.json has invalid JSON at line 2, column 3.", id="bom-json-syntax",
        ),
        pytest.param(
            b'\xef\xbb\xbf{"name": "\xff"}', "javascript",
            "package.json is not valid UTF-8.", id="bom-invalid-encoding",
        ),
        pytest.param(
            b' \xef\xbb\xbf{}', "javascript",
            "package.json has invalid JSON at line 1, column 2.", id="bom-not-at-start",
        ),
        pytest.param(
            b'[]', "javascript", "Root value must be an object.", id="root-type",
        ),
    ],
)
def test_cli_verify_distinguishes_manifest_errors(
    tmp_path, monkeypatch, capsys, malformed_provider_settings,
    data, expected_type, expected_detail,
) -> None:
    if data is not None:
        (tmp_path / "package.json").write_bytes(data)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert error.value.code == 2
    assert captured.err == ""
    assert payload["ok"] is False
    assert payload["project_type"] == expected_type
    assert payload["checks"] == [{"name": "package_json", "ok": False, "detail": expected_detail}]


def test_cli_verify_reports_unreadable_manifest_without_exception_text(
    tmp_path, monkeypatch, capsys, malformed_provider_settings,
) -> None:
    manifest = tmp_path / "package.json"
    manifest.write_text("{}", encoding="utf-8")
    read_text = Path.read_text

    def read_manifest_or_raise(path: Path, *args, **kwargs):
        if path == manifest.resolve():
            raise OSError("simulated read failure with an internal file path")
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_manifest_or_raise)
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert error.value.code == 2
    assert captured.err == ""
    assert payload == {
        "ok": False,
        "project_type": "javascript",
        "checks": [{"name": "package_json", "ok": False, "detail": "Could not read package.json."}],
        "diagnostics": [],
    }


@pytest.mark.parametrize(
    ("name_field", "expected_ok", "expected_detail"),
    [
        pytest.param({}, False, "Declare a package name in package.json.", id="missing"),
        pytest.param({"name": None}, False, "Package name must be a string.", id="null"),
        pytest.param({"name": 123}, False, "Package name must be a string.", id="number"),
        pytest.param({"name": False}, False, "Package name must be a string.", id="boolean"),
        pytest.param({"name": {}}, False, "Package name must be a string.", id="object"),
        pytest.param({"name": ""}, False, "Package name must not be blank.", id="empty"),
        pytest.param({"name": " \t\n"}, False, "Package name must not be blank.", id="whitespace"),
        pytest.param({"name": "demo-game"}, True, "Package name is present.", id="valid"),
    ],
)
def test_cli_verify_explains_package_name_check(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, name_field,
    expected_ok, expected_detail,
) -> None:
    manifest = {**name_field, "scripts": {"build": "vite build"}}
    (tmp_path / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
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
    assert captured.err == ""
    assert payload["ok"] is expected_ok
    checks = {check["name"]: check for check in payload["checks"]}
    assert checks["package_json"]["ok"] is True
    assert checks["package_name"] == {
        "name": "package_name", "ok": expected_ok, "detail": expected_detail,
    }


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


@pytest.mark.parametrize(
    ("html", "expected_ok"),
    [
        pytest.param('<script type="module" src="/src/main.js"></script>', True, id="starter"),
        pytest.param(
            "<SCRIPT src='./src/main.js?v=1' TYPE=module></SCRIPT>",
            True, id="attribute-order-and-quoting",
        ),
        pytest.param(
            '<script type="module">import "./src/main.js";</script>',
            True, id="inline",
        ),
        pytest.param(
            '<!-- <script type="module" src="/src/main.js"></script> -->',
            False, id="comment",
        ),
        pytest.param(
            '<template><script type="module" src="/src/main.js"></script></template>',
            False, id="template",
        ),
        pytest.param(
            '<textarea><script type="module" src="/src/main.js"></script></textarea>',
            False, id="text-content",
        ),
        pytest.param(
            '<template><script type="module"></script></template>'
            '<script type="module" src="./bootstrap.js"></script>',
            True, id="module-after-template",
        ),
        pytest.param('<script type="module">  \n</script>', False, id="empty-inline"),
        pytest.param(
            '<script type="module" src=" ">import "./src/main.js";</script>',
            False, id="empty-src",
        ),
        pytest.param('<script src="/src/main.js"></script>', False, id="classic"),
        pytest.param(
            '<script type="module" src="/src/main.js"></script>'.ljust(MAX_HTML_BYTES),
            True, id="exact-size-limit",
        ),
        pytest.param(
            '<script type="module" src="/src/main.js"></script>'.ljust(MAX_HTML_BYTES + 1),
            False, id="above-size-limit",
        ),
    ],
)
def test_cli_verify_checks_real_html_module_entrypoint(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, html, expected_ok
) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "demo", "scripts": {"build": "vite build"}}), encoding="utf-8"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("console.log('ok');", encoding="utf-8")
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    if expected_ok:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert captured.err == ""
    assert payload["ok"] is expected_ok
    checks = {check["name"]: check for check in payload["checks"]}
    assert checks["entrypoint"]["ok"] is True
    assert checks["html_entry"]["ok"] is expected_ok


@pytest.mark.parametrize(
    ("html", "expected_ok"),
    [
        pytest.param('<script type="module" src="/src/typo.js"></script>', False, id="typo"),
        pytest.param('<script type="module" src="src/chapter.js"></script>', False, id="directory"),
        pytest.param(
            '<script type="module" src="./src/level.js?v=1#boot"></script>',
            True, id="alternate-module",
        ),
        pytest.param(
            '<script type="module" src="/src/main.js"></script>'
            '<script type="module" src="src/typo.js"></script>',
            False, id="existing-entry-does-not-mask-typo",
        ),
        pytest.param(
            '<template><script type="module" src="/src/typo.js"></script></template>'
            '<script type="module" src="/src/level.js"></script>',
            True, id="inert-entry",
        ),
        pytest.param(
            '<base href="/game/"><script type="module" src="src/typo.js"></script>',
            True, id="custom-base-unchecked",
        ),
        pytest.param(
            '<script type="module" src="https://example.invalid/src/typo.js"></script>',
            True, id="external-unchecked",
        ),
    ],
)
def test_cli_verify_checks_plain_local_phaser_module_targets(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, html, expected_ok
) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"demo","scripts":{"build":"vite build"},"dependencies":{"phaser":"^3.90.0"}}',
        encoding="utf-8",
    )
    src = tmp_path / "src"
    src.mkdir()
    (src / "main.js").write_text("export {};", encoding="utf-8")
    (src / "level.js").write_text("export {};", encoding="utf-8")
    (src / "chapter.js").mkdir()
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    if expected_ok:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2

    captured = capsys.readouterr()
    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["ok"] is expected_ok
    checks = {check["name"]: check for check in payload["checks"]}
    assert checks["entrypoint"]["ok"] is True
    assert checks["html_entry"]["ok"] is expected_ok
    if not expected_ok:
        assert "does not refer to a local file" in checks["html_entry"]["detail"]


@pytest.mark.parametrize(
    ("declared", "invalid", "project_type"),
    [
        pytest.param({}, [], "javascript", id="optional"),
        pytest.param(
            {"dependencies": {}, "devDependencies": {}}, [], "javascript", id="empty-maps",
        ),
        pytest.param(
            {"dependencies": ["phaser"]}, ["dependencies"], "javascript", id="array",
        ),
        pytest.param(
            {"devDependencies": "phaser"}, ["devDependencies"], "javascript", id="string",
        ),
        pytest.param(
            {"dependencies": None, "devDependencies": 42},
            ["dependencies", "devDependencies"], "javascript", id="both-invalid",
        ),
        pytest.param(
            {"dependencies": None, "devDependencies": {"phaser": "^3.90.0"}},
            ["dependencies"], "phaser", id="valid-phaser-does-not-mask-malformed-section",
        ),
    ],
)
def test_cli_verify_rejects_non_object_dependency_maps(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, declared, invalid, project_type
) -> None:
    manifest = {
        "name": "demo",
        "scripts": {"build": "vite build"},
        **declared,
    }
    (tmp_path / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("export {};", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<script type="module" src="/src/main.js"></script>', encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    if invalid:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2
    else:
        main()

    captured = capsys.readouterr()
    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["project_type"] == project_type
    assert payload["ok"] is (not invalid)
    if invalid:
        check = next(check for check in payload["checks"] if check["name"] == "dependency_maps")
        assert check["ok"] is False
        assert check["detail"].startswith(", ".join(invalid) + " must be JSON objects")
    assert json.loads((tmp_path / "package.json").read_text(encoding="utf-8")) == manifest


@pytest.mark.parametrize(
    ("fields", "invalid_fields"),
    [
        pytest.param({"dependencies": {"phaser": None}}, ["dependencies"], id="null-runtime"),
        pytest.param({"devDependencies": {"phaser": 3}}, ["devDependencies"], id="number-dev"),
        pytest.param({"dependencies": {"phaser": {}}}, ["dependencies"], id="object-runtime"),
        pytest.param({"devDependencies": {"phaser": []}}, ["devDependencies"], id="array-dev"),
        pytest.param(
            {"dependencies": {"phaser": "^3.80.0"}, "devDependencies": {"phaser": False}},
            ["devDependencies"],
            id="valid-runtime-does-not-mask-invalid-dev",
        ),
        pytest.param(
            {"dependencies": {"phaser": {}}, "devDependencies": {"phaser": False}},
            ["dependencies", "devDependencies"],
            id="both-fields-malformed",
        ),
        pytest.param({"dependencies": {"phaser": "^3.80.0"}}, [], id="valid-range"),
        pytest.param({"devDependencies": {"phaser": "latest"}}, [], id="valid-tag"),
        pytest.param({"dependencies": {"phaser": ""}}, [], id="npm-accepts-implicit-wildcard"),
    ],
)
def test_cli_verify_requires_string_phaser_dependency_values(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, fields, invalid_fields
) -> None:
    manifest = {"name": "demo", "scripts": {"build": "vite build"}, **fields}
    (tmp_path / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    src = tmp_path / "src"
    src.mkdir()
    (src / "main.js").write_text("export {};", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<script type="module" src="/src/main.js"></script>', encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    if invalid_fields:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2
    else:
        main()

    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert captured.err == ""
    assert result["project_type"] == "phaser"
    assert result["ok"] is not bool(invalid_fields)
    check = next(item for item in result["checks"] if item["name"] == "phaser_dependency")
    assert check["ok"] is not bool(invalid_fields)
    if invalid_fields:
        assert check["detail"] == (
            f"Phaser dependency values in {', '.join(invalid_fields)} must be strings."
        )


@pytest.mark.parametrize(
    ("dependency_field", "index_kind"),
    [
        pytest.param("dependencies", "missing", id="runtime-dependency-missing"),
        pytest.param("devDependencies", "missing", id="dev-dependency-missing"),
        pytest.param("dependencies", "directory", id="index-is-directory"),
    ],
)
def test_cli_verify_requires_browser_entry_for_phaser(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, dependency_field, index_kind
) -> None:
    (tmp_path / "package.json").write_text(json.dumps({
        "name": "demo", "scripts": {"build": "vite build"},
        dependency_field: {"phaser": "3.90.0"},
    }), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("export {};", encoding="utf-8")
    if index_kind == "directory":
        (tmp_path / "index.html").mkdir()
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    with pytest.raises(SystemExit) as error:
        main()

    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["ok"] is False
    assert payload["project_type"] == "phaser"
    checks = {check["name"]: check for check in payload["checks"]}
    assert checks["entrypoint"]["ok"] is True
    assert checks["html_entry"] == {
        "name": "html_entry",
        "ok": False,
        "detail": "Restore the index.html file with a module script for the Phaser browser entrypoint.",
    }


@pytest.mark.parametrize(
    "lockfile", ["package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock"]
)
def test_cli_verify_warns_about_empty_lockfile(tmp_path, monkeypatch, capsys, lockfile) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "star-runner", "scripts": {"build": "vite build"}}),
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("console.log('ready');", encoding="utf-8")
    lock = tmp_path / lockfile
    lock.touch()
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()

    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is True
    check = next(item for item in result["checks"] if item["name"] == "lockfile")
    assert check == {
        "name": "lockfile",
        "ok": False,
        "detail": "Dependency lockfiles exist but are empty.",
    }
    assert "Regenerate and commit a dependency lockfile." in result["diagnostics"]
    assert lock.read_bytes() == b""


def test_cli_verify_accepts_nonempty_lockfile_alongside_empty(
    tmp_path, monkeypatch, capsys
) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "star-runner", "scripts": {"build": "vite build"}}),
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.js").write_text("console.log('ready');", encoding="utf-8")
    (tmp_path / "yarn.lock").touch()
    (tmp_path / "package-lock.json").write_text(
        json.dumps({"name": "star-runner", "lockfileVersion": 3, "packages": {"": {}}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    main()

    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is True
    assert any(item["name"] == "lockfile" and item["ok"] for item in result["checks"])
    assert not result["diagnostics"]


@pytest.mark.parametrize("project_type", ["javascript", "phaser"])
@pytest.mark.parametrize(
    ("entry", "expected_detail"),
    [
        pytest.param("empty", "src/main.js is empty. Restore the game entrypoint.", id="empty"),
        pytest.param("missing", "src/main.js is missing.", id="missing"),
        pytest.param("directory", "src/main.js is missing.", id="directory"),
        pytest.param("present", "src/main.js exists.", id="present"),
    ],
)
def test_cli_verify_checks_required_game_entry_contents_are_present(
    tmp_path, monkeypatch, capsys, malformed_provider_settings, project_type, entry, expected_detail
) -> None:
    manifest = {"name": "demo", "scripts": {"build": "vite build"}}
    if project_type == "phaser":
        manifest["dependencies"] = {"phaser": "^3.90.0"}
        (tmp_path / "index.html").write_text(
            '<script type="module" src="/src/main.js"></script>', encoding="utf-8"
        )
    (tmp_path / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "src").mkdir()
    source = tmp_path / "src/main.js"
    if entry == "directory":
        source.mkdir()
    elif entry == "empty":
        source.touch()
    elif entry == "present":
        source.write_text("export {};", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(tmp_path)])

    expected_ok = entry == "present"
    if expected_ok:
        main()
    else:
        with pytest.raises(SystemExit) as error:
            main()
        assert error.value.code == 2

    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert captured.err == ""
    assert result["ok"] is expected_ok
    assert result["project_type"] == project_type
    assert next(item for item in result["checks"] if item["name"] == "entrypoint") == {
        "name": "entrypoint",
        "ok": expected_ok,
        "detail": expected_detail,
    }
    if entry == "empty":
        assert source.read_bytes() == b""
