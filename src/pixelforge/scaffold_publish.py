"""Create-only publication for the fixed Phaser starter, without recursive rollback."""

from __future__ import annotations

import errno
import os
import stat
import sys
import uuid
from collections.abc import Callable
from contextlib import ExitStack, contextmanager

from pixelforge.workspace import Workspace, WorkspaceError

# Existing workspace policy already protects and hides .pixelforge-write-*.
_STAGE_PREFIX = ".pixelforge-write-scaffold-"
_FILES = ("package.json", "index.html", "src/main.js", "src/style.css", "README.md")
_MAX_FILE_BYTES = 256_000
_EXISTS = "Project directory already exists; refusing to overwrite."
_EXISTS_STAGED = _EXISTS + " Private staging may remain."
_UNSUPPORTED = (
    "Safe no-replace scaffold publication is unavailable on this platform or filesystem. "
    "No project was published."
)
_UNSUPPORTED_STAGED = _UNSUPPORTED + " Private staging may remain."
_FAILED = "Starter generation could not be completed safely. No project was published."
_FAILED_STAGED = _FAILED + " Private staging may remain."
_CHANGED = (
    "Starter staging or workspace changed before publication. "
    "No project was published; private staging may remain."
)
_UNCERTAIN = (
    "Starter publication could not be verified. The destination or private staging may exist; "
    "no rollback was attempted. Inspect locally before retrying."
)
_UNSUPPORTED_ERRNOS = {
    errno.ENOSYS, errno.EINVAL, errno.EXDEV,
    getattr(errno, "ENOTSUP", errno.EINVAL), getattr(errno, "EOPNOTSUPP", errno.EINVAL),
}


class _ScaffoldFailure(WorkspaceError):
    """Fixed scaffold outcome, never an untrusted native path or error."""


def _load_noreplace(workspace: Workspace) -> Callable[[int, str, str], None]:
    # A regular POSIX rename may replace an empty existing directory. Do not
    # emulate no-replace with a check followed by rename. The Linux native
    # primitive is used only with guarded directory descriptors.
    if (
        not sys.platform.startswith("linux")
        or not workspace._supports_descriptor_paths()
        or not hasattr(os, "supports_fd")
        or os.scandir not in os.supports_fd
    ):
        raise _ScaffoldFailure(_UNSUPPORTED)
    try:
        import ctypes

        library = ctypes.CDLL(None, use_errno=True)
        native = library.renameat2
        native.argtypes = (
            ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint,
        )
        native.restype = ctypes.c_int
    except (ImportError, AttributeError, OSError):
        raise _ScaffoldFailure(_UNSUPPORTED) from None

    def rename(root_fd: int, source: str, destination: str) -> None:
        # RENAME_NOREPLACE is the Linux renameat2 flag 1. Source and target
        # are fixed relative basenames in the same pinned root descriptor.
        if native(root_fd, os.fsencode(source), root_fd, os.fsencode(destination), 1) != 0:
            number = ctypes.get_errno()
            raise OSError(number, "No-replace scaffold publication failed.")

    return rename


def _directory_identity(value: os.stat_result) -> tuple[int, int, int]:
    if not stat.S_ISDIR(value.st_mode):
        raise _ScaffoldFailure(_CHANGED)
    return value.st_dev, value.st_ino, value.st_mode


def _file_identity(value: os.stat_result) -> tuple[int, ...]:
    if not stat.S_ISREG(value.st_mode) or value.st_nlink != 1:
        raise _ScaffoldFailure(_CHANGED)
    return (
        value.st_dev, value.st_ino, value.st_mode, value.st_size,
        value.st_mtime_ns, value.st_ctime_ns,
    )


def _entry(parent: int, name: str) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None


def _same_directory(parent: int, name: str, descriptor: int) -> bool:
    entry = _entry(parent, name)
    return entry is not None and _directory_identity(entry) == _directory_identity(os.fstat(descriptor))


@contextmanager
def _owned_descriptor(descriptor: int):
    """Close exactly once without replacing an interruption with an ordinary I/O error."""
    interrupted = False
    try:
        yield descriptor
    except (KeyboardInterrupt, SystemExit):
        interrupted = True
        raise
    finally:
        try:
            os.close(descriptor)
        except OSError:
            if not interrupted:
                raise


def _root_is_current(workspace: Workspace, descriptor: int) -> bool:
    # Reopen the canonical root with the existing no-follow policy; a pinned
    # descriptor alone would otherwise allow publishing into a moved root.
    with _owned_descriptor(workspace._open_root_directory()) as current:
        return _directory_identity(os.fstat(current)) == _directory_identity(os.fstat(descriptor))


def _open_directory(parent: int, name: str) -> int:
    return os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)


def _exact_names(descriptor: int, expected: set[str]) -> bool:
    # Check only the small owned-stage directory, not an arbitrary workspace
    # tree. Stop on an unexpected entry rather than enumerate unbounded data.
    remaining = expected.copy()
    with os.scandir(descriptor) as entries:
        for entry in entries:
            if entry.name not in remaining:
                return False
            remaining.remove(entry.name)
    return not remaining


def _write_stage_file(parent: int, name: str, content: bytes) -> tuple[int, ...]:
    descriptor = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        | getattr(os, "O_BINARY", 0), 0o600, dir_fd=parent,
    )
    with _owned_descriptor(descriptor):
        view = memoryview(content)
        written = 0
        while written < len(view):
            accepted = os.write(descriptor, view[written:])
            if not 0 < accepted <= len(view) - written:
                raise _ScaffoldFailure(_FAILED_STAGED)
            written += accepted
        os.fsync(descriptor)
        metadata = os.fstat(descriptor)
        signature = _file_identity(metadata)
        if metadata.st_size != len(content):
            raise _ScaffoldFailure(_FAILED_STAGED)
        return signature


def _verify_file(parent: int, name: str, content: bytes, signature: tuple[int, ...]) -> None:
    current = _entry(parent, name)
    if current is None or _file_identity(current) != signature:
        raise _ScaffoldFailure(_CHANGED)
    descriptor = os.open(
        name, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0), dir_fd=parent,
    )
    with _owned_descriptor(descriptor):
        # Do not read a replacement inode: recheck after the no-follow open.
        if _file_identity(os.fstat(descriptor)) != signature:
            raise _ScaffoldFailure(_CHANGED)
        observed = bytearray()
        while len(observed) <= len(content):
            chunk = os.read(descriptor, min(64 * 1024, len(content) + 1 - len(observed)))
            if not chunk:
                break
            observed.extend(chunk)
        current = _entry(parent, name)
        if (
            bytes(observed) != content
            or _file_identity(os.fstat(descriptor)) != signature
            or current is None
            or _file_identity(current) != signature
        ):
            raise _ScaffoldFailure(_CHANGED)


def _location(path: str, stage: int, source: int) -> tuple[int, str]:
    return (source, path[4:]) if path.startswith("src/") else (stage, path)


def _verify_contents(
    stage: int, source: int, contents: dict[str, bytes], signatures: dict[str, tuple[int, ...]],
) -> None:
    if (
        not _same_directory(stage, "src", source)
        or not _exact_names(stage, {"package.json", "index.html", "src", "README.md"})
        or not _exact_names(source, {"main.js", "style.css"})
    ):
        raise _ScaffoldFailure(_CHANGED)
    for path, content in contents.items():
        parent, name = _location(path, stage, source)
        _verify_file(parent, name, content, signatures[path])


def _encode_contents(files: dict[str, str]) -> dict[str, bytes]:
    # This publication helper is intentionally limited to the existing five
    # scaffold files. It is not a general-purpose directory writer.
    if type(files) is not dict or len(files) != len(_FILES) or tuple(files) != _FILES:
        raise _ScaffoldFailure(_FAILED)
    encoded = {}
    try:
        for path, text in files.items():
            if type(text) is not str or len(text) > _MAX_FILE_BYTES:
                raise _ScaffoldFailure(_FAILED)
            raw = text.encode("utf-8")
            if len(raw) > _MAX_FILE_BYTES:
                raise _ScaffoldFailure(_FAILED)
            encoded[path] = raw
    except UnicodeEncodeError:
        raise _ScaffoldFailure(_FAILED) from None
    return encoded


def _failed_commit(
    workspace: Workspace, root: int, stage: int, stage_name: str, slug: str, error: OSError,
) -> _ScaffoldFailure:
    # A failed or interrupted syscall is not automatically proof of rollback.
    # Only a current root, intact staged name, and destination not referring
    # to our stage permit a definite prepublication failure observation.
    try:
        target = _entry(root, slug)
        if (
            not _root_is_current(workspace, root)
            or not _same_directory(root, stage_name, stage)
            or (target is not None and (target.st_dev, target.st_ino) == (
                os.fstat(stage).st_dev, os.fstat(stage).st_ino,
            ))
        ):
            return _ScaffoldFailure(_UNCERTAIN)
    except (OSError, WorkspaceError):
        return _ScaffoldFailure(_UNCERTAIN)
    if error.errno in (errno.EEXIST, errno.ENOTEMPTY):
        return _ScaffoldFailure(_EXISTS_STAGED)
    if error.errno in _UNSUPPORTED_ERRNOS:
        return _ScaffoldFailure(_UNSUPPORTED_STAGED)
    return _ScaffoldFailure(_FAILED_STAGED)


def publish_scaffold(workspace: Workspace, slug: str, files: dict[str, str]) -> None:
    """Publish all five starter files or refuse; never delete a mutable target.

    Failed private staging may remain for manual inspection. Publication uses
    the supported no-replace namespace operation, not a claim of disk durability,
    cross-file CAS, or isolation against all same-user concurrent processes.
    """
    # Caller validates the slug; defend this private seam too before I/O.
    if (
        type(slug) is not str or not slug or slug.startswith("-") or slug.endswith("-")
        or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789-" for char in slug)
    ):
        raise _ScaffoldFailure(_FAILED)
    if workspace._is_protected((slug,)):
        # Preserve the existing Workspace.resolve destination policy even
        # though publication now addresses only a pinned relative basename.
        raise _ScaffoldFailure(
            "Access to protected configuration, credential, and metadata paths is denied."
        )
    contents = _encode_contents(files)
    staged = False
    attempted = False
    try:
        rename_noreplace = _load_noreplace(workspace)
        with ExitStack() as descriptors:
            root = descriptors.enter_context(_owned_descriptor(workspace._open_root_directory()))
            if _entry(root, slug) is not None:
                raise _ScaffoldFailure(_EXISTS)
            stage_name = _STAGE_PREFIX + uuid.uuid4().hex
            # An existing randomly named stage is not ours. Never reuse or
            # remove it. The directory is private until a successful rename.
            staged = True  # A successful mkdir may be interrupted before return.
            os.mkdir(stage_name, 0o700, dir_fd=root)
            stage = descriptors.enter_context(_owned_descriptor(_open_directory(root, stage_name)))
            if not _same_directory(root, stage_name, stage) or not _exact_names(stage, set()):
                raise _ScaffoldFailure(_CHANGED)
            os.mkdir("src", 0o700, dir_fd=stage)
            source = descriptors.enter_context(_owned_descriptor(_open_directory(stage, "src")))
            if not _same_directory(stage, "src", source) or not _exact_names(source, set()):
                raise _ScaffoldFailure(_CHANGED)
            signatures = {}
            for path, content in contents.items():
                parent, name = _location(path, stage, source)
                signatures[path] = _write_stage_file(parent, name, content)
            _verify_contents(stage, source, contents, signatures)
            if not _root_is_current(workspace, root) or not _same_directory(root, stage_name, stage):
                raise _ScaffoldFailure(_CHANGED)
            attempted = True
            try:
                rename_noreplace(root, stage_name, slug)
            except OSError as error:
                raise _failed_commit(workspace, root, stage, stage_name, slug, error) from None
            # A committed rename is never rolled back by name. Confirm the
            # destination and complete contents before claiming success.
            try:
                if (
                    not _root_is_current(workspace, root)
                    or not _same_directory(root, slug, stage)
                    or _entry(root, stage_name) is not None
                ):
                    raise _ScaffoldFailure(_UNCERTAIN)
                _verify_contents(stage, source, contents, signatures)
            except (OSError, WorkspaceError):
                raise _ScaffoldFailure(_UNCERTAIN) from None
    except (KeyboardInterrupt, SystemExit) as exc:
        exc.add_note(_UNCERTAIN if attempted else _FAILED_STAGED if staged else _FAILED)
        raise
    except _ScaffoldFailure:
        raise
    except (OSError, WorkspaceError, ValueError, RuntimeError):
        # A close or reobservation failure after attempted publication cannot
        # establish nonpublication, and native details must not reach model.
        raise _ScaffoldFailure(_UNCERTAIN if attempted else _FAILED_STAGED if staged else _FAILED) from None
