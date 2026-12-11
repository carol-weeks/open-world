#!/usr/bin/env python3
"""Tests for the 2.11.0 life update (life_world.py and how open_world.py uses it)."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import life_world as lw  # noqa: E402


class LifeWorldTests(unittest.TestCase):
    def test_majors_have_three_courses_of_good_lessons(self):
        self.assertEqual(len(lw.NEW_MAJORS), 6)
        for m in lw.NEW_MAJORS:
            self.assertEqual(len(m["courses"]), 3, m["name"])
            for c in m["courses"]:
                self.assertEqual(len(c["lessons"]), 3, c["name"])
                for fact, q, right, w1, w2 in c["lessons"]:
                    self.assertTrue(fact and q.strip())
                    self.assertEqual(len({right, w1, w2}), 3, q)

    def test_every_new_degree_has_two_jobs(self):
        for m in lw.NEW_MAJORS:
            jobs = [r for r in lw.NEW_ROLES if r.get("degree") == m["degree"]]
            self.assertEqual(len(jobs), 2, m["degree"])
            for r in jobs:
                self.assertEqual(len(r["tasks"]), 3)
        starters = [r for r in lw.NEW_ROLES if not r.get("degree")]
        self.assertGreaterEqual(len(starters), 8)
        self.assertFalse(any("truck" in r["title"].lower() or "driver" in r["title"].lower() for r in starters))

    def test_sounds_exist(self):
        sounds = {f[:-4] for f in os.listdir(os.path.join(ROOT, "sounds")) if f.endswith(".wav")}
        used = [r["sound"] for r in lw.NEW_ROLES] + [a["sound"] for a in lw.NEW_FARM_ANIMALS]
        for name in used:
            self.assertIn(name, sounds)

    def test_journal_records_and_tracks_money(self):
        j = lw.new_journal()
        t = datetime.datetime(2026, 12, 11, 9, 30)
        self.assertTrue(lw.journal_add(j, "Bought a coffee at the mall.", t))
        self.assertFalse(lw.journal_add(j, "Bought a coffee at the mall.", t))
        self.assertEqual(lw.journal_lines(j, "2026-12-11"), ["09:30  Bought a coffee at the mall."])
        lw.journal_money(j, 1000, t)
        lw.journal_money(j, 1250, t)
        lw.journal_money(j, 1200, t)
        self.assertEqual(j["earned"]["2026-12-11"], 250)
        self.assertEqual(j["spent"]["2026-12-11"], 50)
        for d in range(70):
            lw.journal_add(j, f"Day {d} happened today.", t + datetime.timedelta(days=d))
        self.assertLessEqual(len(j["days"]), 60)

    def test_end_of_day_with_spouse_children_and_bills(self):
        life, j = lw.new_life(), lw.new_journal()
        kids = [{"name": "Emma", "days": 29}]
        paid = []
        life["life_day"] = lw.MONTHLY_BILL_DAYS - 1
        msg = lw.end_of_day(life, j, lw.MOODS[0], "Family and parenting", "Josh", "Josh", kids,
                            lambda amount, why: paid.append(amount) or True)
        self.assertIn("Goodnight", msg)
        self.assertGreater(life["joint"], 0)
        self.assertEqual(kids[0]["stage"], "Toddler")
        self.assertEqual(paid, [250])
        self.assertEqual(life["credit"], 655)
        self.assertEqual(life["energy"], 100)
        life["life_day"] = lw.MONTHLY_BILL_DAYS * 2 - 1
        lw.end_of_day(life, j, lw.MOODS[4], "Work and career", "Nobody", None, [], lambda a, w: False)
        self.assertEqual(life["credit"], 630)

    def test_child_stages_and_school(self):
        self.assertEqual(lw.child_stage({"days": 0}), "Newborn")
        self.assertEqual(lw.child_stage({"days": 30 * 6}), "School-age child")
        self.assertEqual(lw.school_for({"days": 30 * 6})["id"], "elementary")
        self.assertIsNone(lw.school_for({"days": 10}))

    def test_online_and_search(self):
        now = 10_000.0
        players = [{"name": "Carol", "city": "Cedar Falls"},
                   {"name": "Mia", "city": "Sunvale", "joined": "2026-12-01", "last_seen": now - 60},
                   {"name": "Leo", "city": "Lakeshore", "joined": "2026-12-01", "last_seen": now - 3600}]
        self.assertEqual([p["name"] for p in players if lw.online_status(p, now)], ["Carol", "Mia"])
        self.assertEqual([p["name"] for p in lw.search_players(players, "  sun ")], ["Mia"])
        self.assertEqual(lw.search_players(players, "LEO")[0]["name"], "Leo")
        self.assertEqual(len(lw.search_players(players, "")), 3)

    def test_merged_into_the_game(self):
        import open_world as ow
        ids = {m["id"] for m in ow.COLLEGE_MAJORS}
        self.assertTrue({"agriculture", "culinary", "music", "vettech", "psychology", "engineering"} <= ids)
        self.assertEqual(len(ow.COLLEGE_MAJORS), len(ids))
        for m in ow.COLLEGE_MAJORS:
            self.assertGreaterEqual(len(ow.degree_jobs_for(m["degree"])), 2, m["name"])
        self.assertGreaterEqual(len(ow.FARM_ANIMALS), 10)
        self.assertTrue(all(a.get("about") for a in ow.FARM_ANIMALS))
        save = ow.new_save()
        self.assertIn("life", save)
        self.assertIn("journal", save)

    def test_degree_job_needs_the_degree(self):
        import open_world as ow
        d = ow.new_save()
        role = ow.find_role("vet_technician")
        self.assertFalse(ow.hire_career_role(d, role)[0])
        d["college"]["degrees"].append("Bachelor of Science in Veterinary Technology")
        self.assertTrue(ow.hire_career_role(d, role)[0])
        res = ow.complete_career_shift(d)
        self.assertTrue(res["ok"])
        self.assertEqual(d["life"]["energy"], 85)


if __name__ == "__main__":
    unittest.main()
