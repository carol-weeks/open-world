#!/usr/bin/env python3
"""2.26.0: the Gas Station (snacks, beer, cigarettes, a lighter, lotto tickets) and a cab to work."""

import os
import random
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import gas_station as gs  # noqa: E402
import rides_food  # noqa: E402


class GasStationTests(unittest.TestCase):
    def test_everything_asked_for_is_sold(self):
        names = " ".join(i["name"].lower() for i in gs.ITEMS)
        for word in ("beer", "chips", "candy", "cigarettes", "lighter"):
            self.assertIn(word, names)
        self.assertEqual(len(gs.TICKETS), 3)

    def test_buying(self):
        d = ow.new_save()
        d["money"] = 100
        inv = d["inventory"]
        drinks, smokes = inv["drinks"], inv["smokes"]
        d["daily"]["hunger"] = 20
        for i in ("beer6", "beer1", "chips", "candy", "cigs", "lighter"):
            ok, msg, snd = gs.buy(d, i)
            self.assertTrue(ok, msg)
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, snd + ".wav")), snd)
        self.assertEqual(inv["drinks"], drinks + 7)
        self.assertEqual(inv["smokes"], smokes + 20)
        self.assertEqual(inv["lighters"], 1)
        self.assertEqual(d["daily"]["hunger"], 33)
        self.assertAlmostEqual(d["money"], 100 - sum(i["price"] for i in gs.ITEMS), places=2)
        d["money"] = 1
        self.assertFalse(gs.buy(d, "beer6")[0])

    def test_lotto_pays_back_about_half(self):
        for t in gs.TICKETS:
            back = sum(p * c for p, c in t["prizes"]) / t["price"]
            self.assertTrue(0.45 < back < 0.8, (t["id"], back))
        d = ow.new_save()
        d["money"] = 10000
        rng = random.Random(1)
        wins = 0
        for _ in range(500):
            ok, msg, prize = gs.scratch(d, "lucky7", rng)
            self.assertTrue(ok)
            wins += prize > 0
        self.assertTrue(60 < wins < 140, wins)     # about 1 in 5 wins something
        self.assertEqual(d["gas_station"]["tickets"], 500)
        self.assertEqual(max(t["prizes"][-1][0] for t in gs.TICKETS), 1000000)

    def test_sounds_are_uncompressed(self):
        for n in ("page_gas", "gas_beer", "gas_chips", "gas_crunch", "gas_candy", "gas_cigs", "gas_lighter",
                  "gas_scratch", "lotto_win", "taxi_horn", "taxi_door"):
            with wave.open(os.path.join(ow.SOUNDS_DIR, n + ".wav")) as w:
                self.assertEqual((w.getframerate(), w.getsampwidth()), (48000, 3), n)

    def test_cab_to_work_counts_as_in_person(self):
        d = ow.new_save()
        d["money"] = 100
        ok, msg = rides_food.take_ride(d, "cab", "work", 4.0, "Work")
        self.assertTrue(ok, msg)
        rides_food.ride_arrive(d, "work", "Work")
        c = d["daily"]["commute"]
        self.assertEqual((c["place"], c["stage"]), ("work", "inside"))
        self.assertTrue(c["at_work_day"])


if __name__ == "__main__":
    unittest.main()
