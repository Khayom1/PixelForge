"""Independent CLI user journey: explicitly selected offline drafts, not game tests."""

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr, ExitStack
from io import StringIO
from unittest.mock import patch

from pixelforge import cli


PROMPT = "Бозии хурди пикселӣ: тухмҳоро гиред. Се хато даврро тамом кунад.\n`literal`"
EDIT = "Бо пахши «Бозӣ» ҳисоб ва хатоҳо аз сифр сар шаванд."
PRIVATE = "A4_SYNTHETIC_PRIVATE_CANARY_39"


def _invoke(workspace, *args, stdin=None):
    # Exact console module entry; independent of installed console scripts.
    env = dict(os.environ)
    env.update({
        "PYTHONPATH": str(Path(cli.__file__).resolve().parents[1]),
        "PYTHONIOENCODING": "utf-8",
        "PIXELFORGE_BASE_URL": "not-a-valid-provider-url",
        "PIXELFORGE_MODEL": "",
        "PIXELFORGE_API_KEY": PRIVATE,
        "PIXELFORGE_TIMEOUT": "not-an-integer",
        "PIXELFORGE_MAX_STEPS": "not-an-integer",
    })
    return subprocess.run(
        [sys.executable, "-m", "pixelforge.cli", *args],
        cwd=workspace, env=env, input=stdin, capture_output=True,
        encoding="utf-8", timeout=15, check=False,
    )


def _digest(draft):
    canonical = json.dumps(draft, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _write(path, draft):
    path.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")


def _review(root, base="base.json", edited="edited.json"):
    return _invoke(root, "brief-review", "--workspace", str(root), "--base", base,
                   "--edited", edited, "--lang", "tg")


def _snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
            if p.is_file() and not p.is_symlink()}


def _draft_pair(tmp_path):
    root = tmp_path / ("workspace-" + PRIVATE)
    root.mkdir()
    generated = _invoke(
        root, "brief", "--stdin", "--format", "json", "--lang", "tg", "--kind", "new-game",
        "--controls", "both", "--genre", "puzzle", "--layout", "landscape",
        "--tile-size", "16", "--canvas-size", "320x180", "--palette-size", "16",
        "--asset-source", "original", stdin=PROMPT,
    )
    assert generated.returncode == 0, generated.stderr
    assert generated.stderr == ""
    base = json.loads(generated.stdout)
    assert base["request"] == PROMPT
    assert base["draft"] is True
    assert base["controls"] == "both"
    assert base["canvas_size"] == {"width": 320, "height": 180}
    edited = copy.deepcopy(base)
    edited["acceptance_checks"].append(EDIT)
    (root / "base.json").write_text(generated.stdout, encoding="utf-8")
    _write(root / "edited.json", edited)
    (root / "unselected-project.txt").write_text(PRIVATE, encoding="utf-8")
    return root, base, edited


def _assert_private_failure(root, result):
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip()
    for marker in (PRIVATE, str(root), PROMPT, EDIT):
        assert marker not in result.stderr
    assert "Traceback" not in result.stderr


class BriefReviewCliAcceptance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pf-a4-review-")
        self.addCleanup(temp.cleanup)
        self.tmp_path = Path(temp.name)
        self.draft_pair = _draft_pair(self.tmp_path)

    def test_actual_cli_review_of_explicit_tajik_edit_is_deterministic_and_read_only(self):
        root, base, edited = self.draft_pair
        before = _snapshot(root)
        first, second = _review(root), _review(root)
        assert first.returncode == second.returncode == 0, first.stderr
        assert first.stderr == second.stderr == ""
        assert first.stdout == second.stdout
        report = json.loads(first.stdout)
        assert {"schema_version", "language", "base_sha256", "edited_sha256",
                "changes", "status"} <= report.keys()
        assert report["language"] == "tg"
        assert report["base_sha256"] == _digest(base)
        assert report["edited_sha256"] == _digest(edited)
        assert report["base_sha256"] != report["edited_sha256"]
        assert report["changes"]
        assert report["status"]
        assert PRIVATE not in first.stdout
        assert _snapshot(root) == before


    def test_actual_cli_noop_semantically_same_despite_different_json_encoding(self):
        root, base, _ = self.draft_pair
        (root / "edited.json").write_text(
            json.dumps(base, sort_keys=True, ensure_ascii=False), encoding="utf-8"
        )
        before = _snapshot(root)
        result = _review(root)
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        assert report["base_sha256"] == report["edited_sha256"] == _digest(base)
        assert _snapshot(root) == before


    def _assert_stale_choice(self, field, value):
        root, _, edited = self.draft_pair
        edited[field] = value
        _write(root / "edited.json", edited)
        before = _snapshot(root)
        _assert_private_failure(root, _review(root))
        assert _snapshot(root) == before


    def test_actual_cli_duplicate_member_refused_before_review(self):
        root, _, edited = self.draft_pair
        encoded = json.dumps(edited, ensure_ascii=False)
        (root / "edited.json").write_text(
            '{"request":"' + PRIVATE + '",' + encoded[1:], encoding="utf-8"
        )
        before = _snapshot(root)
        _assert_private_failure(root, _review(root))
        assert _snapshot(root) == before


    def test_actual_cli_protected_selection_refused_without_path_or_content(self):
        root, _, edited = self.draft_pair
        _write(root / ".env", edited)
        before = _snapshot(root)
        _assert_private_failure(root, _review(root, edited=".env"))
        assert _snapshot(root) == before


    def test_actual_cli_symlink_selection_refused(self):
        root, _, edited = self.draft_pair
        external = self.tmp_path / (PRIVATE + ".json")
        _write(external, edited)
        alias = root / "alias.json"
        try:
            alias.symlink_to(external)
        except (OSError, NotImplementedError):
            self.skipTest("Local symlink fixture unavailable")
        before = _snapshot(root)
        external_before = external.read_bytes()
        _assert_private_failure(root, _review(root, edited="alias.json"))
        assert alias.is_symlink()
        assert external.read_bytes() == external_before
        assert _snapshot(root) == before


    def test_actual_cli_stale_controls(self):
        self._assert_stale_choice("controls", "keyboard")

    def test_actual_cli_stale_genre(self):
        self._assert_stale_choice("genre", "top-down")

    def test_actual_cli_stale_request(self):
        self._assert_stale_choice("request", PRIVATE)

    def test_actual_cli_stale_tile_size(self):
        self._assert_stale_choice("tile_size", 32)


    def test_callable_cli_never_admits_provider_or_settings(self):
        root, _, _ = self.draft_pair

        def deny(*args, **kwargs):
            raise AssertionError("offline review must not access settings, transports or process")

        before = _snapshot(root)
        out, err = StringIO(), StringIO()
        argv = ["pixelforge", "brief-review", "--workspace", str(root),
                "--base", "base.json", "--edited", "edited.json", "--lang", "tg"]
        with ExitStack() as stack:
            stack.enter_context(patch.object(cli.Settings, "from_env", deny))
            stack.enter_context(patch.object(cli, "OpenAICompatibleProvider", deny))
            for target in ("socket.socket", "socket.getaddrinfo",
                           "urllib.request.urlopen", "subprocess.Popen"):
                stack.enter_context(patch(target, deny))
            stack.enter_context(patch.object(sys, "argv", argv))
            stack.enter_context(redirect_stdout(out))
            stack.enter_context(redirect_stderr(err))
            cli.main()
        assert err.getvalue() == ""
        assert json.loads(out.getvalue())["language"] == "tg"
        assert _snapshot(root) == before


if __name__ == "__main__":
    unittest.main(verbosity=2)
