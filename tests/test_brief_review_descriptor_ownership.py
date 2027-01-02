"""Selected-review descriptor ownership under native close and read faults."""
from __future__ import annotations

import os

import pytest

from pixelforge.brief_review_io import BriefReviewInputError, read_review_json, read_review_pair
from pixelforge.workspace import Workspace

PRIVATE = "synthetic-private-native-close-marker"


@pytest.fixture
def selected(tmp_path, monkeypatch):
    if not Workspace._supports_descriptor_paths():
        pytest.skip("native descriptor paths unavailable")
    (tmp_path / "base.json").write_text("{}", encoding="utf-8")
    (tmp_path / "edit.json").write_text("{}", encoding="utf-8")
    real_parent = Workspace._open_parent_directory
    real_open, real_close = os.open, os.close
    parents, targets, closed = [], [], []
    close_faults = {}

    def parent(self, relative, create):
        fd, name = real_parent(self, relative, create)
        parents.append(fd)
        return fd, name

    def opened(name, flags, *args, **kwargs):
        fd = real_open(name, flags, *args, **kwargs)
        if name in ("base.json", "edit.json") and kwargs.get("dir_fd") in parents:
            targets.append((name, fd))
        return fd

    def close(fd):
        real_close(fd)
        kind = "parent" if fd in parents else "target" if fd in [x[1] for x in targets] else None
        if kind is not None:
            closed.append((kind, fd))
            if kind in close_faults:
                raise close_faults[kind]

    monkeypatch.setattr(Workspace, "_supports_descriptor_paths", staticmethod(lambda: True))
    monkeypatch.setattr(Workspace, "_open_parent_directory", parent)
    monkeypatch.setattr(os, "open", opened)
    monkeypatch.setattr(os, "close", close)
    yield tmp_path, parents, targets, closed, close_faults
    # An old failing implementation may leave a descriptor; the synthetic
    # fixture owns it and closes it if still open, without retrying a close.
    for fd in parents + [x[1] for x in targets]:
        try:
            os.fstat(fd)
        except OSError:
            continue
        real_close(fd)


def assert_released(parents, targets, closed):
    assert len(parents) == len(targets) == 1
    assert sorted(closed) == sorted([("parent", parents[0]), ("target", targets[0][1])])
    for fd in [parents[0], targets[0][1]]:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_parent_close_failure_does_not_leak_or_read_second_pair_member(selected):
    root, parents, targets, closed, faults = selected
    faults["parent"] = OSError(PRIVATE)
    with pytest.raises(BriefReviewInputError) as error:
        read_review_pair("base.json", "edit.json", workspace_root=root)
    assert error.value.category == "path"
    assert PRIVATE not in str(error.value) and str(root) not in str(error.value)
    assert [name for name, _ in targets] == ["base.json"]
    assert_released(parents, targets, closed)


def test_payload_close_failure_also_releases_parent_once(selected):
    root, parents, targets, closed, faults = selected
    faults["target"] = OSError(PRIVATE)
    with pytest.raises(BriefReviewInputError) as error:
        read_review_json("base.json", workspace_root=root)
    assert error.value.category == "path" and PRIVATE not in str(error.value)
    assert_released(parents, targets, closed)


def test_primary_interruption_survives_both_cleanup_failures(selected, monkeypatch):
    root, parents, targets, closed, faults = selected
    faults.update(parent=OSError(PRIVATE), target=OSError(PRIVATE))
    interrupt = KeyboardInterrupt("fixture interruption")

    def read(_fd, _size):
        raise interrupt

    monkeypatch.setattr(os, "read", read)
    with pytest.raises(KeyboardInterrupt) as caught:
        read_review_json("base.json", workspace_root=root)
    assert caught.value is interrupt
    assert_released(parents, targets, closed)


def test_parent_close_interruption_leaves_no_open_payload(selected):
    root, parents, targets, closed, faults = selected
    interrupt = KeyboardInterrupt("fixture parent close interruption")
    faults["parent"] = interrupt
    with pytest.raises(KeyboardInterrupt) as caught:
        read_review_json("base.json", workspace_root=root)
    assert caught.value is interrupt
    assert_released(parents, targets, closed)
