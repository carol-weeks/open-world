#!/usr/bin/env python3
"""2.41.0: works out touchscreen gestures from fingers going down, moving and lifting. No window code here, so it
can be tested alone. The phone and Windows game has the same rules (www/touch.js).

Gestures, as (name, fingers, x, y):
  explore: a finger resting on the screen or sliding slowly; say what is under it
  tap, double: one finger; two taps soon after each other are a double tap
  left, right, up, down: a quick swipe
  tap with 2 or 3 fingers
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""

SLOP = 24           # a finger that moves less than this has not moved, in pixels
SWIPE = 60          # a swipe goes at least this far
HOLD = 0.3          # a finger on the screen this long, in seconds, is exploring
DOUBLE = 0.35       # the second tap comes within this time


class Gestures:
    def __init__(self):
        self.reset()
        self.waiting = None         # a single tap that may still become a double tap: (time, x, y)

    def reset(self):
        self.fingers = {}
        self.most = 0
        self.began = 0.0
        self.first = None
        self.exploring = False

    def down(self, fid, x, y, now):
        if not self.fingers:
            self.reset()
            self.began, self.first = now, fid
        self.fingers[fid] = [x, y, x, y]
        self.most = max(self.most, len(self.fingers))
        return []

    def move(self, fid, x, y, now):
        f = self.fingers.get(fid)
        if f is None:
            return []
        f[2:] = [x, y]
        if self.most == 1 and now - self.began >= HOLD:
            self.exploring = True
            return [("explore", 1, x, y)]
        return []

    def up(self, fid, x, y, now):
        f = self.fingers.pop(fid, None)
        if f is None:
            return []
        if fid == self.first:
            self.last = (f[0], f[1], x, y)
        if self.fingers:
            return []
        x0, y0, x1, y1 = self.last
        dx, dy, n, quick = x1 - x0, y1 - y0, self.most, now - self.began
        exploring = self.exploring
        self.reset()
        if exploring:
            return []
        far = max(abs(dx), abs(dy))
        if far >= SWIPE and quick <= 0.6:
            self.waiting = None
            way = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
            return [(way, n, x1, y1)]
        if n > 1:
            self.waiting = None
            return [("tap", n, x1, y1)] if far < SWIPE else []
        if quick >= HOLD or far >= SLOP:
            return [("explore", 1, x1, y1)]
        if self.waiting and now - self.waiting[0] <= DOUBLE + 0.1:
            self.waiting = None
            return [("double", 1, x1, y1)]
        self.waiting = (now, x1, y1)
        return []

    def tick(self, now):
        """Call often. Gives the single tap once no second tap has come, and a finger that rests without moving."""
        out = []
        if self.waiting and not self.fingers and now - self.waiting[0] > DOUBLE:
            out.append(("tap", 1, self.waiting[1], self.waiting[2]))
            self.waiting = None
        if self.most == 1 and self.fingers and not self.exploring and now - self.began >= HOLD:
            x0, y0, x, y = self.fingers[self.first]
            if max(abs(x - x0), abs(y - y0)) < SLOP:
                self.exploring = True
                out.append(("explore", 1, x, y))
        return out

    def cancel(self):
        self.reset()
        self.waiting = None
