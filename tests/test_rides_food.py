#!/usr/bin/env python3
"""2.24.0: free license and cars, food delivery, Uber and Lyft rides, and the optional driving job."""

import os
import random
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world  # noqa: E402
import rides_food  # noqa: E402


class RidesFoodTests(unittest.TestCase):
    def test_everyone_gets_license_and_cars(self):
        d = open_world.new_save()
        names = {open_world.TRUCKS[i][0] for i in d["owned"]}
        for car in ("Chevy Camaro", "Cadillac DeVille", "Dodge Viper", "1967 Chevy Impala", "Chevy Nova"):
            self.assertIn(car, names)
        self.assertTrue(d["licenses"]["drivers"])
        self.assertTrue(d["school"]["cdl"])
        self.assertEqual(d["truck"], 0, "the starter vehicle is still the one you drive")

    def test_old_saves_get_them_once(self):
        d = {"owned": [0, 5], "licenses": {}, "school": {"lessons": []}}
        added = rides_food.give_everyone(d, open_world.TRUCKS)
        self.assertEqual(len(added), 5)
        self.assertEqual(rides_food.give_everyone(d, open_world.TRUCKS), [])
        self.assertEqual(len(d["owned"]), len(set(d["owned"])))
        self.assertIn(5, d["owned"])

    def test_free_cars_are_last_and_have_engine_sounds(self):
        names = [t[0] for t in open_world.TRUCKS]
        self.assertEqual(names[-4:], [c[0] for c in rides_food.FREE_CARS])
        self.assertEqual(names.count("Chevy Camaro"), 1)
        for car in rides_food.GIVEN_CARS:
            kind = open_world.vehicle_sound_kind(names.index(car))
            self.assertIn(kind, ("chevy", "veh_lowrider", "veh_viper427"), car)

    def test_order_food(self):
        d = open_world.new_save()
        d["money"] = 100
        d["daily"]["hunger"] = 20
        ok, msg, order = rides_food.order_food(d, "pizza", 0)
        self.assertTrue(ok, msg)
        self.assertAlmostEqual(d["money"], 100 - rides_food.food_total(16.99)[4], places=2)
        rides_food.deliver(d, order)
        self.assertEqual(d["daily"]["hunger"], 65)
        d["money"] = 1
        self.assertFalse(rides_food.order_food(d, "pizza", 0)[0])

    def test_every_place_has_four_dishes(self):
        self.assertGreaterEqual(len(rides_food.FOOD_PLACES), 10)
        for p in rides_food.FOOD_PLACES:
            self.assertEqual(len(p["items"]), 4, p["id"])

    def test_ride(self):
        d = open_world.new_save()
        d["money"] = 50
        ok, msg = rides_food.take_ride(d, "lyft", "gym", 2.5, "Iron Valley Gym")
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 50 - rides_food.ride_price("lyft", 2.5))
        rides_food.ride_arrive(d, "gym", "Iron Valley Gym")
        self.assertEqual(d["daily"]["commute"]["place"], "gym")
        self.assertEqual(d["daily"]["commute"]["stage"], "inside")
        self.assertGreater(rides_food.ride_price("uber_black", 4), rides_food.ride_price("uberx", 4))

    def test_gig_drives_itself_and_pays(self):
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        from test_self_driving import drive
        for gid in ("uber", "lyft", "ubereats"):
            with self.subTest(gig=gid):
                job = rides_food.make_gig(gid, random.Random(7))
                t, seen = drive(job, seed=7)
                self.assertTrue(t.done)
                self.assertEqual(t.fines, 0)
                d = open_world.new_save()
                m = d["money"]
                msg = rides_food.finish_gig(d, job, t.fines)
                self.assertAlmostEqual(d["money"], m + job["pay"] + job["tip"], places=2)
                self.assertIn("5 stars", msg)
                self.assertEqual(d["rides_food"]["gigs"][gid], 1)

    def test_tabs(self):
        with open(os.path.join(ROOT, "open_world.py"), encoding="utf-8") as f:
            src = f.read()
        block = src[src.index("self.pages = {}"):src.index('self.notebook.connect("switch-page"')]
        tabs = re.findall(r'\("([a-z_]+)", "([^"]*)", (?:self\.build|lambda)', block)
        keys = [k for k, _t in tabs]
        self.assertNotIn("school", keys)
        self.assertIn(("delivery", "Food De_livery, Uber & Lyft"), tabs)
        self.assertNotIn("def build_school", src)


if __name__ == "__main__":
    unittest.main()
