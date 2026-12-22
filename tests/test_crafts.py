#!/usr/bin/env python3
"""2.34.0: the Craft Center: classes, projects, the craft shelf and the craft fair."""

import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import crafts  # noqa: E402
import daily_life  # noqa: E402


class CraftTests(unittest.TestCase):
    def new(self, money=1000):
        d = {"money": money, "life": {"mental": 50}}
        crafts.ensure(d)
        return d

    def test_every_craft_is_complete(self):
        self.assertEqual(len(crafts.CRAFTS), 15)
        self.assertEqual(len({c["id"] for c in crafts.CRAFTS}), 15)
        self.assertIn("crochet", crafts.CRAFT_BY_ID)
        for c in crafts.CRAFTS:
            self.assertEqual(len(c["projects"]), 3, c["id"])
            self.assertEqual(len(c["classes"]), 3, c["id"])
            for steps in c["classes"]:
                self.assertGreaterEqual(len(steps), 4, c["id"])
                for st in steps:
                    self.assertEqual(len(st["key"]), 1)
                    self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", st["sound"] + ".wav")), (c["id"], st))

    def test_classes_in_order_then_projects(self):
        d = self.new()
        self.assertFalse(crafts.start_project(d, "pottery", 0)[0])
        ok, msg, title, steps = crafts.start_class(d, "pottery")
        self.assertTrue(ok, msg)
        self.assertEqual(d["money"], 950)
        self.assertIn("Beginner Pottery", title)
        task = daily_life.new_task("crafts", "pottery", title, steps)
        for st in steps:
            status, _s = daily_life.task_press(task, st["key"])
        self.assertEqual(status, "done")
        self.assertIn("passed the Beginner", crafts.finish_class(d, "pottery"))
        self.assertEqual(crafts.level(d, "pottery"), 1)
        self.assertEqual(crafts.project_choices(d, "pottery"), [(0, "Pinch-pot candy dish")])
        self.assertFalse(crafts.start_project(d, "pottery", 1)[0])
        ok, msg, _t, _s = crafts.start_project(d, "pottery", 0)
        self.assertTrue(ok, msg)
        crafts.finish_project(d, "pottery", 0)
        self.assertEqual(len(d["crafts"]["shelf"]), 1)
        money = d["money"]
        ok, msg = crafts.sell_all(d)
        self.assertTrue(ok)
        self.assertEqual(d["money"], money + crafts.SELL_VALUES[0])
        self.assertFalse(crafts.sell_all(d)[0])

    def test_master_after_three_classes(self):
        d = self.new(money=5000)
        for _ in range(3):
            self.assertTrue(crafts.start_class(d, "knitting")[0])
            crafts.finish_class(d, "knitting")
        self.assertFalse(crafts.start_class(d, "knitting")[0])
        self.assertIn("master", crafts.craft_rows(d)[0])
        self.assertEqual(len(crafts.project_choices(d, "knitting")), 3)

    def test_not_enough_money(self):
        d = self.new(money=10)
        self.assertFalse(crafts.start_class(d, "sewing")[0])
        self.assertEqual(d["money"], 10)

    def test_projects_pay_back(self):
        for lv in range(3):
            self.assertGreater(crafts.SELL_VALUES[lv], crafts.MATERIALS[lv])

    def test_new_sounds_studio_quality(self):
        for name in ("craft_sew", "craft_scissors", "craft_match", "craft_sand", "craft_anvil"):
            with wave.open(os.path.join(ROOT, "sounds", name + ".wav")) as w:
                self.assertEqual((w.getsampwidth(), w.getframerate()), (3, 48000), name)


if __name__ == "__main__":
    unittest.main()
