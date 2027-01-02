"""Exact draft comparison regressions (offline synthetic data)."""
import copy
import hashlib
import json
import unittest

from pixelforge.brief import build_game_brief
from pixelforge.brief_i18n import BRIEF_LANGUAGES
from pixelforge.brief_review import review_briefs


def digest(draft):
    data = json.dumps(draft, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class BriefReviewTests(unittest.TestCase):
    def test_generated_base_all_locales_and_defaults(self):
        for language in BRIEF_LANGUAGES:
            for kind, controls in ((None,None), ("feature",None), (None,"both"), ("feature","both"), ("fix","keyboard")):
                with self.subTest(language=language, kind=kind, controls=controls):
                    base = build_game_brief("Боғ / Garden / 日本", language=language, kind=kind, controls=controls,
                                            tile_size=16, canvas_size="321x181", layout="portrait")
                    out = review_briefs(base, copy.deepcopy(base), language)
                    self.assertEqual(out["base_sha256"], digest(base))
                    self.assertEqual(out["base_sha256"], out["edited_sha256"])
                    self.assertEqual(out["changes"], [])
                    self.assertFalse(out["changed"])

    def test_diff_exact_and_input_immutable(self):
        base = build_game_brief("Garden")
        edited = copy.deepcopy(base)
        edited["design_steps"][0]["decide"] = "![remote](https://invalid.example/)\n<iframe>\u202e"
        edited["acceptance_checks"][0] = "Use exact wording Боғ"
        edited["defaults"][0] = "Clarified assumption"
        edited["note"] = "Draft note"
        edited["acceptance_checks"].append("Added check")
        edited["defaults"].append("Added assumption")
        original = copy.deepcopy((base, edited))
        out = review_briefs(base, edited, "en")
        self.assertTrue(out["changed"])
        self.assertEqual((base, edited), original)
        self.assertEqual(out["base_sha256"], digest(base))
        self.assertEqual(out["edited_sha256"], digest(edited))
        self.assertEqual([r["path"] for r in out["changes"]], [
            "/design_steps/0/decide",
            "/acceptance_checks/0",
            f"/acceptance_checks/{len(base['acceptance_checks'])}",
            "/defaults/0",
            f"/defaults/{len(base['defaults'])}",
            "/note"
        ])
        self.assertEqual(out["schema_version"], 1)
        self.assertEqual(out["status"], "reviewed-draft")
        self.assertEqual(out["changes"][2]["before"], None)
        self.assertEqual(out["changes"][2]["after"], "Added check")
        self.assertEqual(out["changes"][4]["before"], None)
        self.assertEqual(out["changes"][4]["after"], "Added assumption")
        self.assertEqual(json.loads(json.dumps(out, ensure_ascii=True)), out)
        self.assertEqual(out["changes"][0]["after"], edited["design_steps"][0]["decide"])
        for change in out["changes"]:
            self.assertNotEqual(change["before"], change["after"])

    def test_reject_structural_changes(self):
        for field,value in [
            ("request","Other private prompt"), ("tile_size",32), ("controls","touch"), ("kind","fix"),
            ("layout","portrait"), ("draft",1), ("palette_size",True), ("unknown","private marker"),
            ("canvas_size",{"width":20,"height":30,"hidden":"private marker"}),
        ]:
            with self.subTest(field=field):
                base = build_game_brief("Garden", tile_size=16)
                edited = copy.deepcopy(base)
                edited[field] = value
                with self.assertRaises(ValueError) as error:
                    review_briefs(base, edited, "en")
                self.assertNotIn("private", str(error.exception))

    def test_reject_invalid_nested_or_prose(self):
        for i, transform in enumerate([
            lambda x: x["design_steps"].reverse(),
            lambda x: x["design_steps"].pop(),
            lambda x: x["design_steps"][0].update({"hidden":"private marker"}),
            lambda x: x["acceptance_checks"].pop(),
            lambda x: x["defaults"].clear(),
            lambda x: x["acceptance_checks"].extend(["check"] * 128),
            lambda x: x["defaults"].extend(["assumption"] * 128),
            lambda x: x["acceptance_checks"].append(" "),
            lambda x: x["defaults"].append(" "),
            lambda x: x["design_steps"][0].update({"decide":" "}),
            lambda x: x.update(note="private\ud800"),
            lambda x: x.update(note="private\x00"),
            lambda x: x.update(note="x"*300000),
        ]):
            with self.subTest(i=i):
                base = build_game_brief("Garden")
                edited = copy.deepcopy(base)
                transform(edited)
                with self.assertRaises(ValueError) as error:
                    review_briefs(base, edited, "en")
                self.assertNotIn("private", str(error.exception))

    def test_checklist_exact_bound(self):
        base = build_game_brief("Garden")
        edited = copy.deepcopy(base)
        for key in ("defaults", "acceptance_checks"):
            edited[key].extend(["Explicit addition"] * (128-len(base[key])))
        out = review_briefs(base, edited, "en")
        self.assertEqual(len(out["changes"]), 256-len(base["defaults"])-len(base["acceptance_checks"]))
        self.assertTrue(all(change["before"] is None for change in out["changes"]))

    def test_noncanonical_base_and_wrong_locale(self):
        base = build_game_brief("Garden")
        edited = copy.deepcopy(base)
        edited["note"] = "Previously altered base"
        with self.assertRaisesRegex(ValueError, "not an exact generated brief"):
            review_briefs(edited, edited, "en")
        with self.assertRaisesRegex(ValueError, "not an exact generated brief"):
            review_briefs(base, base, "tg")

    def test_key_order_independence(self):
        base = build_game_brief("Garden", canvas_size="10x20")
        edited = dict(reversed(list(base.items())))
        edited["canvas_size"] = dict(reversed(list(base["canvas_size"].items())))
        out = review_briefs(base, edited, "en")
        self.assertFalse(out["changed"])
        self.assertEqual(out["base_sha256"], out["edited_sha256"])

    def test_choices_same_but_generated_prose_tampered(self):
        base = build_game_brief("Garden", tile_size=16)
        base["design_steps"][-1]["decide"] = "Forged"
        with self.assertRaisesRegex(ValueError, "not an exact generated brief"):
            review_briefs(base, base, "en")


if __name__ == "__main__":
    unittest.main()
