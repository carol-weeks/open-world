#!/usr/bin/env python3
"""2.37.0: the Bowling Alley: ten-pin scoring, rolls, friends, pinball, laser tag, karaoke and the snack bar.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""

import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bowling as bw  # noqa: E402


def seq(*vals):
    it = iter(vals)
    return lambda: next(it)


class ScoringTests(unittest.TestCase):
    def test_perfect_game(self):
        frames = [[10]] * 9 + [[10, 10, 10]]
        self.assertEqual(bw.total_score(frames), 300)

    def test_all_spares_with_five(self):
        frames = [[5, 5]] * 9 + [[5, 5, 5]]
        self.assertEqual(bw.total_score(frames), 150)

    def test_nines_and_misses(self):
        self.assertEqual(bw.total_score([[9, 0]] * 10), 90)

    def test_strike_waits_for_bonus(self):
        self.assertEqual(bw.frame_scores([[10], [3]]), [None, None])
        self.assertEqual(bw.frame_scores([[10], [3, 4]]), [17, 24])
        self.assertEqual(bw.frame_scores([[7, 3], [4, 2]]), [14, 20])

    def test_frame_words(self):
        self.assertEqual(bw.frame_text([10]), "strike")
        self.assertEqual(bw.frame_text([7, 3]), "7, spare")
        self.assertEqual(bw.frame_text([0, 4]), "gutter, 4")
        self.assertEqual(bw.frame_text([10, 10, 10], True), "strike, strike, strike")
        self.assertEqual(bw.frame_text([8, 2, 10], True), "8, spare, strike")
        self.assertEqual(bw.frame_text([10, 3, 7], True), "strike, 3, spare")


class RollTests(unittest.TestCase):
    def new(self, money=1000, skill=50):
        d = {"money": money, "friends": []}
        b = bw.ensure(d)
        b["skill"] = skill
        return d, b

    def test_game_costs_lane_and_shoes(self):
        d, b = self.new()
        ok, msg = bw.start_game(d)
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 1000 - bw.LANE_FEE - bw.SHOE_FEE)
        ok, _m = bw.start_game(d)
        self.assertFalse(ok)
        d2, b2 = self.new(money=5)
        self.assertFalse(bw.start_game(d2)[0])

    def test_own_shoes_skip_rental(self):
        d, b = self.new()
        self.assertTrue(bw.buy_pro_shop(d, "shoes")[0])
        m = d["money"]
        bw.start_game(d)
        self.assertEqual(m - d["money"], bw.LANE_FEE)

    def test_far_edge_goes_in_the_gutter(self):
        down, x, gutter = bw.throw(list(bw.ALL_PINS), 1.35, 2, 0, seq(1, 1, 1), True)
        self.assertTrue(gutter)
        self.assertEqual(down, [])

    def test_a_split_is_named(self):
        self.assertTrue(bw.is_split([7, 10]))
        self.assertFalse(bw.is_split([2, 4, 5]))
        self.assertFalse(bw.is_split([1, 7]))

    def test_spare_hint_points_at_the_pins(self):
        self.assertEqual(bw.best_aim([7], False), 0)
        self.assertEqual(bw.best_aim([6, 10], False), 5)
        self.assertEqual(bw.best_aim(list(bw.ALL_PINS), True), bw.POCKET)

    def test_whole_game_ends_and_counts(self):
        d, b = self.new(skill=60)
        bw.start_game(d)
        r = random.Random(4).random
        balls = 0
        while b["game"]:
            st = b["game"]["standing"]
            ok, msg, info = bw.roll(d, bw.best_aim(st, len(st) == 10), 2 if len(st) == 10 else 1, r)
            self.assertTrue(ok, msg)
            balls += 1
            self.assertLessEqual(balls, 21)
        self.assertIn("Game over", msg)
        self.assertEqual(b["games"], 1)
        self.assertGreater(b["best"], 0)
        self.assertTrue(info["over"])

    def test_messages_tell_pins_left(self):
        d, b = self.new()
        bw.start_game(d)
        # aim far left: the ball takes a few pins on the left side
        r = random.Random(1).random
        ok, msg, info = bw.roll(d, 1, 1, r)
        if 0 < info["down"] < 10:
            self.assertIn("Pins left:", msg)
            self.assertIn("aim", msg)

    def test_strike_then_turkey(self):
        d, b = self.new(skill=100)
        bw.start_game(d)
        always = lambda: 0.5    # noqa: E731  no wander, every chain falls
        msgs = [bw.roll(d, bw.POCKET, 2, always)[1] for _ in range(3)]
        self.assertTrue(all("Strike!" in m for m in msgs), msgs)
        self.assertIn("turkey", msgs[2])

    def test_perfect_game_pays(self):
        d, b = self.new(skill=100)
        bw.start_game(d)
        m0 = d["money"]
        always = lambda: 0.5    # noqa: E731
        while b["game"]:
            ok, msg, info = bw.roll(d, bw.POCKET, 2, always)
        self.assertIn("perfect game", msg)
        self.assertEqual(b["best"], 300)
        self.assertEqual(d["money"] - m0, bw.PERFECT_PRIZE)

    def test_rival_bowls_each_frame(self):
        d, b = self.new()
        bw.start_game(d, ("Amy", 45))
        r = random.Random(7).random
        while b["game"] and len(b["game"]["frames"]) == 1:
            ok, msg, info = bw.roll(d, bw.POCKET, 2, r)
        self.assertIn("Amy bowls:", msg)
        self.assertIn("Amy", bw.game_status(d))

    def test_friends_come_first(self):
        d, b = self.new()
        d["friends"] = ["Zoe"]
        self.assertEqual(bw.rivals(d)[0][0], "Zoe")
        self.assertEqual(len(bw.rivals(d)), len(bw.RIVALS) + 1)

    def test_quit(self):
        d, b = self.new()
        bw.start_game(d)
        self.assertTrue(bw.quit_game(d)[0])
        self.assertIsNone(b["game"])


class FunTests(unittest.TestCase):
    def test_pinball_three_balls(self):
        d = {"money": 10}
        b = bw.ensure(d)
        ok, msg = bw.start_pinball(d, seq(0.1))
        self.assertTrue(ok)
        self.assertIn("left flipper", msg)
        ok, msg, info = bw.flip(d, 0, seq(0.9, 0.0, 0.5, 0.0))     # right flipper, no slip
        self.assertTrue(info.get("hit"), msg)
        for _ in range(3):
            side = b["pinball"]["side"] if b["pinball"] else 0
            ok, msg, info = bw.flip(d, (side + 1) % 2 if side != 2 else 0, seq(0.9, 0.5))
        self.assertTrue(info.get("over"), msg)
        self.assertEqual(b["pinball_games"], 1)
        self.assertGreater(b["pinball_best"], 0)

    def test_laser_tag_win(self):
        d = {"money": 100}
        b = bw.ensure(d)
        bw.start_laser(d, seq(0.5))
        for _ in range(bw.LASER_ROUNDS):
            ok, msg, info = bw.fire(d, b["laser"]["spot"], seq(0.5))
        self.assertTrue(info["won"], msg)
        self.assertEqual(d["money"], 100 - bw.LASER_PRICE + bw.LASER_PRIZE)
        self.assertEqual(b["laser_best"], bw.LASER_ROUNDS)

    def test_karaoke_and_snacks(self):
        d = {"money": 50}
        ok, msg, title, steps = bw.start_karaoke(d, 0)
        self.assertTrue(ok)
        self.assertEqual(len(steps), 5)
        self.assertEqual(len({s["key"] for s in steps}), 5)
        self.assertIn("stars", bw.finish_karaoke(d, 0, seq(0.9)))
        daily = {"hunger": 20}
        ok, msg, sound = bw.buy_snack(d, 0, daily)
        self.assertTrue(ok)
        self.assertEqual(sound, "snack_popcorn")
        self.assertEqual(daily["hunger"], 32)

    def test_all_sounds_exist(self):
        import open_world as ow  # noqa: F401  (needs gi; skipped without it)
        names = {"bowl_roll", "bowl_strike", "bowl_hit_many", "bowl_hit_few", "bowl_gutter", "bowl_cheer", "page_bowling",
                 "pinball_play", "pinball_freegame", "laser_blast", "laser_blast_2", "karaoke_applause"}
        names |= {s[3] for s in bw.SNACKS} | {s["sound"] for s in bw.karaoke_steps(0)}
        for n in names:
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, n + ".wav")), n)


if __name__ == "__main__":
    unittest.main()
