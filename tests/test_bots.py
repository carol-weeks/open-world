#!/usr/bin/env python3
"""2.41.0: worker bots and cleaner bots.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import bots  # noqa: E402

T = 1_000_000.0
HOMES = [("apt", "Starter Apartment"), ("house1", "Lakeside Cottage")]


def game(money=100000):
    return {"money": money, "life": {"mental": 50}, "stats": {"earned": 0}}


class Bots(unittest.TestCase):
    def test_hire_pays_for_itself(self):
        for b in bots.WORKERS:
            self.assertGreater(b["pay"] * bots.BATTERY, b["hire"], b["id"])
            self.assertTrue(os.path.exists(f"{ROOT}/sounds/{b['sound']}.wav"), b["sound"])
        for b in bots.CLEANERS:
            self.assertTrue(os.path.exists(f"{ROOT}/sounds/{b['sound']}.wav"), b["sound"])

    def test_not_enough_money(self):
        d = game(59)
        ok, msg = bots.get_bot(d, "dash", False, HOMES, "apt", T)
        self.assertFalse(ok)
        self.assertEqual(d["money"], 59)
        self.assertIsNone(bots.have(d, "dash"))
        self.assertIn("$60", msg)

    def test_worker_earns_and_stops(self):
        d = game()
        ok, msg = bots.get_bot(d, "dash", True, [], None, T)
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 96000)
        self.assertFalse(bots.collect(d, "dash", T + 899)[0])
        ok, msg = bots.collect(d, "dash", T + 2 * 900 + 450)
        self.assertTrue(ok)
        self.assertEqual(d["money"], 96060)
        self.assertEqual(bots.waiting_pay(d, "dash", T + 3 * 900), 30)      # the half shift still counted
        self.assertEqual(bots.waiting_pay(d, "dash", T + 90 * 86400), 240)  # never more than one battery
        out = bots.update(d, [], T + 86400)
        self.assertEqual(len(out), 1)
        self.assertEqual(bots.update(d, [], T + 86460), [])                 # said once
        self.assertIn("8 shifts", bots.collect(d, "dash", T + 86460)[1])
        self.assertEqual(d["stats"]["earned"], 300)
        self.assertFalse(bots.get_bot(d, "dash", True, [], None, T)[0])     # already yours

    def test_hired_worker_leaves_and_pays(self):
        d = game(200)
        bots.get_bot(d, "dash", False, [], None, T)
        self.assertEqual(d["money"], 140)
        bots.get_bot(d, "dash", False, [], None, T + 10)                    # one more day
        self.assertEqual(d["money"], 80)
        self.assertEqual(bots.update(d, [], T + 86400 + 5), [])
        out = bots.update(d, [], T + 2 * 86400 + 5)
        self.assertEqual(len(out), 1)
        self.assertEqual(d["money"], 80 + 240)
        self.assertIsNone(bots.have(d, "dash"))

    def test_collect_all(self):
        d = game()
        self.assertFalse(bots.collect_all(d, T)[0])
        bots.get_bot(d, "dash", True, [], None, T)
        bots.get_bot(d, "rivet", True, [], None, T)
        before = d["money"]
        self.assertTrue(bots.collect_all(d, T + 900)[0])
        self.assertEqual(d["money"] - before, 200)

    def test_cleaner_needs_a_home(self):
        d = game()
        self.assertFalse(bots.get_bot(d, "dusty", True, [], None, T)[0])
        self.assertEqual(d["money"], 100000)

    def test_home_gets_dusty_and_bot_cleans(self):
        d = game()
        bots.update(d, HOMES, T)
        self.assertEqual(bots.level(d, "apt", T), 80)
        self.assertEqual(bots.level(d, "apt", T + 2 * 3600), 70)
        out = bots.update(d, HOMES, T + 13 * 3600)
        self.assertEqual(len(out), 2)                                       # both homes are very messy, said once
        self.assertEqual(bots.update(d, HOMES, T + 13 * 3600 + 60), [])
        t = T + 13 * 3600
        bots.get_bot(d, "dusty", True, HOMES, "apt", t)
        bots.update(d, HOMES, t + 5 * 3600)
        self.assertGreater(bots.level(d, "apt", t + 5 * 3600), 95)
        self.assertEqual(bots.level(d, "house1", t + 5 * 3600), 0)
        self.assertTrue(bots.assign(d, "dusty", "house1", HOMES)[0])
        bots.update(d, HOMES, t + 10 * 3600)
        self.assertGreater(bots.level(d, "house1", t + 10 * 3600), 95)
        self.assertLess(bots.level(d, "apt", t + 10 * 3600), 80)

    def test_clean_now(self):
        d = game()
        bots.update(d, HOMES, T)
        bots.get_bot(d, "suds", False, HOMES, "house1", T)
        t = T + 10
        ok, msg = bots.clean_now(d, "suds", HOMES, "apt", t)
        self.assertTrue(ok)
        self.assertIn("Lakeside Cottage is spotless", msg)
        self.assertEqual(d["life"]["mental"], 53)
        self.assertFalse(bots.clean_now(d, "suds", HOMES, "apt", t + 1)[0])  # already spotless
        self.assertLess(bots.level(d, "apt", t), 81)

    def test_polly_does_every_home(self):
        d = game()
        bots.update(d, HOMES, T)
        bots.get_bot(d, "polly", True, HOMES, "apt", T)
        self.assertFalse(bots.assign(d, "polly", "house1", HOMES)[0])
        bots.update(d, HOMES, T + 1800)
        for h, _n in HOMES:
            self.assertEqual(bots.level(d, h, T + 1800), 100)

    def test_hired_cleaner_stops_when_its_day_is_over(self):
        d = game()
        bots.get_bot(d, "polly", False, HOMES, "apt", T)
        out = bots.update(d, HOMES, T + 86400 + 10 * 3600)
        self.assertTrue(any("is over" in x for x in out))
        self.assertEqual(int(bots.level(d, "apt", T + 86400 + 10 * 3600)), 50)

    def test_home_no_longer_yours(self):
        d = game()
        bots.get_bot(d, "dusty", True, HOMES, "house1", T)
        bots.update(d, HOMES[:1], T + 60)
        self.assertEqual(bots.have(d, "dusty")["home"], "apt")
        bots.update(d, [], T + 120)
        self.assertFalse(bots.clean_now(d, "dusty", [], "apt", T + 130)[0])

    def test_words(self):
        d = game()
        for b in bots.WORKERS + bots.CLEANERS:
            self.assertIn("or buy for", bots.line(d, b, HOMES, T))
            bots.get_bot(d, b["id"], False, HOMES, "apt", T)
            self.assertIn("Hired, 24 hours left", bots.line(d, b, HOMES, T))
        self.assertIn("Dusty and Suds and Polly look after it", bots.home_text(d, "apt", "Starter Apartment", T))
        self.assertIn("Lakeside Cottage", bots.summary(d, HOMES, T))


if __name__ == "__main__":
    unittest.main()
