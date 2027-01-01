"""Guarded text-file operations within a user-selected workspace."""

from __future__ import annotations

import errno
import os
import stat
import tempfile
import uuid
from pathlib import Path

_PROTECTED_NAMES = {
    ".git", ".pixelforge", ".ssh", ".aws", ".azure", ".docker",
    ".env", ".netrc", ".npmrc", ".pypirc", "id_rsa", "id_ed25519",
    "id_ecdsa", "credentials",
}
_PROTECTED_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}
_IGNORED_DIRS = {
    ".git", ".pixelforge", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", ".ruff_cache", ".mypy_cache", ".next", "dist", "build",
    ".cache",
}

# Model navigation is intentionally separate from operator-oriented listing.
MODEL_LIST_FILE_LIMIT = 200
MODEL_LIST_SCAN_LIMIT = 4096
MODEL_LIST_DEPTH_LIMIT = 64
_MODEL_LIST_SCOPE_COMPONENT_LIMIT = 64
_MODEL_LIST_SCOPE_BYTES = 4096
_MODEL_LIST_SCAN_ERROR = "Project listing scan limit reached. Choose a narrower directory."
_MODEL_LIST_DEPTH_ERROR = "Project listing depth limit reached. Choose a narrower directory."
_MODEL_LIST_DIRECTORY_ERROR = "Listing directory does not exist or is not an ordinary directory."
_LIST_TRANSIENT_ERRORS = {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}


class WorkspaceError(ValueError):
    """Workspace path or file policy violation."""


class _ModelScanBudget:
    """Count real entries, including excluded ones, before sorting a directory."""

    def __init__(self) -> None:
        self.remaining = MODEL_LIST_SCAN_LIMIT

    def names(self, directory: int | Path) -> list[str]:
        names: list[str] = []
        with os.scandir(directory) as entries:
            for entry in entries:
                if self.remaining <= 0:
                    # A partial directory cannot be sorted truthfully. Refuse
                    # rather than return an arbitrary subset as a listing.
                    raise WorkspaceError(_MODEL_LIST_SCAN_ERROR)
                self.remaining -= 1
                names.append(entry.name)
        return sorted(names)


class Workspace:
    def __init__(self, root: str | Path, *, create: bool = True) -> None:
        self.root = Path(root).expanduser().resolve()
        if create:
            self.root.mkdir(parents=True, exist_ok=True)
        elif not self.root.is_dir():
            raise WorkspaceError("Choose an existing workspace directory.")

    @staticmethod
    def _supports_descriptor_paths() -> bool:
        required = (os.open, os.mkdir, os.rename, os.stat, os.unlink)
        return (
            hasattr(os, "O_DIRECTORY")
            and hasattr(os, "O_NOFOLLOW")
            and all(operation in os.supports_dir_fd for operation in required)
            and os.stat in os.supports_follow_symlinks
        )

    @staticmethod
    def _supports_descriptor_listing() -> bool:
        return (
            Workspace._supports_descriptor_paths()
            and hasattr(os, "supports_fd")
            and os.listdir in os.supports_fd
        )

    def _open_root_directory(self) -> int:
        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        descriptor = os.open(self.root.anchor, directory_flags)
        try:
            for part in self.root.parts[1:]:
                next_descriptor = os.open(part, directory_flags, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = next_descriptor
            return descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def _open_parent_directory(self, relative_path: str, create: bool) -> tuple[int, str]:
        parts = Path(relative_path).parts
        if not parts:
            raise WorkspaceError("A file path is required.")

        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        descriptor = self._open_root_directory()
        try:
            for part in parts[:-1]:
                try:
                    next_descriptor = os.open(part, directory_flags, dir_fd=descriptor)
                except FileNotFoundError:
                    if not create:
                        raise
                    try:
                        os.mkdir(part, 0o700, dir_fd=descriptor)
                    except FileExistsError:
                        pass
                    next_descriptor = os.open(part, directory_flags, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = next_descriptor
            return descriptor, parts[-1]
        except BaseException:
            os.close(descriptor)
            raise

    @staticmethod
    def _is_protected(parts: tuple[str, ...]) -> bool:
        for part in parts:
            lowered = part.lower()
            if lowered in _PROTECTED_NAMES or lowered.startswith((".env.", ".pixelforge-write-")):
                return True
            if Path(lowered).suffix in _PROTECTED_SUFFIXES:
                return True
        return False

    def resolve(self, relative_path: str) -> Path:
        if (
            not isinstance(relative_path, str)
            or not relative_path
            or "\x00" in relative_path
            or "\\" in relative_path
        ):
            raise WorkspaceError("A non-empty relative path using forward slashes is required.")
        candidate_path = Path(relative_path)
        if candidate_path.is_absolute():
            raise WorkspaceError("Absolute paths are not allowed.")
        if any(part == ".." for part in candidate_path.parts):
            raise WorkspaceError("Parent-directory traversal is not allowed.")
        if self._is_protected(candidate_path.parts):
            raise WorkspaceError(
                "Access to protected configuration, credential, and metadata paths is denied."
            )

        try:
            candidate = (self.root / candidate_path).resolve()
        except (OSError, RuntimeError, UnicodeError):
            # Path.resolve reports symlink loops differently across Python
            # versions; never pass an absolute native path to the model.
            raise WorkspaceError("Path cannot be resolved safely.") from None
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise WorkspaceError("Path escapes the workspace.") from exc

        current = self.root
        for part in candidate_path.parts:
            if part in ("", "."):
                continue
            current = current / part
            if current.is_symlink():
                raise WorkspaceError("Symlinks are not allowed.")
        return candidate

    def _list_files_by_descriptor(self, limit: int) -> list[str]:
        result: list[str] = []
        pending: list[tuple[str, ...]] = [()]
        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        root_descriptor = self._open_root_directory()

        try:
            while pending:
                parts = pending.pop()
                descriptor = os.dup(root_descriptor)
                try:
                    for part in parts:
                        next_descriptor = os.open(
                            part, directory_flags, dir_fd=descriptor
                        )
                        os.close(descriptor)
                        descriptor = next_descriptor

                    names = sorted(os.listdir(descriptor))
                    child_directories: list[tuple[str, ...]] = []
                    files: list[str] = []
                    for name in names:
                        lowered = name.lower()
                        if lowered in _IGNORED_DIRS:
                            continue
                        try:
                            metadata = os.stat(
                                name, dir_fd=descriptor, follow_symlinks=False
                            )
                        except FileNotFoundError:
                            continue

                        relative_parts = (*parts, name)
                        if stat.S_ISDIR(metadata.st_mode):
                            if (
                                not lowered.startswith(".pixelforge-stage-")
                                and not self._is_protected((name,))
                            ):
                                child_directories.append(relative_parts)
                        elif (
                            stat.S_ISREG(metadata.st_mode)
                            and not self._is_protected(relative_parts)
                        ):
                            files.append("/".join(relative_parts))

                    for relative_path in files:
                        result.append(relative_path)
                        if len(result) >= limit:
                            return result
                    pending.extend(reversed(child_directories))
                except OSError as exc:
                    if exc.errno in {errno.ENOENT, errno.ENOTDIR, errno.ELOOP}:
                        continue
                    raise WorkspaceError(
                        "Project files could not be listed safely."
                    ) from exc
                finally:
                    os.close(descriptor)
        finally:
            os.close(root_descriptor)

        return result

    def list_files(self, limit: int = 200) -> list[str]:
        if limit < 1:
            raise WorkspaceError("limit must be positive.")
        if self._supports_descriptor_listing():
            return self._list_files_by_descriptor(limit)

        result: list[str] = []
        for root, directories, filenames in os.walk(self.root, topdown=True, followlinks=False):
            base = Path(root)
            directories[:] = sorted(
                name for name in directories
                if name.lower() not in _IGNORED_DIRS
                and not name.lower().startswith(".pixelforge-stage-")
                and not (base / name).is_symlink()
                and not self._is_protected((name,))
            )
            for name in sorted(filenames):
                path = base / name
                relative = path.relative_to(self.root)
                if path.is_symlink() or self._is_protected(relative.parts):
                    continue
                if path.is_file():
                    result.append(relative.as_posix())
                    if len(result) >= limit:
                        return result
        return result

    @staticmethod
    def _supports_descriptor_scan() -> bool:
        return hasattr(os, "supports_fd") and os.scandir in os.supports_fd

    @staticmethod
    def _model_excluded_directory(name: str) -> bool:
        return (
            name.lower() in _IGNORED_DIRS
            or name.lower().startswith(".pixelforge-stage-")
            or Workspace._is_protected((name,))
        )

    def _model_scope(self, directory: str) -> tuple[str, ...]:
        if not isinstance(directory, str) or not directory:
            raise WorkspaceError("Listing directory must be a relative UTF-8 path.")
        if len(directory) > _MODEL_LIST_SCOPE_BYTES:
            raise WorkspaceError("Listing directory exceeds the path limit.")
        try:
            if len(directory.encode("utf-8")) > _MODEL_LIST_SCOPE_BYTES:
                raise WorkspaceError("Listing directory exceeds the path limit.")
        except UnicodeEncodeError:
            raise WorkspaceError("Listing directory must be a relative UTF-8 path.") from None
        parts = Path(directory).parts
        if len(parts) > _MODEL_LIST_SCOPE_COMPONENT_LIMIT:
            raise WorkspaceError("Listing directory exceeds the path depth limit.")
        self.resolve(directory)
        if any(self._model_excluded_directory(part) for part in parts):
            raise WorkspaceError("Listing directory is excluded from model file enumeration.")
        return parts

    def _portable_model_directory(self, parts: tuple[str, ...]) -> Path | None:
        """Recheck each component without following the final entry at each step."""
        current = Path(self.root.anchor)
        for part in (*self.root.parts[1:], *parts):
            current = current / part
            try:
                metadata = current.stat(follow_symlinks=False)
            except OSError as exc:
                if exc.errno in _LIST_TRANSIENT_ERRORS:
                    return None
                raise
            if not stat.S_ISDIR(metadata.st_mode):
                return None
        return current

    def _walk_model_files(
        self,
        directory: int | Path,
        parts: tuple[str, ...],
        budget: _ModelScanBudget,
        files: list[str],
        depth: int = 0,
    ) -> bool:
        """Keep legacy files-first, sorted depth-first order with bounded work."""
        descriptor = isinstance(directory, int)
        child_directories: list[str] = []
        for name in budget.names(directory):
            relative_parts = (*parts, name)
            # Preserve the original descriptor listing's ignored-name policy.
            # The portable operator listing excludes these only as directories.
            if self._is_protected(relative_parts) or (descriptor and name.lower() in _IGNORED_DIRS):
                continue
            try:
                if descriptor:
                    metadata = os.stat(name, dir_fd=directory, follow_symlinks=False)
                else:
                    metadata = (directory / name).stat(follow_symlinks=False)
            except FileNotFoundError:
                continue
            if stat.S_ISDIR(metadata.st_mode):
                if not self._model_excluded_directory(name):
                    child_directories.append(name)
            elif stat.S_ISREG(metadata.st_mode):
                files.append("/".join(relative_parts))
                if len(files) > MODEL_LIST_FILE_LIMIT:
                    return True

        for child in child_directories:
            if depth >= MODEL_LIST_DEPTH_LIMIT:
                raise WorkspaceError(_MODEL_LIST_DEPTH_ERROR)
            child_parts = (*parts, child)
            if descriptor:
                try:
                    child_fd = os.open(
                        child, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory
                    )
                except OSError as exc:
                    if exc.errno in _LIST_TRANSIENT_ERRORS:
                        continue
                    raise
                try:
                    if self._walk_model_files(child_fd, child_parts, budget, files, depth + 1):
                        return True
                finally:
                    os.close(child_fd)
            else:
                child_path = self._portable_model_directory(child_parts)
                if child_path is not None and self._walk_model_files(
                    child_path, child_parts, budget, files, depth + 1
                ):
                    return True
        return False

    def list_model_files(self, directory: str = ".") -> tuple[list[str], bool]:
        """Enumerate bounded relative paths, and report a proven file-limit truncation."""
        parts = self._model_scope(directory)
        budget = _ModelScanBudget()
        files: list[str] = []
        try:
            if self._supports_descriptor_listing():
                if not self._supports_descriptor_scan():
                    # Do not replace available guarded descriptor traversal
                    # with a weaker path walk merely to support bounded scans.
                    raise WorkspaceError("Bounded project listing is unavailable on this platform.")
                descriptor = self._open_root_directory()
                try:
                    for part in parts:
                        try:
                            next_descriptor = os.open(
                                part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=descriptor,
                            )
                        except OSError as exc:
                            if exc.errno in _LIST_TRANSIENT_ERRORS:
                                raise WorkspaceError(_MODEL_LIST_DIRECTORY_ERROR) from None
                            raise
                        previous = descriptor
                        descriptor = next_descriptor
                        os.close(previous)
                    truncated = self._walk_model_files(descriptor, parts, budget, files)
                finally:
                    os.close(descriptor)
            else:
                path = self._portable_model_directory(parts)
                if path is None:
                    raise WorkspaceError(_MODEL_LIST_DIRECTORY_ERROR)
                truncated = self._walk_model_files(path, parts, budget, files)
        except OSError:
            raise WorkspaceError("Project files could not be listed safely.") from None
        return files[:MODEL_LIST_FILE_LIMIT], truncated

    def read_text(self, relative_path: str, max_bytes: int = 256_000) -> str:
        if max_bytes < 0:
            raise WorkspaceError("max_bytes must not be negative.")
        path = self.resolve(relative_path)
        try:
            if self._supports_descriptor_paths():
                parent_descriptor, filename = self._open_parent_directory(
                    relative_path, create=False
                )
                try:
                    descriptor = os.open(
                        filename,
                        os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
                        dir_fd=parent_descriptor,
                    )
                finally:
                    os.close(parent_descriptor)
            else:
                descriptor = os.open(
                    path,
                    os.O_RDONLY
                    | getattr(os, "O_NOFOLLOW", 0)
                    | getattr(os, "O_NONBLOCK", 0),
                )
        except FileNotFoundError as exc:
            raise WorkspaceError("File does not exist.") from exc
        except OSError as exc:
            raise WorkspaceError("File cannot be opened safely.") from exc

        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise WorkspaceError("File is not a regular file.")
            if metadata.st_nlink != 1:
                raise WorkspaceError("Hard-linked files are not allowed.")
            if metadata.st_size > max_bytes:
                raise WorkspaceError("File exceeds the read limit.")

            content = bytearray()
            while len(content) <= max_bytes:
                chunk = os.read(descriptor, min(64 * 1024, max_bytes + 1 - len(content)))
                if not chunk:
                    break
                content.extend(chunk)
            if len(content) > max_bytes:
                raise WorkspaceError("File exceeds the read limit.")
            if os.fstat(descriptor).st_nlink != 1:
                raise WorkspaceError("Hard-linked files are not allowed.")
            try:
                return content.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise WorkspaceError("Only UTF-8 text files are supported.") from exc
        except OSError as exc:
            raise WorkspaceError("File could not be read safely.") from exc
        finally:
            os.close(descriptor)

    def write_text(self, relative_path: str, content: str, max_bytes: int = 256_000) -> str:
        if type(max_bytes) is not int or max_bytes < 0:
            raise WorkspaceError("max_bytes must be a non-negative integer.")
        if not isinstance(content, str):
            raise WorkspaceError("Only UTF-8 text content is supported.")
        if len(content) > max_bytes:
            raise WorkspaceError("Content exceeds the write limit.")
        try:
            encoded = content.encode("utf-8")
        except UnicodeEncodeError:
            raise WorkspaceError("Only UTF-8 text content is supported.") from None
        if len(encoded) > max_bytes:
            raise WorkspaceError("Content exceeds the write limit.")
        path = self.resolve(relative_path)

        if self._supports_descriptor_paths():
            try:
                parent_descriptor, filename = self._open_parent_directory(
                    relative_path, create=True
                )
            except OSError as exc:
                raise WorkspaceError("Could not prepare output directory.") from exc
            temporary_name = f".pixelforge-write-{uuid.uuid4().hex}"
            temporary_descriptor: int | None = None
            temporary_exists = False
            try:
                try:
                    existing = os.stat(
                        filename, dir_fd=parent_descriptor, follow_symlinks=False
                    )
                except FileNotFoundError:
                    existing = None
                if existing is not None:
                    if not stat.S_ISREG(existing.st_mode):
                        raise WorkspaceError("Target exists and is not a regular file.")
                    if existing.st_nlink != 1:
                        raise WorkspaceError("Hard-linked files are not allowed.")

                temporary_descriptor = os.open(
                    temporary_name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=parent_descriptor,
                )
                temporary_exists = True
                stream = os.fdopen(temporary_descriptor, "wb")
                temporary_descriptor = None
                with stream as temporary:
                    if temporary.write(encoded) != len(encoded):
                        raise WorkspaceError("Could not write complete project file.")
                    temporary.flush()
                    os.fsync(temporary.fileno())
                os.rename(
                    temporary_name,
                    filename,
                    src_dir_fd=parent_descriptor,
                    dst_dir_fd=parent_descriptor,
                )
                temporary_exists = False
            except WorkspaceError:
                raise
            except OSError as exc:
                raise WorkspaceError("Could not write project file.") from exc
            finally:
                try:
                    if temporary_descriptor is not None:
                        os.close(temporary_descriptor)
                finally:
                    try:
                        if temporary_exists:
                            try:
                                os.unlink(temporary_name, dir_fd=parent_descriptor)
                            except FileNotFoundError:
                                pass
                            except OSError:
                                raise WorkspaceError(
                                    "Could not clean up incomplete project file."
                                ) from None
                    finally:
                        os.close(parent_descriptor)
        else:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise WorkspaceError("Could not prepare output directory.") from exc
            path = self.resolve(relative_path)
            try:
                existing = path.stat(follow_symlinks=False)
            except FileNotFoundError:
                existing = None
            except OSError:
                raise WorkspaceError("Target file could not be checked safely.") from None
            if existing is not None:
                if not stat.S_ISREG(existing.st_mode):
                    raise WorkspaceError("Target exists and is not a regular file.")
                if existing.st_nlink != 1:
                    raise WorkspaceError("Hard-linked files are not allowed.")

            temporary_name: str | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb", prefix=".pixelforge-write-", dir=path.parent, delete=False
                ) as temporary:
                    temporary_name = temporary.name
                    if temporary.write(encoded) != len(encoded):
                        raise WorkspaceError("Could not write complete project file.")
                    temporary.flush()
                    os.fsync(temporary.fileno())
                os.replace(temporary_name, path)
                temporary_name = None
            except OSError as exc:
                raise WorkspaceError("Could not write project file.") from exc
            finally:
                if temporary_name:
                    try:
                        os.unlink(temporary_name)
                    except FileNotFoundError:
                        pass
                    except OSError:
                        raise WorkspaceError("Could not clean up incomplete project file.") from None

        return path.relative_to(self.root).as_posix()
