#!/usr/bin/env python3
"""Smoke tests for the Open World Linux GTK3 game."""

import os
import sys
import tempfile
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class OpenWorldTests(unittest.TestCase):
    def test_sounds_directory_and_wavs(self):
        import open_world

        self.assertEqual(open_world.APP_NAME, "Open World")
        self.assertIsNotNone(open_world.SOUNDS_DIR)
        self.assertTrue(os.path.isdir(open_world.SOUNDS_DIR))
        wavs = [f for f in os.listdir(open_world.SOUNDS_DIR) if f.endswith(".wav")]
        self.assertGreaterEqual(len(wavs), 160)
        for fn in ("fingerprint_scan.wav", "fingerprint_denied.wav", "door_lock.wav", "door_unlock.wav"):
            self.assertIn(fn, wavs)
        for name in wavs:
            with wave.open(os.path.join(open_world.SOUNDS_DIR, name), "rb") as w:
                self.assertIn(w.getnchannels(), (1, 2), name)
                self.assertIn(w.getsampwidth(), (2, 3, 4), name)   # 2.27.1: 24-bit sounds play too
                self.assertGreater(w.getnframes(), 0, name)
                if name.startswith(("punch", "kick", "heavy_hit", "block", "whoosh", "hurt", "ko_hit", "fight_bell", "arena_cheer", "page_", "mall_food_court", "grocery_scan", "shopping_bag", "coffee_", "fridge_", "eat_meal", "plane_", "fingerprint_", "door_", "place_", "room_", "outdoors", "rain")):
                    self.assertGreaterEqual(w.getframerate(), 44100, name)
                    self.assertEqual(w.getnchannels(), 2, name)

    def test_save_roundtrip_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            import open_world

            old_data_dir = open_world.DATA_DIR
            old_save = open_world.SAVE_FILE
            try:
                open_world.DATA_DIR = tmp
                open_world.SAVE_FILE = os.path.join(tmp, "save.json")
                data = open_world.new_save()
                self.assertEqual(data["money"], 50000)
                self.assertFalse(data["grant"])
                self.assertTrue(data["plane"]["owned"])
                self.assertEqual(data["plane"]["fuel"], 100.0)
                self.assertGreaterEqual(data["inventory"]["groceries"], 6)
                self.assertGreaterEqual(data["inventory"]["coffee"], 6)
                self.assertFalse(data["home"]["apt_rented"])
                self.assertEqual(data["home"]["rent_due"], 350)
                self.assertFalse(data["employment"]["hired"])
                self.assertFalse(data["bank"]["opened"])
                open_world.write_save(data)
                loaded = open_world.load_save()
                self.assertEqual(loaded["money"], 50000)
                self.assertTrue(loaded["plane"]["owned"])
                self.assertEqual(loaded["day"], 1)

                player_data = open_world.new_save()
                player_data["driver"] = "Alex"
                open_world.grant_money(player_data)
                self.assertEqual(player_data["money"], 50467.49)
                self.assertTrue(player_data["grant"])

                dev_data = open_world.new_save()
                dev_data["driver"] = "Josh"
                open_world.grant_money(dev_data)
                self.assertGreaterEqual(dev_data["money"], 800_000_000)
                self.assertTrue(dev_data["grant"])
                self.assertEqual(open_world.grant_money(dev_data), "")          # only once

                # 2.38.0: a developer who already had a game going gets $800,000,000 once too
                old_dev = open_world.new_save()
                old_dev["driver"] = "Carol Weeks"
                old_dev["grant"] = True
                old_dev["money"] = 1000
                self.assertIn("800,000,000", open_world.grant_money(old_dev))
                self.assertEqual(old_dev["money"], 800_001_000)
                open_world.grant_money(old_dev)
                self.assertEqual(old_dev["money"], 800_001_000)
                given = open_world.new_save()
                given["driver"] = "Alex"
                given["grant"] = True
                self.assertEqual(open_world.grant_money(given), "")
            finally:
                open_world.DATA_DIR = old_data_dir
                open_world.SAVE_FILE = old_save

    def test_mall_kitchen_and_homes(self):
        import open_world

        self.assertIn("Coffee Pot", open_world.HOME_ROOMS[3])
        self.assertIn("Fridge", open_world.HOME_ROOMS[3])
        self.assertEqual(len(open_world.HOMES), 15)
        for h in open_world.HOMES:
            self.assertIn("Coffee Pot", h["desc"])
            self.assertIn("Fridge", h["desc"])
        self.assertTrue(any(it["kind"] == "grocery" for it in open_world.MALL_ITEMS))
        self.assertTrue(any(it["kind"] == "coffee" for it in open_world.MALL_ITEMS))
        self.assertTrue(any(it["kind"] == "mall_gear" for it in open_world.MALL_ITEMS))

    def test_combat_system(self):
        import types
        import open_world

        self.assertEqual(len(open_world.FIGHTERS), 6)
        self.assertEqual(len(open_world.COMBAT_GEAR), 4)      # 2.25.1: Brass Knuckles
        data = open_world.new_save()
        c = data["combat"]
        self.assertEqual(c["hp"], 100)
        self.assertEqual(c["max_hp"], 100)
        self.assertEqual(c["stamina"], 100)
        self.assertEqual(c["level"], 1)
        self.assertIsNone(c["active"])

        for m in ("fight_bell", "punch", "kick", "heavy_hit", "block", "whoosh", "hurt", "ko_hit", "arena_cheer"):
            self.assertTrue(hasattr(open_world.Sound, m), m)

        # Simulate combat + kitchen recovery without opening a display window
        dummy = types.SimpleNamespace(
            data=data,
            say=lambda *a, **kw: None,
            save=lambda: None,
            refresh_all=lambda: None,
            refresh_home=lambda: None,
            snd=lambda: False,
            check_not_handcuffed=lambda: True,
        )
        for fn in (
            "_combat_state", "_combat_bonuses", "_apply_combat_xp",
            "start_fight", "combat_move", "train_gym", "rest_combat",
            "buy_combat_gear", "brew_coffee", "use_fridge",
        ):
            setattr(dummy, fn, types.MethodType(getattr(open_world.TruckWindow, fn), dummy))

        self.assertTrue(dummy.buy_combat_gear(open_world.COMBAT_GEAR[0]))
        self.assertIn("boxing_gloves", data["combat"]["gear"])
        self.assertTrue(dummy.train_gym())
        self.assertGreaterEqual(data["combat"]["xp"], 20)
        self.assertTrue(dummy.rest_combat())
        self.assertTrue(dummy.start_fight(open_world.FIGHTERS[0]))
        self.assertIsNotNone(data["combat"]["active"])
        money_before = data["money"]
        for _ in range(12):
            if not data["combat"]["active"]:
                break
            act = data["combat"]["active"]
            if data["combat"]["combo"] >= 2 and data["combat"]["stamina"] >= 25:
                dummy.combat_move("finisher")
            elif act["intent"] == "guard" and data["combat"]["stamina"] >= 22:
                dummy.combat_move("kick")
            elif data["combat"]["stamina"] >= 10:
                dummy.combat_move("jab")
            else:
                dummy.combat_move("block")
        self.assertIsNone(data["combat"]["active"])
        self.assertGreaterEqual(data["combat"]["wins"], 1)
        self.assertGreater(data["money"], money_before)

        data["home"]["inside"] = True
        data["combat"]["hp"] = 50
        data["combat"]["stamina"] = 40
        self.assertTrue(dummy.brew_coffee())
        self.assertGreater(data["combat"]["stamina"], 40)
        self.assertTrue(dummy.use_fridge())
        self.assertGreater(data["combat"]["hp"], 50)

    def test_fingerprint_lock_and_soundscapes(self):
        import types
        import open_world

        for m in ("fingerprint_scan", "fingerprint_denied", "scene", "hush", "_on_amb_need_data"):
            self.assertTrue(hasattr(open_world.Sound, m), m)
        data = open_world.new_save()
        self.assertIn("fingerprint_enrolled", data["home"])
        self.assertFalse(data["home"]["fingerprint_enrolled"])

        spoken = []
        dummy = types.SimpleNamespace(
            data=data,
            say=lambda msg, *a, **kw: spoken.append(msg),
            save=lambda: None,
            refresh_all=lambda: None,
            refresh_home=lambda: None,
            room_sound=lambda d: None,
            _active_home=lambda: open_world.HOMES[0],
            snd=lambda: False,
            check_not_handcuffed=lambda: True,
        )
        for fn in ("rent_apartment", "toggle_home_lock", "check_fingerprint_lock", "toggle_home_inside"):
            setattr(dummy, fn, types.MethodType(getattr(open_world.TruckWindow, fn), dummy))

        self.assertTrue(dummy.rent_apartment())
        self.assertTrue(data["home"]["fingerprint_enrolled"])
        self.assertTrue(data["home"]["locked"])
        # Locked door denies exit
        dummy.toggle_home_inside()
        self.assertTrue(data["home"]["inside"])
        self.assertIn("fingerprint lock", spoken[-1].lower())
        # Verify & unlock via fingerprint scan
        self.assertTrue(dummy.check_fingerprint_lock())
        self.assertIn("fingerprint verified", spoken[-1].lower())
        self.assertTrue(dummy.toggle_home_lock())
        self.assertFalse(data["home"]["locked"])
        self.assertTrue(dummy.toggle_home_inside())
        self.assertFalse(data["home"]["inside"])
        # Re-lock outside with fingerprint
        self.assertTrue(dummy.toggle_home_lock())
        self.assertTrue(data["home"]["locked"])

    def test_daily_streak_pays_40000_once_a_day(self):
        import datetime
        import open_world as ow

        d = ow.new_save()
        d["driver"] = "Alex"
        day = datetime.date(2026, 12, 10)
        start = d["money"]
        self.assertEqual(ow.claim_daily_streak(d, day)["count"], 1)
        self.assertEqual(d["money"], start + 40000)
        self.assertIsNone(ow.claim_daily_streak(d, day))
        self.assertEqual(d["money"], start + 40000)
        self.assertEqual(ow.claim_daily_streak(d, day + datetime.timedelta(days=1))["count"], 2)
        got = ow.claim_daily_streak(d, day + datetime.timedelta(days=5))
        self.assertEqual(got["count"], 1)
        self.assertEqual(d["streak"]["best"], 2)
        self.assertEqual(d["money"], start + 120000)
        nobody = ow.new_save()
        self.assertIsNone(ow.claim_daily_streak(nobody, day))

    def test_notifications(self):
        import open_world as ow

        d = ow.new_save()
        ow.add_notification(d, "one")
        ow.add_notification(d, "two")
        self.assertEqual(d["notifications"][0]["text"], "two")
        self.assertEqual(ow.unread_count(d), 2)
        for _ in range(250):
            ow.add_notification(d, "x")
        self.assertEqual(len(d["notifications"]), ow.MAX_NOTIFICATIONS)

    def test_pregnancy_nine_months_and_nine_days(self):
        import datetime
        import open_world as ow

        start = datetime.date(2026, 1, 1)
        p = ow.new_pregnancy()
        p.update({"active": True, "mode": "days", "start": start.isoformat()})
        weeks, tris = [], []
        for day in range(10):
            prog = ow.pregnancy_progress(p, start + datetime.timedelta(days=day))
            weeks.append(prog["week"])
            tris.append(prog["trimester"])
            self.assertEqual(prog["month"], min(9, day + 1))
        self.assertEqual(tris[:9], [1, 1, 1, 2, 2, 2, 3, 3, 3])
        self.assertEqual(weeks, sorted(weeks))
        self.assertTrue(ow.pregnancy_progress(p, start + datetime.timedelta(days=9))["ready"])
        self.assertFalse(ow.pregnancy_progress(p, start + datetime.timedelta(days=8))["ready"])
        p["mode"] = "months"
        prog = ow.pregnancy_progress(p, start + datetime.timedelta(days=140))
        self.assertEqual(prog["week"], 21)
        self.assertEqual(prog["trimester"], 2)
        self.assertEqual(prog["due"], "2026-10-08")
        self.assertTrue(ow.pregnancy_progress(p, start + datetime.timedelta(days=280))["ready"])
        status = dict((a["id"], st) for a, st in ow.appointment_status(p, prog))
        self.assertEqual(status["anatomy"], "due")
        self.assertEqual(status["glucose"], "upcoming")
        self.assertIn(ow.todays_craving(p, start), ow.CRAVINGS)
        self.assertEqual(ow.baby_size(20), "a banana")

    def test_pets_pay_800_for_care(self):
        import open_world as ow

        d = ow.new_save()
        pet = ow.new_pet(ow.SHELTER_ANIMALS[0])
        before = d["money"]
        self.assertEqual(ow.pet_care_pay(d, pet), 800)
        ow.pet_care_pay(d, pet)
        self.assertEqual(d["money"], before + 1600)
        self.assertEqual(pet["cared"], 2)
        pet["updated"] -= ow.PET_STAT_DROP_SECONDS * 30
        ow.decay_pet(pet)
        self.assertEqual(pet["hunger"], 40)

    def test_built_homes_join_home_list(self):
        import open_world as ow

        d = ow.new_save()
        b = {"id": "built_1_0", "kind": "farm", "name": "Sunny Acres", "city": "Westbrook", "size": "medium",
             "stage": 0, "done": False, "fields": [None] * 4, "animals": {}}
        d["builds"].append(b)
        self.assertEqual(len(ow.all_homes(d)), len(ow.HOMES))
        self.assertEqual(ow.build_stage_cost(b, 0), 10000)
        b["done"] = True
        self.assertEqual(ow.all_homes(d)[-1]["name"], "Sunny Acres")

    def test_new_sounds_present(self):
        import open_world as ow

        for name in ("notification", "friend_request", "friend_accept", "streak_reward", "pet_adopt",
                     "cat_meow", "pet_eat", "pet_bowl", "pet_toy", "groom_bath", "groom_dryer",
                     "build_hammer", "build_saw", "page_build", "page_pets", "farm_chicken", "farm_cow",
                     "farm_goat", "baby_heartbeat"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, name + ".wav")), name)

    def test_old_save_upgrades(self):
        with tempfile.TemporaryDirectory() as tmp:
            import json
            import open_world as ow

            old = (ow.DATA_DIR, ow.SAVE_FILE)
            try:
                ow.DATA_DIR = tmp
                ow.SAVE_FILE = os.path.join(tmp, "save.json")
                with open(ow.SAVE_FILE, "w") as f:
                    json.dump({"driver": "Sam", "money": 10}, f)
                d = ow.load_save()
                self.assertEqual(d["streak"]["count"], 0)
                self.assertFalse(d["pregnancy"]["active"])
                self.assertEqual(d["friend_requests"]["sent"], [])
                self.assertEqual(d["pets"], [])
                self.assertIn("food", d["pet_supplies"])
            finally:
                ow.DATA_DIR, ow.SAVE_FILE = old

    def test_everyday_life_sounds(self):
        import datetime
        import random
        import open_world as ow

        rng = random.Random(1)
        sunday = datetime.datetime(2026, 12, 13, 9, 30)
        picks = {ow.everyday_life_sound(sunday, "Maple Ridge", rng) for _ in range(200)}
        self.assertIn("life_church_bells", picks)
        self.assertIn("life_playground", picks)
        night = datetime.datetime(2026, 12, 10, 2, 0)
        picks = {ow.everyday_life_sound(night, "Ironport", rng) for _ in range(200)}
        self.assertTrue(picks <= {None, "dog_bark", "life_highway"})
        for step in ow.DAILY_ROUTINE:
            for name, _delay in step["sounds"]:
                self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, name + ".wav")), name)
        for name in ("life_church_bells", "life_playground", "life_highway", "life_ac_unit",
                     "keys_jingle", "alarm_clock", "shower", "toilet_flush"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, name + ".wav")), name)


    def test_archery_classes(self):
        import random
        import open_world as ow
        d = ow.new_save()
        self.assertEqual(d["archery"]["passed"], 0)
        ok, msg = ow.archery_begin(d, 1)
        self.assertFalse(ok)
        self.assertIn("Pass Archery 1", msg)
        rng = random.Random(4)
        ok, msg = ow.archery_begin(d, 0, rng)
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 50000 - 45)
        self.assertFalse(ow.archery_begin(d, 0, rng)[0])       # one end at a time
        for _ in range(ow.ARCHERY_ARROWS):
            res = ow.archery_shoot(d, -d["archery"]["end"]["drift"], rng)   # always aim into the wind
            self.assertTrue(res["msg"])
        self.assertTrue(res["finished"])
        self.assertTrue(res["passed_class"], res["msg"])
        self.assertEqual(d["archery"]["passed"], 1)
        self.assertIsNone(d["archery"]["end"])
        self.assertEqual(d["archery"]["arrows"], 6)
        # perfect aim at skill 9 and short range always hits the gold; aiming the wrong way scores less
        self.assertEqual(ow.shot_ring(9, 1, -1, 10, rng)[0], 10)
        self.assertLess(max(ow.shot_ring(0, 1, 1, 70, rng)[0] for _ in range(50)), 5)
        self.assertEqual(ow.ring_text(0)[:4], "Miss")
        self.assertIn("Bullseye", ow.ring_text(10))
        self.assertFalse(ow.archery_shoot(d, 0)["ok"])
        ok, _ = ow.archery_begin(d, None, rng)                  # practice end at 10 meters
        self.assertTrue(ok)
        self.assertEqual(d["archery"]["end"]["distance"], 10)
        for name in ("archery_draw", "archery_hit", "pass_whoosh", "grass_step", "page_college", "class_bell",
                     "class_writing", "class_book"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, name + ".wav")), name)

    def test_college_degree(self):
        import random
        import open_world as ow
        d = ow.new_save()
        self.assertFalse(ow.college_pay(d)[0])
        self.assertTrue(ow.college_enroll(d, "nursing")[0])
        self.assertFalse(ow.college_lecture(d)[0])              # tuition first
        rng = random.Random(1)
        m = ow.find_major("nursing")
        for ci, course in enumerate(m["courses"]):
            ok, msg = ow.college_pay(d)
            self.assertTrue(ok, msg)
            self.assertFalse(ow.college_start_exam(d, rng)[0])  # lectures first
            for _ in course["lessons"]:
                ok, msg = ow.college_lecture(d)
                self.assertTrue(ok, msg)
            self.assertFalse(ow.college_lecture(d)[0])
            self.assertIn(course["lessons"][0][0], ow.college_notes(d))
            self.assertTrue(ow.college_start_exam(d, rng)[0])
            if ci == 0:                                          # fail once on purpose, then retake for free
                for _ in course["lessons"]:
                    q, answers = ow.exam_question(d)
                    lesson = next(l for l in course["lessons"] if l[1] == q)
                    res = ow.college_answer(d, next(i for i, a in enumerate(answers) if a != lesson[2]))
                self.assertTrue(res["finished"])
                self.assertFalse(res["passed"])
                self.assertTrue(ow.college_start_exam(d, rng)[0])
            for _ in course["lessons"]:
                q, answers = ow.exam_question(d)
                lesson = next(l for l in course["lessons"] if l[1] == q)
                res = ow.college_answer(d, answers.index(lesson[2]))
                self.assertTrue(res["correct"])
            self.assertTrue(res["passed"], res["msg"])
        self.assertTrue(res["graduated"])
        self.assertEqual(d["money"], 50000 - 3 * ow.COLLEGE_TUITION)
        self.assertEqual(d["college"]["credits"], 12)
        self.assertEqual(d["college"]["degrees"], ["Bachelor of Science in Nursing"])
        self.assertEqual(ow.degree_pay(d, 200), 240)
        self.assertFalse(ow.college_enroll(d, "nursing")[0])
        self.assertTrue(ow.college_enroll(d, "business")[0])
        for m in ow.COLLEGE_MAJORS:                              # every question has three different answers
            for course in m["courses"]:
                for lesson in course["lessons"]:
                    self.assertEqual(len(lesson), 5)
                    self.assertEqual(len(set(lesson[2:])), 3, lesson[1])

    def test_old_save_gets_classes(self):
        import json
        import open_world as ow
        with tempfile.TemporaryDirectory() as tmp:
            old = ow.SAVE_FILE
            try:
                ow.SAVE_FILE = os.path.join(tmp, "save.json")
                d = ow.new_save()
                del d["archery"], d["college"]
                with open(ow.SAVE_FILE, "w") as f:
                    json.dump(d, f)
                d = ow.load_save()
                self.assertEqual(d["archery"]["passed"], 0)
                self.assertEqual(d["college"]["degrees"], [])
            finally:
                ow.SAVE_FILE = old

    def test_degree_jobs(self):
        import random
        import open_world as ow
        d = ow.new_save()
        major_degrees = {m["degree"] for m in ow.COLLEGE_MAJORS}
        for m in ow.COLLEGE_MAJORS:
            jobs = ow.degree_jobs_for(m["degree"])
            self.assertGreaterEqual(len(jobs), 2, m["name"])
        for role in ow.EMPLOYMENT_ROLES:
            if "degree" in role:
                self.assertIn(role["degree"], major_degrees, role["id"])
                self.assertTrue(role.get("tasks"), role["id"])
            if "sound" in role:
                self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, role["sound"] + ".wav")), role["sound"])
        # Starter jobs stay open without a degree
        for sid in ("clerk", "it_help_desk", "computer_repair"):
            role = ow.find_role(sid)
            self.assertIsNotNone(role)
            self.assertTrue(ow.has_degree_for_role(d, role))
        # Degree job is locked before earning the Education degree
        teacher = ow.find_role("elem_teacher")
        spec_ed = ow.find_role("special_ed_teacher")
        nurse = ow.find_role("registered_nurse")
        ok, msg = ow.hire_career_role(d, teacher)
        self.assertFalse(ok)
        self.assertIn("Bachelor of Arts in Education", msg)
        self.assertIn("Education", msg)
        self.assertFalse(d["employment"]["hired"])
        # Starter job can still be hired
        ok, msg = ow.hire_career_role(d, ow.find_role("clerk"))
        self.assertTrue(ok, msg)
        # Earn the Education degree through lectures and exams
        rng = random.Random(2)
        self.assertTrue(ow.college_enroll(d, "education")[0])
        m = ow.find_major("education")
        for course in m["courses"]:
            self.assertTrue(ow.college_pay(d)[0])
            for _ in course["lessons"]:
                self.assertTrue(ow.college_lecture(d)[0])
            self.assertTrue(ow.college_start_exam(d, rng)[0])
            for _ in course["lessons"]:
                q, answers = ow.exam_question(d)
                lesson = next(l for l in course["lessons"] if l[1] == q)
                res = ow.college_answer(d, answers.index(lesson[2]))
        self.assertTrue(res["graduated"])
        self.assertIn("Elementary School Teacher", res["msg"])
        self.assertIn("Special Education Teacher", res["msg"])
        self.assertTrue(ow.has_degree_for_role(d, teacher))
        self.assertTrue(ow.has_degree_for_role(d, spec_ed))
        self.assertFalse(ow.has_degree_for_role(d, nurse))
        # Hire as Elementary School Teacher and complete shifts cycling through tasks
        ok, msg = ow.hire_career_role(d, teacher)
        self.assertTrue(ok, msg)
        self.assertEqual(d["employment"]["role_id"], "elem_teacher")
        money_before = d["money"]
        res1 = ow.complete_career_shift(d)
        self.assertTrue(res1["ok"])
        self.assertEqual(res1["pay"], 744)
        self.assertEqual(res1["sound"], "class_bell")
        self.assertEqual(res1["task"], teacher["tasks"][0])
        self.assertIn(teacher["tasks"][0], res1["msg"])
        self.assertEqual(d["money"], money_before + 744)
        res2 = ow.complete_career_shift(d)
        self.assertEqual(res2["task"], teacher["tasks"][1])
        # Legacy or unknown role_id still completes shifts cleanly
        d["employment"]["role_id"] = "custom_unknown_role"
        res3 = ow.complete_career_shift(d)
        self.assertTrue(res3["ok"])
        self.assertEqual(res3["task"], "")
        self.assertIsNone(res3["sound"])


if __name__ == "__main__":
    unittest.main()
