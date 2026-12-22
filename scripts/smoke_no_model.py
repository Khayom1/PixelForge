"""Replay the no-model CLI quick start against an installed PixelForge package."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Run the console script's entry point in a separate interpreter. Catch accidental
# network and child-process calls by this Python CLI; this is not a sandbox.
CLI = """
import sys

def offline(event, args):
    if event.startswith("socket.") or event in {
        "subprocess.Popen", "os.exec", "os.posix_spawn", "os.spawn", "os.system",
    }:
        raise RuntimeError("Unexpected network or process call in smoke check: " + event)

sys.addaudithook(offline)
from pixelforge.cli import main
sys.argv[0] = "pixelforge"
main()
"""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def run_cli(root: Path, *args: str, expected_exit: int = 0) -> str:
    # Keep basic platform settings without inheriting model config or credentials.
    keep = {"SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    result = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", "-c", CLI, *args],
        cwd=root,
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )
    require(
        result.returncode == expected_exit and not result.stderr,
        f"{args[0]}: expected exit {expected_exit}, got {result.returncode}: {result.stderr}",
    )
    return result.stdout


def snapshot(root: Path) -> dict[str, bytes | None]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


def main() -> None:
    with TemporaryDirectory(prefix="pixelforge-smoke-") as tmp:
        root = Path(tmp).resolve()
        game = root / "star-runner"
        run_cli(root, "init", "--engine", "phaser", "--name", "Star Runner", "--output", str(game))
        before = snapshot(game)
        listed = set(run_cli(root, "inspect", "--workspace", str(game)).splitlines())
        require({"package.json", "index.html", "src/main.js"} <= listed, "Starter files missing")

        result = json.loads(run_cli(root, "verify", "--workspace", str(game)))
        checks = {item["name"]: item["ok"] for item in result["checks"]}
        require(result["ok"] is True and result["project_type"] == "phaser", "Invalid starter")
        require(checks.get("lockfile") is False, "Expected a pre-install lockfile warning")
        require(snapshot(game) == before, "Inspect or verify modified the starter")

        # Deliberately break only the disposable starter. Verify must fail read-only.
        (game / "src" / "main.js").unlink()
        before = snapshot(game)
        result = json.loads(run_cli(root, "verify", "--workspace", str(game), expected_exit=2))
        checks = {item["name"]: item["ok"] for item in result["checks"]}
        require(result["ok"] is False and checks.get("entrypoint") is False, "Missing entry accepted")
        require(snapshot(game) == before, "Failed verification modified the starter")

    print("Passed: no-model init, inspect, verify, and missing-entrypoint check.")


if __name__ == "__main__":
    main()
