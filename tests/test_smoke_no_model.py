"""Offline regression checks for the optional cache-only build smoke."""

import runpy
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

SMOKE = Path(__file__).resolve().parents[1] / "scripts" / "smoke_no_model.py"
check_cached_build = runpy.run_path(str(SMOKE))["check_cached_build"]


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
