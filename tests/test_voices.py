#!/usr/bin/env python3
"""2.41.0: touchscreen gestures, and the robots' own voices.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import bots  # noqa: E402
from touch_gestures import Gestures  # noqa: E402


def play(steps):
    """steps: (what, finger, x, y, time). Returns the names of the gestures, ending with a late tick."""
    g, out = Gestures(), []
    for what, fid, x, y, t in steps:
        out += g.tick(t) if what == "tick" else getattr(g, what)(fid, x, y, t)
    return [(e[0], e[1]) for e in out + g.tick(steps[-1][4] + 2)]


class Touch(unittest.TestCase):
    def test_tap_and_double_tap(self):
        one = [("down", 1, 50, 50, 0), ("up", 1, 52, 50, .1)]
        self.assertEqual(play(one), [("tap", 1)])
        self.assertEqual(play(one + [("down", 1, 50, 50, .25), ("tick", 0, 0, 0, .4), ("up", 1, 50, 50, .42)]), [("double", 1)])
        self.assertEqual(play(one + [("tick", 0, 0, 0, .6), ("down", 1, 50, 50, 1), ("up", 1, 50, 50, 1.1)]),
                         [("tap", 1), ("tap", 1)])

    def test_swipes(self):
        for way, x, y in (("right", 200, 60), ("left", -100, 50), ("down", 50, 200), ("up", 60, -90)):
            self.assertEqual(play([("down", 1, 50, 50, 0), ("move", 1, x, y, .1), ("up", 1, x, y, .2)]), [(way, 1)])

    def test_two_and_three_fingers(self):
        for n in (2, 3):
            tap = [("down", i, 50 * i, 50, 0) for i in range(n)] + [("up", i, 50 * i, 50, .15) for i in range(n)]
            self.assertEqual(play(tap), [("tap", n)])
        both = [("down", 0, 50, 50, 0), ("down", 1, 90, 50, .02), ("up", 1, -60, 50, .2), ("up", 0, -100, 50, .22)]
        self.assertEqual(play(both), [("left", 2)])

    def test_exploring(self):
        self.assertEqual(play([("down", 1, 50, 50, 0), ("move", 1, 60, 90, .5), ("move", 1, 60, 200, .8), ("up", 1, 60, 200, .9)]),
                         [("explore", 1), ("explore", 1)])
        self.assertEqual(play([("down", 1, 50, 50, 0), ("tick", 0, 0, 0, .4), ("up", 1, 50, 50, .9)]), [("explore", 1)])


class Voices(unittest.TestCase):
    def test_every_robot_has_every_line_recorded(self):
        for b in bots.WORKERS + bots.CLEANERS:
            self.assertEqual(set(bots.VOICES[b["id"]]), {"hi", "mine", "work", "wait", "bye"})
        for bid, lines in bots.VOICES.items():
            for what in lines:
                self.assertGreater(os.path.getsize(os.path.join(ROOT, "sounds", bots.voice(bid, what)[0] + ".wav")), 60000)
        self.assertIsNone(bots.voice("dash", "nothing"))
        self.assertIsNone(bots.voice("nobody", "hi"))

    def test_the_line_fits(self):
        d, homes = {"money": 90000}, [("apt", "Your apartment")]
        self.assertIsNone(bots.voice_for(d, "dash", "collect", False))
        bots.get_bot(d, "dash", False, homes, "apt", 1000)
        self.assertEqual(bots.voice_for(d, "dash", "get", True)[0], "bot_dash_hi")
        bots.get_bot(d, "dash", True, homes, "apt", 1000)
        self.assertEqual(bots.voice_for(d, "dash", "get", True)[0], "bot_dash_mine")
        self.assertIsNone(bots.voice_for(d, "dash", "get", False))
        self.assertEqual(bots.voice_for(d, "dash", "collect", False)[0], "bot_dash_wait")
        self.assertEqual(bots.voice_for(d, "dash", "collect", True)[0], "bot_dash_work")

    def test_empty_battery_and_goodbye(self):
        d, homes, said = {"money": 90000}, [("apt", "Your apartment")], []
        bots.get_bot(d, "dash", True, homes, "apt", 1000)
        bots.get_bot(d, "suds", False, homes, "apt", 1000)
        out = bots.update(d, homes, 1000 + bots.DAY + 5, said)
        self.assertEqual([s[0] for s in said], ["bot_dash_wait", "bot_suds_bye"])
        self.assertGreaterEqual(len(out), 2)


if __name__ == "__main__":
    unittest.main()
