# Primary owners: Carol Weeks and Joshua Hildebrand
"""Tests for Open World 2.17.0, the Daily Life update (daily_life.py)."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import open_world as ow  # noqa: E402
import daily_life as dl  # noqa: E402
import city_life as cl  # noqa: E402


class DailyLifeTests(unittest.TestCase):
    def setUp(self):
        self.d = ow.new_save()

    def test_no_deliveries_or_cdl(self):
        self.assertFalse(any(r["id"] in ("courier", "freight") for r in ow.EMPLOYMENT_ROLES))
        self.assertFalse(any(s["id"] in ("cdl", "written") for s in ow.SCHOOL_LESSONS))
        for i in dl.COMMERCIAL_TRUCKS:
            self.assertFalse(dl.for_sale(i, [0]))
            self.assertTrue(dl.for_sale(i, [0, i]))      # you keep a big rig you already own
        self.assertTrue(any(t[0] == "Family Sedan" for t in ow.TRUCKS))
        self.assertEqual(ow.vehicle_sound_kind(len(ow.TRUCKS) - 1 - len(ow.world_more.VEHICLES) - len(ow.rides_food.FREE_CARS) - 1 - len(ow.market.EVS) - len(ow.rides_food.LATE_FREE_CARS)), "ford")

    def test_commute_in_order(self):
        d = self.d
        ok, _m, _s = dl.commute_action(d, "start")
        self.assertFalse(ok)
        for act in ("walk_out", "get_in", "start"):
            ok, msg, seq = dl.commute_action(d, act, "Family Sedan")
            self.assertTrue(ok, msg)
            self.assertTrue(seq)
        self.assertTrue(dl.can_drive(d)[0])
        self.assertFalse(dl.commute_action(d, "get_out")[0])          # engine still running
        job = dl.commute_job(d, "work", "Maple Ridge", "Granite City Tech Hub")
        self.assertTrue(job["commute"])
        self.assertEqual(job["to"], "Granite City Tech Hub")
        dl.arrive(d, "work")
        for act in ("turn_off", "get_out", "walk_in"):
            ok, msg, _s = dl.commute_action(d, act, today="2026-12-14")
            self.assertTrue(ok, msg)
        self.assertTrue(dl.onsite_today(d, "2026-12-14"))
        self.assertIn("clock in", msg)
        for name in ("engine_off", "car_door_out", "car_door_in", "keys_jingle", "seat_belt"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, name + ".wav")), name)

    def test_engines_and_animals_2_17_1(self):
        self.assertEqual(dl.sound_kind_for(7), "sedan")
        self.assertEqual(dl.sound_kind_for(9), "diesel")
        for n in ("engine_sedan", "engine_diesel", "engine_start_sedan", "engine_start_diesel", "engine_off_diesel",
                  "engine_start_car_2", "dog_bark_3", "dog_bark_4", "cat_meow_5", "farm_horse_2", "farm_cow_2",
                  "farm_sheep_2", "farm_goat_2", "farm_chicken_2", "farm_chicken_3", "farm_duck_3", "farm_rabbit_2"):
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, n + ".wav")), n)

    def test_every_tab_has_a_sound_2_17_2(self):
        names = [v[0] for v in dl.TAB_SCENES.values()] + list(dl.JOB_CATEGORY_SOUNDS.values()) \
            + list(dl.DESTINATION_SOUNDS.values()) + list(dl.MEAL_SOUNDS.values())
        for n in names:
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, n + ".wav")), n)
        old = {"jobs", "store", "mall", "combat", "plane", "bank_phone", "friends", "garage", "school", "jail", "court",
               "map", "pets", "build", "classes", "home", "restaurants", "travel", "fun", "marina", "arcade"}
        src = open(os.path.join(os.path.dirname(ow.__file__), "open_world.py")).read()
        import re
        keys = re.findall(r'\("([a-z_]+)", "[^"]*", self\.build_', src)
        self.assertGreater(len(keys), 30)
        for k in keys:
            self.assertTrue(k in old or k in dl.TAB_SCENES, f"tab {k} has no sound of its own")
        self.assertEqual({k for k, _n in dl.DESTINATIONS}, set(dl.DESTINATION_SOUNDS))
        self.assertTrue({c[0] for c in ow.city_life.JOB_CATEGORIES} <= set(dl.JOB_CATEGORY_SOUNDS))

    def test_clock(self):
        real = datetime.datetime(2026, 12, 14, 20, 0).timestamp()
        ok, msg = dl.set_custom_time(self.d, 7, 15, real)
        self.assertTrue(ok)
        now = dl.game_now(self.d, real + 60)
        self.assertEqual((now.hour, now.minute), (7, 16))
        self.assertEqual(dl.meal_for_time(now), "breakfast")
        self.assertIn("7:16 in the morning", dl.clock_text(self.d, real + 60))
        dl.set_real_time(self.d)
        self.assertEqual(dl.game_now(self.d, real).hour, 20)
        self.assertFalse(dl.set_custom_time(self.d, 25, 0)[0])

    def test_tasks_and_cooking(self):
        r = dl.find_recipe("pancakes")
        t = dl.cook_task(r)
        self.assertEqual(dl.task_press(t, "x")[0], "wrong")
        for i, s in enumerate(r["steps"]):
            st, _ = dl.task_press(t, s["key"])
            self.assertEqual(st, "done" if i == len(r["steps"]) - 1 else "ok")
        self.d["daily"]["hunger"] = 20
        msg = dl.finish_meal(self.d, r, self.d["life"])
        self.assertIn("pancakes", msg.lower())
        self.assertEqual(self.d["daily"]["hunger"], 60)
        for meal in ("breakfast", "lunch", "dinner"):
            self.assertGreaterEqual(len(dl.recipes_for(meal)), 3)
        self.assertFalse(dl.set_menu(self.d, "lunch", "pancakes")[0])
        self.assertTrue(dl.set_menu(self.d, "lunch", "chicken_salad")[0])

    def test_every_step_sound_exists(self):
        steps = [s for r in dl.RECIPES for s in r["steps"]] + [s for j in dl.MECHANIC_JOBS for s in j["steps"]]
        steps += dl.WFH_STEPS + dl.IT_WFH_STEPS + dl.APPLY_STEPS
        names = {s["sound"] for s in steps} | {e["sound"] for e in dl.GYM_EQUIPMENT} | {"gym_ambience", "store_supermarket", "mall_arcade", "shop_chime"}
        for n in names:
            self.assertTrue(os.path.exists(os.path.join(ow.SOUNDS_DIR, n + ".wav")), n)

    def test_gym_and_mechanic(self):
        d = self.d
        self.assertFalse(dl.gym_member(d, "2026-12-14"))
        self.assertEqual(dl.gym_join(d, True, "2026-12-14"), dl.GYM_MONTH)
        self.assertTrue(dl.gym_member(d, "2027-01-12"))
        self.assertFalse(dl.gym_member(d, "2027-01-13"))
        eq = dl.find_equipment("treadmill")
        msg = dl.finish_workout(d, eq, d["life"])
        self.assertIn("Fitness 24", msg)
        st = dl.wear(d, 0, 70)
        self.assertLess(st["oil"], 25)
        self.assertIn("Engine oil", dl.warnings(d, 0))
        dl.mech_finish(d, 0, dl.find_mech_job("oil"))
        self.assertEqual(dl.car_state(d, 0)["oil"], 100)
        self.assertEqual(dl.mech_cost(dl.find_mech_job("body"), True, 10), 250)

    def test_it_jobs_remote_and_shops(self):
        ids = {r["id"] for r in ow.EMPLOYMENT_ROLES}
        self.assertTrue({"it_help_desk", "network_admin", "cyber_analyst"} <= ids)
        self.assertTrue(any(m["degree"] == dl.IT_DEGREE for m in ow.COLLEGE_MAJORS))
        self.assertGreaterEqual(len(ow.degree_jobs_for(dl.IT_DEGREE)), 2)
        self.assertTrue(dl.remote_ok(ow.find_role("it_help_desk")))
        self.assertFalse(dl.remote_ok(ow.find_role("computer_repair")))
        self.assertEqual(len(cl.interview_questions(ow.find_role("it_help_desk"))), 4)
        yeah = cl.find_store("yeah")
        self.assertEqual(yeah["name"], "YEAH! Store")
        self.assertGreaterEqual(len(yeah["items"]), 15)
        tools = next(i for i in yeah["items"] if i.get("tool_set"))
        self.assertIn("Mechanic tab", cl.apply_item(self.d, yeah, tools))
        self.assertTrue(self.d["daily"]["tool_set"])
        self.assertTrue(cl.find_store("grocery") and cl.find_store("autoparts"))
        self.assertTrue(all(len(s["items"]) >= 10 for s in cl.MALL_STORES + cl.TOWN_SHOPS))

    def test_hunger_and_old_saves(self):
        d = {"settings": {}}
        daily = dl.ensure(d)
        daily["last_hunger_ts"] = 1000.0
        daily["hunger"] = 50
        self.assertEqual(dl.hunger_tick(d, 1000.0 + 3 * dl.HUNGER_DROP_SECONDS + 5), 47)
        self.assertEqual(dl.hunger_words(5), "starving")


if __name__ == "__main__":
    unittest.main()
