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
                open(os.path.join(d, "greetings", f"home_{i + 1}.wav"), "wb").close()
            old = dict(greetings.RECORDED)
            greetings.RECORDED["home"] = [True, True, True]
            try:
                text, path = greetings.Greeter(d).next("home")
            finally:
                greetings.RECORDED.clear()
                greetings.RECORDED.update(old)
            i = GREETINGS["home"].index(text)
            self.assertEqual(path, os.path.join(d, "greetings", f"home_{i + 1}.wav"))

    def test_recordings_are_uncompressed_wav(self):
        import importlib.util
        import wave
        spec = importlib.util.spec_from_file_location("make_greetings", os.path.join(ROOT, "tools", "make_greetings.py"))
        mg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mg)
        asked = []
        mg.speak = lambda key, voice, text: (asked.append(text), (24000, b"\x01\x00" * 2400))[1]
        os.environ["ELEVENLABS_API_KEY"] = "test"
        try:
            with tempfile.TemporaryDirectory() as d:
                a, b = os.path.join(d, "a"), os.path.join(d, "b")
                data = {"home": ["Hi.", "Hello.", "Hey."]}
                mg.record(data, [a, b])
                self.assertEqual(len(asked), 3)
                for folder in (a, b):
                    with wave.open(os.path.join(folder, "home_2.wav"), "rb") as w:
                        self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()),
                                         (1, 2, 24000, 2400))
                mg.record(data, [a, b])
                self.assertEqual(len(asked), 3, "greetings already recorded are kept")
                self.assertEqual(mg.recorded(a, data), {"home": [True, True, True]})
        finally:
            del os.environ["ELEVENLABS_API_KEY"]

    def test_greetings_are_on_in_a_new_save(self):
        import open_world
        self.assertTrue(open_world._new_save()["settings"]["greetings"])


if __name__ == "__main__":
    unittest.main()
