#!/usr/bin/env python3
"""2.23.0: every drive drives itself. These tests run whole trips with no keys pressed
and check that the vehicle arrives, keeps to the speed limit and stops at red lights."""

import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world  # noqa: E402

STATS = {"top": 110, "accel": 9.0, "lpk": 0.35, "tank": 160}
SETTINGS = {"traffic": 2, "autobrake": False}


def drive(job, fuel=160.0, seed=1, max_minutes=60):
    """Run a trip the way the game window does, but with nobody at the keys."""
    random.seed(seed)
    t = open_world.Trip(job, dict(STATS), dict(SETTINGS), fuel)
    seen = []
    for _ in range(int(max_minutes * 60 / 0.1)):
        events = []
        t.update(0.1, events)
        for kind, _text in events:
            seen.append(kind)
            if kind == "auto_refuel":
                ok, _ = t.can_refuel()
                assert ok, "the car asked for fuel where it cannot pull in"
                t.fuel = STATS["tank"]
                t.refuelling = 4.0
                t.target = t.speed = 0
        if t.done:
            break
    return t, seen


def job(km, **extra):
    j = {"to": "Test Town", "km": km, "cargo": "Test", "class": 1, "pay": 100, "weight": 0.1,
         "fragile": False, "hazard": False, "deadline": 3600}
    j.update(extra)
    return j


class SelfDrivingTests(unittest.TestCase):
    def test_school_lessons_drive_themselves(self):
        for item in open_world.SCHOOL_LESSONS:
            if item["kind"] != "drive":
                continue
            with self.subTest(lesson=item["id"]):
                fuel = 95.0 if item["id"] == "l3" else 160.0
                t, seen = drive(job(item["km"], school=item, to="Driving School Yard"), fuel=fuel)
                self.assertTrue(t.done, f"{item['id']} never arrived")
                self.assertIn("arrived", seen)
                self.assertEqual(t.fines, 0, f"{item['id']} got fined")
                self.assertNotIn("light_fine", seen)
                self.assertNotIn("missed", seen)

    def test_lesson_three_stops_for_fuel(self):
        item = next(i for i in open_world.SCHOOL_LESSONS if i["id"] == "l3")
        t, seen = drive(job(item["km"], school=item), fuel=95.0)
        self.assertIn("auto_refuel", seen)
        self.assertIn("refuelled", seen)

    def test_many_road_trips_arrive_without_fines(self):
        crashes = 0
        for seed in range(25):
            km = 2 + seed % 9
            with self.subTest(seed=seed, km=km):
                t, seen = drive(job(km), seed=seed)
                self.assertTrue(t.done, f"trip {seed} of {km} km never arrived")
                self.assertEqual(t.fines, 0, f"trip {seed} got fined")
                self.assertNotIn("missed", seen)
                self.assertNotIn("empty", seen)
                crashes += t.crashes
        self.assertEqual(crashes, 0)

    def test_low_fuel_long_trip_refuels(self):
        t, seen = drive(job(12), fuel=8.0, seed=3)
        self.assertTrue(t.done)
        self.assertIn("auto_refuel", seen)
        self.assertNotIn("empty", seen)

    def test_no_manual_driving_left(self):
        with open(os.path.join(ROOT, "open_world.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("Drive there yourself", src)
        self.assertNotIn("Easy drive (A)", src)
        self.assertNotIn("def try_pass_vehicle", src)


if __name__ == "__main__":
    unittest.main()
