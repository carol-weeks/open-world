#!/usr/bin/env python3
"""2.29.0: Aqua Sona and Sona Cleaning Services."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import open_world as ow  # noqa: E402
import cleaning_jobs as cj  # noqa: E402
import city_life  # noqa: E402
import daily_life  # noqa: E402


class CleaningJobTests(unittest.TestCase):
    def test_roles_are_in_the_game_once(self):
        ids = [r["id"] for r in ow.EMPLOYMENT_ROLES]
        for r in cj.ROLES:
            self.assertEqual(ids.count(r["id"]), 1, r["id"])
        cj.merge_into_game(ow, city_life)          # a second merge adds nothing
        self.assertEqual(len(ids), len(ow.EMPLOYMENT_ROLES))

    def test_two_companies_and_no_cottage_care(self):
        self.assertEqual({r["employer"] for r in cj.ROLES}, {"Aqua Sona", "Sona Cleaning Services"})
        self.assertNotIn("cottage", repr(cj.ROLES).lower())
        self.assertIn("Sona Cleaning Services", cj.TAB_TITLE)

    def test_category_and_interview(self):
        self.assertIn("cleaning", [c[0] for c in city_life.JOB_CATEGORIES])
        for r in cj.ROLES:
            self.assertEqual(city_life.role_category(r), "cleaning")
            self.assertFalse(daily_life.remote_ok(r))
            qs = city_life.interview_questions(r)
            self.assertEqual(len(qs), 4)

    def test_hire_and_shift_pays(self):
        d = ow.new_save()
        self.assertFalse(cj.is_cleaning_job(d))
        role = cj.find("aqua_pool_tech")
        ok, msg = ow.hire_career_role(d, role)
        self.assertTrue(ok, msg)
        self.assertTrue(cj.is_cleaning_job(d))
        self.assertIs(cj.shift_steps(role), cj.AQUA_STEPS)
        self.assertIs(cj.shift_steps(cj.find("sona_house_cleaner")), cj.SONA_STEPS)
        cash = d["money"]
        res = ow.complete_career_shift(d)
        self.assertTrue(res["ok"])
        self.assertEqual(d["money"], cash + 210)
        self.assertIn("Aqua Sona", cj.summary(d))

    def test_steps_have_unique_keys_and_real_sounds(self):
        for steps in (cj.AQUA_STEPS, cj.SONA_STEPS):
            keys = [s["key"] for s in steps]
            self.assertEqual(len(keys), len(set(keys)))
            for s in steps:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", s["sound"] + ".wav")), s["sound"])
        for r in cj.ROLES:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", r["sound"] + ".wav")), r["sound"])


if __name__ == "__main__":
    unittest.main()
