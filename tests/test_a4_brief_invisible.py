"""Regression coverage for the brief-only invisible request boundary."""

import contextlib
import io
import json
import unittest
from unittest.mock import patch

from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.cli import console_main
from pixelforge.runtime import validate_user_prompt


class BriefInvisibleRequestTests(unittest.TestCase):
    invisible = (
        "\u200b",
        "\u2060",
        "\u200d",
        "\u200c",
        "\ufeff",
        "\u202a\u202c",
        " \u00a0\u200b\u2060\t\u200d\n",
    )
    meaningful = (
        "Бозии хурди муаммо",
        "می\u200cروم",
        "👩\u200d💻 game",
        " \u200bA\u2060 ",
        "!",
    )

    @staticmethod
    def call_brief(*args, stdin=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch("sys.argv", ["pixelforge", "brief", *args]),
            patch("sys.stdin", io.TextIOWrapper(io.BytesIO(stdin or b""), encoding="utf-8")),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            try:
                console_main()
            except SystemExit as exc:
                status = exc.code or 0
            else:
                status = 0
        return status, stdout.getvalue(), stderr.getvalue()

    def test_build_rejects_format_only_and_existing_blank_inputs(self):
        for prompt in (*self.invisible, "", " \t\n\u00a0"):
            with (
                self.subTest(prompt=repr(prompt)),
                self.assertRaisesRegex(ValueError, "Prompt cannot be empty"),
            ):
                build_game_brief(prompt)

    def test_edited_markdown_draft_rejects_format_only_requests(self):
        draft = build_game_brief("Make a game")
        for prompt in self.invisible:
            with (
                self.subTest(prompt=repr(prompt)),
                self.assertRaisesRegex(ValueError, "Prompt cannot be empty"),
            ):
                format_brief_markdown({**draft, "request": prompt})

    def test_meaningful_requests_are_not_normalized(self):
        for prompt in self.meaningful:
            with self.subTest(prompt=repr(prompt)):
                draft = build_game_brief(prompt)
                self.assertEqual(draft["request"], prompt)
                self.assertEqual(draft["kind"], "feature")
                self.assertEqual(draft["controls"], "both")
                self.assertIn(prompt, format_brief_markdown(draft))
                self.assertIn(prompt, format_brief_markdown({
                    **build_game_brief("initial draft"), "request": prompt,
                }))

    def test_real_cli_inline_json_and_markdown(self):
        for prompt in (*self.invisible, *self.meaningful):
            for fmt in ("json", "markdown"):
                with self.subTest(prompt=repr(prompt), fmt=fmt):
                    code, output, error = self.call_brief("--prompt", prompt, "--format", fmt)
                    if prompt in self.invisible:
                        self.assertEqual(code, 2)
                        self.assertEqual(output, "")
                        self.assertIn("Prompt cannot be empty", error)
                    else:
                        self.assertEqual(code, 0)
                        self.assertEqual(error, "")
                        if fmt == "json":
                            self.assertEqual(json.loads(output)["request"], prompt)
                        else:
                            self.assertIn(prompt, output)

    def test_real_cli_stdin_rejects_format_only_and_preserves_joiners(self):
        for prompt in ("\u200b\u2060", "\ufeff\u200d", "می\u200cروم", "👩\u200d💻"):
            with self.subTest(prompt=repr(prompt)):
                code, output, error = self.call_brief("--stdin", stdin=prompt.encode("utf-8"))
                if prompt in ("\u200b\u2060", "\ufeff\u200d"):
                    self.assertEqual(code, 2)
                    self.assertEqual(output, "")
                    self.assertIn("Prompt cannot be empty", error)
                else:
                    self.assertEqual(code, 0)
                    self.assertEqual(error, "")
                    self.assertEqual(json.loads(output)["request"], prompt)

    def test_shared_validator_and_existing_error_priority_unchanged(self):
        for prompt in self.invisible:
            validate_user_prompt(prompt)
        for prompt, error in (
            ("\u200b\0", "NUL characters"),
            ("\u200b\ud800", "not valid UTF-8"),
            ("\u200b" * 21846, "exceeds the 64 KiB limit"),
        ):
            with self.subTest(prompt=repr(prompt[:4])), self.assertRaisesRegex(ValueError, error):
                build_game_brief(prompt)
