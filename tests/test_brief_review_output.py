"""Bounded review report output failure must not leak selected content."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pixelforge import cli
from pixelforge.brief import build_game_brief


class ShortWriter(io.StringIO):
    def write(self, text):
        return max(0, len(text) - 1)


class FlushFailure(io.StringIO):
    def flush(self):
        raise OSError("synthetic private sink detail")


class BriefReviewOutputTests(unittest.TestCase):
    def test_output_failure_is_fixed_and_nonzero(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            draft = json.dumps(build_game_brief("PRIVATE_REVIEW_PROMPT"))
            for filename in ("base.json", "edited.json"):
                (root / filename).write_text(draft, encoding="utf-8")
            argv = ["pixelforge", "brief-review", "--workspace", str(root),
                    "--base", "base.json", "--edited", "edited.json", "--lang", "en"]
            for sink in (ShortWriter(), FlushFailure()):
                with self.subTest(sink=type(sink).__name__):
                    err = io.StringIO()
                    with patch.object(sys, "argv", argv), patch.object(sys, "stdout", sink), \
                            patch.object(sys, "stderr", err):
                        with self.assertRaises(cli._IncompleteOutput) as exc:
                            cli.main()
                    self.assertEqual(exc.exception.code, 2)
                    self.assertIn("could not write the complete JSON report", err.getvalue())
                    self.assertNotIn("PRIVATE_REVIEW_PROMPT", err.getvalue())
                    self.assertNotIn("synthetic private sink detail", err.getvalue())
                    self.assertNotIn(str(root), err.getvalue())
                    self.assertEqual((root / "base.json").read_text(), draft)
                    self.assertEqual((root / "edited.json").read_text(), draft)


if __name__ == "__main__":
    unittest.main()
