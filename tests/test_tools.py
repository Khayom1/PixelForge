import json
import os
from pathlib import Path

import pytest

from pixelforge.tools import build_registry
from pixelforge.workspace import Workspace, WorkspaceError


def test_phaser_scaffold(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game", json.dumps({"name": "Star Runner", "directory": "star-runner"})
    )
    assert result["ok"]
    assert "star-runner/src/main.js" in result["result"]["files"]
    assert "Phaser.Game" in (tmp_path / "star-runner/src/main.js").read_text()


def test_rejects_bad_project_directory(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game", json.dumps({"name": "Unsafe", "directory": "../escape"})
    )
    assert not result["ok"]


def test_unknown_tool_is_denied(tmp_path) -> None:
    assert build_registry(Workspace(tmp_path)).execute("shell", "{}")["ok"] is False


def test_write_text_file_accepts_empty_content(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute(
        "write_text_file", json.dumps({"path": "empty.txt", "content": ""})
    )
    assert result["ok"]
    target = tmp_path / "empty.txt"
    assert target.is_file()
    assert target.read_text(encoding="utf-8") == ""


def test_write_text_file_rejects_non_text_content(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute(
        "write_text_file", json.dumps({"path": "invalid.txt", "content": 42})
    )
    assert not result["ok"]
    assert "must be text" in result["error"]
    assert not (tmp_path / "invalid.txt").exists()


def test_game_title_is_html_escaped(tmp_path) -> None:
    malicious_title = '<img src=x onerror=alert(1)>'
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game",
        json.dumps({"name": malicious_title, "directory": "safe-game"}),
    )
    assert result["ok"]
    generated = (tmp_path / "safe-game/index.html").read_text()
    assert "&lt;img" in generated
    assert "<img" not in generated


def test_scaffold_package_manifest_is_valid_json(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game",
        json.dumps({"name": "Manifest Test", "directory": "manifest-test"}),
    )
    assert result["ok"]
    manifest = json.loads((tmp_path / "manifest-test/package.json").read_text())
    assert manifest["dependencies"]["phaser"].startswith("^3.")


def test_scaffold_refuses_to_overwrite_existing_project(tmp_path) -> None:
    existing = tmp_path / "star-runner"
    existing.mkdir()
    sentinel = existing / "package.json"
    sentinel.write_text('{"private": true, "keep": true}', encoding="utf-8")

    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game",
        json.dumps({"name": "Star Runner", "directory": "star-runner"}),
    )

    assert not result["ok"]
    assert "already exists" in result["error"]
    assert json.loads(sentinel.read_text(encoding="utf-8"))["keep"] is True
    assert not (existing / "src").exists()


def test_scaffold_rolls_back_partial_generation(tmp_path, monkeypatch) -> None:
    original_write = Workspace.write_text

    def fail_on_entrypoint(self, relative_path, content, max_bytes=256_000):
        if Path(relative_path).name == "main.js":
            raise WorkspaceError("simulated write failure")
        return original_write(self, relative_path, content, max_bytes)

    monkeypatch.setattr(Workspace, "write_text", fail_on_entrypoint)
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game",
        json.dumps({"name": "Incomplete", "directory": "incomplete-game"}),
    )

    assert not result["ok"]
    assert "simulated write failure" in result["error"]
    assert not (tmp_path / "incomplete-game").exists()

def test_phaser_scaffold_uses_requested_title_as_a_readable_heading(tmp_path) -> None:
    title = 'Ситораи "Нав" & Friends'
    result = build_registry(Workspace(tmp_path)).execute(
        "create_phaser_game",
        json.dumps({"name": title, "directory": "nova-rocket"}),
    )
    assert result["ok"]
    page = (tmp_path / "nova-rocket/index.html").read_text(encoding="utf-8")
    escaped_title = "Ситораи &quot;Нав&quot; &amp; Friends"
    assert f'<h1 id="game-title" dir="auto">{escaped_title}</h1>' in page
    assert f"<title>{escaped_title}</title>" in page
    js = (tmp_path / "nova-rocket/src/main.js").read_text(encoding="utf-8")
    assert "this.add.text(" not in js


def test_verify_project_reports_missing_lockfile_but_valid_core(tmp_path) -> None:
    (tmp_path / "package.json").write_text(json.dumps({
        "name": "demo", "scripts": {"build": "vite build"},
        "dependencies": {"phaser": "^3.90.0"},
    }), encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.js").write_text("console.log('ok');", encoding="utf-8")
    result = build_registry(Workspace(tmp_path)).execute("verify_project", "{}")
    assert result["ok"]
    assert result["result"]["project_type"] == "phaser"
    assert any(item["name"] == "lockfile" and not item["ok"] for item in result["result"]["checks"])


def test_verify_project_rejects_missing_manifest(tmp_path) -> None:
    result = build_registry(Workspace(tmp_path)).execute("verify_project", "{}")
    assert result["ok"]
    assert result["result"]["ok"] is False
    assert result["result"]["checks"][0]["name"] == "package_json"


def test_scaffold_cancellation_preserves_existing_files_and_can_retry(tmp_path, monkeypatch):
    previous = tmp_path / "existing-project" / "notes.txt"
    previous.parent.mkdir()
    previous.write_bytes(b"keep previous project")
    unrelated = tmp_path / "notes.txt"
    unrelated.write_bytes(b"keep unrelated file")
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    target = tmp_path / "cancelled-game"
    registry = build_registry(Workspace(tmp_path))
    args = json.dumps({"name": "Village", "directory": target.name})
    original_fsync = os.fsync
    cancelled = KeyboardInterrupt("cancelled by user")
    calls = 0

    def interrupt_second_write(fd):
        nonlocal calls
        calls += 1
        if calls == 2:
            assert (target / "package.json").is_file()
            raise cancelled
        original_fsync(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", interrupt_second_write)
        with pytest.raises(KeyboardInterrupt) as exc:
            registry.execute("create_phaser_game", args)
    assert exc.value is cancelled
    assert calls == 2
    assert not target.exists()
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == before
    assert previous.read_bytes() == b"keep previous project"
    assert unrelated.read_bytes() == b"keep unrelated file"

    result = registry.execute("create_phaser_game", args)
    assert result["ok"]
    assert len(result["result"]["files"]) == 5
    assert all((tmp_path / name).is_file() for name in result["result"]["files"])
    assert not list(target.rglob(".pixelforge-write-*"))
