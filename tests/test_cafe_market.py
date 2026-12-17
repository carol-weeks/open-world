#!/usr/bin/env python3
"""2.28.0: Little Kettle Cafe (Kitchen tab), Coffee Shops, Flea Markets and Antique Stores."""

import ast
import glob
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import cafe_market as cm  # noqa: E402
import city_life  # noqa: E402
import daily_life  # noqa: E402


def all_market_items():
    return [(m, v, it) for m in cm.MARKETS for v in m["vendors"] for it in v["items"]]


class CafeGameTests(unittest.TestCase):
    def new(self, money=1000):
        d = ow.new_save()
        d["money"] = money
        return d

    def play(self, d, misses=0):
        t = cm.order_task(d)
        for _ in range(misses):
            daily_life.task_press(t, "?")
        for s in list(t["steps"]):
            self.assertIn(daily_life.task_press(t, s["key"])[0], ("ok", "done"))
        return cm.finish_order(d, t["misses"])

    def test_starting_menu_and_order(self):
        d = self.new()
        self.assertEqual([m["id"] for m in cm.cafe_menu(d)], ["drip", "tea", "toast", "muffin"])
        ok, msg = cm.next_customer(d, random.Random(1))
        self.assertTrue(ok)
        self.assertIn("would like", msg)
        ok, again = cm.next_customer(d, random.Random(2))
        self.assertFalse(ok)
        self.assertIn("still waiting", again)
        t = cm.order_task(d)
        self.assertEqual(t["steps"][-1]["key"], "h")

    def test_perfect_order_pays_profit_and_tip(self):
        d = self.new(100)
        cm.next_customer(d, random.Random(3))
        total = cm.order_total(d["cafe"]["order"])
        msg = self.play(d)
        self.assertIn("3 stars", msg)
        tip = round(total * 0.20, 2)
        self.assertAlmostEqual(d["money"], round(100 + total - round(total * cm.SUPPLY_SHARE, 2) + tip, 2))
        self.assertIsNone(d["cafe"]["order"])
        self.assertEqual(d["cafe"]["served"], 1)

    def test_mistakes_lower_the_tip(self):
        d = self.new(0)
        cm.next_customer(d, random.Random(4))
        msg = self.play(d, misses=3)
        self.assertIn("1 star", msg)
        self.assertIn("tip $0.00", msg)

    def test_upgrades_unlock_menu_and_tips(self):
        d = self.new(1000)
        ok, _ = cm.buy_upgrade(d, "espresso")
        self.assertTrue(ok)
        self.assertIn("latte", [m["id"] for m in cm.cafe_menu(d)])
        self.assertFalse(cm.buy_upgrade(d, "espresso")[0])
        cm.buy_upgrade(d, "lights")
        self.assertEqual(cm.tip_bonus(d), 10)
        poor = self.new(5)
        self.assertFalse(cm.buy_upgrade(poor, "griddle")[0])
        self.assertEqual(poor["money"], 5)

    def test_level_up_after_ten(self):
        d = self.new(0)
        rng = random.Random(5)
        for _ in range(10):
            cm.next_customer(d, rng)
            msg = self.play(d)
        self.assertIn("level 2", msg)
        self.assertEqual(cm.cafe_level(d), 2)

    def test_every_menu_step_has_a_real_sound(self):
        for m in cm.CAFE_MENU:
            for s in m["steps"]:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", s["sound"] + ".wav")), s["sound"])
            keys = [s["key"] for s in m["steps"]]
            self.assertTrue(all(len(k) == 1 and k.isalpha() for k in keys), m["id"])
        for u in cm.CAFE_UPGRADES:
            self.assertTrue(u["id"] in {m["needs"] for m in cm.CAFE_MENU} or u["tip"] > 0, u["id"])


class CoffeeShopTests(unittest.TestCase):
    def test_six_shops_with_their_own_menus(self):
        self.assertEqual(len(cm.COFFEE_SHOPS), 6)
        for s in cm.COFFEE_SHOPS:
            self.assertEqual(len(s["items"]), 8, s["id"])

    def test_enjoy_and_punch_card(self):
        d = ow.new_save()
        shop = cm.COFFEE_SHOP_BY_ID["night_owl"]
        item = shop["items"][0]
        d["life"]["energy"] = 50
        msg = cm.enjoy(d, shop, item, item["price"])
        self.assertIn("more awake", msg)
        self.assertEqual(d["life"]["energy"], 60)
        for _ in range(8):
            cm.enjoy(d, shop, item, item["price"])
        self.assertEqual(cm.coffee_price(d, shop, item), 0)
        self.assertIn("Free with your punch card", cm.enjoy(d, shop, item, 0))
        self.assertEqual(cm.coffee_price(d, shop, item), item["price"])
        other = cm.COFFEE_SHOP_BY_ID["blue_heron"]
        self.assertEqual(cm.coffee_price(d, other, other["items"][0]), other["items"][0]["price"])

    def test_food_fills_you_up(self):
        d = ow.new_save()
        daily_life.ensure(d)["hunger"] = 20
        shop = cm.COFFEE_SHOP_BY_ID["night_owl"]
        panini = next(i for i in shop["items"] if "Panini" in i["name"])
        cm.enjoy(d, shop, panini, panini["price"])
        self.assertEqual(daily_life.ensure(d)["hunger"], 42)


class MarketTests(unittest.TestCase):
    def test_markets_and_vendors(self):
        flea = [m for m in cm.MARKETS if m["kind"] == "flea"]
        antique = [m for m in cm.MARKETS if m["kind"] == "antique"]
        self.assertEqual(len(flea), 2)
        self.assertEqual(len(antique), 3)
        for m in cm.MARKETS:
            self.assertGreaterEqual(len(m["vendors"]), 4, m["id"])
            for v in m["vendors"]:
                self.assertEqual(len(v["items"]), 8, v["id"])

    def test_every_product_name_is_unique_in_the_whole_game(self):
        mine = [it["name"] for _m, _v, it in all_market_items()] + \
               [it["name"] for s in cm.COFFEE_SHOPS for it in s["items"]]
        self.assertEqual(len(mine), len(set(mine)))
        elsewhere = set()
        for path in glob.glob(os.path.join(ROOT, "*.py")):
            if os.path.basename(path) == "cafe_market.py":
                continue
            for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    elsewhere.add(node.value.strip().lower())
                    elsewhere.update(p.strip().lower() for p in node.value.split(";"))
        for _kind, store in city_life.all_stores():
            elsewhere.update(i["name"].lower() for i in store["items"])
        clash = [n for n in mine if n.lower() in elsewhere]
        self.assertEqual(clash, [])

    def test_haggle_once(self):
        d = ow.new_save()
        m = cm.MARKET_BY_ID["riverside"]
        v = m["vendors"][0]
        it = v["items"][1]
        ok, msg = cm.haggle(d, m, v, it)
        self.assertTrue(ok)
        self.assertEqual(cm.market_price(d, m, v, it), round(it["price"] * 0.85, 2))
        self.assertFalse(cm.haggle(d, m, v, it)[0])

    def test_firm_prices(self):
        d = ow.new_save()
        m = cm.MARKET_BY_ID["riverside"]
        v = next(x for x in m["vendors"] if x["haggle"] == 0)
        ok, msg = cm.haggle(d, m, v, v["items"][0])
        self.assertFalse(ok)
        self.assertIn("firm", msg)
        self.assertEqual(cm.market_price(d, m, v, v["items"][0]), v["items"][0]["price"])

    def test_antiques_are_one_of_a_kind(self):
        d = ow.new_save()
        m = cm.MARKET_BY_ID["grandfather_oak"]
        v = m["vendors"][1]
        it = next(i for i in v["items"] if i.get("furniture"))
        msg = cm.bought(d, m, v, it, it["price"])
        self.assertIn("delivered to your home", msg)
        self.assertTrue(cm.is_sold(d, m, v, it))
        self.assertIn("sold", cm.item_words(d, m, v, it))
        self.assertFalse(cm.haggle(d, m, v, it)[0])
        flea = cm.MARKET_BY_ID["railyard"]
        fv = flea["vendors"][0]
        cm.bought(d, flea, fv, fv["items"][0], 1)
        self.assertFalse(cm.is_sold(d, flea, fv, fv["items"][0]))

    def test_gifts_go_to_inventory(self):
        d = ow.new_save()
        m = cm.MARKET_BY_ID["railyard"]
        v = next(x for x in m["vendors"] if x["id"] == "mama_lous_jewelry")
        before = d["inventory"].get("gifts", 0)
        cm.bought(d, m, v, v["items"][0], 18)
        self.assertEqual(d["inventory"]["gifts"], before + 1)


if __name__ == "__main__":
    unittest.main()
