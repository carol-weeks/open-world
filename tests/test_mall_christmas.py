# Open World 2.22.0 tests: 160 different stores and Christmas at the mall.
import os
import sys
import unittest
import wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import christmas  # noqa: E402
import holidays  # noqa: E402
import mall_world  # noqa: E402


class MallStores(unittest.TestCase):
    def test_160_stores_40_different_products(self):
        stores = mall_world.build_mall_stores()
        self.assertEqual(len(stores), 160)
        names = []
        for s in stores:
            self.assertEqual(len(s["items"]), 40, s["name"])
            names += [i["name"].lower() for i in s["items"]]
        self.assertEqual(len(names), 6400)
        self.assertEqual(len(set(names)), 6400, "no product is sold in two stores")

    def test_every_store_has_a_specialty_and_label(self):
        for s in mall_world.build_mall_stores():
            self.assertTrue(s["specialty"])
            self.assertIn(s["specialty"], mall_world.shop_label(s))

    def test_departments_still_group_four_stores(self):
        stores = mall_world.build_mall_stores()
        depts = mall_world.departments(stores)
        self.assertEqual(len(depts), 40)
        for d in depts:
            self.assertEqual(sum(1 for s in stores if s["kind"] == d), 4)

    def test_touch_tone_blind_store_has_200_of_its_own(self):
        t = mall_world.build_touch_tone_store()
        names = {i["name"].lower() for i in t["items"]}
        self.assertEqual(len(t["items"]), 200)
        self.assertEqual(len(names), 200)
        self.assertFalse(names & {i["name"].lower() for i in mall_world.build_blind_store()["items"]})
        self.assertEqual(len(mall_world.TOUCH_TONE_CATEGORIES), 10)
        self.assertEqual(t["kind"], mall_world.build_blind_store()["kind"])   # same department as Bright Path

    def test_adult_store_has_40(self):
        self.assertEqual(len(mall_world.build_adult_store()["items"]), 40)


class Christmas(unittest.TestCase):
    def test_season(self):
        self.assertTrue(christmas.in_season("2026-12-15"))
        self.assertTrue(christmas.in_season("2027-01-06"))
        self.assertTrue(christmas.in_season("2026-11-20"))
        self.assertFalse(christmas.in_season("2026-11-19"))
        self.assertFalse(christmas.in_season("2026-07-04"))
        self.assertTrue(christmas.in_season("2026-07-04", "on"))
        self.assertFalse(christmas.in_season("2026-12-25", "off"))

    def test_days_until(self):
        self.assertEqual(christmas.days_until_christmas("2026-12-15"), 10)
        self.assertEqual(christmas.days_until_christmas("2026-12-26"), 364)
        self.assertIn("10 days", christmas.mall_greeting("2026-12-15"))

    def test_playlist_cycles_all_carols(self):
        pl = christmas.carol_playlist(3)
        self.assertEqual(sorted(pl), sorted(christmas.CAROLS))
        self.assertEqual(pl[0], christmas.CAROL_ORDER[3])

    def test_santa_bell_wrap(self):
        d = {"money": 30, "inventory": {}}
        ok, msg = christmas.visit_santa(d)
        self.assertTrue(ok)
        self.assertIn("Ho ho ho", msg)
        self.assertEqual(d["money"], 15)
        self.assertTrue(christmas.give_to_bell_ringer(d, 5)[0])
        self.assertEqual(d["christmas"]["given"], 5)
        self.assertTrue(christmas.wrap_gift(d)[0])
        self.assertEqual(d["money"], 5)
        self.assertFalse(christmas.visit_santa(d)[0])
        self.assertFalse(christmas.give_to_bell_ringer(d, 50)[0])

    def test_decorations_go_around(self):
        t0, _ = christmas.decoration(0)
        tn, _ = christmas.decoration(len(christmas.DECORATIONS))
        self.assertEqual(t0, tn)
        self.assertIn("1 of", t0)

    def test_sounds_are_uncompressed_wav(self):
        snd = os.path.join(HERE, "sounds")
        files = [os.path.join(snd, n + ".wav") for n in christmas.all_sounds()]
        files += [os.path.join(snd, "music", n + ".wav") for n in christmas.CAROLS]
        for f in files:
            self.assertTrue(os.path.exists(f), f)
            with wave.open(f) as w:
                self.assertEqual(w.getframerate(), 48000, f)
                self.assertEqual(w.getsampwidth(), 3, f)
                self.assertEqual(w.getcomptype(), "NONE", f)


class Holidays(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(holidays.easter_date(2026).isoformat(), "2026-04-05")
        self.assertEqual(holidays.easter_date(2027).isoformat(), "2027-03-28")
        self.assertEqual(holidays.thanksgiving_date(2026).isoformat(), "2026-11-26")
        for day, want in [("2026-01-02", "new_year"), ("2026-02-14", "valentines"), ("2026-03-17", "st_patricks"),
                          ("2026-04-04", "easter"), ("2026-07-04", "july4"), ("2026-10-15", "halloween"),
                          ("2026-11-26", "thanksgiving"), ("2026-11-27", "christmas"), ("2026-12-15", "christmas"),
                          ("2026-12-31", "new_year"), ("2026-08-20", None)]:
            self.assertEqual(holidays.holiday_for_date(day), want, day)

    def test_choose_holiday(self):
        self.assertEqual(holidays.current("halloween", "2026-12-15"), "halloween")
        self.assertIsNone(holidays.current("none", "2026-12-15"))
        self.assertEqual(holidays.current("auto", "2026-12-15"), "christmas")
        self.assertEqual([c[0] for c in holidays.SETTING_CHOICES][0], "auto")
        self.assertEqual(len(holidays.ORDER), 8)

    def test_every_holiday_has_decorations_music_and_activity(self):
        for hid in holidays.ORDER:
            h = holidays.HOLIDAYS[hid]
            self.assertGreaterEqual(len(h["decorations"]), 6, hid)
            self.assertGreaterEqual(len(h["music"]), 3, hid)
            if hid != "christmas":
                self.assertTrue(h["activity"], hid)
            for slug in h["music"]:
                self.assertNotEqual(holidays.song_title(slug), "", slug)

    def test_activity(self):
        d = {"money": 20}
        ok, msg, snd = holidays.do_activity(d, "thanksgiving")
        self.assertTrue(ok)
        self.assertEqual(d["money"], 10)
        self.assertEqual(d["holidays"]["thanksgiving"], 1)
        self.assertTrue(holidays.do_activity(d, "halloween")[0])
        self.assertEqual(d["money"], 10)
        self.assertFalse(holidays.do_activity({"money": 1}, "valentines")[0])

    def test_holiday_files_are_uncompressed_wav(self):
        snd = os.path.join(HERE, "sounds")
        files = [os.path.join(snd, n + ".wav") for n in holidays.all_sounds()]
        files += [os.path.join(snd, "music", n + ".wav") for n in holidays.MUSIC_WAV]
        for f in files:
            with wave.open(f) as w:
                self.assertEqual((w.getframerate(), w.getsampwidth(), w.getcomptype()), (48000, 3, "NONE"), f)
        for h in holidays.HOLIDAYS.values():
            for m in h["music"]:
                base = os.path.join(snd, "music", m)
                self.assertTrue(os.path.exists(base + ".wav") or os.path.exists(base + ".ogg"), m)


if __name__ == "__main__":
    unittest.main()
