#!/usr/bin/env python3
"""2.25.0: electric vehicles and the marketplace (sell what you own)."""

import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import market  # noqa: E402
import rides_food  # noqa: E402
import types  # noqa: E402


def lists():
    return types.SimpleNamespace(
        TRUCKS=ow.TRUCKS, HOMES=ow.HOMES, BOATS=ow.fun_world.BOATS, BIKES=ow.world_more.BIKES,
        STORE_ITEMS=ow.STORE_ITEMS, MALL_ITEMS=ow.MALL_ITEMS, COMBAT_GEAR=ow.COMBAT_GEAR,
        find_store=ow.city_life.find_store, PLAYROOM_ITEMS=ow.world_more.PLAYROOM_ITEMS,
        ROOM_NURSERY_ITEMS=ow.world_more.NURSERY_ITEMS, CORVETTE_NAME=rides_food.CORVETTE_NAME,
        CORVETTE_VALUE=rides_food.CORVETTE_VALUE, GIVEN_CARS=rides_food.GIVEN_CARS)


class MarketTests(unittest.TestCase):
    def test_evs_are_last_with_their_own_sounds(self):
        names = [t[0] for t in ow.TRUCKS]
        late = len(ow.rides_food.LATE_FREE_CARS)      # 2.33.1: the Trans Am comes after the EVs
        self.assertEqual(names[-len(market.EVS) - late:-late], [e[1] for e in market.EVS])
        kinds = set()
        for e in market.EVS:
            k = ow.vehicle_sound_kind(names.index(e[1]))
            kinds.add(k)
            for f in (k, k + "_loop"):
                with wave.open(os.path.join(ow.SOUNDS_DIR, f + ".wav")) as w:
                    self.assertEqual((w.getframerate(), w.getsampwidth()), (44100, 2), f)
        self.assertEqual(len(kinds), len(market.EVS))
        for f in ("veh_corvette68_ev", "veh_corvette68_ev_loop", "page_market"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, f + ".wav")), f)

    def test_sell_vehicles_but_not_the_one_you_drive(self):
        d = ow.new_save()
        g = lists()
        keys = {x["key"] for x in market.sellables(d, g)}
        self.assertNotIn(f"veh:{d['truck']}", keys)
        viper = next(i for i, t in enumerate(ow.TRUCKS) if t[0] == "Dodge Viper")
        m = d["money"]
        ok, msg = market.sell(d, g, f"veh:{viper}")
        self.assertTrue(ok, msg)
        self.assertNotIn(viper, d["owned"])
        self.assertAlmostEqual(d["money"], m + 95000 * 0.6, places=2)
        rides_food.give_everyone(d, ow.TRUCKS)
        self.assertNotIn(viper, d["owned"], "a sold free car is not given back")

    def test_sell_all_kinds_of_things(self):
        d = ow.new_save()
        g = lists()
        house = next(h for h in ow.HOMES if h["id"] != "apt")
        d["home"]["owned"] = ["apt", house["id"]]
        d["home"]["active"] = "apt"
        d["home"]["furniture"] = [next(i["id"] for i in ow.STORE_ITEMS if i["kind"] == "furniture")]
        d["inventory"]["mall_items"] = [ow.MALL_ITEMS[0]["id"]]
        d["combat"]["gear"] = ["mma_belt"] if any(x["id"] == "mma_belt" for x in ow.COMBAT_GEAR) else [ow.COMBAT_GEAR[0]["id"]]
        d["combat"]["max_hp"] = 125
        d.setdefault("marina", {})["boats"] = [ow.fun_world.BOATS[0]["id"]]
        ow.world_more.ensure_bikes(d)["owned"] = [{"id": ow.world_more.BIKES[0][0], "color": "Red"}]
        store = ow.city_life.MALL_STORES[0]
        d["city_life"]["owned_items"] = {f"{store['id']}:{store['items'][0]['name']}": 2}
        rooms = ow.world_more.ensure_rooms(d)
        rooms["playroom"]["items"] = [ow.world_more.PLAYROOM_ITEMS[0][0]]
        rooms["nursery"]["items"] = [ow.world_more.NURSERY_ITEMS[0][0]]
        kinds = {x["key"].split(":")[0] for x in market.sellables(d, g)}
        self.assertEqual(kinds, {"veh", "home", "boat", "bike", "furn", "mall", "gear", "shop", "play", "nurs"})
        start = d["money"]
        while True:
            left = [x for x in market.sellables(d, g) if not x["key"].startswith("veh:")]
            if not left:
                break
            ok, msg = market.sell(d, g, left[0]["key"])
            self.assertTrue(ok, msg)
        self.assertGreater(d["money"], start)
        self.assertEqual(d["home"]["owned"], ["apt"], "the home you live in is never sold")
        self.assertEqual(d["city_life"]["owned_items"], {})
        self.assertEqual(d["combat"]["max_hp"], 100 if "mma_belt" in [x["id"] for x in ow.COMBAT_GEAR] else 125)
        self.assertEqual(d["market"]["sold"], 10)

    def test_cannot_sell_the_home_you_live_in(self):
        d = ow.new_save()
        house = next(h for h in ow.HOMES if h["id"] != "apt")
        d["home"]["owned"] = [house["id"]]
        d["home"]["active"] = house["id"]
        self.assertFalse(any(x["key"].startswith("home:") for x in market.sellables(d, lists())))

    def test_sold_corvette_stays_sold(self):
        d = ow.new_save()
        d["home"]["owned"] = ["maple_house"]
        rides_food.give_home_corvette(d, ow.TRUCKS)
        cv = rides_food.corvette_index(ow.TRUCKS)
        ok, _msg = market.sell(d, lists(), f"veh:{cv}")
        self.assertTrue(ok)
        self.assertFalse(rides_food.give_home_corvette(d, ow.TRUCKS))
        self.assertNotIn(cv, d["owned"])


if __name__ == "__main__":
    unittest.main()
