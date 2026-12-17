#!/usr/bin/env python3
"""2.29.1: jobs at the Vape Shop and the coffee shops, on the Jobs tab."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import shop_jobs as sj  # noqa: E402
import cafe_market  # noqa: E402
import city_life  # noqa: E402


class ShopJobTests(unittest.TestCase):
    def group(self):
        return [r for r in ow.EMPLOYMENT_ROLES if city_life.role_category(r) == "coffee_vape"]

    def test_group_on_the_jobs_tab(self):
        self.assertIn("coffee_vape", [c[0] for c in city_life.JOB_CATEGORIES])
        ids = [r["id"] for r in ow.EMPLOYMENT_ROLES]
        for r in sj.ROLES:
            self.assertEqual(ids.count(r["id"]), 1, r["id"])
        self.assertIn("barista", [r["id"] for r in self.group()])

    def test_every_coffee_shop_and_the_vape_shop_hire(self):
        employers = {r["employer"] for r in self.group()}
        for shop in cafe_market.COFFEE_SHOPS:
            self.assertIn(shop["name"], employers)
        self.assertIn(sj.VAPE_SHOP, employers)

    def test_vape_interview_and_hire(self):
        role = ow.find_role("vape_associate")
        qs = city_life.interview_questions(role)
        self.assertEqual(len(qs), 4)
        self.assertTrue(all(q["q"] in [i[0] for i in sj.INTERVIEW] for q in qs))
        d = ow.new_save()
        ok, msg = ow.hire_career_role(d, role)
        self.assertTrue(ok, msg)
        cash = d["money"]
        self.assertTrue(ow.complete_career_shift(d)["ok"])
        self.assertEqual(d["money"], cash + 175)

    def test_sounds_exist(self):
        for r in sj.ROLES:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", r["sound"] + ".wav")), r["sound"])


if __name__ == "__main__":
    unittest.main()
