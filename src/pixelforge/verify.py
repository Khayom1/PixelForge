"""Bounded, read-only verification for generated 2D game projects."""

from __future__ import annotations

import json
import math
import os
import re
import stat
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NoReturn

from pixelforge.workspace import Workspace, WorkspaceError

MAX_MANIFEST_BYTES = 256_000
MAX_HTML_BYTES = 1 << 20
MAX_FILE_COUNT = 2_000
MAX_SCAN_ENTRIES = 4_096
MAX_SCAN_DEPTH = 64
MAX_MANIFEST_DEPTH = 64
MAX_MANIFEST_STRUCTURE_TOKENS = 50_000
MAX_MANIFEST_NUMBER_CHARS = 128
_MANIFEST_SURROGATE = re.compile(r"[\ud800-\udfff]")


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
        self._inline_candidate = False
        self._script_has_source = False
        self._source = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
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
        if self._inline_candidate and data.strip():
            self._script_has_source = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "template" and self._template_depth:
            self._template_depth -= 1
        if tag == "script":
            self.has_module |= self._script_has_source
            if self._source:
                self.module_sources.append(self._source)
            self._source = ""
            self._script_has_source = self._inline_candidate = False


_SIMPLE_SRC_MODULE = re.compile(r"(?:/|\./)?(src/[A-Za-z0-9_-][A-Za-z0-9_.-]*)")


def _local_file_metadata(workspace: Workspace, relative: str) -> os.stat_result:
    """Observe a selected local path without following a final or parent link.

    The descriptor backend reuses the existing Workspace parent traversal.
    The portable fallback uses its ordinary no-link lexical/path guard and
    lstat; it is not a race-proof filesystem snapshot.
    """
    try:
        path = workspace.resolve(relative)
    except RuntimeError:
        # Path.resolve on some supported Python versions uses RuntimeError
        # for symlink loops. Never return its native/path-bearing message.
        raise WorkspaceError("File could not be resolved safely.") from None
    if not workspace._supports_descriptor_paths():
        return path.lstat()
    parent, name = workspace._open_parent_directory(relative, create=False)
    try:
        return os.stat(name, dir_fd=parent, follow_symlinks=False)
    finally:
        os.close(parent)


def _is_local_regular(metadata: os.stat_result) -> bool:
    return stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1


def _missing_local_module(workspace: Workspace, sources: list[str]) -> str | None:
    """Check simple local module targets without resolving URLs or reading scripts."""
    for source in dict.fromkeys(sources):
        path = re.split(r"[?#]", source, maxsplit=1)[0]
        match = _SIMPLE_SRC_MODULE.fullmatch(path)
        if not match:
            continue
        local = match[1]
        try:
            metadata = _local_file_metadata(workspace, local)
            if not _is_local_regular(metadata):
                return local
        except (WorkspaceError, OSError):
            # A missing, linked or uninspectable simple local target is not
            # evidence of a safe local file. Keep only the relative name from
            # the explicitly selected, guarded HTML (never the link target).
            return local
    return None


def _check_html_entrypoint(workspace: Workspace, *, is_phaser: bool) -> dict[str, Any]:
    """Read only the bounded, explicitly selected local HTML source."""
    try:
        before = _local_file_metadata(workspace, "index.html")
        if not _is_local_regular(before):
            return _check("html_entry", False, "index.html must be a regular local file, not a link.")
        if before.st_size > MAX_HTML_BYTES:
            return _check("html_entry", False, "index.html exceeds the verification size limit.")
        html = workspace.read_text("index.html", max_bytes=MAX_HTML_BYTES)
        after = _local_file_metadata(workspace, "index.html")
        if not _same_manifest_observation(before, after):
            return _check("html_entry", False, "index.html changed during verification.")
    except WorkspaceError as error:
        # Use fixed diagnostics; Workspace failures are not source text or
        # evidence of module declarations outside the selected project.
        if str(error) == "File exceeds the read limit.":
            return _check("html_entry", False, "index.html exceeds the verification size limit.")
        if str(error) == "Only UTF-8 text files are supported.":
            return _check("html_entry", False, "index.html could not be read as UTF-8.")
        return _check("html_entry", False, "index.html could not be inspected as a regular local file.")
    except (OSError, UnicodeDecodeError, RuntimeError):
        return _check("html_entry", False, "index.html could not be read as UTF-8.")

    parser = _ModuleEntryParser()
    try:
        parser.feed(html)
        parser.close()
    except AssertionError:
        # Older stdlib parsers can raise on malformed markup declarations.
        return _check("html_entry", False, "index.html could not be parsed.")
    if is_phaser and not parser.has_base_href:
        missing = _missing_local_module(workspace, parser.module_sources)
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


def _has_reparse_alias(metadata: os.stat_result) -> bool:
    # Some portable directory entries can look like directories while
    # referring to a reparse target. Do not infer a safe local identity.
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(metadata, "st_file_attributes", 0) & reparse)


def _check_lockfile(workspace: Workspace) -> tuple[dict[str, Any], str | None]:
    found_empty = found_unsafe = False
    for name in ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock"):
        path = workspace.root / name
        try:
            before = path.lstat()
            if stat.S_ISDIR(before.st_mode) and not _has_reparse_alias(before):
                continue
            if not _is_local_regular(before) or _has_reparse_alias(before):
                found_unsafe = True
                continue
            after = _local_file_metadata(workspace, name)
            if not _same_manifest_observation(before, after) or _has_reparse_alias(after):
                found_unsafe = True
                continue
        except (FileNotFoundError, NotADirectoryError):
            # A package manager may replace a lockfile during observation.
            continue
        except (WorkspaceError, OSError, RuntimeError):
            found_unsafe = True
            continue
        if after.st_size > 0:
            return _check("lockfile", True, "A non-empty dependency lockfile is present."), None
        found_empty = True
    if found_unsafe:
        return (
            _check("lockfile", False,
                   "Dependency lockfiles could not be inspected as regular local files."),
            "Regenerate and commit a dependency lockfile.",
        )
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


class _ManifestLimit(ValueError):
    """The bounded manifest profile rejected excessive decoding complexity."""


class _DuplicateManifestName(ValueError):
    """A JSON object contains ambiguous member names."""


class _ManifestNumber(ValueError):
    """A manifest number is outside the finite verification range."""


class _ManifestUnicode(ValueError):
    """A decoded JSON string contains an isolated surrogate."""


def _manifest_shape(text: str) -> None:
    """Bound JSON nesting/structure before allocating a decoded object tree.

    Syntax and error locations still belong to the strict JSON decoder.
    Punctuation inside escaped strings does not count as structure.
    """
    depth = tokens = 0
    in_string = escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
            tokens += 1
        elif char in "}]":
            depth = max(0, depth - 1)
        elif char in ",:":
            tokens += 1
        if depth > MAX_MANIFEST_DEPTH or tokens > MAX_MANIFEST_STRUCTURE_TOKENS:
            raise _ManifestLimit


def _unique_manifest_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for name, value in pairs:
        if name in result:
            raise _DuplicateManifestName
        result[name] = value
    return result


def _manifest_integer(token: str) -> int:
    if len(token) > MAX_MANIFEST_NUMBER_CHARS:
        raise _ManifestLimit
    return int(token)


def _manifest_float(token: str) -> float:
    if len(token) > MAX_MANIFEST_NUMBER_CHARS:
        raise _ManifestLimit
    result = float(token)
    if not math.isfinite(result):
        raise _ManifestNumber
    return result


def _check_manifest_unicode(value: Any) -> None:
    # UTF-8 decoding does not reject a JSON escape for a lone surrogate.
    # Bound this iterative traversal by the prechecked structural budget.
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            for key, child in item.items():
                if _MANIFEST_SURROGATE.search(key):
                    raise _ManifestUnicode
                pending.append(child)
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str) and _MANIFEST_SURROGATE.search(item):
            raise _ManifestUnicode


def _same_manifest_observation(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        stat.S_ISREG(after.st_mode) and after.st_nlink == 1
        and os.path.samestat(before, after)
        and before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
    )


class _ScanIncomplete(ValueError):
    """Enumeration did not establish a complete bounded project observation."""


def _directory_identity(metadata: os.stat_result) -> bool:
    return (
        stat.S_ISDIR(metadata.st_mode)
        and metadata.st_ino > 0
        and not _has_reparse_alias(metadata)
    )


def _same_directory_observation(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        _directory_identity(before)
        and _directory_identity(after)
        and os.path.samestat(before, after)
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
    )


def _supports_scan_descriptors() -> bool:
    return Workspace._supports_descriptor_paths() and os.scandir in os.supports_fd


def _project_files(root: Path) -> Iterator[Path]:
    """Count only regular entries, bounding enumeration itself, not just file count.

    The descriptor backend anchors traversal to the selected root and checks
    children without following links. The portable fallback reobserves local
    directory identity; it cannot eliminate all concurrent path changes.
    """
    observed_entries = 0

    def admit_entry() -> None:
        nonlocal observed_entries
        observed_entries += 1
        if observed_entries > MAX_SCAN_ENTRIES:
            raise _ScanIncomplete

    def enter_directory(metadata: os.stat_result, depth: int) -> None:
        if depth > MAX_SCAN_DEPTH or not _directory_identity(metadata):
            raise _ScanIncomplete

    def by_descriptor(descriptor: int, path: Path, expected: os.stat_result,
                      depth: int) -> Iterator[Path]:
        before = os.fstat(descriptor)
        enter_directory(before, depth)
        if not _same_directory_observation(expected, before):
            raise _ScanIncomplete
        with os.scandir(descriptor) as entries:
            for entry in entries:
                admit_entry()
                metadata = os.stat(entry.name, dir_fd=descriptor, follow_symlinks=False)
                if stat.S_ISLNK(metadata.st_mode):
                    continue
                if _has_reparse_alias(metadata):
                    raise _ScanIncomplete
                child = path / entry.name
                if stat.S_ISDIR(metadata.st_mode):
                    if entry.name == "node_modules":
                        continue
                    enter_directory(metadata, depth + 1)
                    child_fd = os.open(
                        entry.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=descriptor,
                    )
                    try:
                        yield from by_descriptor(child_fd, child, metadata, depth + 1)
                    finally:
                        os.close(child_fd)
                elif stat.S_ISREG(metadata.st_mode):
                    yield child
        if not _same_directory_observation(before, os.fstat(descriptor)):
            raise _ScanIncomplete

    def by_path(path: Path, expected: os.stat_result, depth: int) -> Iterator[Path]:
        before = path.lstat()
        enter_directory(before, depth)
        if not _same_directory_observation(expected, before):
            raise _ScanIncomplete
        with os.scandir(path) as entries:
            for entry in entries:
                admit_entry()
                # Avoid a cached or following observation of a path whose
                # containing directory is no longer the selected one.
                if not _same_directory_observation(before, path.lstat()):
                    raise _ScanIncomplete
                child = path / entry.name
                metadata = child.lstat()
                if stat.S_ISLNK(metadata.st_mode):
                    continue
                if _has_reparse_alias(metadata):
                    raise _ScanIncomplete
                if stat.S_ISDIR(metadata.st_mode):
                    if entry.name == "node_modules":
                        continue
                    enter_directory(metadata, depth + 1)
                    yield from by_path(child, metadata, depth + 1)
                elif stat.S_ISREG(metadata.st_mode):
                    yield child
        if not _same_directory_observation(before, path.lstat()):
            raise _ScanIncomplete

    expected = root.lstat()
    enter_directory(expected, 0)
    if _supports_scan_descriptors():
        descriptor = Workspace(root, create=False)._open_root_directory()
        try:
            yield from by_descriptor(descriptor, root, expected, 0)
        finally:
            os.close(descriptor)
        if not _same_directory_observation(expected, root.lstat()):
            raise _ScanIncomplete
    else:
        yield from by_path(root, expected, 0)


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
        with closing(_project_files(root)) as entries:
            for file_count, _ in enumerate(entries, start=1):
                if file_count > MAX_FILE_COUNT:
                    return VerificationResult(
                        False, "unknown",
                        (_check("file_count", False, f"Project exceeds {MAX_FILE_COUNT} files."),),
                        ("Verification stopped before deeper inspection.",),
                    )
    except (_ScanIncomplete, WorkspaceError, OSError, RuntimeError):
        return VerificationResult(
            False, "unknown",
            (_check(
                "file_count", False,
                "Project file enumeration could not be completed within safe verification bounds.",
            ),),
            ("Verification stopped before deeper inspection.",),
        )


    package_path = root / "package.json"
    try:
        observed_manifest = package_path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        checks.append(_check("package_json", False, "package.json is missing."))
        diagnostics.append("Only JavaScript projects with package.json are currently recognized.")
        return VerificationResult(False, "unknown", tuple(checks), tuple(diagnostics))
    except OSError:
        checks.append(_check("package_json", False, "Could not read package.json."))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))
    if not stat.S_ISREG(observed_manifest.st_mode) or observed_manifest.st_nlink != 1:
        checks.append(_check("package_json", False, "package.json must be a regular local file, not a link."))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))
    if observed_manifest.st_size > MAX_MANIFEST_BYTES:
        checks.append(_check("package_json_size", False, "package.json exceeds the safety limit."))
        return VerificationResult(False, "javascript", tuple(checks), tuple(diagnostics))

    manifest_error = None
    manifest_check = "package_json"
    try:
        # Reuse the guarded, byte-bounded workspace reader, including its
        # no-follow/regular-file checks. A preliminary stat is not a read cap.
        text = Workspace(root, create=False).read_text("package.json", max_bytes=MAX_MANIFEST_BYTES)
        if not _same_manifest_observation(observed_manifest, package_path.lstat()):
            manifest_error = "package.json changed during verification."
        else:
            # npm accepts an initial UTF-8 BOM. Ignore only the first marker.
            text = text.removeprefix("\ufeff")
            _manifest_shape(text)
            manifest = json.loads(
                text,
                parse_constant=_reject_non_json_number,
                parse_int=_manifest_integer,
                parse_float=_manifest_float,
                object_pairs_hook=_unique_manifest_object,
            )
            _check_manifest_unicode(manifest)
    except WorkspaceError as error:
        # Preserve existing public verifier vocabulary; do not echo a path
        # or exception detail from the reader.
        if str(error) == "File exceeds the read limit.":
            manifest_check = "package_json_size"
            manifest_error = "package.json exceeds the safety limit."
        elif str(error) == "Only UTF-8 text files are supported.":
            manifest_error = "package.json is not valid UTF-8."
        else:
            manifest_error = "Could not read package.json."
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
    except _DuplicateManifestName:
        manifest_error = "package.json contains duplicate JSON member names."
    except _ManifestNumber:
        manifest_error = "package.json contains a number outside the finite verification range."
    except _ManifestUnicode:
        manifest_error = "package.json contains an invalid Unicode string."
    except (_ManifestLimit, RecursionError, OverflowError, MemoryError):
        manifest_error = "package.json exceeds the bounded verification complexity limit."

    if manifest_error is not None:
        checks.append(_check(manifest_check, False, manifest_error))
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

    workspace = Workspace(root, create=False)
    try:
        entry_stat = _local_file_metadata(workspace, "src/main.js")
    except (FileNotFoundError, NotADirectoryError):
        checks.append(_check("entrypoint", False, "src/main.js is missing."))
    except (WorkspaceError, OSError):
        checks.append(_check("entrypoint", False, "src/main.js could not be inspected as a regular local file."))
    else:
        if stat.S_ISLNK(entry_stat.st_mode) or (stat.S_ISREG(entry_stat.st_mode) and entry_stat.st_nlink != 1):
            checks.append(_check("entrypoint", False, "src/main.js must be a regular local file, not a link."))
        elif not stat.S_ISREG(entry_stat.st_mode):
            checks.append(_check("entrypoint", False, "src/main.js is missing."))
        elif entry_stat.st_size == 0:
            checks.append(_check("entrypoint", False, "src/main.js is empty. Restore the game entrypoint."))
        else:
            checks.append(_check("entrypoint", True, "src/main.js exists."))

    lockfile_check, lockfile_diagnostic = _check_lockfile(workspace)
    checks.append(lockfile_check)
    if lockfile_diagnostic:
        diagnostics.append(lockfile_diagnostic)

    # A linked index must be treated as unsafe even for JavaScript
    # projects, where a genuinely absent HTML entrypoint remains optional.
    index = root / "index.html"
    missing_index = False
    try:
        index_stat = index.lstat()
    except (FileNotFoundError, NotADirectoryError):
        missing_index = True
    except OSError:
        checks.append(_check("html_entry", False, "index.html could not be inspected as a regular local file."))
    else:
        if stat.S_ISLNK(index_stat.st_mode):
            checks.append(_check("html_entry", False, "index.html must be a regular local file, not a link."))
        elif stat.S_ISREG(index_stat.st_mode):
            checks.append(_check_html_entrypoint(workspace, is_phaser=is_phaser))
        else:
            missing_index = True
    if missing_index and is_phaser:
        checks.append(_check(
            "html_entry", False,
            "Restore the index.html file with a module script for the Phaser browser entrypoint.",
        ))

    ok = all(item["ok"] for item in checks if item["name"] not in {"lockfile"})
    return VerificationResult(ok, project_type, tuple(checks), tuple(diagnostics))
