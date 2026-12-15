"""2.19.0: the Closet and Put Things Away."""
import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import home_life as hl  # noqa: E402
import city_life  # noqa: E402


def save():
    return {"city_life": {"owned_items": {}}, "life": {"energy": 50, "health": 50, "mental": 50}, "home": {}}


class PlacesTest(unittest.TestCase):
    def test_things_go_where_they_belong(self):
        cases = {("Blue Jeans", "clothing"): "closet", ("Running Shoes", "shoes"): "shoes",
                 ("Milk, Eggs & Bacon Pack (6 meals)", "grocery"): "fridge", ("Bag of Ground Coffee (10 pots)", "grocery"): "pantry",
                 ("Teddy Bear", "toys"): "toybox", ("Cozy Leggings", "clothing"): "closet", ("Satin Pajama Set", "lingerie"): "dresser",
                 ("Hair Dryer", "beauty"): "bathroom", ("Potted Fruit Tree", "garden"): "garage", ("Coffee Maker", "home"): "kitchen",
                 ("Daily Vitamins", "pharmacy"): "medicine", ("Washer and Dryer", "appliances"): "laundry",
                 ("Talking Watch", "jewelry"): "jewelry", ("Cookbook", "books"): "bookshelf"}
        for (name, store), want in cases.items():
            self.assertEqual(hl.place_for(name, store), want, name)

    def test_every_store_item_has_a_place(self):
        for s in city_life.MALL_STORES + city_life.TOWN_SHOPS:
            for it in s["items"]:
                self.assertIn(hl.place_for(it["name"], s["id"]), hl.PLACE_NAMES, it["name"])

    def test_every_sound_is_an_uncompressed_wav(self):
        names = {n for p in hl.PLACES for n in p[2:]} | {"shopping_bag", "get_dressed", "hangers"}
        for n in names:
            with wave.open(os.path.join(ROOT, "sounds", n + ".wav")) as w:
                self.assertEqual(w.getsampwidth(), 2, n)
                self.assertEqual(w.getcomptype(), "NONE", n)


class PutAwayTest(unittest.TestCase):
    def test_bags_put_away_and_look(self):
        d = save()
        hl.add_to_bags(d, "Blue Jeans", "clothing")
        hl.add_to_bags(d, "Milk, Eggs & Bacon Pack (6 meals)", "grocery")
        hl.add_to_bags(d, "Teddy Bear", "toys")
        ok, msg, seq = hl.put_away(d, 0)
        self.assertTrue(ok)
        self.assertIn("bedroom closet", msg)
        self.assertEqual(seq[1][0], "hangers")
        ok, msg, _s = hl.put_away(d, 0, "pantry")
        self.assertIn("usually goes in the fridge", msg)
        ok, msg, _s = hl.put_all_away(d)
        self.assertTrue(ok)
        self.assertEqual(d["home_life"]["bags"], [])
        self.assertIn("Teddy Bear", hl.look_in(d, "toybox"))
        self.assertIn("empty", hl.look_in(d, "garage"))
        self.assertFalse(hl.put_all_away(d)[0])
        ok, _msg = hl.take_out(d, "toybox", "Teddy Bear")
        self.assertTrue(ok)
        self.assertEqual(len(d["home_life"]["bags"]), 1)

    def test_old_purchases_are_already_put_away(self):
        d = save()
        d["city_life"]["owned_items"] = {"clothing:Winter Coat": 1, "shoes:Work Boots": 2}
        h = hl.ensure(d)
        self.assertEqual(h["stored"]["closet"], ["Winter Coat"])
        self.assertEqual(h["stored"]["shoes"], ["Work Boots", "Work Boots"])
        self.assertEqual(h["bags"], [])

    def test_shop_purchases_go_in_bags(self):
        d = save()
        hl.install(city_life)
        store = city_life.find_store("clothing")
        city_life.apply_item(d, store, store["items"][0])
        self.assertEqual(d["home_life"]["bags"][0]["name"], store["items"][0]["name"])
        furn = city_life.find_store("furniture")
        city_life.apply_item(d, furn, furn["items"][0])
        self.assertEqual(len(d["home_life"]["bags"]), 1)
        self.assertIn(furn["items"][0]["name"], d["home_life"]["stored"]["living"])


class ClosetTest(unittest.TestCase):
    def test_starter_clothes_and_getting_dressed(self):
        d = save()
        self.assertGreaterEqual(len(hl.outfits(d)), 12)
        self.assertGreaterEqual(len(hl.shoes(d)), 8)
        ok, msg, seq = hl.get_dressed(d, 2, 2)
        self.assertTrue(ok)
        self.assertIn("sunday best", msg)
        self.assertIn("black dress shoes", hl.wearing(d))
        self.assertFalse(hl.get_dressed(d, 99, 0)[0])

    def test_bought_clothes_show_up_once_put_away(self):
        d = save()
        hl.add_to_bags(d, "Winter Coat", "clothing")
        hl.add_to_bags(d, "Work Boots", "shoes")
        self.assertNotIn("Winter Coat", [n for n, _w in hl.outfits(d)])
        hl.put_all_away(d)
        self.assertIn("Winter Coat", [n for n, _w in hl.outfits(d)])
        self.assertIn("Work Boots", [n for n, _w in hl.shoes(d)])


if __name__ == "__main__":
    unittest.main()
