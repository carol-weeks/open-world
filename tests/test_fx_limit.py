#!/usr/bin/env python3
"""2.29.2: walking through the shops must not pile up sound effects (each one is its own pipeline
and its own connection to the sound server). Plays into silent fake sinks, never out loud."""

import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402


@unittest.skipIf(ow.Gst is None, "GStreamer is not available")
class FxLimitTests(unittest.TestCase):
    def setUp(self):
        self._pl = ow.Gst.parse_launch
        ow.Gst.parse_launch = lambda s: self._pl(s.replace("autoaudiosink", "fakesink sync=true"))
        self.snd = ow.Sound()
        if not self.snd.ok:
            self.skipTest("sound engine did not start")

    def tearDown(self):
        self.snd.shutdown()
        ow.Gst.parse_launch = self._pl

    def test_never_more_than_the_limit(self):
        names = [n for n in ("shop_bell", "shop_chime", "door_open", "chime", "cash", "notification",
                             "shopping_bag", "register_beep", "coffee_pour", "splash", "vacuum", "dishes",
                             "trash_bin", "pg_broom", "sink_faucet", "mail_open") if n in self.snd._samples]
        for _ in range(12):
            for n in names:
                self.snd._play_wav(n)
                self.assertLessEqual(len(self.snd._fx_pipes), self.snd.FX_MAX)

    def test_same_sound_is_not_restarted_at_once(self):
        self.snd._play_wav("shop_bell")
        n = len(self.snd._fx_pipes)
        for _ in range(50):
            self.snd._play_wav("shop_bell")
        self.assertEqual(len(self.snd._fx_pipes), n)
        time.sleep(self.snd.FX_REPEAT_S + 0.02)
        self.snd._play_wav("shop_bell")
        self.assertEqual(len(self.snd._fx_pipes), n + 1)


if __name__ == "__main__":
    unittest.main()
