"""Synthetic selected JSON rebind tests: no real project or provider involved."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pixelforge.brief_review_io import BriefReviewInputError, read_review_json, read_review_pair
from pixelforge.workspace import Workspace


class ReviewRebindTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "selected"
        self.folder.mkdir()
        self.target = self.folder / "draft.json"
        self.target.write_text('{"edited":"old"}', encoding="utf-8")

    def read(self):
        return read_review_json("selected/draft.json", workspace_root=self.root)

    def reject_race(self, mutation, descriptor_mode):
        original = os.read
        called = False

        def read_and_mutate(fd, size):
            nonlocal called
            data = original(fd, size)
            if data and not called:
                called = True
                try:
                    mutation()
                except PermissionError:
                    self.skipTest("filesystem forbids this synthetic rebind while open")
            return data

        with (
            patch.object(Workspace, "_supports_descriptor_paths", return_value=descriptor_mode),
            patch("os.read", side_effect=read_and_mutate),
            self.assertRaises(BriefReviewInputError) as cm,
        ):
            self.read()
        self.assertTrue(called, "the synthetic mutation must actually run")
        self.assertEqual(cm.exception.category, "path")
        self.assertNotIn(str(self.root), str(cm.exception))

    def replace_parent(self):
        self.folder.rename(self.root / "detached")
        self.folder.mkdir()
        self.target.write_text('{"edited":"new"}', encoding="utf-8")

    def replace_file(self):
        replacement = self.folder / "replacement.json"
        replacement.write_text('{"edited":"new"}', encoding="utf-8")
        self.target.rename(self.folder / "detached-draft.json")
        replacement.replace(self.target)

    def rewrite_file(self):
        self.target.write_text('{"edited":"changed-size"}', encoding="utf-8")

    @unittest.skipUnless(Workspace._supports_descriptor_paths(), "descriptor platform unavailable")
    def test_descriptor_parent_rebind(self):
        self.reject_race(self.replace_parent, True)

    def test_portable_parent_rebind(self):
        self.reject_race(self.replace_parent, False)

    @unittest.skipUnless(Workspace._supports_descriptor_paths(), "descriptor platform unavailable")
    def test_descriptor_target_rebind(self):
        self.reject_race(self.replace_file, True)

    def test_portable_target_rebind(self):
        self.reject_race(self.replace_file, False)

    def test_in_place_change(self):
        self.reject_race(self.rewrite_file, False)

    def test_change_after_parse_before_return(self):
        import pixelforge.brief_review_io as io

        original = io._validate_unicode

        def parse_then_rebind(value):
            original(value)
            self.replace_file()

        with (
            patch.object(io, "_validate_unicode", side_effect=parse_then_rebind),
            self.assertRaises(BriefReviewInputError) as cm,
        ):
            self.read()
        self.assertEqual(cm.exception.category, "path")

    @unittest.skipUnless(Workspace._supports_descriptor_paths(), "descriptor platform unavailable")
    def test_parent_replaced_between_lookup_and_open(self):
        original = Workspace._open_parent_directory
        called = False

        def rebind_then_open(workspace, relative_path, create):
            nonlocal called
            called = True
            self.replace_parent()
            return original(workspace, relative_path, create=create)

        with (
            patch.object(Workspace, "_open_parent_directory", rebind_then_open),
            self.assertRaises(BriefReviewInputError) as cm,
        ):
            self.read()
        self.assertTrue(called)
        self.assertEqual(cm.exception.category, "path")

    def _make_base(self):
        parent = self.root / "base"
        parent.mkdir()
        (parent / "draft.json").write_text('{"base":"old"}', encoding="utf-8")
        return parent

    def test_pair_rechecks_base_during_edited_read(self):
        base_parent = self._make_base()
        original = os.read
        called = False

        def read_and_rebind_base(fd, size):
            nonlocal called
            data = original(fd, size)
            if b'"edited"' in data and not called:
                called = True
                base_parent.rename(self.root / "detached-base")
                base_parent.mkdir()
                (base_parent / "draft.json").write_text('{"base":"new"}', encoding="utf-8")
            return data

        with (
            patch("os.read", side_effect=read_and_rebind_base),
            self.assertRaises(BriefReviewInputError) as cm,
        ):
            read_review_pair("base/draft.json", "selected/draft.json", workspace_root=self.root)
        self.assertTrue(called)
        self.assertEqual(cm.exception.category, "path")
        self.assertNotIn(str(self.root), str(cm.exception))

    def test_pair_unchanged(self):
        self._make_base()
        self.assertEqual(
            read_review_pair("base/draft.json", "selected/draft.json", workspace_root=self.root),
            ({"base": "old"}, {"edited": "old"}),
        )

    def test_existing_read(self):
        self.assertEqual(self.read(), {"edited": "old"})


if __name__ == "__main__":
    unittest.main()
