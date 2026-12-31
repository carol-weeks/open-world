#!/usr/bin/env python3
"""2.42.0: worker bots that do daily missions, daily achievements, and the mission you started.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai_missions as am  # noqa: E402
import bots  # noqa: E402
import goals_story as gs  # noqa: E402

T, DAY = 1000000, "2026-12-31"
HOMES = [("apt", "Starter Apartment")]


def game(*mine):
    d = {"money": 100000, "stats": {"earned": 0}}
    for bid in mine or ("dash",):
        bots.get_bot(d, bid, True, HOMES, "apt", T)
    return d


class Missions(unittest.TestCase):
    def test_send_and_do_one_thing_every_five_minutes(self):
        d = game()
        ok, msg = am.send(d, "dash", "both", T, DAY)
        self.assertTrue(ok, msg)
        self.assertEqual(am.update(d, T + 299, DAY), ([], []))
        lines, _r = am.update(d, T + 300, DAY)
        self.assertIn("did this for you: 1 ", lines[0])
        self.assertEqual(sum(d["goals"]["counts"][e] for e in gs.VARIETY_EVENTS), 1)
        self.assertIn("1 thing done", am.line(d, bots.find("dash"), T + 300))

    def test_every_day_of_a_year_ends_and_pays(self):
        whole = 0
        for i in range(365):
            day = (datetime.date(2026, 1, 1) + datetime.timedelta(days=i)).isoformat()
            d = game()
            am.send(d, "dash", "both", T, day)
            before, now = d["money"], T
            for _ in range(20):
                now += 3600
                am.update(d, now, day)
                if not bots.have(d, "dash").get("job"):
                    break
            self.assertNotIn("job", bots.have(d, "dash"), day)
            self.assertIsNone(am.next_thing(d, "both", day))
            self.assertGreater(d["money"], before)
            self.assertEqual((d["goals"]["counts"]["friend"], d["goals"]["counts"]["streak"]), (0, 0))
            self.assertTrue(all(d["goals"]["dmissions"]["done"]) or "dm_goal_rush" in str([gs.DAILY_MISSION_POOL[x]["id"] for x in d["goals"]["dmissions"]["picks"]]), day)
            whole += am.all_done(d, "both", day)
        self.assertGreater(whole, 250)

    def test_away_for_long_does_at_most_twelve(self):
        d = game()
        gs.start_mission(d, 1)
        am.send(d, "dash", "both", T, DAY)
        am.update(d, T + 10 * 86400, DAY)
        self.assertLessEqual(sum(d["goals"]["counts"][e] for e in gs.VARIETY_EVENTS), am.MOST)

    def test_the_mission_you_started(self):
        d = game("dash", "penny")
        self.assertIn("no mission running", am.send(d, "dash", "mission", T, DAY)[1])
        gs.start_mission(d, 1)                          # Road Warrior: 3 drives and 2 gig trips
        self.assertTrue(am.send(d, "dash", "mission", T, DAY)[0])
        self.assertTrue(am.send(d, "penny", "mission", T, DAY)[0])
        lines, rewards = am.update(d, T + 900, DAY)
        self.assertIn("road_warrior", d["goals"]["missions_done"])
        self.assertTrue(any("Mission complete: Road Warrior" in t for t, _s in rewards))
        self.assertTrue(all(not bots.have(d, b).get("job") for b in ("dash", "penny")), lines)

    def test_only_you_can_make_friends(self):
        d = game()
        gs.start_mission(d, [m["id"] for m in gs.MISSIONS].index("social_butterfly"))
        ok, msg = am.send(d, "dash", "mission", T, DAY)
        self.assertFalse(ok)
        self.assertIn("Only you can make friends", msg)

    def test_pay_stops_during_missions_and_starts_again(self):
        d = game()
        ok, msg = am.send(d, "dash", "both", T + 1800, DAY)
        self.assertIn("first brings you $60", msg)
        self.assertEqual(bots.waiting_pay(d, "dash", T + 9999), 0)
        self.assertIn("doing missions", bots.collect(d, "dash", T + 9999)[1])
        self.assertIn("doing missions", bots.collect_all(d, T + 9999)[1])
        self.assertIn("Doing missions for you", bots.line(d, bots.find("dash"), HOMES, T + 9999))
        self.assertTrue(am.call_back(d, "dash", T + 10000)[0])
        self.assertEqual(bots.waiting_pay(d, "dash", T + 10900), 30)

    def test_a_hired_bot_stops_when_its_day_is_over(self):
        d = {"money": 1000}
        bots.get_bot(d, "dash", False, HOMES, "apt", T)
        am.send(d, "dash", "both", T + 86000, DAY)
        am.update(d, T + 90000, DAY)
        self.assertEqual(sum(d["goals"]["counts"][e] for e in gs.VARIETY_EVENTS), 1)
        out = bots.update(d, HOMES, T + 90000)
        self.assertIsNone(bots.have(d, "dash"))
        self.assertTrue(any(t == "Your day with Dash the Delivery Bot is over. Hire it again any time." for t in out), out)

    def test_wrong_bot(self):
        d = game("dusty")
        self.assertFalse(am.send(d, "dusty", "both", T, DAY)[0])
        self.assertFalse(am.send(d, "dash", "both", T, DAY)[0])
        self.assertFalse(am.call_back(d, "dash", T)[0])


if __name__ == "__main__":
    unittest.main()
