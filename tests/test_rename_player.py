#!/usr/bin/env python3
"""2.21.2: the built-in player Carol is now Amy, and old saves move over."""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402


class RenameTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old = ow.PLAYERS_FILE
        ow.PLAYERS_FILE = os.path.join(self.dir.name, "players.json")

    def tearDown(self):
        ow.PLAYERS_FILE = self.old
        self.dir.cleanup()

    def write_players(self, players):
        with open(ow.PLAYERS_FILE, "w") as f:
            json.dump(players, f)

    def test_built_in_player_is_amy(self):
        names = [p["name"] for p in ow.DEFAULT_PLAYERS]
        self.assertIn("Amy", names)
        self.assertNotIn("Carol", names)

    def test_old_players_file_loses_carol(self):
        self.write_players([{"name": "Carol", "city": "Cedar Falls", "vehicle": "Road Hauler", "status": "x"},
                            {"name": "Josh", "city": "Maple Ridge", "joined": "2026-12-10"}])
        names = [p["name"] for p in ow.everyone_joined("josh")]
        self.assertIn("Amy", names)
        self.assertNotIn("Carol", names)
        names = [p["name"] for p in ow.load_players("josh", "Maple Ridge", "Sedan")]
        self.assertIn("Amy", names)
        self.assertNotIn("Carol", names)

    def test_save_moves_from_carol_to_amy(self):
        self.write_players([])
        data = ow._new_save()
        data.update({"driver": "josh", "friends": ["Sam", "Carol"], "spouse": "Carol", "seen_players": ["Carol", "Ray"]})
        data["friend_requests"] = {"sent": ["Carol"], "received": []}
        ow.rename_built_in_player(data)
        self.assertEqual(data["friends"], ["Sam", "Amy"])
        self.assertEqual(data["spouse"], "Amy")
        self.assertEqual(data["seen_players"], ["Amy", "Ray"])
        self.assertEqual(data["friend_requests"]["sent"], ["Amy"])

    def test_a_real_player_called_carol_keeps_her_name(self):
        self.write_players([{"name": "Carol", "city": "Redstone", "joined": "2026-12-15"}])
        data = ow._new_save()
        data.update({"driver": "josh", "friends": ["Carol"]})
        ow.rename_built_in_player(data)
        self.assertEqual(data["friends"], ["Carol"])
        names = [p["name"] for p in ow.everyone_joined("josh")]
        self.assertIn("Carol", names)
        self.assertIn("Amy", names)


if __name__ == "__main__":
    unittest.main()
