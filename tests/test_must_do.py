#!/usr/bin/env python3
"""2.38.0: Must Do Today, the everyday things you must do each day.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import goals_story as gs  # noqa: E402

DAY = "2026-12-23"


class MustDoTests(unittest.TestCase):
    def test_list_is_the_same_every_day(self):
        self.assertEqual(gs.MUST_COUNT, 6)
        a, b = {"money": 0}, {"money": 0}
        self.assertEqual([r.split(":")[0] for r in gs.must_rows(a, DAY)],
                         [r.split(":")[0] for r in gs.must_rows(b, "2027-03-04")])
        for _id, _text, events, need in gs.MUST_DO:
            self.assertGreaterEqual(need, 1)
            for e in events:
                self.assertIn(e, gs.EVENT_IDS)

    def test_each_pays_once_and_all_pay_a_bonus(self):
        d = {"money": 0}
        gs.record(d, "food_order", 1, DAY)
        g = gs.ensure(d)
        self.assertEqual(g["musts"]["done"][1], True)
        before = d["money"]
        gs.record(d, "cook", 1, DAY)            # eating again pays nothing more on the Must Do list
        self.assertEqual(sum(g["musts"]["done"]), 1)
        self.assertNotIn("Must Do done", " ".join(t for t, _s in gs.record(d, "ai_food", 1, DAY)))
        self.assertGreaterEqual(d["money"], before)
        msgs = []
        for e in ("streak", "gig", "bowl", "ride", "friend"):
            msgs += gs.record(d, e, 1, DAY)
        words = " ".join(t for t, _s in msgs)
        self.assertIn("Everything on today's Must Do list is done", words)
        self.assertTrue(all(g["musts"]["done"]))
        self.assertEqual(g["dstats"]["must_days"], 1)
        self.assertEqual(gs.must_streak(d, DAY), 1)
        self.assertIn("Everything on today's Must Do list is done", gs.must_left_words(d, DAY))
        self.assertIn("6 of 6 done", gs.must_info(d, DAY))

    def test_new_day_starts_fresh_and_streak_grows(self):
        d = {"money": 0}
        for day in ("2026-12-23", "2026-12-24"):
            for e in ("streak", "cook", "task", "gym", "trip", "visit"):
                gs.record(d, e, 1, day)
        self.assertEqual(gs.must_streak(d, "2026-12-24"), 2)
        self.assertEqual(gs.ensure(d)["dstats"]["best_must_streak"], 2)
        self.assertEqual(gs.must_streak(d, "2026-12-26"), 0)          # a day missed
        self.assertIn("0 of 6 done", gs.must_info(d, "2026-12-26"))
        self.assertIn("Eat a meal", gs.must_left_words(d, "2026-12-26"))

    def test_old_saves_get_the_list(self):
        d = {"money": 5, "goals": {"counts": {"cook": 4}, "dstats": {"goal_days": 2}}}
        gs.must_rows(d, DAY)
        self.assertEqual(d["goals"]["dstats"]["goal_days"], 2)
        self.assertEqual(len(d["goals"]["musts"]["done"]), gs.MUST_COUNT)


if __name__ == "__main__":
    unittest.main()
