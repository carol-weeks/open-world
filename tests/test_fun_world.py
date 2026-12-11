#!/usr/bin/env python3
"""Tests for the 2.14.0 update (fun_world.py): license tests, library, marina, arcade, stores."""
import json
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import fun_world as fw  # noqa: E402


class FunWorldTests(unittest.TestCase):
    def test_license_tests_are_six_questions_four_to_pass(self):
        for kind, t in fw.LICENSE_TESTS.items():
            self.assertGreaterEqual(len(t["questions"]), 6, kind)
            qs = fw.license_test(kind, random.Random(3))
            self.assertEqual(len(qs), 6)
            right = [q["answer"] for q in qs]
            self.assertTrue(fw.grade_test(qs, right[:4] + [(a + 1) % 4 for a in right[4:]])[1])
            self.assertFalse(fw.grade_test(qs, right[:3] + [(a + 1) % 4 for a in right[3:]])[1])
            for q in qs:
                self.assertEqual(len(set(q["options"])), 4, q["q"])
        d = {"school": {"cdl": False}}
        fw.grant_license(d, "cdl")
        fw.grant_license(d, "drivers")
        self.assertTrue(fw.has_license(d, "cdl") and fw.has_license(d, "drivers") and d["school"]["written"])

    def test_library_shelf_search_and_chapters(self):
        self.assertGreaterEqual(len(fw.SHELF), 30)
        self.assertEqual(len({b["id"] for b in fw.SHELF}), len(fw.SHELF))
        self.assertIn("librivoxaudio", fw.search_url("sherlock"))
        books = fw.parse_search({"response": {"docs": [{"identifier": "x", "title": "T", "creator": ["A", "B"]}]}})
        self.assertEqual(books, [{"id": "x", "title": "T", "author": "A", "genre": "search"}])
        meta = {"metadata": {"identifier": "book1"}, "files": [
            {"name": "b_02.mp3", "format": "VBR MP3", "title": "Two", "track": "2/2", "length": "61.5"},
            {"name": "b_01.mp3", "format": "VBR MP3", "title": "One", "track": "1/2", "length": "120"},
            {"name": "b_01_64kb.mp3", "format": "64Kbps MP3", "title": "One", "length": "02:00"}]}
        ch = fw.chapters(meta)
        self.assertEqual([c["title"] for c in ch], ["One", "Two"])
        self.assertEqual(ch[0]["url"], "https://archive.org/download/book1/b_01.mp3")
        self.assertEqual(ch[0]["seconds"], 120)
        lib = fw.new_library()
        fw.bookmark(lib, fw.SHELF[0], 3, 95.7)
        self.assertEqual(lib["bookmarks"][fw.SHELF[0]["id"]]["chapter"], 3)
        self.assertEqual(fw.time_text(3725), "1 hour 2 minutes")

    def test_marina(self):
        sizes = {b["size"] for b in fw.BOATS}
        self.assertEqual(sizes, {"small", "medium", "large", "ship"})
        d = {"licenses": {}, "school": {}, "marina": fw.new_marina()}
        kayak, yacht = fw.boat("kayak"), fw.boat("yacht")
        self.assertTrue(fw.can_take_out(d, kayak)[0])
        self.assertFalse(fw.can_take_out(d, yacht)[0])
        d["licenses"]["captain"] = True
        self.assertFalse(fw.can_take_out(d, yacht)[0])
        d["marina"]["club"] = True
        self.assertTrue(fw.can_take_out(d, yacht)[0])

    def test_arcade(self):
        self.assertEqual(fw.stop_score(10), 50)
        self.assertEqual(fw.stop_score(13), 0)
        self.assertIn(fw.skee_roll(2, random.Random(1)), fw.SKEE_HOLES[2])
        self.assertGreater(fw.tickets_for("whack", 10), fw.tickets_for("whack", 5))
        self.assertEqual(len(fw.whack_sequence(10)), 10)

    def test_stores_liquor_spa_and_stock(self):
        import open_world as ow
        ids = {s["id"] for s in ow.city_life.MALL_STORES}
        self.assertTrue({"liquor", "spa"} <= ids)
        for s in ow.city_life.MALL_STORES + ow.city_life.TOWN_SHOPS:
            self.assertGreaterEqual(len(s["items"]), 6, s["name"])
            self.assertEqual(len({i["name"] for i in s["items"]}), len(s["items"]), s["name"])
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, s["sound"] + ".wav")), s["sound"])
        for r in ow.EMPLOYMENT_ROLES:
            self.assertIn(ow.city_life.role_field(r), ow.city_life.INTERVIEW, r["id"])

    def test_new_sounds_are_full_quality(self):
        import wave
        import open_world as ow
        for n in ("marina", "boat_engine", "ship_horn", "waves", "splash", "spa", "arcade", "arcade_coin", "arcade_hit",
                  "arcade_miss", "arcade_win", "arcade_prize", "arcade_start"):
            with wave.open(os.path.join(ow.SOUNDS_DIR, n + ".wav")) as w:
                self.assertEqual(w.getframerate(), 44100, n)


if __name__ == "__main__":
    unittest.main()
