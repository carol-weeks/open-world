"""2.20.0: stores and colors, the Car Dealership, bicycles, Playground, Day Care, Nursery, Playroom,
School for the Blind and the Guide Dog School."""
import hashlib
import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import mall_world as mw  # noqa: E402
import world_more as wm  # noqa: E402
import city_life  # noqa: E402
import home_life  # noqa: E402

SOUNDS = os.path.join(ROOT, "sounds")


def wav_ok(name, longest=45.0):
    path = os.path.join(SOUNDS, name + ".wav")
    if not os.path.exists(path):
        return False
    with wave.open(path) as w:
        return w.getsampwidth() == 2 and w.getcomptype() == "NONE" and w.getframerate() == 44100 \
            and w.getnframes() / w.getframerate() <= longest


class StoresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mw.install(city_life, home_life)

    def test_160_new_stores_with_40_products_each(self):
        new = [s for s in city_life.MALL_STORES if s.get("dept") and s["dept"] not in ("blind", "adult")]
        self.assertEqual(len(new), 160)
        for s in city_life.MALL_STORES + city_life.TOWN_SHOPS:
            if s["id"] == "brightpath":
                continue
            self.assertGreaterEqual(len(s["items"]), 40, s["name"])
            self.assertEqual(len({i["name"] for i in s["items"]}), len(s["items"]), s["name"])

    def test_blind_store_has_160_products(self):
        s = city_life.find_store("brightpath")
        self.assertEqual(len(s["items"]), 160)
        self.assertEqual(len({i["name"] for i in s["items"]}), 160)
        self.assertEqual(len({i["category"] for i in s["items"]}), 8)

    def test_adult_boutique(self):
        s = city_life.find_store("velvetrose")
        self.assertEqual(len(s["items"]), 40)
        self.assertTrue(all(i.get("adult") for i in s["items"]))

    def test_main_street_has_more_shops(self):
        self.assertGreaterEqual(len(city_life.TOWN_SHOPS), 16)

    def test_colors(self):
        s = next(x for x in city_life.MALL_STORES if x["id"] == "shoes_premium")
        self.assertIn("Rainbow", mw.colors_for(s))
        self.assertEqual(len(mw.COLORS["vehicle"]), 20)

    def test_every_store_sound_is_an_uncompressed_wav(self):
        for s in city_life.MALL_STORES + city_life.TOWN_SHOPS:
            self.assertTrue(wav_ok(s["sound"]), s["sound"])


class DealershipTest(unittest.TestCase):
    def test_40_vehicles_each_with_its_own_sound(self):
        self.assertEqual(len(wm.VEHICLES), 40)
        self.assertEqual(len({v[0] for v in wm.VEHICLES}), 40)
        sizes = set()
        for v in wm.VEHICLES:
            self.assertTrue(wav_ok("veh_" + v[0]), v[0])
            self.assertTrue(wav_ok("veh_" + v[0] + "_loop"), v[0])
            with open(os.path.join(SOUNDS, f"veh_{v[0]}.wav"), "rb") as f:
                sizes.add(hashlib.sha256(f.read()).hexdigest())
        self.assertEqual(len(sizes), 40, "every vehicle recording is different")
        self.assertTrue(any(v[2] == 3 for v in wm.VEHICLES), "four wheelers and off-road")

    def test_vehicles_join_the_game(self):
        trucks = []
        wm.extend_vehicles(trucks)
        wm.extend_vehicles(trucks)
        self.assertEqual(len(trucks), 40)
        self.assertEqual(wm.sound_id_for_name("Trail Boss ATV Four Wheeler"), "trailboss")


class ParkTest(unittest.TestCase):
    def test_bikes_and_bike_path(self):
        d = {"life": {"health": 50, "mental": 50}}
        self.assertFalse(wm.ride_path(d, "2026-12-15")[0])
        self.assertTrue(wm.rent_bike(d, "2026-12-15")[0])
        ok, msg, seq = wm.ride_path(d, "2026-12-15")
        self.assertTrue(ok)
        self.assertEqual(len(seq), len(wm.BIKE_PATH))
        self.assertFalse(wm.ride_path(d, "2026-12-16")[0])
        self.assertTrue(wm.buy_bike(d, "tandem", "Red")[0])
        self.assertTrue(wm.ride_path(d, "2026-12-16")[0])

    def test_playground_has_everything(self):
        names = " ".join(p[1].lower() for p in wm.PLAYGROUND)
        for word in ("swing", "slide", "merry-go-round", "seesaw", "picnic", "monkey bars", "sandbox"):
            self.assertIn(word, names)
        kids = [{"name": "Ava"}, {"name": "Ben"}]
        report = wm.child_playground_report(kids)
        self.assertEqual([r[0] for r in report], ["Ava", "Ben"])

    def test_daycare(self):
        kid = {"name": "Ava", "care": 50}
        self.assertTrue(wm.daycare_drop({}, kid, "2026-12-15")[0])
        self.assertFalse(wm.daycare_drop({}, kid, "2026-12-15")[0])
        ok, msg = wm.daycare_pick({}, kid, "2026-12-15")
        self.assertTrue(ok)
        self.assertEqual(kid["care"], 60)


class RoomsTest(unittest.TestCase):
    def test_nursery(self):
        d = {}
        wm.nursery_paint(d, "Mint Green")
        wm.nursery_theme(d, "Under the Sea")
        self.assertTrue(wm.nursery_add(d, "crib")[0])
        self.assertFalse(wm.nursery_add(d, "crib")[0])
        msg, seq = wm.nursery_clean(d, "vacuum", "2026-12-15")
        self.assertIn("percent clean", msg)
        tour = wm.nursery_tour(d)
        self.assertIn("mint green", tour)
        self.assertIn("crib", tour)

    def test_playroom(self):
        d = {}
        self.assertFalse(wm.playroom_add(d, "ballpit")[0])
        self.assertTrue(wm.playroom_build(d)[0])
        self.assertTrue(wm.playroom_add(d, "ballpit")[0])
        kids = [{"name": "Ava", "care": 50}]
        ok, msg, seq = wm.playroom_play(d, kids)
        self.assertTrue(ok)
        self.assertEqual(kids[0]["care"], 58)


class BlindSchoolTest(unittest.TestCase):
    def test_courses(self):
        d = {}
        lesson = wm.course_lesson(d, "braille")
        self.assertIn("six dots", lesson[0])
        self.assertFalse(wm.answer_lesson(d, "braille", "Four")[0])
        for _ in range(len(wm.BLIND_COURSES[0][3])):
            lesson = wm.course_lesson(d, "braille")
            self.assertTrue(wm.answer_lesson(d, "braille", lesson[2])[0])
        self.assertIn("Braille reading", d["blind_school"]["certificates"])
        self.assertIsNone(wm.course_lesson(d, "braille"))

    def test_guide_dog(self):
        d = {"life": {}}
        self.assertFalse(wm.guide_choose(d, 0)[0])
        self.assertTrue(wm.guide_apply(d)[0])
        self.assertTrue(wm.guide_choose(d, 2)[0])
        self.assertFalse(wm.guide_walk(d)[0])
        for _ in wm.GUIDE_TRAINING:
            self.assertTrue(wm.guide_next_lesson(d)[0])
        self.assertTrue(d["guide_dog"]["graduated"])
        self.assertTrue(wm.guide_walk(d)[0])


class SoundsTest(unittest.TestCase):
    def test_every_new_sound_is_an_uncompressed_wav(self):
        names = set()
        for p in wm.PLAYGROUND:
            names.update(n for n, _t in p[3])
        for x in wm.PLAYROOM_ITEMS + wm.NURSERY_ITEMS:
            names.add(x[3])
        for c in wm.NURSERY_CLEAN:
            names.update(n for n, _t in c[3])
        for c in wm.BLIND_COURSES:
            names.update(n for n, _t in c[2])
        for t in wm.GUIDE_TRAINING:
            names.update(n for n, _t in t[3])
        names.update(s for _n, _t, s in wm.BIKE_PATH)
        names.update({"bike_bell", "dealer_door", "dealer_lock", "paint_brush", "daycare_room", "pg_park"})
        for n in sorted(names):
            self.assertTrue(wav_ok(n), n)


if __name__ == "__main__":
    unittest.main()
