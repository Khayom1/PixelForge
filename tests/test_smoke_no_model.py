"""Offline regression checks for the optional cache-only build smoke."""

import os
import runpy
import subprocess
import venv
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import Mock, patch

import pytest

SMOKE = Path(__file__).resolve().parents[1] / "scripts" / "smoke_no_model.py"
smoke = runpy.run_path(str(SMOKE))
check_cached_build = smoke["check_cached_build"]


@pytest.fixture
def clean_python(tmp_path):
    environment = tmp_path / "fresh environment"
    venv.EnvBuilder(with_pip=False).create(environment)
    relative = "Scripts/python.exe" if os.name == "nt" else "bin/python"
    return environment / relative


def test_smoke_in_uninstalled_venv_gives_clean_install_guidance(clean_python):
    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    expected = (
        "PixelForge is not installed for this Python. Activate the intended virtual "
        "environment and run `python -m pip install -e .` from the PixelForge checkout, "
        "then rerun the smoke check."
    )
    assert result.stderr.splitlines() == [expected]


def test_smoke_does_not_hide_a_broken_install(clean_python):
    broken_install = (
        "from pathlib import Path; import sysconfig; "
        "path = Path(sysconfig.get_path('purelib')) / 'pixelforge'; path.mkdir(); "
        "(path / '__init__.py').touch(); "
        "(path / 'cli.py').write_text('import fixture_missing_dependency', encoding='utf-8')"
    )
    fixture = subprocess.run(
        [str(clean_python), "-I", "-c", broken_install],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )
    assert fixture.returncode == 0, fixture.stderr

    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert "fixture_missing_dependency" in result.stderr
    assert "PixelForge is not installed" not in result.stderr


def install_cli_fixture(python, *, entry_points="pixelforge = pixelforge.cli:console_main", module="", change=""):
    package = SMOKE.parents[1] / "src" / "pixelforge"
    setup = r'''
import shutil
import sys
import sysconfig
from pathlib import Path

site = Path(sysconfig.get_path("purelib"))
target = site / "pixelforge"
shutil.copytree(sys.argv[1], target)
entry_points, module, change = sys.argv[2:]
if entry_points != "absent":
    metadata = site / "pixelforge_ai-0.0.0.dist-info"
    metadata.mkdir()
    (metadata / "METADATA").write_text("Name: pixelforge-ai\nVersion: 0.0.0\n", encoding="utf-8")
    (metadata / "entry_points.txt").write_text(
        "[console_scripts]\n" + entry_points + "\n", encoding="utf-8"
    )
if module:
    with (target / module).open("a", encoding="utf-8") as source:
        source.write(change)
'''
    installed = subprocess.run(
        [
            str(python), "-I", "-c", setup, str(package),
            entry_points if entry_points is not None else "absent", module, change,
        ],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )
    assert installed.returncode == 0, installed.stderr


@pytest.mark.parametrize(
    "entry_points",
    [None, "other = pixelforge.cli:main", "pixelforge = pixelforge.cli:not_main"],
    ids=["missing-distribution", "missing-command", "wrong-command-target"],
)
def test_python_smoke_requires_the_expected_installed_console_entry(clean_python, entry_points):
    install_cli_fixture(clean_python, entry_points=entry_points)
    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    expected = (
        "This Python can import PixelForge, but its installed pixelforge command metadata "
        "is missing or incorrect. Reinstall it with `python -m pip install -e .` "
        "from the PixelForge checkout, then rerun the smoke check."
    )
    assert result.stderr.splitlines() == [expected]


@pytest.mark.parametrize("stylesheet", ["missing", "empty"])
def test_python_only_smoke_rejects_broken_starter_stylesheet(clean_python, stylesheet):
    # Exercise the documented command against a disposable installed package
    # that returns an otherwise valid starter with missing or empty imported CSS.
    mutation = """
_original_create_phaser_game = create_phaser_game

def create_phaser_game(workspace, name, directory):
    result = _original_create_phaser_game(workspace, name, directory)
    stylesheet = workspace.root / directory / "src" / "style.css"
"""
    if stylesheet == "missing":
        mutation += "    stylesheet.unlink()\n"
    else:
        mutation += '    stylesheet.write_bytes(b"")\n'
    mutation += "    return result\n"
    install_cli_fixture(clean_python, module="tools.py", change=mutation)

    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr.splitlines() == ["Missing or empty starter stylesheet: src/style.css"]


@pytest.mark.parametrize("stage", ["inspect", "verify", "failed verify"])
def test_python_smoke_detects_unexpected_write_beside_the_starter(clean_python, stage):
    mutation = f'''
_original_main = main

def main():
    command = sys.argv[1]
    if command == "verify" and not (Path.cwd() / "star-runner" / "src/main.js").is_file():
        command = "failed verify"
    if command == {stage!r}:
        (Path.cwd() / "fixture-side-output.txt").write_text("unexpected", encoding="utf-8")
    return _original_main()
'''
    install_cli_fixture(clean_python, module="cli.py", change=mutation)

    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr.splitlines() == [
        f"PixelForge {stage} changed the temporary smoke workspace; expected a read-only command."
    ]


@pytest.mark.parametrize(
    ("name", "status"),
    [("package_json", None), ("build_script", False), ("entrypoint", "true")],
    ids=["omitted-check", "failed-check", "non-boolean-status"],
)
def test_python_smoke_rejects_a_summary_that_disagrees_with_required_checks(
    clean_python, name, status
):
    mutation = f'''
from dataclasses import replace

_original_verify_project = verify_project

def verify_project(root):
    report = _original_verify_project(root)
    if not report.ok:
        return report
    checks = []
    simulated_status = {status!r}
    for check in report.checks:
        if check["name"] != {name!r}:
            checks.append(check)
        elif simulated_status is not None:
            checks.append(dict(check, ok=simulated_status))
    return replace(report, checks=tuple(checks))
'''
    install_cli_fixture(clean_python, module="cli.py", change=mutation)
    result = subprocess.run(
        [str(clean_python), str(SMOKE)],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )

    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr.splitlines() == [
        f"PixelForge verify did not report a passing {name} check for the generated starter."
    ]


@pytest.mark.parametrize("stage", ["init", "inspect", "verify"])
def test_python_smoke_timeout_names_stage_without_inline_child_command(tmp_path, stage):
    child_fixture = "fixture-private-child-command"
    timeout = TimeoutExpired(["python", "-c", child_fixture, stage], 15)

    with (
        patch("subprocess.run", side_effect=timeout) as process,
        pytest.raises(SystemExit) as error,
    ):
        smoke["run_cli"](tmp_path, stage, "--output", str(tmp_path / child_fixture))

    message = str(error.value.code)
    assert message.startswith(f"PixelForge {stage} exceeded the 15-second smoke check limit.")
    assert "Retry" in message and "busy" in message
    assert child_fixture not in message
    assert message.splitlines() == [message]
    process.assert_called_once()
    assert process.call_args.kwargs["timeout"] == 15


@pytest.fixture
def starter(tmp_path):
    game = tmp_path / "starter"
    game.mkdir()
    (game / "package.json").write_text('{"scripts":{"build":"vite build"}}', encoding="utf-8")
    (game / "package-lock.json").write_text(
        '{"lockfileVersion":3,"packages":{"node_modules/phaser":{"version":"3.90.0"},'
        '"node_modules/vite":{"version":"6.4.6"}}}', encoding="utf-8",
    )
    return tmp_path, game, tmp_path / "npm-cache"


@pytest.mark.parametrize(
    ("contents", "diagnostic"),
    [
        pytest.param(None, "did not write a readable package-lock.json", id="missing"),
        pytest.param("{", "did not write a readable package-lock.json", id="malformed"),
        pytest.param('{"packages":{}}', "did not lock Phaser", id="missing-phaser"),
        pytest.param(
            '{"packages":{"node_modules/phaser":{"version":"3.90.0"},'
            '"node_modules/vite":{"version":null}}}',
            "did not lock Vite",
            id="missing-vite-version",
        ),
    ],
)
def test_cached_build_checks_the_lockfile_before_running_vite(starter, contents, diagnostic):
    root, game, cache = starter
    lockfile = game / "package-lock.json"
    if contents is None:
        lockfile.unlink()
    else:
        lockfile.write_text(contents, encoding="utf-8")
    success = CompletedProcess(["npm", "install"], 0, "", "")
    with (
        patch("subprocess.run", side_effect=[success]) as run,
        pytest.raises(SystemExit, match=diagnostic),
    ):
        check_cached_build(root, game, cache, npm="npm")

    run.assert_called_once()
    assert run.call_args.args[0][-1] == "install"


@pytest.mark.parametrize("prefix", ["npm error", "npm ERR!"], ids=["current-npm", "legacy-npm"])
def test_install_cache_miss_exits_with_actionable_hint(starter, prefix):
    root, game, cache = starter
    result = CompletedProcess(
        ["npm", "install"],
        1,
        "",
        f"{prefix} code ENOTCACHED\n{prefix} log location: fixture-npm-debug.log\n",
    )
    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=result) as run,
        pytest.raises(SystemExit) as error,
    ):
        check_cached_build(root, game, cache)

    message = str(error.value.code)
    assert "npm cache miss (ENOTCACHED)" in message
    assert "omit --npm-cache" in message
    assert "No download was attempted." in message
    assert "fixture-npm-debug.log" not in message
    run.assert_called_once()
    command = run.call_args.args[0]
    assert command[-1] == "install"
    assert {"--offline", "--ignore-scripts"} <= set(command)
    assert command[command.index("--cache") + 1] == str(cache)
    assert run.call_args.kwargs["cwd"] == game


@pytest.mark.parametrize(
    ("stage", "stderr"),
    [
        ("install", "npm error code EACCES\nnpm error See ENOTCACHED documentation.\n"),
        ("run build", "npm error code ENOTCACHED\n"),
    ],
    ids=["unrelated-install-error", "build-error"],
)
def test_only_install_cache_miss_gets_cache_hint(starter, stage, stderr):
    failure = CompletedProcess(["npm", *stage.split()], 1, "", stderr)
    results = (
        [failure]
        if stage == "install"
        else [CompletedProcess(["npm", "install"], 0, "", ""), failure]
    )
    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", side_effect=results) as run,
        pytest.raises(RuntimeError, match=f"npm {stage} failed with the supplied cache") as error,
    ):
        check_cached_build(*starter)

    assert stderr.strip() in str(error.value)
    assert "omit --npm-cache" not in str(error.value)
    assert run.call_count == len(results)


@pytest.mark.parametrize("stage", ["install", "run build"])
def test_cached_build_timeout_names_the_stage_without_exposing_command(starter, stage):
    private_detail = "fixture-private-cache-path"
    timeout = TimeoutExpired(["npm", "--cache", private_detail, *stage.split()], 120)
    results = [timeout]
    if stage == "run build":
        results.insert(0, CompletedProcess(["npm", "install"], 0, "", ""))
    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", side_effect=results) as run,
        pytest.raises(SystemExit) as error,
    ):
        check_cached_build(*starter)

    message = str(error.value.code)
    assert f"npm {stage} exceeded the 120-second smoke check limit." in message
    assert "omit --npm-cache" in message
    assert private_detail not in message
    assert run.call_count == len(results)
    assert run.call_args.kwargs["timeout"] == 120


def test_offline_build_cache_accepts_a_quoted_home_relative_path(tmp_path, monkeypatch):
    home = tmp_path / "fixture home"
    cache = home / "npm cache"
    cache.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))

    assert smoke["resolve_build_cache"]("~/npm cache") == cache.resolve()
    assert not list(cache.iterdir())


def test_offline_build_cache_reports_unresolvable_home_without_a_traceback(tmp_path):
    with (
        patch.object(Path, "expanduser", side_effect=RuntimeError("home does not exist")),
        pytest.raises(SystemExit) as error,
    ):
        smoke["resolve_build_cache"]("~/npm cache")

    assert error.value.code == (
        "--npm-cache must point to an existing directory; "
        "omit it to run only the Python checks."
    )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("cache_kind", ["missing", "file"])
def test_smoke_rejects_invalid_cache_path_without_creating_it(tmp_path, cache_kind, monkeypatch):
    parent = tmp_path / "custom cache folder"
    cache = parent / "npm cache"
    if cache_kind == "file":
        parent.mkdir()
        cache.write_bytes(b"unchanged")
    workspace = Mock(side_effect=AssertionError("Unexpected smoke workspace"))
    monkeypatch.setitem(smoke["main"].__globals__, "TemporaryDirectory", workspace)
    with (
        patch("sys.argv", [str(SMOKE), "--npm-cache", str(cache)]),
        patch("subprocess.run", side_effect=AssertionError("Unexpected process")) as process,
        pytest.raises(SystemExit) as error,
    ):
        smoke["main"]()

    assert str(error.value.code) == (
        "--npm-cache must point to an existing directory; "
        "omit it to run only the Python checks."
    )
    workspace.assert_not_called()
    process.assert_not_called()
    if cache_kind == "missing":
        assert not parent.exists()
    else:
        assert cache.read_bytes() == b"unchanged"


@pytest.mark.parametrize("options", [("--npm-cache", ""), ("--npm-cache=",)])
def test_smoke_rejects_empty_cache_without_falling_back_to_cwd(tmp_path, monkeypatch, options):
    monkeypatch.chdir(tmp_path)
    workspace = Mock(side_effect=AssertionError("Unexpected smoke workspace"))
    monkeypatch.setitem(smoke["main"].__globals__, "TemporaryDirectory", workspace)
    with (
        patch("sys.argv", [str(SMOKE), *options]),
        patch("subprocess.run", side_effect=AssertionError("Unexpected process")) as process,
        pytest.raises(SystemExit) as error,
    ):
        smoke["main"]()

    assert error.value.code == (
        "--npm-cache must point to an existing directory; "
        "omit it to run only the Python checks."
    )
    process.assert_not_called()
    workspace.assert_not_called()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("tools", "missing"),
    [
        ({}, "Node.js and npm"),
        ({"npm": "/fixture/npm"}, "Node.js"),
        ({"node": "/fixture/node"}, "npm"),
    ],
)
def test_smoke_build_reports_missing_node_tools_before_starting(tmp_path, monkeypatch, tools, missing):
    workspace = Mock(side_effect=AssertionError("Unexpected smoke workspace"))
    monkeypatch.setitem(smoke["main"].__globals__, "TemporaryDirectory", workspace)
    with (
        patch("sys.argv", [str(SMOKE), "--npm-cache", str(tmp_path)]),
        patch("shutil.which", side_effect=tools.get),
        patch("subprocess.run", side_effect=AssertionError("Unexpected process")) as process,
        pytest.raises(SystemExit) as error,
    ):
        smoke["main"]()

    assert str(error.value.code) == (
        f"Optional build requires {missing} on PATH. Install the missing tools, "
        "or omit --npm-cache to run only the Python checks."
    )
    process.assert_not_called()
    workspace.assert_not_called()
    assert not list(tmp_path.iterdir())


def write_production_fixture(game, html):
    assets = game / "dist" / "assets"
    assets.mkdir(parents=True)
    (assets.parent / "index.html").write_text(html, encoding="utf-8")
    (assets / "index-mQ0.js").write_text("export {};", encoding="utf-8")
    return assets


@pytest.mark.parametrize(
    "css_present",
    [False, True],
    ids=["missing", "empty"],
)
def test_cached_build_rejects_missing_or_empty_stylesheet(starter, css_present):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<script type="module" crossorigin src="/assets/index-mQ0.js"></script>'
        '<link rel="stylesheet" crossorigin href="/assets/index-Hw9.css">',
    )
    if css_present:
        (assets / "index-Hw9.css").touch()

    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=CompletedProcess(["npm"], 0, "", "")),
        pytest.raises(RuntimeError, match="Missing or empty built stylesheet: index-Hw9.css"),
    ):
        check_cached_build(*starter)


def test_cached_build_rejects_inert_script_and_stylesheet_markup(starter):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<!-- <script type="module" src="/assets/index-mQ0.js"></script> -->'
        '<script type="module" data-src="/assets/index-mQ0.js"></script>'
        '<script type="application/json" src="/assets/index-mQ0.js"></script>'
        '<link rel="stylesheet" href="/assets/index-Hw9.css">',
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=CompletedProcess(["npm"], 0, "", "")),
        pytest.raises(RuntimeError, match="Built index has no local JavaScript module"),
    ):
        check_cached_build(*starter)


@pytest.mark.parametrize(
    ("link", "error"),
    [
        ("", "Built index has no local stylesheet"),
        (
            '<link rel="stylesheet" href="https://example.invalid/game.css">',
            "Built index has an unexpected stylesheet URL; expected /assets/…",
        ),
        ('<link href=/assets/index-Hw9.css rel=StyleSheet crossorigin>', None),
    ],
    ids=["absent-reference", "external-reference", "valid-vite-asset"],
)
def test_cached_build_checks_actual_stylesheet_references(starter, link, error):
    _, game, _ = starter
    assets = write_production_fixture(
        game, '<script src="/assets/index-mQ0.js" type="module"></script>' + link,
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=CompletedProcess(["npm"], 0, "", "")),
    ):
        if error:
            with pytest.raises(RuntimeError, match=error):
                check_cached_build(*starter)
        else:
            check_cached_build(*starter)


@pytest.mark.parametrize(
    ("active", "expected_error"),
    [
        ('<link rel="stylesheet" href="/assets/index-Hw9.css">', "JavaScript module"),
        ('<script src="/assets/index-mQ0.js" type="module"></script>', "stylesheet"),
    ],
    ids=["module-in-template-only", "stylesheet-in-template-only"],
)
def test_cached_build_ignores_assets_in_nested_templates(starter, active, expected_error):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<template><template><script src="/assets/index-mQ0.js" type="module"></script>'
        '</template><link rel="stylesheet" href="/assets/index-Hw9.css"></template>' + active,
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=CompletedProcess(["npm"], 0, "", "")),
        pytest.raises(RuntimeError, match=f"Built index has no local {expected_error}"),
    ):
        check_cached_build(*starter)


@pytest.mark.parametrize("wrapper", ["noscript", "textarea", "title", "iframe"])
@pytest.mark.parametrize("missing", ["JavaScript module", "stylesheet"])
def test_built_asset_check_ignores_references_in_inert_text(starter, wrapper, missing):
    _, game, _ = starter
    script = '<script type="module" src="/assets/index-mQ0.js"></script>'
    stylesheet = '<link rel="stylesheet" href="/assets/index-Hw9.css">'
    hidden = script if missing == "JavaScript module" else stylesheet
    active = stylesheet if missing == "JavaScript module" else script
    assets = write_production_fixture(game, f"<{wrapper}>{hidden}</{wrapper}>" + active)
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with pytest.raises(RuntimeError, match=f"Built index has no local {missing}"):
        smoke["check_built_assets"](game / "dist")


@pytest.mark.parametrize(
    ("terminator", "executes"),
    [(">", False), (" />", False), ("></script>", True), (" /></script>", True)],
    ids=["unclosed", "slash-unclosed", "closed", "slash-with-close"],
)
def test_built_asset_check_requires_a_complete_module_script(starter, terminator, executes):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<link rel="stylesheet" href="/assets/index-Hw9.css">'
        '<script type="module" src="/assets/index-mQ0.js"' + terminator,
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    if executes:
        smoke["check_built_assets"](game / "dist")
    else:
        with pytest.raises(RuntimeError, match="Built index has no local JavaScript module"):
            smoke["check_built_assets"](game / "dist")


def test_built_asset_check_does_not_count_stylesheet_inside_slash_opened_script(starter):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<script type="module" src="/assets/index-mQ0.js" />'
        '<link rel="stylesheet" href="/assets/index-Hw9.css"></script>',
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with pytest.raises(RuntimeError, match="Built index has no local stylesheet"):
        smoke["check_built_assets"](game / "dist")


def test_built_asset_check_resumes_after_noscript_fallback(starter):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<noscript><script type="module" src="/assets/not-built.js"></script>'
        '<link rel="stylesheet" href="/assets/not-built.css"></noscript>'
        '<script type="module" src="/assets/index-mQ0.js"></script>'
        '<link rel="stylesheet" href="/assets/index-Hw9.css">',
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    smoke["check_built_assets"](game / "dist")


def test_cached_build_checks_active_assets_after_templates(starter):
    _, game, _ = starter
    assets = write_production_fixture(
        game,
        '<template><script src="/assets/unused.js" type="module"></script>'
        '<link rel="stylesheet" href="/assets/unused.css"></template>'
        '<script src="/assets/index-mQ0.js" type="module"></script>'
        '<link rel="stylesheet" href="/assets/index-Hw9.css">',
    )
    (assets / "index-Hw9.css").write_text("body { margin: 0; }", encoding="utf-8")

    with (
        patch("shutil.which", side_effect={"npm": "npm", "node": "node"}.get),
        patch("subprocess.run", return_value=CompletedProcess(["npm"], 0, "", "")),
    ):
        check_cached_build(*starter)
