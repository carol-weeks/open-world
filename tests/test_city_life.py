#!/usr/bin/env python3
"""Tests for the 2.12.0 city life update (city_life.py and how open_world.py uses it)."""

import os
import random
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import city_life as cl  # noqa: E402


def player(money=500.0, checking=300.0, opened=True):
    return {"money": money, "bank": {"opened": opened, "checking": checking, "savings": 0.0, "history": []},
            "life": {"energy": 50, "health": 50, "mental": 50}, "home": {"furniture": []}, "inventory": {"gifts": 0, "buzz": 0},
            "children": [{"name": "Emma", "care": 50}], "city_life": cl.new_city_life(), "employment": {}}


class CityLifeTests(unittest.TestCase):
    def test_new_majors_have_courses_and_jobs(self):
        self.assertEqual(len(cl.MAJORS), 7)
        for m in cl.MAJORS:
            self.assertEqual(len(m["courses"]), 3, m["name"])
            for c in m["courses"]:
                self.assertEqual(len(c["lessons"]), 3, c["name"])
                for fact, q, right, w1, w2 in c["lessons"]:
                    self.assertTrue(fact and q.strip())
                    self.assertEqual(len({right, w1, w2}), 3, q)
            jobs = [r for r in cl.ROLES if r.get("degree") == m["degree"]]
            self.assertGreaterEqual(len(jobs), 2, m["degree"])

    def test_every_degree_in_the_game_has_jobs(self):
        import open_world as ow
        for m in ow.COLLEGE_MAJORS:
            jobs = [r for r in ow.EMPLOYMENT_ROLES if r.get("degree") == m["degree"]]
            self.assertGreaterEqual(len(jobs), 2, m["degree"])

    def test_jobs_at_schools_hospitals_and_doctors_offices(self):
        import open_world as ow
        cats = {cl.role_category(r) for r in ow.EMPLOYMENT_ROLES}
        for key, _label in cl.JOB_CATEGORIES[1:]:
            self.assertIn(key, cats, key)
        employers = " ".join(r["employer"] for r in ow.EMPLOYMENT_ROLES)
        for word in ("School", "Hospital", "Family Doctors", "Dental", "Airport", "Rail", "Transit", "Cinema", "Tavern"):
            self.assertIn(word, employers)
        ids = [r["id"] for r in ow.EMPLOYMENT_ROLES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_interview_is_four_questions_and_three_right_hires(self):
        import open_world as ow
        for role in ow.EMPLOYMENT_ROLES:
            self.assertIn(cl.role_field(role), cl.INTERVIEW, role["id"])
            qs = cl.interview_questions(role, random.Random(7))
            self.assertEqual(len(qs), 4)
            for q in qs:
                self.assertEqual(len(q["options"]), 4)
                self.assertEqual(len(set(q["options"])), 4, q["q"])
            right = [q["answer"] for q in qs]
            self.assertEqual(cl.grade_interview(qs, right), (4, True))
            three = right[:3] + [(right[3] + 1) % 4]
            self.assertEqual(cl.grade_interview(qs, three), (3, True))
            two = right[:2] + [(right[2] + 1) % 4, (right[3] + 1) % 4]
            self.assertEqual(cl.grade_interview(qs, two), (2, False))

    def test_bank_any_amount(self):
        d = player()
        self.assertEqual(cl.parse_amount("$1,234.567"), 1234.57)
        for bad in ("", "abc", "-5", "0", "nan"):
            self.assertIsNone(cl.parse_amount(bad), bad)
        self.assertTrue(cl.bank_move(d, "deposit", "123.45")[0])
        self.assertAlmostEqual(d["money"], 376.55)
        self.assertAlmostEqual(d["bank"]["checking"], 423.45)
        self.assertTrue(cl.bank_move(d, "withdraw", "23.45")[0])
        self.assertTrue(cl.bank_move(d, "save", "100")[0])
        self.assertTrue(cl.bank_move(d, "unsave", "40")[0])
        self.assertEqual((d["bank"]["checking"], d["bank"]["savings"]), (340.0, 60.0))
        ok, msg = cl.bank_move(d, "withdraw", "5000")
        self.assertFalse(ok)
        self.assertIn("only have", msg)
        self.assertFalse(cl.bank_move(player(opened=False), "deposit", "10")[0])

    def test_bank_card_fingerprint_pin(self):
        d = player()
        self.assertFalse(cl.card_pay(d, 10, "Left thumb", "Tacos")[0])
        self.assertTrue(cl.issue_card(d, "Left thumb")[0])
        self.assertEqual(len(d["city_life"]["card"]["number"]), 16)
        ok, _ = cl.card_pay(d, 12.5, "Left thumb", "Tacos")
        self.assertTrue(ok)
        self.assertEqual(d["bank"]["checking"], 287.5)
        self.assertEqual(d["money"], 500.0)
        for _ in range(cl.CARD_TRIES):
            self.assertFalse(cl.card_pay(d, 1, "Right thumb", "Gum")[0])
        self.assertTrue(d["city_life"]["card"]["locked"])
        self.assertFalse(cl.card_pay(d, 1, "Left thumb", "Gum")[0])
        self.assertFalse(cl.unlock_card(d, "Right thumb")[0])
        self.assertTrue(cl.unlock_card(d, "Left thumb")[0])
        self.assertFalse(cl.card_pay(d, 10000, "Left thumb", "A boat")[0])

    def test_stores(self):
        names = " ".join(s["name"] + " " + s["kind"] for s in cl.MALL_STORES).lower()
        for word in ("furniture", "clothing", "sports", "technology", "jewel", "book", "lingerie", "bath and body", "toy", "baby"):
            self.assertIn(word, names)
        self.assertGreaterEqual(len(cl.MALL_STORES), 15)
        self.assertGreaterEqual(len(cl.TOWN_SHOPS), 5)
        for s in cl.MALL_STORES + cl.TOWN_SHOPS:
            self.assertGreaterEqual(len(s["items"]), 2, s["name"])
            for it in s["items"]:
                self.assertGreater(it["price"], 0)
        d = player()
        toys = cl.find_store("toys")
        cl.apply_item(d, toys, toys["items"][0])
        self.assertGreater(d["children"][0]["care"], 50)
        furn = cl.find_store("furniture")
        self.assertIn("home", cl.apply_item(d, furn, furn["items"][0]))
        self.assertEqual(len(d["home"]["furniture"]), 1)

    def test_restaurants_bars_and_clubs(self):
        kinds = [v["kind"] for v in cl.RESTAURANTS]
        self.assertGreaterEqual(kinds.count("restaurant"), 10)
        self.assertGreaterEqual(kinds.count("bar") + kinds.count("club"), 4)
        self.assertEqual(len({v["cuisine"] for v in cl.RESTAURANTS}), len(cl.RESTAURANTS))
        d = player()
        bar = next(v for v in cl.RESTAURANTS if v["kind"] == "bar")
        beer = next(m for m in bar["menu"] if m[6])
        self.assertIn("do not drive", cl.order_food(d, bar, beer))
        self.assertEqual(d["inventory"]["buzz"], 1)
        self.assertTrue(any(not m[6] for m in bar["menu"]), "every bar has something without alcohol")

    def test_travel(self):
        import open_world as ow
        modes = {m["id"]: m for m in cl.TRAVEL}
        self.assertEqual(set(modes), {"air", "train", "bus"})
        self.assertEqual(len(cl.travel_options(modes["bus"], "Maple Ridge", list(ow.CITIES))), len(ow.CITIES) - 1)
        self.assertEqual(cl.travel_options(modes["air"], "Maple Ridge", list(ow.CITIES)), [])
        self.assertIn("Ocean Bay", cl.travel_options(modes["air"], "Granite City", list(ow.CITIES)))
        km = ow.city_distance("Granite City", "Ocean Bay")
        self.assertGreater(cl.fare(modes["air"], km), cl.fare(modes["train"], km))
        self.assertGreater(cl.fare(modes["train"], km), cl.fare(modes["bus"], km))
        for m in cl.TRAVEL:
            for st in m["stations"] or []:
                self.assertIn(st, ow.CITIES)

    def test_concerts_and_movies(self):
        d = player()
        self.assertIn("encore", cl.attend_concert(d, cl.CONCERTS[0]))
        self.assertIn("popcorn", cl.watch_movie(d, cl.MOVIES[0], ["Large Popcorn with Butter"]))
        self.assertEqual(d["life"]["mental"], 75)

    def test_journal_has_eight_multiple_choice_questions(self):
        d = player()
        d["employment"] = {"hired": True, "role_title": "Bank Teller"}
        qs = cl.journal_questions(d, 120, 30)
        self.assertEqual(len(qs), 8)
        for q in qs:
            self.assertGreaterEqual(len(q["options"]), 2)
        self.assertIn("Bank Teller", qs[1]["options"][0])
        self.assertIn("$120", qs[5]["q"])
        story = cl.record_journal_answers(d, "2026-12-11", qs, [0] * 8)
        self.assertEqual(len(d["city_life"]["journal_answers"]["2026-12-11"]), 8)
        self.assertIn("wonderful", story)

    def test_texting_players(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "messages.json")
            self.assertFalse(cl.send_text(path, "Carol", "Carol", "hi")[0])
            self.assertFalse(cl.send_text(path, "Carol", "Josh", "   ")[0])
            ok, _msg, reply = cl.send_text(path, "Carol", "Josh", "Want to see a movie?")
            self.assertTrue(ok)
            self.assertIsNone(reply)
            self.assertEqual(cl.unread_count(path, "Josh"), 1)
            self.assertEqual(cl.inbox(path, "Josh")[0]["text"], "Want to see a movie?")
            self.assertEqual(cl.unread_count(path, "Josh"), 0)
            ok, _msg, reply = cl.send_text(path, "Carol", "Ray", "Hello", regulars={"Ray"})
            self.assertTrue(reply)
            self.assertEqual(cl.unread_count(path, "Carol"), 1)
            self.assertEqual(len(cl.conversation(path, "Carol", "Ray")), 2)

    def test_map_places_to_live_and_work(self):
        import open_world as ow
        ps = cl.places(ow.HOMES, ow.EMPLOYMENT_ROLES, list(ow.CITIES))
        kinds = {p["kind"] for p in ps}
        self.assertTrue({"live", "work", "shop", "eat", "travel", "fun"} <= kinds)
        for p in ps:
            self.assertIn(p["city"], ow.CITIES, p["name"])
        rented = {r["city"] for r in cl.RENTALS}
        self.assertEqual(rented, set(ow.CITIES))
        d = player()
        ok, msg = cl.rent_place(d, "r_ocean")
        self.assertTrue(ok)
        self.assertTrue(d["home"]["apt_rented"])
        self.assertEqual(d["home"]["rent_due"], 1100)

    def test_livestock_market_starts_a_farm(self):
        import open_world as ow
        d = player()
        d["driver"] = "Carol Weeks"
        d["builds"] = []
        ids = [a["id"] for a in ow.FARM_ANIMALS]
        duck = next(a for a in ow.FARM_ANIMALS if a["id"] == "duck")
        farm, msg = cl.buy_livestock(d, duck, ids)
        self.assertIsNone(farm)
        self.assertIn("farm first", msg)
        farm, msg = cl.buy_livestock(d, duck, ids, start_farm=True)
        self.assertTrue(farm["done"] and farm["kind"] == "farm" and farm["name"] == "Carol's Starter Farm")
        self.assertEqual(farm["animals"]["duck"], 1)
        self.assertIn("Starter Farm", msg)
        farm2, msg = cl.buy_livestock(d, duck, ids)
        self.assertIs(farm2, farm)
        self.assertEqual(farm["animals"]["duck"], 2)
        self.assertEqual(len(d["builds"]), 1)

    def test_every_farm_animal_has_its_own_clear_sound(self):
        import wave
        import open_world as ow
        sounds = [a["sound"] for a in ow.FARM_ANIMALS]
        self.assertEqual(len(sounds), len(set(sounds)))
        for s in sounds:
            with wave.open(os.path.join(ow.SOUNDS_DIR, s + ".wav")) as w:
                self.assertEqual(w.getframerate(), 44100, s)

    def test_old_saves_get_city_life(self):
        import json
        import open_world as ow
        with tempfile.TemporaryDirectory() as tmp:
            old_dir, old_save = ow.DATA_DIR, ow.SAVE_FILE
            try:
                ow.DATA_DIR, ow.SAVE_FILE = tmp, os.path.join(tmp, "save.json")
                s = ow.new_save()
                del s["city_life"]
                with open(ow.SAVE_FILE, "w") as f:
                    json.dump(s, f)
                d = ow.load_save()
                self.assertFalse(d["city_life"]["card"]["has"])
                self.assertEqual(d["city_life"]["pay_with"], "cash")
            finally:
                ow.DATA_DIR, ow.SAVE_FILE = old_dir, old_save


if __name__ == "__main__":
    unittest.main()
