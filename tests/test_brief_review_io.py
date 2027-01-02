import json
import os
import tempfile
import unittest
from pathlib import Path

from pixelforge.brief_review_io import (
    BriefReviewInputError,
    MAX_REVIEW_JSON_BYTES,
    read_review_json,
)


class ReviewInputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, data, name="draft.json"):
        (self.root / name).write_bytes(data)
        return name

    def reject(self, name, category=None, root=None):
        with self.assertRaises(BriefReviewInputError) as cm:
            read_review_json(name, workspace_root=self.root if root is None else root)
        self.assertNotIn(str(self.root), str(cm.exception))
        self.assertNotIn("secret-SENTINEL", str(cm.exception))
        if category:
            self.assertEqual(cm.exception.category, category)

    def test_unicode_object_and_exact_size(self):
        value = {"request": "Тоҷикӣ 中文 😊", "review": {"approved": False}}
        name = self.put(json.dumps(value, ensure_ascii=False).encode())
        self.assertEqual(read_review_json(name, workspace_root=self.root), value)
        exact = b'{"x":"' + b'a' * (MAX_REVIEW_JSON_BYTES - 8) + b'"}'
        self.assertEqual(len(exact), MAX_REVIEW_JSON_BYTES)
        self.put(exact)
        self.assertEqual(len(read_review_json(name, workspace_root=self.root)["x"]), len(exact)-8)
        self.put(exact + b' ')
        self.reject(name, "path")

    def test_reject_non_json_and_non_objects(self):
        cases = [b'\xef\xbb\xbf{}', b'[]', b'null', b'42', b'"text"', b'{',
                 b'{"x": NaN}', b'{"x": Infinity}', b'{"x": -Infinity}', b'{"x": 1e999}',
                 b'{"x":0,"x":1}', b'{"x":{"secret-SENTINEL":0,"secret-SENTINEL":1}}',
                 b'{"x":"\\ud800"}', b'{"\\udfff":"x"}', b'{"x":0} trailing',
                 b'['*1200 + b']'*1200, b'{"x":' + b'9'*5000 + b'}']
        for data in cases:
            with self.subTest(data=data[:30]):
                self.reject(self.put(data), "json")
        self.reject(self.put(b'\xff'), "path")

    def test_path_boundaries(self):
        self.put(b'{}')
        for name in ("", "../secret-SENTINEL.json", str(self.root / "draft.json"),
                     "a/../draft.json", "a\\draft.json", "C:secret-SENTINEL.json", "\0", ".", "missing.json"):
            with self.subTest(name=name):
                self.reject(name, "path")
        for name in (".env", ".env.local", "id_rsa", "secret.pem", ".git", ".pixelforge-write-x"):
            self.reject(self.put(b'{}', name), "path")
        self.assertFalse((self.root / "missing.json").exists())
        (self.root / "directory").mkdir()
        self.reject("directory", "path")
        self.reject("draft.json", "path", self.root / "not-created")
        self.assertFalse((self.root / "not-created").exists())

    @unittest.skipUnless(hasattr(os, "symlink"), "symlink unavailable")
    def test_links(self):
        self.put(b'{}')
        try:
            (self.root / "alias.json").symlink_to(self.root / "draft.json")
            (self.root / "alias-dir").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("symlink privilege unavailable")
        self.reject("alias.json", "path")
        self.reject("alias-dir/draft.json", "path")
        self.reject("draft.json", "path", self.root / "alias-dir")
        (self.root / "nested").mkdir()
        (self.root / "nested/draft.json").write_bytes(b'{}')
        self.reject("draft.json", "path", self.root / "alias-dir/nested")
        os.link(self.root / "draft.json", self.root / "hard.json")
        self.reject("hard.json", "path")
        self.reject("draft.json", "path")

    def test_protected_designated_root(self):
        protected = self.root / ".git"
        protected.mkdir()
        (protected / "draft.json").write_bytes(b'{}')
        self.reject("draft.json", "path", protected)


if __name__ == '__main__':
    unittest.main()
