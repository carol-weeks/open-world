#!/usr/bin/env python3
"""2.40.0: elevators in the apartment buildings, and visitors at your door.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import door_visitors as dv  # noqa: E402
import elevators as el  # noqa: E402


class ElevatorTests(unittest.TestCase):
    def test_buildings(self):
        for hid in ("apt", "loft", "penthouse", "mansion"):
            self.assertTrue(el.has_elevator(hid))
            b = el.building(hid)
            floors = [f for f, _n, _t in b["stops"]]
            self.assertIn(b["home"], floors)
            self.assertIn(b["lobby"], floors)
            self.assertEqual(floors, sorted(floors))
        self.assertFalse(el.has_elevator("house1"))

    def test_ride_home_and_out(self):
        d = {"home": {}}
        secs, msg = el.ride_home(d, "apt")
        self.assertGreater(secs, 0)
        self.assertIn("up from Lobby to Fourth floor", msg)
        self.assertTrue(el.at_home_floor(d, "apt"))
        self.assertEqual(el.ride_home(d, "apt"), (0, ""))      # already there
        secs, msg = el.ride_out(d, "apt")
        self.assertIn("down", msg)
        self.assertEqual(el.where(d, "apt"), 0)

    def test_other_floors_and_long_rides(self):
        d = {"home": {}}
        _s, msg = el.ride(d, "apt", 6)
        self.assertIn("Rooftop garden", msg)
        s_short = el.ride_seconds(0, 4)
        s_long = el.ride_seconds(0, 40)
        self.assertGreater(s_long, s_short)
        self.assertEqual(el.ride(d, "apt", 99)[0], 0)
        self.assertEqual(el.ride(d, "house1", 1)[0], 0)

    def test_private_elevator_needs_no_ride_to_go_home(self):
        d = {"home": {}}
        self.assertEqual(el.ride_home(d, "mansion"), (0, ""))
        self.assertTrue(el.at_home_floor(d, "mansion"))
        _s, msg = el.ride(d, "mansion", 3)
        self.assertIn("Rooftop terrace", msg)


class VisitorTests(unittest.TestCase):
    def player(self):
        return {"money": 100, "life": {"energy": 50, "mental": 50}, "daily": {"hunger": 40},
                "inventory": {"groceries": 0}, "employment": {"hired": False}, "home": {}}

    def test_visitors_are_complete(self):
        ids = set()
        for v in dv.VISITORS:
            self.assertNotIn(v["id"], ids)
            ids.add(v["id"])
            for k in ("kind", "who", "line", "offer", "sound"):
                self.assertTrue(v.get(k), (v["id"], k))
            self.assertIn(v["kind"], dv.KIND_WORDS)
            self.assertIn(v["sound"], ("door_bell", "door_knock"))
        kinds = {v["kind"] for v in dv.VISITORS}
        self.assertEqual(kinds, {"food", "job", "service"})

    def test_arrival_only_at_home_with_a_gap(self):
        d = self.player()
        rng = random.Random(1)
        self.assertIsNone(dv.maybe_arrive(d, False, now=10000, rng=rng))
        came = None
        t = 10000
        while not came:
            t += 60
            came = dv.maybe_arrive(d, True, now=t, rng=rng)
        self.assertIs(dv.current(d, t), came)
        self.assertIsNone(dv.maybe_arrive(d, True, now=t + 60, rng=rng))   # one at a time
        self.assertIsNone(dv.current(d, t + dv.WAIT_SECONDS + 1))          # gone after waiting
        self.assertIsNone(dv.maybe_arrive(d, True, now=t + dv.WAIT_SECONDS + 2, rng=rng))   # the gap

    def test_setting_off_means_nobody_comes(self):
        d = self.player()
        d["settings"] = {"door_visitors": False}
        rng = random.Random(2)
        self.assertTrue(all(dv.maybe_arrive(d, True, now=10000 + i * 1000, rng=rng) is None for i in range(50)))

    def test_apartments_get_no_lawn_care_and_pet_visitors_need_pets(self):
        d = self.player()
        ids = {v["id"] for v in dv.choices(d, is_house=False, has_pets=False)}
        self.assertNotIn("lawn", ids)
        self.assertNotIn("dogwalker", ids)
        ids = {v["id"] for v in dv.choices(d, is_house=True, has_pets=True)}
        self.assertTrue({"lawn", "dogwalker"} <= ids)

    def test_food_costs_and_feeds(self):
        d = self.player()
        dv.come_now(d, "pizza", now=500)
        v, words = dv.answer(d, now=501)
        self.assertEqual(v["id"], "pizza")
        self.assertIn("pepperoni", words)
        ok, msg = dv.accept(d, now=502)
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 88)
        self.assertEqual(d["daily"]["hunger"], 75)
        self.assertIsNone(dv.current(d, 503))

    def test_not_enough_cash(self):
        d = self.player()
        d["money"] = 3
        dv.come_now(d, "cleaner", now=500)
        ok, msg = dv.accept(d, now=501)
        self.assertFalse(ok)
        self.assertEqual(d["money"], 3)
        self.assertIsNotNone(dv.current(d, 502))     # still at the door

    def test_gig_pays_and_free_food(self):
        d = self.player()
        dv.come_now(d, "movers", now=500)
        ok, _m = dv.accept(d, now=501)
        self.assertTrue(ok)
        self.assertEqual(d["money"], 280)
        self.assertEqual(d["life"]["energy"], 38)
        dv.come_now(d, "cookies", now=600)
        ok, msg = dv.accept(d, now=601)
        self.assertTrue(ok)
        self.assertIn("free", msg)
        self.assertEqual(d["money"], 280)

    def test_groceries_go_in_the_fridge(self):
        d = self.player()
        dv.come_now(d, "groceries", now=500)
        self.assertTrue(dv.accept(d, now=501)[0])
        self.assertEqual(d["inventory"]["groceries"], 5)

    def test_recruiter_hires(self):
        d = self.player()
        dv.come_now(d, "recruiter", now=500)

        def hire(data):
            data["employment"]["hired"] = True
            return True, "You're hired!"
        ok, msg = dv.accept(d, hire=hire, now=501)
        self.assertTrue(ok)
        self.assertTrue(d["employment"]["hired"])
        self.assertNotIn("recruiter", [v["id"] for v in dv.choices(d, True, True)])

    def test_decline(self):
        d = self.player()
        dv.come_now(d, "handyman", now=500)
        self.assertIn("No problem", dv.decline(d, now=501))
        self.assertIsNone(dv.current(d, 502))
        self.assertEqual(d["money"], 100)


if __name__ == "__main__":
    unittest.main()
