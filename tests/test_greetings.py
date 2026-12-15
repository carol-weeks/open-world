#!/usr/bin/env python3
"""2.21.0: the tab greetings."""

import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import greetings  # noqa: E402
from greetings_data import GREETINGS, RECORDED  # noqa: E402


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class GreetingTests(unittest.TestCase):
    def test_every_tab_has_three_greetings(self):
        with open(os.path.join(ROOT, "open_world.py")) as f:
            src = f.read()
        block = src[src.index("self.pages = {}"):src.index('self.notebook.connect("switch-page"')]
        tabs = re.findall(r'\("([a-z_]+)", "[^"]*", (?:self\.build|lambda)', block)
        self.assertGreaterEqual(len(tabs), 40)
        for tab in tabs:
            key = greetings.key_for(tab)
            self.assertIn(key, GREETINGS, tab)
            self.assertEqual(len(GREETINGS[key]), 3, tab)

    def test_data_matches_the_source(self):
        with open(os.path.join(ROOT, "tools", "greetings.json")) as f:
            self.assertEqual(json.load(f), GREETINGS)
        self.assertEqual(set(RECORDED), set(GREETINGS))
        for lines in GREETINGS.values():
            for text in lines:
                self.assertLess(len(text), 140, text)
                self.assertTrue(text.strip() == text and text[-1] in ".!?", text)

    def test_greetings_take_turns_and_wait_before_repeating(self):
        clock = Clock()
        g = greetings.Greeter(None, clock=clock)
        self.assertTrue(g.due("store"))
        first, path = g.next("store")
        self.assertIsNone(path)
        self.assertIn(first, GREETINGS["store"])
        self.assertFalse(g.due("store"))
        clock.now += greetings.AGAIN_AFTER - 1
        self.assertFalse(g.due("store"))
        self.assertTrue(g.due("home"))
        clock.now += 1
        self.assertTrue(g.due("store"))
        seen = {first}
        for _ in range(2):
            clock.now += greetings.AGAIN_AFTER
            seen.add(g.next("store")[0])
        self.assertEqual(seen, set(GREETINGS["store"]))

    def test_bank_and_phone_tab(self):
        self.assertTrue(greetings.Greeter(None).has("bank_phone"))
        self.assertIn(greetings.Greeter(None).next("bank_phone")[0], GREETINGS["bank"])

    def test_no_greeting_for_unknown_or_welcome(self):
        g = greetings.Greeter(None)
        self.assertFalse(g.due("welcome"))
        self.assertFalse(g.due(""))

    def test_recording_is_used_when_there_is_one(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "greetings"))
            for i in range(3):
                open(os.path.join(d, "greetings", f"home_{i + 1}.mp3"), "wb").close()
            old = dict(greetings.RECORDED)
            greetings.RECORDED["home"] = [True, True, True]
            try:
                text, path = greetings.Greeter(d).next("home")
            finally:
                greetings.RECORDED.clear()
                greetings.RECORDED.update(old)
            i = GREETINGS["home"].index(text)
            self.assertEqual(path, os.path.join(d, "greetings", f"home_{i + 1}.mp3"))

    def test_greetings_are_on_in_a_new_save(self):
        import open_world
        self.assertTrue(open_world._new_save()["settings"]["greetings"])


if __name__ == "__main__":
    unittest.main()
