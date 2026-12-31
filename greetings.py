# Primary owners: Carol Weeks and Joshua Hildebrand
"""2.21.0: a short, light-hearted greeting each time you walk into a tab (Josh asked for it).

The words are in greetings_data.py (made from tools/greetings.json). Each tab has three
greetings that take turns. A greeting waits a moment after you arrive, so the screen reader
says the tab's name first, and is skipped when you have already moved on to another tab, so
moving through the tabs quickly stays quiet. The same tab does not greet you again for two
minutes. A recorded voice (sounds/greetings, uncompressed WAV made with ElevenLabs) plays
when there is one; otherwise the game speaks the words. Settings has a switch to turn greetings off.
"""
import os
import random
import time

from greetings_data import GREETINGS, RECORDED

DELAY_MS = 1200          # after arriving, before the greeting
AGAIN_AFTER = 120.0      # seconds before the same tab greets you again
TAB_KEYS = {"bank_phone": "bank", "aiwork": "bots"}   # the computer's tab names that differ from the phone's


def key_for(tab):
    return TAB_KEYS.get(tab, tab)


class Greeter:
    def __init__(self, sounds_dir=None, clock=time.monotonic, rng=None):
        self.sounds_dir = sounds_dir
        self.clock = clock
        self.rng = rng or random.Random()
        self.last = {}
        self.turn = {}

    def has(self, tab):
        return key_for(tab) in GREETINGS

    def due(self, tab):
        """Whether walking into tab now earns a greeting."""
        k = key_for(tab)
        if k not in GREETINGS:
            return False
        seen = self.last.get(k)
        return seen is None or self.clock() - seen >= AGAIN_AFTER

    def next(self, tab):
        """The next greeting for tab: (words, recording path or None). Marks the tab greeted."""
        k = key_for(tab)
        lines = GREETINGS[k]
        if k not in self.turn:
            self.turn[k] = self.rng.randrange(len(lines))
        i = self.turn[k] % len(lines)
        self.turn[k] = i + 1
        self.last[k] = self.clock()
        path = None
        if self.sounds_dir and RECORDED.get(k, [])[i:i + 1] == [True]:
            p = os.path.join(self.sounds_dir, "greetings", f"{k}_{i + 1}.wav")
            if os.path.exists(p):
                path = p
        return lines[i], path
