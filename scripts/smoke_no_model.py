"""Replay the no-model CLI quick start against an installed PixelForge package."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

# Run the known console script entry point in a separate interpreter. Catch
# accidental network and child-process calls; this is not a sandbox.
MISSING_INSTALL_EXIT = 3
BROKEN_ENTRY_POINT_EXIT = 4
CLI_TIMEOUT_SECONDS = 15
REQUIRED_STARTER_CHECKS = (
    "package_json", "package_name", "build_script", "entrypoint", "html_entry",
)
CLI = (
    f"MISSING_INSTALL_EXIT = {MISSING_INSTALL_EXIT}\n"
    f"BROKEN_ENTRY_POINT_EXIT = {BROKEN_ENTRY_POINT_EXIT}\n"
) + """
import sys
from importlib.metadata import PackageNotFoundError, distribution

def offline(event, args):
    if event.startswith("socket.") or event in {
        "subprocess.Popen", "os.exec", "os.posix_spawn", "os.spawn", "os.system",
    }:
        raise RuntimeError("Unexpected network or process call in smoke check: " + event)

sys.addaudithook(offline)
try:
    from pixelforge.cli import console_main
except ModuleNotFoundError as error:
    if error.name != "pixelforge":
        raise
    raise SystemExit(MISSING_INSTALL_EXIT) from None
try:
    entry_points = [
        entry.value for entry in distribution("pixelforge-ai").entry_points
        if entry.group == "console_scripts" and entry.name == "pixelforge"
    ]
except PackageNotFoundError:
    entry_points = []
if entry_points != ["pixelforge.cli:console_main"]:
    raise SystemExit(BROKEN_ENTRY_POINT_EXIT)
# Never load an arbitrary callable from metadata.
sys.argv[0] = "pixelforge"
console_main()
"""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def run_cli(root: Path, *args: str, expected_exit: int = 0) -> str:
    # Keep basic platform settings without inheriting model config or credentials.
    keep = {"SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", "-c", CLI, *args],
            cwd=root,
            env=env,
            capture_output=True,
            encoding="utf-8",
            timeout=CLI_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(
            f"PixelForge {args[0]} exceeded the {CLI_TIMEOUT_SECONDS}-second smoke check limit. "
            "Retry on a less busy machine."
        ) from None
    if result.returncode == MISSING_INSTALL_EXIT and not result.stdout and not result.stderr:
        raise SystemExit(
            "PixelForge is not installed for this Python. Activate the intended virtual "
            "environment and run `python -m pip install -e .` from the PixelForge checkout, "
            "then rerun the smoke check."
        )
    if result.returncode == BROKEN_ENTRY_POINT_EXIT and not result.stdout and not result.stderr:
        raise SystemExit(
            "This Python can import PixelForge, but its installed pixelforge command metadata "
            "is missing or incorrect. Reinstall it with `python -m pip install -e .` "
            "from the PixelForge checkout, then rerun the smoke check."
        )
    require(
        result.returncode == expected_exit and not result.stderr,
        f"{args[0]}: expected exit {expected_exit}, got {result.returncode}: {result.stderr}",
    )
    return result.stdout


WorkspaceSnapshot = tuple[set[str], dict[str, bytes | None]]


def snapshot(game: Path) -> WorkspaceSnapshot:
    # Track sibling names without reading any new files outside the generated game.
    return (
        {path.name for path in game.parent.iterdir()},
        {
            path.relative_to(game).as_posix(): path.read_bytes() if path.is_file() else None
            for path in game.rglob("*")
        },
    )


def check_read_only(game: Path, before: WorkspaceSnapshot, stage: str) -> None:
    if snapshot(game) != before:
        raise SystemExit(
            f"PixelForge {stage} changed the temporary smoke workspace; "
            "expected a read-only command."
        )


def find_build_npm() -> str:
    node, npm = shutil.which("node"), shutil.which("npm")
    if npm is None or node is None:
        missing = " and ".join(
            name for name, executable in (("Node.js", node), ("npm", npm)) if executable is None
        )
        raise SystemExit(
            f"Optional build requires {missing} on PATH. Install the missing tools, "
            "or omit --npm-cache to run only the Python checks."
        )
    return npm


def check_install_lockfile(game: Path) -> None:
    """Verify that npm recorded both direct starter requirements before building."""
    try:
        lock = json.loads((game / "package-lock.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise SystemExit("npm install did not write a readable package-lock.json.") from None
    if not isinstance(lock, dict):
        raise SystemExit("npm install did not write a valid package-lock.json object.")

    # npm v2/v3 locks expose installed packages by path; v1 locks use names.
    modern = "packages" in lock
    entries = lock.get("packages" if modern else "dependencies")
    for name, label in (("phaser", "Phaser"), ("vite", "Vite")):
        key = f"node_modules/{name}" if modern else name
        record = entries.get(key) if isinstance(entries, dict) else None
        version = record.get("version") if isinstance(record, dict) else None
        if not isinstance(version, str) or not version.strip():
            raise SystemExit(f"npm install did not lock {label} in package-lock.json.")


def check_cached_build(root: Path, game: Path, cache: Path, *, npm: str | None = None) -> None:
    if npm is None:
        npm = find_build_npm()
    manifest = json.loads((game / "package.json").read_text(encoding="utf-8"))
    require(manifest["scripts"].get("build") == "vite build", "Unexpected starter build command")

    # No user npm config, model variables, or lifecycle scripts. The explicit
    # build below runs the known Vite command, not the contents of a user project.
    keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TMP", "TEMP", "TMPDIR"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    env["npm_config_update_notifier"] = "false"
    env["npm_config_userconfig"] = str(root / "empty-user.npmrc")
    env["npm_config_globalconfig"] = str(root / "empty-global.npmrc")
    base = [npm, "--cache", str(cache), "--offline", "--no-audit", "--no-fund", "--ignore-scripts"]
    timeout_seconds = 120
    for args in (["install"], ["run", "build"]):
        try:
            result = subprocess.run(
                [*base, *args],
                cwd=game,
                env=env,
                capture_output=True,
                encoding="utf-8",
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit(
                f"npm {' '.join(args)} exceeded the {timeout_seconds}-second smoke check limit. "
                "Retry the optional build on a less busy machine, or omit --npm-cache "
                "to run only the Python checks."
            ) from None
        if args == ["install"] and result.returncode and re.search(
            r"^npm (?:error|ERR!) code ENOTCACHED[ \t]*$", result.stderr, re.MULTILINE,
        ):
            raise SystemExit(
                "npm cache miss (ENOTCACHED): use a cache from a successful starter install "
                "on this platform, or omit --npm-cache to run only the Python checks. "
                "No download was attempted."
            )
        require(
            result.returncode == 0,
            f"npm {' '.join(args)} failed with the supplied cache:\n{result.stdout}{result.stderr}",
        )

        if args == ["install"]:
            check_install_lockfile(game)

    check_built_assets(game / "dist")


class BuiltAssets(HTMLParser):
    """Collect the generated entry module and stylesheet without executing them."""

    # The built game runs with scripting enabled; tags in noscript fallback
    # text or other raw-text containers are therefore not active references.
    CDATA_CONTENT_ELEMENTS = (
        *HTMLParser.CDATA_CONTENT_ELEMENTS,
        "noscript", "textarea", "title", "iframe", "xmp", "noembed", "noframes",
    )

    def __init__(self) -> None:
        super().__init__()
        self.modules: list[str] = []
        self.stylesheets: list[str] = []
        self._template_depth = 0
        self._module_source: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "template":
            self._template_depth += 1
        if self._template_depth:
            return

        values = dict(attrs)
        if tag == "script":
            if (values.get("type") or "").lower() == "module" and "src" in values:
                self._module_source = values["src"] or ""
        elif tag == "link" and "stylesheet" in (values.get("rel") or "").lower().split():
            self.stylesheets.append(values.get("href") or "")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            # A slash does not close HTML script elements. Treat what follows as
            # script text until the browser would encounter a real closing tag.
            self.handle_starttag(tag, attrs)
            self.set_cdata_mode(tag)
        else:
            super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            if self._module_source is not None:
                self.modules.append(self._module_source)
            self._module_source = None
        elif tag == "template" and self._template_depth:
            self._template_depth -= 1


def check_built_assets(dist: Path) -> None:
    assets = BuiltAssets()
    assets.feed((dist / "index.html").read_text(encoding="utf-8"))
    assets.close()
    for kind, extension, urls in (
        ("JavaScript module", "js", assets.modules),
        ("stylesheet", "css", assets.stylesheets),
    ):
        require(bool(urls), f"Built index has no local {kind}")
        for url in urls:
            match = re.fullmatch(rf"/assets/([A-Za-z0-9_.-]+\.{extension})", url)
            if match is None:
                raise RuntimeError(f"Built index has an unexpected {kind} URL; expected /assets/…")
            name = match.group(1)
            asset = dist / "assets" / name
            require(
                asset.is_file() and asset.stat().st_size > 0,
                f"Missing or empty built {kind}: {name}",
            )


def resolve_build_cache(value: str | None) -> Path | None:
    if value is None:
        return None
    # Path("") is ".", but an explicitly empty shell argument is not a cache choice.
    try:
        cache = Path(value).expanduser().resolve() if value else None
    except (OSError, RuntimeError):
        cache = None
    if cache is None or not cache.is_dir():
        raise SystemExit(
            "--npm-cache must point to an existing directory; "
            "omit it to run only the Python checks."
        )
    return cache


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--npm-cache", help="Also build from this populated npm cache")
    args = parser.parse_args()
    cache = resolve_build_cache(args.npm_cache)
    npm = find_build_npm() if cache is not None else None
    with TemporaryDirectory(prefix="pixelforge-smoke-") as tmp:
        root = Path(tmp).resolve()
        game = root / "star-runner"
        run_cli(root, "init", "--engine", "phaser", "--name", "Star Runner", "--output", str(game))
        before = snapshot(game)
        listed = set(run_cli(root, "inspect", "--workspace", str(game)).splitlines())
        check_read_only(game, before, "inspect")
        require({"package.json", "index.html", "src/main.js"} <= listed, "Starter files missing")
        stylesheet = game / "src" / "style.css"
        if "src/style.css" not in listed or not stylesheet.is_file() or stylesheet.stat().st_size == 0:
            raise SystemExit("Missing or empty starter stylesheet: src/style.css")

        result = json.loads(run_cli(root, "verify", "--workspace", str(game)))
        checks = {item["name"]: item["ok"] for item in result["checks"]}
        require(result["ok"] is True and result["project_type"] == "phaser", "Invalid starter")
        for name in REQUIRED_STARTER_CHECKS:
            if checks.get(name) is not True:
                raise SystemExit(
                    f"PixelForge verify did not report a passing {name} check for the generated starter."
                )
        require(checks.get("lockfile") is False, "Expected a pre-install lockfile warning")
        check_read_only(game, before, "verify")

        # Deliberately break only the disposable starter. Verify must fail read-only.
        (game / "src" / "main.js").unlink()
        before = snapshot(game)
        result = json.loads(run_cli(root, "verify", "--workspace", str(game), expected_exit=2))
        checks = {item["name"]: item["ok"] for item in result["checks"]}
        require(result["ok"] is False and checks.get("entrypoint") is False, "Missing entry accepted")
        check_read_only(game, before, "failed verify")

        if cache is not None:
            build_game = root / "build-smoke"
            run_cli(
                root, "init", "--engine", "phaser", "--name", "Build Smoke",
                "--output", str(build_game),
            )
            check_cached_build(root, build_game, cache, npm=npm)

    print("Passed: no-model init, inspect, verify, and missing-entrypoint check.")
    if cache is not None:
        print("Passed: cache-only npm lockfile, Vite build, and local JavaScript/CSS asset checks.")


if __name__ == "__main__":
    main()
