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
            self.assertEqual(daily_life.remote_ok(r), r["employer"] == "Aqua Sona", r["id"])
            qs = city_life.interview_questions(r)
            self.assertEqual(len(qs), 4)

    def test_hire_and_shift_pays(self):
        d = ow.new_save()
        self.assertFalse(cj.is_cleaning_job(d))
        role = cj.find("aqua_installer")
        ok, msg = ow.hire_career_role(d, role)
        self.assertTrue(ok, msg)
        self.assertTrue(cj.is_cleaning_job(d))
        self.assertIs(cj.shift_steps(role), cj.AQUA_STEPS)
        self.assertIs(cj.shift_steps(cj.find("sona_house_cleaner")), cj.SONA_STEPS)
        cash = d["money"]
        res = ow.complete_career_shift(d)
        self.assertTrue(res["ok"])
        self.assertEqual(d["money"], cash + 240)
        self.assertIn("Aqua Sona", cj.summary(d))

    def test_steps_have_unique_keys_and_real_sounds(self):
        for steps in (cj.AQUA_STEPS, cj.SONA_STEPS):
            keys = [s["key"] for s in steps]
            self.assertEqual(len(keys), len(set(keys)))
            for s in steps:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", s["sound"] + ".wav")), s["sound"])
        for r in cj.ROLES:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", r["sound"] + ".wav")), r["sound"])


    def test_aqua_sona_is_water_filtration_from_home_or_in_person(self):
        aqua = [r for r in cj.ROLES if r["employer"] == "Aqua Sona"]
        self.assertEqual(len(aqua), 3)
        self.assertTrue(all(r["field"] == "water" and r["remote"] for r in aqua))
        self.assertNotIn("pool", repr(aqua).lower())
        task = daily_life.wfh_task(cj.find("aqua_remote_tech"))
        self.assertIs(task["steps"], cj.AQUA_WFH_STEPS)
        self.assertIsNot(daily_life.wfh_task(ow.find_role("accountant"))["steps"], cj.AQUA_WFH_STEPS)
        for s in cj.AQUA_WFH_STEPS:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", s["sound"] + ".wav")), s["sound"])
        self.assertEqual(len({s["key"] for s in cj.AQUA_WFH_STEPS}), len(cj.AQUA_WFH_STEPS))

    def test_old_pool_job_moves_to_water_filtration(self):
        d = ow.new_save()
        d["employment"].update({"hired": True, "role_id": "aqua_pool_tech", "role_title": "Pool Cleaning Technician",
                                "employer": "Aqua Sona", "pay": 210})
        cj.migrate(d)
        self.assertEqual(d["employment"]["role_id"], "aqua_service_tech")
        self.assertEqual(d["employment"]["role_title"], "Water Filtration Service Technician")


if __name__ == "__main__":
    unittest.main()
