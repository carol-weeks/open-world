#!/usr/bin/env python3
"""Every sound is full quality (2.28.3: 24-bit, 48000 Hz, stereo PCM, not muffled), and the fast engine mixer matches the old one."""
import array
import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)


class SoundQualityTests(unittest.TestCase):
    def test_every_sound_is_full_quality_pcm(self):
        # 2.27.1: at least 44100 Hz 16-bit, uncompressed; new sounds may be 24-bit 48000 Hz or better.
        import open_world as ow
        files = [f for f in os.listdir(ow.SOUNDS_DIR) if f.endswith(".wav")]
        self.assertGreater(len(files), 250)
        for f in files:
            with wave.open(os.path.join(ow.SOUNDS_DIR, f)) as w:
                self.assertEqual(w.getcomptype(), "NONE", f)
                self.assertGreaterEqual(w.getframerate(), 44100, f)
                self.assertIn(w.getsampwidth(), (2, 3, 4), f)

    def test_24_bit_sounds_load_at_full_quality(self):
        import open_world as ow
        if ow.np is None:
            self.skipTest("numpy not installed")
        sr, ch, arr, raw = ow._load_wav(os.path.join(ow.SOUNDS_DIR, "vape_hit.wav"))
        self.assertEqual((sr, ch), (48000, 2))
        self.assertEqual(ow._raw_format((sr, ch, arr, raw)), "S32LE")
        s32 = array.array("i")
        s32.frombytes(raw)
        self.assertEqual(len(s32), len(arr))
        self.assertTrue(any(v & 0xFF00 for v in s32[:20000]), "the low 8 bits of 24-bit sound are kept")
        self.assertEqual([v >> 16 for v in s32[:5000]], list(arr[:5000]))
        self.assertEqual(ow._raw_format(ow._load_wav(os.path.join(ow.SOUNDS_DIR, "smoke.wav"))), "S32LE")

    def test_every_sound_is_24_bit_48000_stereo(self):
        # 2.28.3: Carol's rule for every update: every sound is 24-bit, 48000 Hz, stereo, uncompressed.
        import open_world as ow
        bad = []
        for dp, _dn, fn in os.walk(ow.SOUNDS_DIR):
            for f in fn:
                if f.endswith(".wav"):
                    with wave.open(os.path.join(dp, f)) as w:
                        got = (w.getsampwidth() * 8, w.getframerate(), w.getnchannels(), w.getcomptype())
                    if got != (24, 48000, 2, "NONE"):
                        bad.append((f, got))
        self.assertEqual(bad, [])

    def test_numpy_engine_mix_matches_the_loop(self):
        import open_world as ow
        if ow.np is None:
            self.skipTest("numpy not installed")
        il = array.array("h", [i * 37 % 2000 - 1000 for i in range(500)])
        ir = array.array("h", [i * 53 % 1800 - 900 for i in range(500)])
        rl = array.array("h", [i * 11 % 3000 - 1500 for i in range(300)])
        rr = array.array("h", [i * 7 % 2600 - 1300 for i in range(300)])
        fake = type("S", (), {})()
        fake._eng_banks = {"truck": ((il, ir), (rl, rr))}
        fake._eng_kind = "truck"
        n, rate, mix, pos, rpos = 64, 1.37, 0.4, 12.5, 3.25
        data = ow.Sound._eng_mix_numpy(fake, n, rate, mix, pos, rpos)
        got = array.array("h", data)
        want = []
        p, q = pos, rpos
        for _i in range(n):
            i0 = int(p) % 500; i1 = (i0 + 1) % 500; f = p - int(p)
            r0 = int(q) % 300; r1 = (r0 + 1) % 300; g = q - int(q)
            want.append((il[i0] + (il[i1] - il[i0]) * f) * (1 - mix) + (rl[r0] + (rl[r1] - rl[r0]) * g) * mix)
            want.append((ir[i0] + (ir[i1] - ir[i0]) * f) * (1 - mix) + (rr[r0] + (rr[r1] - rr[r0]) * g) * mix)
            p = (p + rate) % 500; q = (q + rate * 0.92) % 300
        self.assertTrue(all(abs(a - b) <= 1.5 for a, b in zip(got, want)))
        self.assertAlmostEqual(fake._eng_pos, p, places=6)


if __name__ == "__main__":
    unittest.main()
