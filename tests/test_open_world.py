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
        self.assertGreaterEqual(len(wavs), 158)
        for name in wavs:
            with wave.open(os.path.join(open_world.SOUNDS_DIR, name), "rb") as w:
                self.assertIn(w.getnchannels(), (1, 2), name)
                self.assertEqual(w.getsampwidth(), 2, name)
                self.assertGreater(w.getnframes(), 0, name)
                if name.startswith(("punch", "kick", "heavy_hit", "block", "whoosh", "hurt", "ko_hit", "fight_bell", "arena_cheer", "page_combat", "page_mall", "mall_food_court", "grocery_scan", "shopping_bag", "coffee_", "fridge_", "eat_meal", "page_plane", "plane_")):
                    self.assertEqual(w.getframerate(), 22050, name)
                    self.assertEqual(w.getnchannels(), 2, name)

    def test_save_roundtrip_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            import open_world

            old_data_dir = open_world.DATA_DIR
            old_save = open_world.SAVE_FILE
            try:
                open_world.DATA_DIR = tmp
                open_world.SAVE_FILE = os.path.join(tmp, "save.json")
                data = open_world.new_save()
                self.assertEqual(data["money"], 50000)
                self.assertFalse(data["grant"])
                self.assertTrue(data["plane"]["owned"])
                self.assertEqual(data["plane"]["fuel"], 100.0)
                self.assertGreaterEqual(data["inventory"]["groceries"], 6)
                self.assertGreaterEqual(data["inventory"]["coffee"], 6)
                self.assertFalse(data["home"]["apt_rented"])
                self.assertEqual(data["home"]["rent_due"], 350)
                self.assertFalse(data["employment"]["hired"])
                self.assertFalse(data["bank"]["opened"])
                open_world.write_save(data)
                loaded = open_world.load_save()
                self.assertEqual(loaded["money"], 50000)
                self.assertTrue(loaded["plane"]["owned"])
                self.assertEqual(loaded["day"], 1)

                player_data = open_world.new_save()
                player_data["driver"] = "Alex"
                open_world.grant_money(player_data)
                self.assertEqual(player_data["money"], 50467.49)
                self.assertTrue(player_data["grant"])

                dev_data = open_world.new_save()
                dev_data["driver"] = "Josh"
                open_world.grant_money(dev_data)
                self.assertGreaterEqual(dev_data["money"], 2365946)
                self.assertTrue(dev_data["grant"])
            finally:
                open_world.DATA_DIR = old_data_dir
                open_world.SAVE_FILE = old_save

    def test_mall_kitchen_and_homes(self):
        import open_world

        self.assertIn("Coffee Pot", open_world.HOME_ROOMS[3])
        self.assertIn("Fridge", open_world.HOME_ROOMS[3])
        self.assertEqual(len(open_world.HOMES), 15)
        for h in open_world.HOMES:
            self.assertIn("Coffee Pot", h["desc"])
            self.assertIn("Fridge", h["desc"])
        self.assertTrue(any(it["kind"] == "grocery" for it in open_world.MALL_ITEMS))
        self.assertTrue(any(it["kind"] == "coffee" for it in open_world.MALL_ITEMS))
        self.assertTrue(any(it["kind"] == "mall_gear" for it in open_world.MALL_ITEMS))

    def test_combat_system(self):
        import types
        import open_world

        self.assertEqual(len(open_world.FIGHTERS), 6)
        self.assertEqual(len(open_world.COMBAT_GEAR), 3)
        data = open_world.new_save()
        c = data["combat"]
        self.assertEqual(c["hp"], 100)
        self.assertEqual(c["max_hp"], 100)
        self.assertEqual(c["stamina"], 100)
        self.assertEqual(c["level"], 1)
        self.assertIsNone(c["active"])

        for m in ("fight_bell", "punch", "kick", "heavy_hit", "block", "whoosh", "hurt", "ko_hit", "arena_cheer"):
            self.assertTrue(hasattr(open_world.Sound, m), m)

        # Simulate combat + kitchen recovery without opening a display window
        dummy = types.SimpleNamespace(
            data=data,
            say=lambda *a, **kw: None,
            save=lambda: None,
            refresh_all=lambda: None,
            refresh_home=lambda: None,
            snd=lambda: False,
            check_not_handcuffed=lambda: True,
        )
        for fn in (
            "_combat_state", "_combat_bonuses", "_apply_combat_xp",
            "start_fight", "combat_move", "train_gym", "rest_combat",
            "buy_combat_gear", "brew_coffee", "use_fridge",
        ):
            setattr(dummy, fn, types.MethodType(getattr(open_world.TruckWindow, fn), dummy))

        self.assertTrue(dummy.buy_combat_gear(open_world.COMBAT_GEAR[0]))
        self.assertIn("boxing_gloves", data["combat"]["gear"])
        self.assertTrue(dummy.train_gym())
        self.assertGreaterEqual(data["combat"]["xp"], 20)
        self.assertTrue(dummy.rest_combat())
        self.assertTrue(dummy.start_fight(open_world.FIGHTERS[0]))
        self.assertIsNotNone(data["combat"]["active"])
        money_before = data["money"]
        for _ in range(12):
            if not data["combat"]["active"]:
                break
            act = data["combat"]["active"]
            if data["combat"]["combo"] >= 2 and data["combat"]["stamina"] >= 25:
                dummy.combat_move("finisher")
            elif act["intent"] == "guard" and data["combat"]["stamina"] >= 22:
                dummy.combat_move("kick")
            elif data["combat"]["stamina"] >= 10:
                dummy.combat_move("jab")
            else:
                dummy.combat_move("block")
        self.assertIsNone(data["combat"]["active"])
        self.assertGreaterEqual(data["combat"]["wins"], 1)
        self.assertGreater(data["money"], money_before)

        data["home"]["inside"] = True
        data["combat"]["hp"] = 50
        data["combat"]["stamina"] = 40
        self.assertTrue(dummy.brew_coffee())
        self.assertGreater(data["combat"]["stamina"], 40)
        self.assertTrue(dummy.use_fridge())
        self.assertGreater(data["combat"]["hp"], 50)


if __name__ == "__main__":
    unittest.main()
