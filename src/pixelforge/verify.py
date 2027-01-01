"""Bounded, read-only verification for generated 2D game projects."""

from __future__ import annotations

import json
import os
import re
import stat
from collections.abc import Iterator
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NoReturn

MAX_MANIFEST_BYTES = 256_000
MAX_HTML_BYTES = 1 << 20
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


class _ModuleEntryParser(HTMLParser):
    """Recognize script declarations without resolving URLs or reading JavaScript."""

    # These elements contain text, not nested script declarations. Older supported
    # Python versions only include script/style in the parser's raw-text list.
    CDATA_CONTENT_ELEMENTS = (
        *HTMLParser.CDATA_CONTENT_ELEMENTS,
        "textarea", "title", "iframe", "xmp", "noembed", "noframes", "noscript",
    )

    def __init__(self) -> None:
        super().__init__()
        self.has_module = False
        self.has_base_href = False
        self.module_sources: list[str] = []
        self._template_depth = 0
        self._plaintext = False
        self._foreign_roots: list[str] = []
        self._select_depth = 0
        self._inline_candidate = False
        self._script_has_source = False
        self._source = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._plaintext:
            return
        if tag in {"svg", "math"}:
            self._foreign_roots.append(tag)
        if tag == "select":
            self._select_depth += 1
        if tag == "plaintext" and not self._foreign_roots and not self._select_depth:
            # HTML's obsolete plaintext element consumes the remainder of the
            # document as literal text, even if a closing tag appears later.
            # Older supported HTMLParser versions may still emit tag events.
            # Do not apply this HTML-only inference inside SVG/MathML: the
            # static verifier does not implement foreign-content tree building
            # or the special select insertion modes.
            self._plaintext = True
            return
        if tag == "template":
            self._template_depth += 1
        if self._template_depth:
            return
        if tag == "base":
            self.has_base_href |= any(name == "href" for name, _ in attrs)
        if tag != "script":
            return
        attributes: dict[str, str | None] = {}
        for name, value in attrs:
            attributes.setdefault(name, value)
        if (attributes.get("type") or "").strip().lower() == "module":
            self._inline_candidate = "src" not in attributes
            self._source = (attributes.get("src") or "").strip()
            self._script_has_source = bool(self._source)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # An XML-style empty script isn't a complete HTML script declaration.
        if tag not in {"script", "template"}:
            super().handle_startendtag(tag, attrs)

    def handle_data(self, data: str) -> None:
        if not self._plaintext and self._inline_candidate and data.strip():
            self._script_has_source = True

    def handle_endtag(self, tag: str) -> None:
        if self._plaintext:
            return
        if tag in {"svg", "math"} and self._foreign_roots and self._foreign_roots[-1] == tag:
            self._foreign_roots.pop()
        if tag == "select" and self._select_depth:
            self._select_depth -= 1
        if tag == "template" and self._template_depth:
            self._template_depth -= 1
        if tag == "script":
            self.has_module |= self._script_has_source
            if self._source:
                self.module_sources.append(self._source)
            self._source = ""
            self._script_has_source = self._inline_candidate = False


_SIMPLE_SRC_MODULE = re.compile(r"(?:/|\./)?(src/[A-Za-z0-9_-][A-Za-z0-9_.-]*)")


def _missing_local_module(root: Path, sources: list[str]) -> str | None:
    """Check normal starter-style references without resolving URLs or following symlinks."""
    if (root / "src").is_symlink():
        return None
    for source in dict.fromkeys(sources):
        path = re.split(r"[?#]", source, maxsplit=1)[0]
        match = _SIMPLE_SRC_MODULE.fullmatch(path)
        if not match:
            continue
        local = match[1]
        try:
            mode = (root / local).lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            return local
        except OSError:
            # Permissions or platform-specific path handling can make this inconclusive.
            continue
        if not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)):
            return local
    return None


def _check_html_entrypoint(index: Path, *, is_phaser: bool) -> dict[str, Any]:
    try:
        with index.open("rb") as source:
            data = source.read(MAX_HTML_BYTES + 1)
        if len(data) > MAX_HTML_BYTES:
            return _check("html_entry", False, "index.html exceeds the verification size limit.")
        html = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return _check("html_entry", False, "index.html could not be read as UTF-8.")

    parser = _ModuleEntryParser()
    try:
        parser.feed(html)
        parser.close()
    except AssertionError:
        # Older stdlib parsers can raise on malformed markup declarations.
        return _check("html_entry", False, "index.html could not be parsed.")
    if is_phaser and not parser.has_base_href:
        missing = _missing_local_module(index.parent, parser.module_sources)
        if missing is not None:
            return _check(
                "html_entry", False,
                f"Module source {missing} in index.html does not refer to a local file.",
            )
    return _check(
        "html_entry",
        parser.has_module,
        "index.html declares a module script." if parser.has_module
        else "Declare a module script with a non-empty src or inline body in index.html.",
    )


_STARTER_IMPORTS = b"import Phaser from 'phaser';\nimport './style.css';\n"


def _missing_starter_stylesheet(entrypoint: Path) -> bool:
    """Recognize the generated import prelude, not arbitrary JavaScript dependencies."""
    # Keep the source read local and bounded. Like the HTML check, do not
    # inspect symlinked entrypoints or try to resolve arbitrary imports.
    if entrypoint.parent.is_symlink():
        return False
    try:
        if not stat.S_ISREG(entrypoint.lstat().st_mode):
            return False
        flags = (
            os.O_RDONLY | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        )
        fd = os.open(entrypoint, flags)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return False
            # Allow a UTF-8 BOM and CRLF (including on Windows-generated files).
            prefix = os.read(fd, len(_STARTER_IMPORTS) + 5)
        finally:
            os.close(fd)
    except OSError:
        # Without a readable prelude we cannot identify the generated starter.
        return False
    prefix = prefix.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")
    if not prefix.startswith(_STARTER_IMPORTS):
        return False

    try:
        # Only inspect metadata, like the existing main.js entrypoint check.
        # A symlink to a regular file is valid; a broken link or directory isn't.
        return not stat.S_ISREG(entrypoint.with_name("style.css").stat().st_mode)
    except OSError:
        return True


def _check_lockfile(root: Path) -> tuple[dict[str, Any], str | None]:
    found_empty = False
    for name in ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock"):
        path = root / name
        if not path.is_file():
            continue
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            # A package manager may replace the lockfile while we check it.
            continue
        if size > 0:
            return _check("lockfile", True, "A non-empty dependency lockfile is present."), None
        found_empty = True
    if found_empty:
        return (
            _check("lockfile", False, "Dependency lockfiles exist but are empty."),
            "Regenerate and commit a dependency lockfile.",
        )
    return (
        _check("lockfile", False, "No dependency lockfile found."),
        "Add and commit a lockfile before reproducible releases.",
    )


class _NonJsonNumber(ValueError):
    """Python's JSON decoder otherwise accepts these non-JSON values."""


def _reject_non_json_number(token: str) -> NoReturn:
    raise _NonJsonNumber(token)


def _raise_walk_error(error: OSError) -> NoReturn:
    # os.walk otherwise suppresses directory enumeration errors by default.
    raise error


def _project_files(root: Path) -> Iterator[Path]:
    """Count project files but do not descend into npm's installed dependencies."""
    for directory, subdirectories, filenames in os.walk(
        root, topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        if "node_modules" in subdirectories:
            subdirectories.remove("node_modules")
        for name in filenames:
            path = Path(directory) / name
            if path.is_file():
                yield path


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

    try:
        for file_count, _ in enumerate(_project_files(root), start=1):
            if file_count > MAX_FILE_COUNT:
                return VerificationResult(
                    False, "unknown",
                    (_check("file_count", False, f"Project exceeds {MAX_FILE_COUNT} files."),),
                    ("Verification stopped before deeper inspection.",),
                )
    except OSError:
        return VerificationResult(
            False, "unknown",
            (_check("file_count", False, "Could not count all project files."),),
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

    manifest_error = None
    try:
        # npm accepts a UTF-8 BOM written by some editors. Ignore only the initial marker.
        manifest = json.loads(
            package_path.read_text(encoding="utf-8-sig"),
            parse_constant=_reject_non_json_number,
        )
    except OSError:
        manifest_error = "Could not read package.json."
    except UnicodeDecodeError:
        manifest_error = "package.json is not valid UTF-8."
    except json.JSONDecodeError as error:
        manifest_error = f"package.json has invalid JSON at line {error.lineno}, column {error.colno}."
    except _NonJsonNumber as error:
        manifest_error = (
            f"package.json contains {error}, which is not a JSON number. "
            "Use a finite number or null."
        )

    if manifest_error is not None:
        checks.append(_check("package_json", False, manifest_error))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    is_object = isinstance(manifest, dict)
    checks.append(_check("package_json", is_object, "Valid JSON object." if is_object else "Root value must be an object."))
    if not is_object:
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    invalid_dependency_maps = []
    phaser_dependencies = {}
    for field in ("dependencies", "devDependencies"):
        if field not in manifest:
            continue
        dependencies = manifest[field]
        if not isinstance(dependencies, dict):
            invalid_dependency_maps.append(field)
        elif "phaser" in dependencies:
            phaser_dependencies[field] = dependencies["phaser"]
    if invalid_dependency_maps:
        fields = ", ".join(invalid_dependency_maps)
        checks.append(_check(
            "dependency_maps", False,
            f"{fields} must be JSON objects mapping package names to version strings.",
        ))
    is_phaser = bool(phaser_dependencies)
    project_type = "phaser" if is_phaser else "javascript"
    if is_phaser:
        invalid_fields = [
            field for field, value in phaser_dependencies.items() if not isinstance(value, str)
        ]
        # npm accepts tags, ranges and even an implicit wildcard (an empty string).
        # Only check the declared value type here, not package availability.
        checks.append(_check(
            "phaser_dependency",
            not invalid_fields,
            f"Phaser dependency values in {', '.join(invalid_fields)} must be strings."
            if invalid_fields else "Phaser dependencies are declared as strings.",
        ))
    scripts = manifest.get("scripts", {})

    package_name = manifest.get("name")
    if "name" not in manifest:
        checks.append(_check("package_name", False, "Declare a package name in package.json."))
    elif not isinstance(package_name, str):
        checks.append(_check("package_name", False, "Package name must be a string."))
    elif not package_name.strip():
        checks.append(_check("package_name", False, "Package name must not be blank."))
    else:
        checks.append(_check("package_name", True, "Package name is present."))
    build_script = scripts.get("build") if isinstance(scripts, dict) else None
    has_build_script = isinstance(build_script, str) and bool(build_script.strip())
    checks.append(_check(
        "build_script",
        has_build_script,
        "Build script is declared." if has_build_script
        else "Declare a non-empty build script in package.json.",
    ))

    entrypoint = root / "src" / "main.js"
    try:
        entry_stat = entrypoint.stat()
    except (FileNotFoundError, NotADirectoryError):
        entry_stat = None
    if entry_stat is None or not stat.S_ISREG(entry_stat.st_mode):
        checks.append(_check("entrypoint", False, "src/main.js is missing."))
    elif entry_stat.st_size == 0:
        checks.append(_check("entrypoint", False, "src/main.js is empty. Restore the game entrypoint."))
    elif is_phaser and _missing_starter_stylesheet(entrypoint):
        checks.append(_check(
            "entrypoint", False,
            "Generated src/main.js imports src/style.css, but it does not refer to a regular file.",
        ))
    else:
        checks.append(_check("entrypoint", True, "src/main.js exists."))

    lockfile_check, lockfile_diagnostic = _check_lockfile(root)
    checks.append(lockfile_check)
    if lockfile_diagnostic:
        diagnostics.append(lockfile_diagnostic)

    index = root / "index.html"
    if index.is_file():
        checks.append(_check_html_entrypoint(index, is_phaser=is_phaser))
    elif is_phaser:
        checks.append(_check(
            "html_entry", False,
            "Restore the index.html file with a module script for the Phaser browser entrypoint.",
        ))

    ok = all(item["ok"] for item in checks if item["name"] not in {"lockfile"})
    return VerificationResult(ok, project_type, tuple(checks), tuple(diagnostics))
