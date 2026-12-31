#!/usr/bin/env python3
"""2.41.0: AI helicopters, and vehicles that Sona AI delivers.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import ai_garage as g  # noqa: E402
import bots  # noqa: E402
import home_visits  # noqa: E402
import market  # noqa: E402

TRUCKS = ["Starter", "Red Car", "Blue Van"]
CARS = [("Red Car", 20000), ("Blue Van", 30000)]


def new(cash=1000000):
    return {"money": cash, "city": "Ironport", "owned": [0], "truck": 0, "stats": {"earned": 0}}


class Helicopters(unittest.TestCase):
    def test_buy_fly_charge_sell(self):
        d = new()
        self.assertFalse(g.fly_heli(d, "hopper", "Westbrook", 5)[0])
        self.assertTrue(g.buy_heli(d, "hopper")[0])
        self.assertFalse(g.buy_heli(d, "hopper")[0])
        self.assertEqual(d["money"], 915000)
        self.assertFalse(g.fly_heli(d, "hopper", "Ironport", 0)[0])
        self.assertTrue(g.fly_heli(d, "hopper", "Westbrook", 10)[0])
        self.assertEqual((d["city"], d["money"], g.state(d)["helis"]["hopper"]["charge"]), ("Westbrook", 915000, 60))
        self.assertTrue(g.fly_heli(d, "hopper", "Ironport", 10, True)[0])
        self.assertEqual((d["money"], d["stats"]["earned"]), (915900, 900))
        self.assertIn("Charge it first", g.fly_heli(d, "hopper", "Westbrook", 10)[1])
        self.assertIn("too far", g.fly_heli(d, "hopper", "Westbrook", 26)[1])
        g.charge_heli(d, "hopper")
        self.assertEqual(d["money"], 915900 - 80 * g.CHARGE_PRICE)
        self.assertFalse(g.charge_heli(d, "hopper")[0])
        g.sell_heli(d, "hopper")
        self.assertEqual((d["money"], g.state(d)["helis"]), (915580 + 51000, {}))

    def test_no_money(self):
        d = new(100)
        self.assertFalse(g.buy_heli(d, "nova")[0])
        self.assertFalse(g.order(d, CARS, TRUCKS, "Red Car", "buy", "drive")[0])
        self.assertEqual(d["money"], 100)

    def test_every_helicopter_and_vehicle_talks(self):
        for h in g.HELIS:
            for what in ("mine", "work", "wait"):
                self.assertTrue(bots.voice(h["id"], what)[1].startswith(g.short(h) + " says"))
        for n in ("heli_start", "heli_fly", "heli_land"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", n + ".wav")))


class Vehicles(unittest.TestCase):
    def test_buy_comes_by_itself_and_goes_back_for_all_the_money(self):
        d = new()
        self.assertTrue(g.order(d, CARS, TRUCKS, "Red Car", "buy", "drive", 1000)[0])
        self.assertFalse(g.order(d, CARS, TRUCKS, "Red Car", "buy", "drive", 1000)[0])
        self.assertEqual(g.update(d, TRUCKS, 1010), [])
        self.assertEqual(g.update(d, TRUCKS, 1061)[0][1], "arrived")
        self.assertEqual((d["owned"], d["money"]), ([0, 1], 980000))
        d["truck"] = 1
        self.assertTrue(g.give_back(d, TRUCKS, "Red Car", 2000)[0])
        self.assertEqual((d["owned"], d["truck"], d["money"]), ([0], 0, 1000000))

    def test_too_late_to_return(self):
        d = new()
        g.order(d, CARS, TRUCKS, "Red Car", "buy", "drive", 1000)
        g.update(d, TRUCKS, 1061)
        g.update(d, TRUCKS, 1061 + 7 * g.DAY + 5)
        self.assertFalse(g.give_back(d, TRUCKS, "Red Car", 1061 + 7 * g.DAY + 9)[0])
        self.assertEqual(d["owned"], [0, 1])

    def test_try_then_buy(self):
        d = new()
        g.order(d, CARS, TRUCKS, "Blue Van", "try", "heli", 1000)
        self.assertEqual(d["money"], 1000000 - 600 - 750)
        self.assertEqual(g.update(d, TRUCKS, 1026)[0][1], "heli")
        lists = types.SimpleNamespace(TRUCKS=[(n, 1, 5000) for n in TRUCKS], CORVETTE_NAME="", CORVETTE_VALUE=0, HOMES=[], BOATS=[],
                                      BIKES=[], STORE_ITEMS=[], MALL_ITEMS=[], COMBAT_GEAR=[], PLAYROOM_ITEMS=[], ROOM_NURSERY_ITEMS=[])
        self.assertEqual(market.sellables(d, lists), [], "a vehicle on trial can not be sold")
        self.assertTrue(g.keep(d, CARS, TRUCKS, "Blue Van", 2000)[0])
        self.assertEqual(d["money"], 1000000 - 30000 - 750)
        self.assertEqual(len(market.sellables(d, lists)), 1)

    def test_a_trial_ends_by_itself_but_not_while_driving(self):
        d = new()
        g.order(d, CARS, TRUCKS, "Red Car", "try", "pickup", 1000)
        self.assertFalse(g.pick_up(d, TRUCKS, 1001)[0])
        self.assertEqual(g.update(d, TRUCKS, 1016)[0][1], "ready")
        self.assertEqual(g.update(d, TRUCKS, 1017), [], "said only once")
        self.assertTrue(g.pick_up(d, TRUCKS, 1020)[0])
        d["truck"], late = 1, 1020 + 3 * g.DAY + 1
        self.assertEqual(g.update(d, TRUCKS, late, busy=True), [])
        self.assertEqual(g.update(d, TRUCKS, late)[0][1], "gone")
        self.assertEqual((d["owned"], d["truck"], d["money"]), ([0], 0, 1000000 - 400))

    def test_cancel_and_sold(self):
        d = new()
        g.order(d, CARS, TRUCKS, "Red Car", "buy", "heli", 1000)
        g.give_back(d, TRUCKS, "Red Car", 1001)
        self.assertEqual((d["money"], g.my_rows(d, TRUCKS, 1002)), (1000000, []))
        g.order(d, CARS, TRUCKS, "Red Car", "buy", "drive", 1000)
        g.update(d, TRUCKS, 1061)
        self.assertEqual(len(g.my_rows(d, TRUCKS, 1062)), 1)
        d["owned"].remove(1)                    # sold on the Marketplace, then bought again elsewhere
        g.my_rows(d, TRUCKS, 1063)
        d["owned"].append(1)
        self.assertFalse(g.give_back(d, TRUCKS, "Red Car", 1064)[0], "no money back for a vehicle that was sold")

    def test_food_by_helicopter(self):
        o = {"place": "X", "item": "Tacos", "courier": "heli"}
        self.assertIn("helicopter", home_visits.food_steps(o, ai=True)[2])
        d = {}
        self.assertIn("AI helicopter", home_visits.food_arrives(d, o, home=True, ai=True)[0])
        self.assertIn("helicopter", home_visits.answer_door(d, True)[1])
        self.assertEqual(bots.courier(o), "heli")


if __name__ == "__main__":
    unittest.main()
