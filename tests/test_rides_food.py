#!/usr/bin/env python3
"""2.24.0: free license and cars, food delivery, Uber and Lyft rides, and the optional driving job."""

import os
import random
import re
import sys
import unittest
import wave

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
        d = {"owned": [0, 5], "licenses": {}, "school": {"lessons": []}, "home": {"owned": []}}
        added = rides_food.give_everyone(d, open_world.TRUCKS)
        self.assertEqual(len(added), 6)
        self.assertIn("1977 Pontiac Trans Am", added)
        self.assertEqual(rides_food.give_everyone(d, open_world.TRUCKS), [])
        self.assertEqual(len(d["owned"]), len(set(d["owned"])))
        self.assertIn(5, d["owned"])

    def test_free_cars_are_last_and_have_engine_sounds(self):
        names = [t[0] for t in open_world.TRUCKS]
        n = len(open_world.market.EVS) + len(rides_food.LATE_FREE_CARS)
        self.assertEqual(names[-5 - n:-n], [c[0] for c in rides_food.FREE_CARS] + [rides_food.CORVETTE_NAME])
        self.assertEqual(names[-1], "1977 Pontiac Trans Am")      # 2.33.1, at the very end
        self.assertEqual(names.count("Chevy Camaro"), 1)
        for car in rides_food.GIVEN_CARS + [rides_food.CORVETTE_NAME]:
            kind = open_world.vehicle_sound_kind(names.index(car))
            self.assertTrue(kind.startswith("veh_"), car)
            for f in (kind, kind + "_loop"):      # its own recording, uncompressed
                with wave.open(os.path.join(open_world.SOUNDS_DIR, f + ".wav")) as w:
                    self.assertEqual((w.getframerate(), w.getsampwidth()), (44100, 2), f)
        self.assertEqual(len({open_world.vehicle_sound_kind(names.index(c)) for c in rides_food.GIVEN_CARS}), 6)

    def test_home_corvette_with_engine_and_electric_option(self):
        d = open_world.new_save()
        cv = rides_food.corvette_index(open_world.TRUCKS)
        self.assertNotIn(cv, d["owned"])
        d["home"]["owned"] = ["apt"]          # renting does not count
        self.assertFalse(rides_food.give_home_corvette(d, open_world.TRUCKS))
        d["home"]["owned"] = ["apt", "maple_house"]
        self.assertTrue(rides_food.give_home_corvette(d, open_world.TRUCKS))
        self.assertEqual(d["owned"][0], cv, "first in the garage")
        self.assertFalse(rides_food.give_home_corvette(d, open_world.TRUCKS), "only once")
        self.assertTrue(rides_food.can_drive_vehicle(d, cv, open_world.TRUCKS)[0], "it comes with its engine")
        self.assertFalse(rides_food.is_electric(d))
        self.assertFalse(rides_food.convert_step(d, in_use=True)[0], "not while you drive it")
        for i in range(len(rides_food.TO_ELECTRIC_STEPS)):
            ok, msg, snd = rides_food.convert_step(d)
            self.assertTrue(ok, msg)
            if i < len(rides_food.TO_ELECTRIC_STEPS) - 1:
                self.assertFalse(rides_food.can_drive_vehicle(d, cv, open_world.TRUCKS)[0], "half done")
        self.assertTrue(rides_food.is_electric(d))
        self.assertEqual(rides_food.corvette_sound(d), "veh_corvette68_ev")
        for _ in rides_food.TO_V8_STEPS:
            rides_food.convert_step(d)
        self.assertFalse(rides_food.is_electric(d))
        self.assertEqual(rides_food.corvette_sound(d), "veh_corvette68")
        old = {"home": {"owned": ["maple_house"]}, "owned": [0], "corvette68": {"steps": 4, "built": False}}
        rides_food.give_home_corvette(old, open_world.TRUCKS)
        self.assertTrue(old["corvette68"]["built"], "a half-built engine from 2.24.1 is finished")
        for steps in (rides_food.TO_ELECTRIC_STEPS, rides_food.TO_V8_STEPS):
            for _text, sound in steps:
                self.assertTrue(os.path.exists(os.path.join(open_world.SOUNDS_DIR, sound + ".wav")), sound)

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
