#!/usr/bin/env python3
"""2.27.0: the Vape Shop. Buying a vape replaces smoking."""

import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import vape_shop as vs  # noqa: E402
import daily_life  # noqa: E402
import music_world  # noqa: E402
import greetings_data  # noqa: E402


class VapeShopTests(unittest.TestCase):
    def new(self, money=500):
        d = ow.new_save()
        d["money"] = money
        vs.ensure(d)
        return d

    def test_new_player_still_smokes(self):
        d = self.new()
        self.assertFalse(vs.vaping(d))
        self.assertFalse(vs.hit(d)[0])

    def test_buying_a_vape_replaces_smoking(self):
        d = self.new()
        smokes = d["inventory"]["smokes"]
        ok, msg = vs.buy_device(d, "disposable")
        self.assertTrue(ok, msg)
        self.assertIn("replaces smoking", msg)
        self.assertTrue(vs.vaping(d))
        self.assertAlmostEqual(d["money"], 500 - 19.99, places=2)
        ok, msg = vs.hit(d)
        self.assertTrue(ok, msg)
        self.assertEqual(d["vape_shop"]["puffs"], 59)
        self.assertEqual(d["inventory"]["smokes"], smokes)      # cigarettes are kept, not used

    def test_switch_back_and_forth(self):
        d = self.new()
        self.assertFalse(vs.toggle(d)[0])
        vs.buy_device(d, "pod")
        self.assertTrue(vs.toggle(d)[0])
        self.assertFalse(vs.vaping(d))
        vs.toggle(d)
        self.assertTrue(vs.vaping(d))
        vs.toggle(d)
        vs.buy_device(d, "box")          # buying another vape switches back to vaping
        self.assertTrue(vs.vaping(d))

    def test_refills_fit_only_their_vape(self):
        d = self.new()
        self.assertFalse(vs.buy_refill(d, "pods")[0])
        vs.buy_device(d, "pod")
        self.assertFalse(vs.buy_refill(d, "juice")[0])
        ok, msg = vs.buy_refill(d, "pods")
        self.assertTrue(ok, msg)
        self.assertEqual(d["vape_shop"]["puffs"], 100)
        vs.buy_device(d, "box")
        self.assertEqual(d["vape_shop"]["puffs"], 30)
        self.assertTrue(vs.buy_refill(d, "juice")[0])
        self.assertEqual(d["vape_shop"]["puffs"], 180)

    def test_empty_and_poor(self):
        d = self.new(money=5)
        self.assertFalse(vs.buy_device(d, "disposable")[0])
        self.assertEqual(d["money"], 5)
        d["money"] = 100
        vs.buy_device(d, "disposable")
        d["vape_shop"]["puffs"] = 0
        ok, msg = vs.hit(d)
        self.assertFalse(ok)
        self.assertIn("new one", msg)

    def test_flavor(self):
        d = self.new()
        self.assertTrue(vs.set_flavor(d, "Mango")[0])
        self.assertFalse(vs.set_flavor(d, "Pickle")[0])
        vs.buy_device(d, "pod")
        self.assertIn("mango pod vape", vs.device_name(d))

    def test_sounds_tab_and_greetings(self):
        for name in ("vape_hit", "page_vape"):
            with wave.open(os.path.join(ow.SOUNDS_DIR, name + ".wav")) as w:
                self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (2, 3, 48000))   # 24-bit, 48 kHz
        self.assertEqual(daily_life.TAB_SCENES["vape"][0], "page_vape")
        self.assertIn("vape", music_world.TAB_MUSIC)
        self.assertIn("vape", music_world.TAB_ARRIVAL_SOUNDS)
        self.assertTrue(greetings_data.GREETINGS["vape"])

    def test_old_saves_load(self):
        d = ow.new_save()
        d.pop("vape_shop", None)
        self.assertFalse(vs.vaping(d))
        self.assertEqual(d["vape_shop"]["flavor"], vs.FLAVORS[0])


if __name__ == "__main__":
    unittest.main()
