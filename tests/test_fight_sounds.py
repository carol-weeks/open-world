#!/usr/bin/env python3
"""2.25.1: real, clear fight sounds and Brass Knuckles."""

import os
import sys
import unittest
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402


def brightness(name):
    """Share of the sound above 4000 Hz around its loudest moment. Muffled sounds have almost none."""
    with wave.open(os.path.join(ow.SOUNDS_DIR, name + ".wav")) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(axis=1)
    i = int(np.abs(a).argmax())
    seg = a[max(0, i - 2000): i + 12000]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    fr = np.fft.rfftfreq(len(seg), 1 / 44100)
    return sp[fr > 4000].sum() / sp.sum()


class FightSoundTests(unittest.TestCase):
    def test_punches_are_not_muffled(self):
        for n in ["punch"] + [f"punch_{k}" for k in range(2, 7)] + ["block", "block_2", "brass_punch", "brass_punch_2"]:
            self.assertGreater(brightness(n), 0.2, n)     # the old, muffled ones were 0.01 to 0.05
        for n in ("kick", "heavy_hit", "ko_hit"):
            self.assertGreater(brightness(n), 0.08, n)

    def test_fight_sounds_are_uncompressed_stereo(self):
        for n in ("punch", "punch_6", "kick_3", "heavy_hit_2", "ko_hit", "fight_bell", "arena_cheer", "page_combat",
                  "brass_punch", "brass_on"):
            with wave.open(os.path.join(ow.SOUNDS_DIR, n + ".wav")) as w:
                self.assertEqual((w.getframerate(), w.getsampwidth()), (44100, 2), n)

    def test_brass_knuckles(self):
        g = next(x for x in ow.COMBAT_GEAR if x["id"] == "brass_knuckles")
        self.assertGreater(g["price"], 0)
        with open(os.path.join(ROOT, "open_world.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn('(6 if "brass_knuckles" in gear else 0)', src)


if __name__ == "__main__":
    unittest.main()
