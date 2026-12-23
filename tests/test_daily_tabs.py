#!/usr/bin/env python3
"""2.36.0: the Daily Goals, Daily Missions and Daily Achievements tabs.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import goals_story as gs  # noqa: E402

DAY = "2026-12-23"


def new():
    d = {"money": 1000.0}
    gs.ensure(d)
    return d


def do_mission(d, m, day):
    out = []
    for ev, n in m["parts"]:
        for _ in range(n):
            out += gs.record(d, ev, 1, day)
    return out


class DailyTabTests(unittest.TestCase):
    def test_picks_are_different_stable_and_change_by_day(self):
        m = gs.daily_mission_picks(DAY)
        a = gs.daily_ach_picks(DAY)
        self.assertEqual(len(set(m)), gs.DAILY_MISSION_COUNT)
        self.assertEqual(len(set(a)), gs.DAILY_ACH_COUNT)
        self.assertEqual(m, gs.daily_mission_picks(DAY))
        days = [(datetime.date(2026, 12, 1) + datetime.timedelta(days=k)).isoformat() for k in range(30)]
        self.assertGreater(len({tuple(gs.daily_mission_picks(x)) for x in days}), 20)
        self.assertGreater(len({tuple(gs.daily_ach_picks(x)) for x in days}), 20)
        for x in days:      # never two daily achievements about the same thing
            kinds = [gs.DAILY_ACH_POOL[i][4] or "variety" for i in gs.daily_ach_picks(x)]
            self.assertEqual(len(kinds), len(set(kinds)), x)

    def test_pins_for_the_phone(self):
        # www/goals.js must pick the same; tests/test_game.py checks the same numbers.
        self.assertEqual(gs.daily_mission_picks(DAY), [4, 9, 8])
        self.assertEqual(gs.daily_ach_picks(DAY), [5, 1, 9, 12])

    def test_daily_mission_finishes_and_pays(self):
        d = new()
        dm = gs.roll_day(d, DAY)["dmissions"]
        m = gs.DAILY_MISSION_POOL[dm["picks"][0]]
        start = d["money"]
        msgs = do_mission(d, m, DAY)
        self.assertTrue(dm["done"][0])
        self.assertTrue(any(f"Daily mission complete: {m['name']}" in t for t, _s in msgs), msgs)
        self.assertGreaterEqual(d["money"] - start, m["reward"])
        self.assertEqual(d["goals"]["counts"]["daily_mission"], 1)
        self.assertEqual(d["goals"]["dstats"]["missions"], 1)
        self.assertIn("Done", gs.daily_mission_rows(d, DAY)[0])

    def test_all_three_missions_pay_a_bonus_once(self):
        d = new()
        dm = gs.roll_day(d, DAY)["dmissions"]
        msgs = []
        for idx in dm["picks"]:
            msgs += do_mission(d, gs.DAILY_MISSION_POOL[idx], DAY)
        self.assertTrue(all(dm["done"]))
        self.assertEqual(sum("Every daily mission is done" in t for t, _s in msgs), 1)
        msgs = gs.record(d, "task", 1, DAY)
        self.assertFalse(any("Every daily mission" in t for t, _s in msgs))
        self.assertEqual(d["goals"]["dstats"]["mission_days"], 1)

    def test_new_day_starts_fresh_and_first_action_counts(self):
        d = new()
        gs.roll_day(d, DAY)
        gs.record(d, "task", 5, DAY)
        nxt = "2026-12-24"
        gs.record(d, "task", 1, nxt)
        g = d["goals"]
        self.assertEqual(g["dmissions"]["day"], nxt)
        self.assertEqual(g["counts"]["task"] - g["dmissions"]["base"]["task"], 1)
        self.assertEqual(g["counts"]["task"] - g["daily"]["base"]["task"], 1)
        self.assertEqual(g["counts"]["task"] - g["dach"]["base"]["task"], 1)

    def test_daily_achievement_count_and_variety(self):
        d = new()
        da = gs.roll_day(d, DAY)["dach"]
        a = gs.DAILY_ACH_POOL[da["picks"][0]]          # Master Chef: cook 3 today
        self.assertEqual(a[0], "da_master_chef")
        start = d["money"]
        gs.record(d, "cook", 2, DAY)
        self.assertFalse(da["done"][0])
        self.assertIn("2 of 3", gs.daily_ach_rows(d, DAY)[0])
        msgs = gs.record(d, "cook", 1, DAY)
        self.assertTrue(da["done"][0])
        self.assertTrue(any("Daily achievement earned: Master Chef" in t for t, _s in msgs), msgs)
        self.assertGreaterEqual(d["money"] - start, a[6])
        # check the variety rule directly
        jack = gs.DAILY_ACH_POOL[[x[0] for x in gs.DAILY_ACH_POOL].index("da_jack")]
        for ev in ["ride", "gig", "buy", "gym"]:
            gs.record(d, ev, 1, DAY)
        self.assertEqual(gs._ach_have(d["goals"], da["base"], jack), 5)      # cook + 4 more

    def test_all_four_daily_achievements_pay_a_bonus(self):
        d = new()
        da = gs.roll_day(d, DAY)["dach"]
        msgs = []
        for _ in range(10):
            for ev in gs.VARIETY_EVENTS + ["daily_goal", "daily_mission"]:
                msgs += gs.record(d, ev, 1, DAY)
        self.assertTrue(all(da["done"]))
        self.assertEqual(sum("every daily achievement today" in t for t, _s in msgs), 1)
        self.assertEqual(d["goals"]["dstats"]["badges"], gs.DAILY_ACH_COUNT)

    def test_goal_streak_and_history(self):
        d = new()
        for day in ["2026-12-21", "2026-12-22", "2026-12-23"]:
            dl = gs._daily(d, gs.roll_day(d, day), day)
            for idx in dl["picks"]:
                ev, n, _t = gs.DAILY_POOL[idx]
                gs.record(d, ev, n, day)
            self.assertTrue(all(dl["done"]), day)
        self.assertEqual(gs.goal_streak(d, "2026-12-23"), 3)
        self.assertEqual(gs.goal_streak(d, "2026-12-24"), 3)       # still alive until tomorrow ends
        self.assertEqual(gs.goal_streak(d, "2026-12-26"), 0)
        self.assertIn("3 days in a row", gs.daily_goals_info(d, "2026-12-23"))
        rows = gs.history_rows(d, "2026-12-23")
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[0].startswith("Wednesday, December 23: 3 of 3 goals"), rows[0])

    def test_history_keeps_seven_days(self):
        d = new()
        for k in range(10):
            day = (datetime.date(2026, 12, 1) + datetime.timedelta(days=k)).isoformat()
            gs.record(d, "task", 1, day)
        self.assertEqual(len(d["goals"]["dstats"]["history"]), 7)

    def test_info_lines(self):
        d = new()
        now = datetime.datetime(2026, 12, 23, 21, 30)
        self.assertIn("New missions in 2 hours and 30 minutes", gs.daily_missions_info(d, DAY, now))
        self.assertIn("0 of 4 earned", gs.daily_ach_info(d, DAY, now))
        self.assertIn("0 of 3 done", gs.daily_goals_info(d, DAY, now))

    def test_old_saves_get_the_new_parts(self):
        d = {"money": 5, "goals": {"counts": {"task": 4}, "unlocked": {}, "daily": {}}}
        g = gs.ensure(d)
        self.assertEqual(g["counts"]["daily_mission"], 0)
        self.assertEqual(g["dstats"]["badges"], 0)
        self.assertIn("daily_mission", gs.EVENT_IDS)
        self.assertNotIn("daily_mission", gs.STORY_GOAL_EVENTS)


if __name__ == "__main__":
    unittest.main()
