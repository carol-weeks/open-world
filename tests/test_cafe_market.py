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


class HomeCookingTests(unittest.TestCase):
    """2.28.2: cooking at home for yourself and your family (no cafe, no customers)."""

    def new(self, money=1000):
        d = ow.new_save()
        d["money"] = money
        return d

    def play(self, d, misses=0):
        t = cm.request_task(d)
        for _ in range(misses):
            daily_life.task_press(t, "?")
        for s in list(t["steps"]):
            self.assertIn(daily_life.task_press(t, s["key"])[0], ("ok", "done"))
        return cm.finish_request(d, t["misses"])

    def test_alone_you_cook_for_yourself(self):
        d = self.new()
        self.assertEqual([p["who"] for p in cm.household(d)], ["you"])
        self.assertEqual([m["id"] for m in cm.home_dishes(d)], ["drip", "tea", "toast", "muffin"])
        ok, msg = cm.next_request(d, random.Random(1))
        self.assertTrue(ok)
        self.assertIn("making yourself", msg)
        self.assertIn("Groceries", msg)
        self.assertFalse(cm.next_request(d, random.Random(2))[0])
        t = cm.request_task(d)
        self.assertEqual(t["steps"][-1]["key"], "h")
        self.assertIn("table", t["steps"][-1]["prompt"])

    def test_cooking_for_yourself_fills_you_up_and_pays_nothing(self):
        d = self.new(100)
        daily_life.ensure(d)["hunger"] = 20
        d["home_cook"] = {"request": {"who": "you", "name": "You", "items": ["toast"]}}
        cm.ensure_home_cook(d)
        msg = self.play(d)
        self.assertIn("3 stars", msg)
        self.assertEqual(daily_life.ensure(d)["hunger"], 30)
        self.assertEqual(d["money"], 100)          # groceries are paid by the window before cooking
        self.assertEqual(d["home_cook"]["dishes"], 1)
        self.assertIsNone(d["home_cook"]["request"])
        self.assertNotIn("tip", msg.lower())

    def test_family_asks_too(self):
        d = self.new()
        d["spouse"] = "Josh"
        d["children"] = [{"name": "Lily", "days": 150, "care": 70}, {"name": "Baby Sam", "days": 10, "care": 80},
                         {"name": "Tom", "days": 450, "care": 70}]
        names = [p["name"] for p in cm.household(d)]
        self.assertEqual(names, ["You", "Josh", "Lily", "Tom"])     # babies under one do not ask
        cm.buy_kitchen_item(d, "espresso")
        for seed in range(60):
            d["home_cook"]["request"] = None
            cm.next_request(d, random.Random(seed))
            req = d["home_cook"]["request"]
            if req["name"] == "Lily":
                self.assertFalse({"drip", "latte"} & set(req["items"]), "no coffee for a 5 year old")
        d["home_cook"]["request"] = {"who": "child", "name": "Lily", "items": ["cocoa"]}
        msg = self.play(d)
        self.assertIn("Lily loves it", msg)
        self.assertEqual(d["children"][0]["care"], 75)
        self.assertEqual(d["home_cook"]["family_meals"], 1)
        self.assertIn("Josh comes into the kitchen", cm.request_words({"who": "spouse", "name": "Josh", "items": ["tea"]}))

    def test_mistakes_lower_the_stars(self):
        d = self.new()
        d["home_cook"] = {"request": {"who": "you", "name": "You", "items": ["tea"]}}
        self.assertIn("1 star", self.play(d, misses=3))

    def test_appliances_and_comforts(self):
        d = self.new(1000)
        self.assertTrue(cm.buy_kitchen_item(d, "espresso")[0])
        self.assertIn("latte", [m["id"] for m in cm.home_dishes(d)])
        self.assertNotIn("latte", [m["id"] for m in cm.home_dishes(d, grown_up=False)])
        self.assertFalse(cm.buy_kitchen_item(d, "espresso")[0])
        cm.buy_kitchen_item(d, "table")
        self.assertEqual(cm.joy(d), 2)
        poor = self.new(5)
        self.assertFalse(cm.buy_kitchen_item(poor, "griddle")[0])
        self.assertEqual(poor["money"], 5)

    def test_level_up_after_ten_dishes(self):
        d = self.new()
        for _ in range(10):
            d["home_cook"] = d.get("home_cook", {})
            d["home_cook"]["request"] = {"who": "you", "name": "You", "items": ["tea"]}
            msg = self.play(d)
        self.assertIn("level 2 home cook", msg)

    def test_old_cafe_saves_move_over(self):
        d = self.new(10)
        d["cafe"] = {"served": 12, "stars": 30, "upgrades": ["espresso", "lights", "tip_jar"],
                     "order": {"customer": "x", "items": ["drip"]}}
        h = cm.ensure_home_cook(d)
        self.assertNotIn("cafe", d)
        self.assertEqual((h["dishes"], h["stars"], h["items"], h["request"]), (12, 30, ["espresso"], None))
        self.assertEqual(d["money"], 105)          # 80 + 15 for the cafe decorations
        cm.ensure_home_cook(d)
        self.assertEqual(d["money"], 105)          # only once

    def test_every_step_has_a_real_sound(self):
        for m in cm.HOME_DISHES:
            for s in m["steps"]:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", s["sound"] + ".wav")), s["sound"])
                self.assertTrue(len(s["key"]) == 1 and s["key"].isalpha() and s["key"] != "h", m["id"])
        for u in cm.HOME_KITCHEN_ITEMS:
            self.assertTrue(u["id"] in {m["needs"] for m in cm.HOME_DISHES} or u["joy"] > 0, u["id"])

    def test_no_cafe_words_left(self):
        words = " ".join([cm.HOME_COOK_NAME] + [m["name"] for m in cm.HOME_DISHES] +
                         [u["name"] + u["about"] for u in cm.HOME_KITCHEN_ITEMS]).lower()
        for w in ("cafe", "customer", "tip", "counter", "sale"):
            self.assertNotIn(w, words)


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
