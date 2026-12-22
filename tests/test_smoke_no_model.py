"""Offline regression checks for the optional cache-only build smoke."""

import runpy
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import Mock, patch

import pytest

SMOKE = Path(__file__).resolve().parents[1] / "scripts" / "smoke_no_model.py"
smoke = runpy.run_path(str(SMOKE))
check_cached_build = smoke["check_cached_build"]


@pytest.fixture
def starter(tmp_path):
    game = tmp_path / "starter"
    game.mkdir()
    (game / "package.json").write_text('{"scripts":{"build":"vite build"}}', encoding="utf-8")
    return tmp_path, game, tmp_path / "npm-cache"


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
