"""CLI freshness regressions using deterministic synthetic file-name rebindings."""

import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from pixelforge import cli
from pixelforge.brief import build_game_brief

PRIVATE = "SYNTHETIC_REBIND_CANARY_814"
EXPECTED_ERROR = (
    "PixelForge brief-review: selected draft inputs are invalid or unsafe; "
    "use the original generated JSON and an explicit prose-only edit.\n"
)


def _encode(draft):
    return json.dumps(draft, ensure_ascii=False).encode("utf-8")


class BriefReviewCliRebind(unittest.TestCase):
    def _case(self, *, parent_swap):
        temp = tempfile.TemporaryDirectory(prefix="pf-a4-cli-rebind-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        selected = root / ("selected-" + PRIVATE)
        selected.mkdir()
        path = selected / "edited.json"
        base = build_game_brief("Бозии хурди муаммо", language="tg")
        old = copy.deepcopy(base)
        old["acceptance_checks"].append("Old draft " + PRIVATE)
        new = copy.deepcopy(base)
        new["acceptance_checks"].append("New draft " + PRIVATE)
        base_path = root / "base.json"
        base_path.write_bytes(_encode(base))
        old_bytes = _encode(old)
        new_bytes = _encode(new)
        path.write_bytes(old_bytes)
        original_stat = path.stat()
        original_identity = original_stat.st_dev, original_stat.st_ino
        moved = root / "previous"
        old_path = moved / "edited.json" if parent_swap else moved
        replacement = root / "replacement"
        if parent_swap:
            replacement.mkdir()
            (replacement / "edited.json").write_bytes(new_bytes)
        else:
            replacement.write_bytes(new_bytes)
        injected = []
        original_read = os.read

        def rebind_after_first_nonempty_chunk(fd, size):
            # Identify the actually opened selected file, not a guessed read count.
            meta = os.fstat(fd)
            chunk = original_read(fd, size)
            if chunk and (meta.st_dev, meta.st_ino) == original_identity and not injected:
                if parent_swap:
                    selected.rename(moved)
                    replacement.rename(selected)
                else:
                    path.rename(moved)
                    replacement.rename(path)
                injected.append(True)
            return chunk

        def deny(*args, **kwargs):
            raise AssertionError("offline CLI attempted provider or process")

        argv = [
            "pixelforge", "brief-review", "--workspace", str(root),
            "--base", "base.json", "--edited", str(path.relative_to(root).as_posix()),
            "--lang", "tg",
        ]
        out, err = io.StringIO(), io.StringIO()
        with (
            patch.object(sys, "argv", argv),
            patch.object(os, "read", rebind_after_first_nonempty_chunk),
            patch.object(cli.Settings, "from_env", deny),
            patch.object(cli, "OpenAICompatibleProvider", deny),
            patch("urllib.request.urlopen", deny),
            patch("socket.socket", deny),
            patch("subprocess.Popen", deny),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            try:
                cli.main()
            except SystemExit as exc:
                code = exc.code
            else:
                code = 0

        # The injection is part of the fixture, not a mutation by the CLI.
        self.assertEqual(injected, [True], "race must occur on the actual selected read")
        self.assertEqual(path.read_bytes(), new_bytes)
        self.assertEqual(old_path.read_bytes(), old_bytes)
        self.assertEqual(base_path.read_bytes(), _encode(base))
        self.assertNotIn(PRIVATE, err.getvalue())
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), EXPECTED_ERROR)

    @unittest.skipUnless(os.name == "posix", "POSIX open-file rename fixture")
    def test_rebound_parent_during_selected_read_refused(self):
        self._case(parent_swap=True)

    @unittest.skipUnless(os.name == "posix", "POSIX open-file rename fixture")
    def test_replaced_leaf_during_selected_read_refused(self):
        self._case(parent_swap=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
