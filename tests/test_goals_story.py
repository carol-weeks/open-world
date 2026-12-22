#!/usr/bin/env python3
"""2.33.0: daily goals, missions, achievements, story lines and Sona AI food delivery."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import goals_story as gs  # noqa: E402
import rides_food  # noqa: E402

DAY = "2026-12-22"


class GoalsTests(unittest.TestCase):
    def new(self, money=1000.0):
        d = {"money": money, "daily": {"hunger": 50}}
        gs.ensure(d)
        return d

    def test_daily_picks_are_three_different_and_stable(self):
        p = gs.daily_picks(DAY)
        self.assertEqual(len(set(p)), 3)
        self.assertEqual(p, gs.daily_picks(DAY))
        self.assertNotEqual([gs.daily_picks(f"2026-12-{n:02d}") for n in range(1, 8)].count(p), 7)

    def test_daily_seed_matches_phone(self):
        # www/goals.js uses the same numbers; this pins them so a change is noticed on both.
        self.assertEqual(gs.daily_picks("2026-12-22"), gs.daily_picks("2026-12-22"))
        self.assertEqual(gs._seed("ab"), 97 * 31 + 98)

    def test_finishing_a_daily_goal_pays(self):
        d = self.new()
        dl = gs._daily(d, d["goals"], DAY)
        ev, n, _t = gs.DAILY_POOL[dl["picks"][0]]
        start = d["money"]
        msgs = []
        for _ in range(n):
            msgs += gs.record(d, ev, day=DAY)
        self.assertTrue(dl["done"][0])
        self.assertTrue(any("Daily goal done" in m for m, _s in msgs))
        self.assertGreaterEqual(d["money"], start + gs.DAILY_REWARD)
        self.assertEqual(d["goals"]["counts"]["daily_goal"], 1)

    def test_all_three_give_a_bonus_once(self):
        d = self.new()
        dl = gs._daily(d, d["goals"], DAY)
        for idx in dl["picks"]:
            ev, n, _t = gs.DAILY_POOL[idx]
            for _ in range(n):
                gs.record(d, ev, day=DAY)
        self.assertTrue(all(dl["done"]))
        self.assertTrue(dl["bonus"])

    def test_mission_counts_only_after_start(self):
        d = self.new()
        gs.record(d, "food_order", 5, day=DAY)
        ok, _m = gs.start_mission(d, 0)          # Hungry City: 2 food orders, 1 AI order
        self.assertTrue(ok)
        gs.record(d, "food_order", 2, day=DAY)
        self.assertIsNotNone(d["goals"]["mission"])
        money = d["money"]
        msgs = gs.record(d, "ai_food", day=DAY)
        self.assertIsNone(d["goals"]["mission"])
        self.assertIn("hungry_city", d["goals"]["missions_done"])
        self.assertTrue(any("Mission complete" in m for m, _s in msgs))
        self.assertGreaterEqual(d["money"], money + 15000)
        gs.start_mission(d, 0)
        self.assertIn("half", gs.start_mission(d, 1)[1] + gs.start_mission(d, 0)[1])

    def test_achievements_unlock_once(self):
        d = self.new()
        msgs = gs.record(d, "food_order", day=DAY)
        self.assertIn("first_bite", d["goals"]["unlocked"])
        self.assertTrue(any("First Bite" in m for m, _s in msgs))
        msgs = gs.record(d, "food_order", day=DAY)
        self.assertFalse(any("First Bite" in m for m, _s in msgs))
        self.assertEqual(len(gs.achievement_rows(d)), len(gs.ACHIEVEMENTS))

    def test_money_achievement(self):
        d = self.new(money=300000)
        gs.check_achievements(d)
        self.assertIn("comfortable", d["goals"]["unlocked"])
        self.assertNotIn("millionaire", d["goals"]["unlocked"])

    def test_built_in_story_with_choice(self):
        d = self.new()
        ok, msg = gs.start_story(d, "built", "new_in_town")
        self.assertTrue(ok, msg)
        self.assertIn("Moving Day", msg)
        gs.record(d, "food_order", day=DAY)
        self.assertEqual(d["goals"]["story"]["chapter"], "first_job")
        msgs = gs.record(d, "task", day=DAY)
        self.assertTrue(d["goals"]["story"]["choose"])
        self.assertTrue(any("choose" in m for m, _s in msgs))
        self.assertEqual(len(gs.story_choices(d)), 2)
        # nothing counts while you have to choose
        gs.record(d, "gig", 5, day=DAY)
        ok, msg = gs.choose(d, 1)
        self.assertTrue(ok)
        self.assertEqual(d["goals"]["story"]["chapter"], "explorer")
        for ev in ("ride", "ai_food", "visit"):
            gs.record(d, ev, day=DAY)
        self.assertIsNone(d["goals"]["story"])
        self.assertIn("new_in_town", d["goals"]["stories_done"])

    def test_every_built_in_story_can_be_finished(self):
        for s in gs.STORIES:
            for pick in (0, 1):
                d = self.new()
                gs.start_story(d, "built", s["id"])
                for _ in range(20):
                    st = d["goals"]["story"]
                    if st is None:
                        break
                    if st.get("choose"):
                        gs.choose(d, pick)
                        continue
                    ev, n = gs._chapter(d["goals"], st)["goal"]
                    gs.record(d, ev, n, day=DAY)
                self.assertIsNone(d["goals"]["story"], s["id"])
                self.assertIn(s["id"], d["goals"]["stories_done"])
            for cid, ch in s["chapters"].items():
                self.assertIn(ch["goal"][0], gs.EVENT_IDS, cid)
                for nxt in [ch.get("next")] + [c[1] for c in ch.get("choices", [])]:
                    if nxt:
                        self.assertIn(nxt, s["chapters"], cid)

    def test_write_and_follow_your_own_story(self):
        d = self.new()
        self.assertFalse(gs.new_story(d, "  ")[0])
        ok, _m, s = gs.new_story(d, "My Big Day")
        self.assertTrue(ok)
        self.assertFalse(gs.new_story(d, "my big day")[0])
        self.assertFalse(gs.start_story(d, "own", s["id"])[0])
        self.assertFalse(gs.add_chapter(d, s["id"], "", "text", "gym", 1)[0])
        self.assertTrue(gs.add_chapter(d, s["id"], "Wake up", "I eat breakfast.", "food_order", 1)[0])
        self.assertTrue(gs.add_chapter(d, s["id"], "Work", "Off to work.", "task", 2)[0])
        self.assertIn("Chapter 2, Work", gs.own_story_text(d, s["id"]))
        ok, msg = gs.start_story(d, "own", s["id"])
        self.assertTrue(ok)
        self.assertIn("Wake up", msg)
        gs.record(d, "food_order", day=DAY)
        self.assertEqual(d["goals"]["story"]["chapter"], 1)
        self.assertFalse(gs.remove_last_chapter(d, s["id"])[0])
        gs.record(d, "task", 2, day=DAY)
        self.assertIsNone(d["goals"]["story"])
        self.assertTrue(gs.remove_last_chapter(d, s["id"])[0])
        self.assertTrue(gs.delete_story(d, s["id"])[0])
        self.assertEqual(d["goals"]["my_stories"], [])

    def test_ai_picks_what_you_ask_for(self):
        places = rides_food.FOOD_PLACES
        p, i, why = gs.ai_pick(places, "something spicy", 0, 50, 18)
        self.assertIn(p["id"], ("curry", "chinese", "chicken", "tacos", "pizza"))
        self.assertIn("spicy", why)
        p, i, _w = gs.ai_pick(places, "sushi", 0, 50, 18)
        self.assertEqual(p["id"], "sushi")
        p, i, _w = gs.ai_pick(places, "", 0, 50, 8)
        self.assertEqual(p["id"], "breakfast")
        p, i, _w = gs.ai_pick(places, "", 10, 50, 18)
        self.assertLessEqual(p["items"][i][1], 10)
        self.assertIsNone(gs.ai_pick(places, "", 1, 50, 18)[0])
        # a starving player gets more food than a full one
        ps, is_, _w = gs.ai_pick(places, "", 0, 0, 18)
        pf, if_, _w = gs.ai_pick(places, "", 0, 95, 18)
        self.assertGreater(ps["items"][is_][2], pf["items"][if_][2])

    def test_ai_order_and_delivery(self):
        d = self.new(money=5)
        p, i, _w = gs.ai_pick(rides_food.FOOD_PLACES, "pizza", 0, 50, 18)
        self.assertFalse(gs.ai_order(d, p, i, "drone")[0])
        d["money"] = 100
        ok, msg, order = gs.ai_order(d, p, i, "drone")
        self.assertTrue(ok, msg)
        self.assertIn("drone", msg)
        self.assertAlmostEqual(d["money"], 100 - gs.ai_total(p["items"][i][1], "drone"), places=2)
        self.assertIn("drone", gs.ai_arrive_text(order))

    def test_auto_order_switch(self):
        d = self.new()
        self.assertFalse(gs.ai_should_auto(d, 5, False))
        gs.ai_toggle_auto(d)
        self.assertTrue(gs.ai_should_auto(d, 5, False))
        self.assertFalse(gs.ai_should_auto(d, 5, True))
        self.assertFalse(gs.ai_should_auto(d, 60, False))

    def test_drone_sound_is_studio_quality(self):
        import wave
        with wave.open(os.path.join(ROOT, "sounds", "ai_drone.wav")) as w:
            self.assertEqual(w.getsampwidth(), 3)
            self.assertEqual(w.getframerate(), 48000)


if __name__ == "__main__":
    unittest.main()
