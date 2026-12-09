#!/usr/bin/env python3
"""Smoke tests for the Open World Linux GTK3 game."""

import os
import sys
import tempfile
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class OpenWorldTests(unittest.TestCase):
    def test_sounds_directory_and_wavs(self):
        import open_world

        self.assertEqual(open_world.APP_NAME, "Open World")
        self.assertIsNotNone(open_world.SOUNDS_DIR)
        self.assertTrue(os.path.isdir(open_world.SOUNDS_DIR))
        wavs = [f for f in os.listdir(open_world.SOUNDS_DIR) if f.endswith(".wav")]
        self.assertGreaterEqual(len(wavs), 120)
        for name in wavs:
            with wave.open(os.path.join(open_world.SOUNDS_DIR, name), "rb") as w:
                self.assertIn(w.getnchannels(), (1, 2), name)
                self.assertEqual(w.getsampwidth(), 2, name)
                self.assertGreater(w.getnframes(), 0, name)

    def test_save_roundtrip_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_data_dir = None
            old_save = None
            import open_world

            old_data_dir = open_world.DATA_DIR
            old_save = open_world.SAVE_FILE
            try:
                open_world.DATA_DIR = tmp
                open_world.SAVE_FILE = os.path.join(tmp, "save.json")
                data = open_world.new_save()
                self.assertEqual(data["money"], 0)
                self.assertFalse(data["grant"])
                self.assertFalse(data["home"]["apt_rented"])
                self.assertEqual(data["home"]["rent_due"], 350)
                self.assertFalse(data["employment"]["hired"])
                self.assertFalse(data["bank"]["opened"])
                open_world.write_save(data)
                loaded = open_world.load_save()
                self.assertEqual(loaded["money"], 0)
                self.assertEqual(loaded["day"], 1)

                player_data = open_world.new_save()
                player_data["driver"] = "Alex"
                open_world.grant_money(player_data)
                self.assertEqual(player_data["money"], 50467.49)
                self.assertTrue(player_data["grant"])

                dev_data = open_world.new_save()
                dev_data["driver"] = "Josh"
                open_world.grant_money(dev_data)
                self.assertEqual(dev_data["money"], 2365946)
                self.assertTrue(dev_data["grant"])
            finally:
                open_world.DATA_DIR = old_data_dir
                open_world.SAVE_FILE = old_save


if __name__ == "__main__":
    unittest.main()
