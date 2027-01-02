"""Synthetic bounded package-manifest integrity tests; never run a project/model."""
from __future__ import annotations

import json
import os
import sys

import pytest

from pixelforge.cli import main
from pixelforge.verify import (
    MAX_MANIFEST_BYTES,
    MAX_MANIFEST_DEPTH,
    MAX_MANIFEST_NUMBER_CHARS,
    MAX_MANIFEST_STRUCTURE_TOKENS,
    verify_project,
)
from pixelforge.workspace import Workspace

PRIVATE = "synthetic-private-manifest-fixture-04a9"
BASE = b'{"name":"local-demo","scripts":{"build":"synthetic-never-run"}}'


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "chosen-project"
    root.mkdir()
    (root / "src").mkdir()
    (root / "src/main.js").write_text("export {};", encoding="utf-8")
    manifest = root / "package.json"
    manifest.write_bytes(BASE)
    return root, manifest


def rejected(root, name, detail):
    result = verify_project(root)
    assert not result.ok
    assert result.project_type == "javascript"
    assert result.checks == ({"name": name, "ok": False, "detail": detail},)
    assert PRIVATE not in json.dumps(result.as_dict())
    return result


@pytest.mark.parametrize(
    "content,detail",
    [
        (
            b'{"name":"' + PRIVATE.encode() + b'","name":"safe","scripts":{"build":"vite build"}}',
            "package.json contains duplicate JSON member names.",
        ),
        (
            b'{"name":"safe","scripts":{"build":"' + PRIVATE.encode()
            + b'","\\u0062uild":"vite build"}}',
            "package.json contains duplicate JSON member names.",
        ),
        (
            BASE[:-1] + b',"data":{"x":1,"x":2}}',
            "package.json contains duplicate JSON member names.",
        ),
        (
            BASE[:-1] + b',"tuning":1e9999}',
            "package.json contains a number outside the finite verification range.",
        ),
        (
            BASE[:-1] + b',"tuning":' + b"1" * (MAX_MANIFEST_NUMBER_CHARS + 1) + b"}",
            "package.json exceeds the bounded verification complexity limit.",
        ),
        (
            BASE[:-1] + b',"tuning":' + b"1" * 5000 + b"}",
            "package.json exceeds the bounded verification complexity limit.",
        ),
        (
            BASE[:-1] + b',"tuning":' + b"[" * MAX_MANIFEST_DEPTH + b"0"
            + b"]" * MAX_MANIFEST_DEPTH + b"}",
            "package.json exceeds the bounded verification complexity limit.",
        ),
        (
            BASE[:-1] + b',"tuning":[' + b"0," * MAX_MANIFEST_STRUCTURE_TOKENS + b"0]}",
            "package.json exceeds the bounded verification complexity limit.",
        ),
        (
            BASE[:-1] + b',"ignored":"\\ud800"}',
            "package.json contains an invalid Unicode string.",
        ),
        (
            BASE[:-1] + b',"\\udfff":"ignored"}',
            "package.json contains an invalid Unicode string.",
        ),
    ],
)
def test_manifest_profile_returns_fixed_failure_and_no_mutation(project, content, detail):
    root, manifest = project
    manifest.write_bytes(content)
    rejected(root, "package_json", detail)
    assert manifest.read_bytes() == content


def test_valid_manifest_boundary_bom_unicode_and_quoted_punctuation(project):
    root, manifest = project
    # Exactly 64 nested containers including the root object. Long
    # punctuation inside a quoted string is not structural JSON evidence.
    nested = b"[" * (MAX_MANIFEST_DEPTH - 1) + b"0" + b"]" * (MAX_MANIFEST_DEPTH - 1)
    content = (
        b'\xef\xbb\xbf' + BASE[:-1] + b',"number":'
        + b"1" * MAX_MANIFEST_NUMBER_CHARS
        + b',"text":"' + (b"[]{}:," * 9000)
        + b' \\ud83c\\udf1f","nested":' + nested + b"}"
    )
    content += b" " * (MAX_MANIFEST_BYTES - len(content))
    assert len(content) == MAX_MANIFEST_BYTES
    manifest.write_bytes(content)
    assert verify_project(root).ok
    assert manifest.read_bytes() == content


def test_manifest_growth_after_preflight_cannot_bypass_actual_read_cap(project, monkeypatch):
    root, manifest = project
    real_read = os.read
    target = manifest.stat()
    grown = False
    bytes_read = 0

    def read(descriptor, count):
        nonlocal grown, bytes_read
        info = os.fstat(descriptor)
        if os.path.samestat(target, info):
            if not grown:
                grown = True
                with manifest.open("ab") as file:
                    file.write(b" " * (MAX_MANIFEST_BYTES + 1))
            block = real_read(descriptor, count)
            bytes_read += len(block)
            return block
        return real_read(descriptor, count)

    monkeypatch.setattr(os, "read", read)
    rejected(root, "package_json_size", "package.json exceeds the safety limit.")
    assert grown
    assert bytes_read <= MAX_MANIFEST_BYTES + 1
    assert manifest.stat().st_size > MAX_MANIFEST_BYTES


def test_manifest_observed_in_place_rewrite_after_read_fails_closed(project, monkeypatch):
    root, manifest = project
    original = Workspace.read_text

    def read(workspace, relative_path, *args, **kwargs):
        text = original(workspace, relative_path, *args, **kwargs)
        if workspace.root == root and relative_path == "package.json":
            # Same inode/file size; ctime/mtime observation is still checked.
            manifest.write_bytes(BASE.replace(b"local-demo", b"other-demo"))
            os.utime(manifest, ns=(1, 1))
        return text

    monkeypatch.setattr(Workspace, "read_text", read)
    rejected(root, "package_json", "package.json changed during verification.")


def test_outside_symlink_and_hardlink_manifest_never_open_for_read(project, monkeypatch):
    root, manifest = project
    outside = root.parent / "synthetic-other.json"
    outside.write_bytes(BASE)
    for kind in ("symlink", "hardlink"):
        manifest.unlink()
        try:
            if kind == "symlink":
                manifest.symlink_to(outside)
            else:
                os.link(outside, manifest)
        except (OSError, NotImplementedError):
            pytest.skip(f"local fixture cannot create {kind}")
        with monkeypatch.context() as scoped:
            scoped.setattr(Workspace, "read_text", lambda *a, **k: pytest.fail("read linked manifest"))
            rejected(root, "package_json", "package.json must be a regular local file, not a link.")
        assert outside.read_bytes() == BASE


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFO fixture unavailable")
def test_fifo_manifest_is_not_opened(project, monkeypatch):
    root, manifest = project
    manifest.unlink()
    os.mkfifo(manifest)
    monkeypatch.setattr(Workspace, "read_text", lambda *a, **k: pytest.fail("read FIFO manifest"))
    rejected(root, "package_json", "package.json must be a regular local file, not a link.")


def test_actual_cli_manifest_failure_remains_structured_no_provider_or_raw_data(
    project, monkeypatch, capsys,
):
    root, manifest = project
    manifest.write_bytes(BASE[:-1] + b',"private":"' + PRIVATE.encode()
                         + b'","private":"synthetic"}')
    monkeypatch.setattr(sys, "argv", ["pixelforge", "verify", "--workspace", str(root)])
    with pytest.raises(SystemExit) as error:
        main()
    captured = capsys.readouterr()
    assert error.value.code == 2
    assert captured.err == ""
    assert json.loads(captured.out)["checks"] == [{
        "name": "package_json", "ok": False,
        "detail": "package.json contains duplicate JSON member names.",
    }]
    assert PRIVATE not in captured.out
