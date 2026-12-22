"""Bounded, read-only verification for generated 2D game projects."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_MANIFEST_BYTES = 256_000
MAX_FILE_COUNT = 2_000


@dataclass(frozen=True, slots=True)
class VerificationResult:
    ok: bool
    project_type: str
    checks: tuple[dict[str, Any], ...]
    diagnostics: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "project_type": self.project_type,
            "checks": list(self.checks),
            "diagnostics": list(self.diagnostics),
        }


def _check(name: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "ok": ok, "detail": detail}


def verify_project(root: Path) -> VerificationResult:
    """Inspect project invariants without installing, executing, or mutating anything."""
    root = root.expanduser().resolve()
    checks: list[dict[str, Any]] = []
    diagnostics: list[str] = []

    if not root.exists() or not root.is_dir():
        return VerificationResult(
            False, "unknown", (_check("workspace", False, "Project directory does not exist."),),
            ("Choose an existing project directory.",),
        )

    files = [path for path in root.rglob("*") if path.is_file()]
    if len(files) > MAX_FILE_COUNT:
        return VerificationResult(
            False, "unknown",
            (_check("file_count", False, f"Project exceeds {MAX_FILE_COUNT} files."),),
            ("Verification stopped before deeper inspection.",),
        )

    package_path = root / "package.json"
    if not package_path.is_file():
        checks.append(_check("package_json", False, "package.json is missing."))
        diagnostics.append("Only JavaScript projects with package.json are currently recognized.")
        return VerificationResult(False, "unknown", tuple(checks), tuple(diagnostics))

    if package_path.stat().st_size > MAX_MANIFEST_BYTES:
        checks.append(_check("package_json_size", False, "package.json exceeds the safety limit."))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    try:
        manifest = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        checks.append(_check("package_json", False, "package.json is not valid UTF-8 JSON."))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    is_object = isinstance(manifest, dict)
    checks.append(_check("package_json", is_object, "Valid JSON object." if is_object else "Root value must be an object."))
    if not is_object:
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    dependencies = manifest.get("dependencies", {})
    dev_dependencies = manifest.get("devDependencies", {})
    scripts = manifest.get("scripts", {})
    is_phaser = isinstance(dependencies, dict) and "phaser" in dependencies
    is_phaser = is_phaser or isinstance(dev_dependencies, dict) and "phaser" in dev_dependencies
    project_type = "phaser" if is_phaser else "javascript"

    checks.append(_check("package_name", isinstance(manifest.get("name"), str) and bool(manifest["name"].strip()),
                         "Package name is present." if manifest.get("name") else "Package name is missing."))
    build_script = scripts.get("build") if isinstance(scripts, dict) else None
    has_build_script = isinstance(build_script, str) and bool(build_script.strip())
    checks.append(_check(
        "build_script",
        has_build_script,
        "Build script is declared." if has_build_script
        else "Declare a non-empty build script in package.json.",
    ))

    entrypoint = root / "src" / "main.js"
    checks.append(_check("entrypoint", entrypoint.is_file(),
                         "src/main.js exists." if entrypoint.is_file() else "src/main.js is missing."))

    lockfiles = [root / name for name in ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock")]
    has_lockfile = any(path.is_file() for path in lockfiles)
    checks.append(_check("lockfile", has_lockfile,
                         "A dependency lockfile is present." if has_lockfile else "No dependency lockfile found."))
    if not has_lockfile:
        diagnostics.append("Add and commit a lockfile before reproducible releases.")

    index = root / "index.html"
    if index.is_file():
        try:
            html = index.read_text(encoding="utf-8")
            checks.append(_check("html_entry", '<script type="module"' in html,
                                 "index.html references a module entrypoint." if '<script type="module"' in html else "Module entrypoint reference is missing."))
        except (OSError, UnicodeDecodeError):
            checks.append(_check("html_entry", False, "index.html could not be read as UTF-8."))

    ok = all(item["ok"] for item in checks if item["name"] not in {"lockfile"})
    return VerificationResult(ok, project_type, tuple(checks), tuple(diagnostics))
