#!/usr/bin/env python3
"""2.39.0: buying the Starter Apartment, and payment plans for the apartment and houses.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import home_buying as hb  # noqa: E402

DAY = "2026-12-26"


def player(cash=0, checking=None):
    d = {"money": cash, "home": {"owned": [], "apt_rented": False}}
    d["bank"] = {"opened": checking is not None, "checking": checking or 0, "history": []}
    return d


class TermsTests(unittest.TestCase):
    def test_terms_add_up(self):
        t = hb.terms(6500)
        self.assertEqual(t["down"], 650)
        self.assertEqual(t["financed"], 5850)
        self.assertAlmostEqual(t["owed"], 5850 * 1.06, places=2)
        self.assertEqual(t["payments"], hb.PAYMENTS)
        self.assertAlmostEqual(t["payment"] * t["payments"], t["owed"], delta=0.25)
        self.assertIn("24 monthly payments", hb.terms_text(6500))

    def test_small_down_payment_has_a_floor(self):
        self.assertEqual(hb.terms(3000)["down"], 500)


class PlanTests(unittest.TestCase):
    def test_apartment_on_a_plan_is_yours_at_once(self):
        d = player(cash=5000)
        t = hb.open_plan(d, "apt", "Starter Apartment", hb.APARTMENT_PRICE, DAY)
        self.assertTrue(hb.apartment_owned(d))
        self.assertTrue(d["home"]["apt_rented"])
        self.assertIn("apt", d["home"]["owned"])
        self.assertTrue(hb.has_plan(d, "apt"))
        self.assertEqual(hb.plans(d)["apt"]["next_due"], "2027-01-25")
        self.assertEqual(t["down"], 2500)

    def test_payments_come_from_checking_first_then_cash(self):
        d = player(cash=10000, checking=10000)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        pay = hb.plans(d)["house1"]["payment"]
        ok, msg = hb.pay(d, "house1")
        self.assertTrue(ok, msg)
        self.assertAlmostEqual(d["bank"]["checking"], 10000 - pay, places=2)
        self.assertEqual(d["money"], 10000)
        self.assertIn("Home payment", d["bank"]["history"][0])
        d["bank"]["checking"] = 0
        ok, msg = hb.pay(d, "house1")
        self.assertTrue(ok, msg)
        self.assertAlmostEqual(d["money"], 10000 - pay, places=2)

    def test_not_enough_money_says_so_and_changes_nothing(self):
        d = player(cash=0)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        before = dict(hb.plans(d)["house1"])
        ok, msg = hb.pay(d, "house1")
        self.assertFalse(ok)
        self.assertIn("don't have", msg)
        self.assertEqual(hb.plans(d)["house1"], before)

    def test_all_payments_pay_it_off(self):
        d = player(cash=100000)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        owed = hb.plans(d)["house1"]["owed"]
        for _ in range(hb.PAYMENTS):
            ok, msg = hb.pay(d, "house1")
            self.assertTrue(ok, msg)
        self.assertFalse(hb.has_plan(d, "house1"))
        self.assertIn("paid off", msg)
        self.assertAlmostEqual(100000 - d["money"], owed, places=1)
        self.assertIn("house1", d["home"]["owned"])

    def test_pay_off_at_once(self):
        d = player(cash=100000)
        hb.open_plan(d, "loft", "Ironport Loft", 9500, DAY)
        owed = hb.plans(d)["loft"]["owed"]
        ok, msg = hb.pay_off(d, "loft")
        self.assertTrue(ok, msg)
        self.assertAlmostEqual(100000 - d["money"], owed, places=2)
        self.assertEqual(hb.summary(d), "")


class AutopayTests(unittest.TestCase):
    def test_nothing_due_says_nothing(self):
        d = player(cash=100000)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        self.assertEqual(hb.autopay(d, "2027-01-24"), [])

    def test_due_payments_come_out_by_themselves(self):
        d = player(cash=100000)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        msgs = hb.autopay(d, "2027-03-01")     # two payments due by then
        self.assertEqual(len(msgs), 2)
        self.assertEqual(hb.plans(d)["house1"]["payments_left"], hb.PAYMENTS - 2)
        self.assertEqual(hb.plans(d)["house1"]["next_due"], "2027-03-26")

    def test_missed_payment_is_said_once(self):
        d = player(cash=0)
        hb.open_plan(d, "house1", "Lakeside Cottage", 6500, DAY)
        self.assertEqual(len(hb.autopay(d, "2027-01-25")), 1)
        self.assertEqual(hb.autopay(d, "2027-01-26"), [])
        d["money"] = 100000
        self.assertEqual(len(hb.autopay(d, "2027-01-27")), 1)
        self.assertIn("payments left", hb.summary(d))


if __name__ == "__main__":
    unittest.main()
