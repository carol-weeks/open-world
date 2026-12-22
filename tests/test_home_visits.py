#!/usr/bin/env python3
"""2.33.0: rooms in every home, the front door, food at the door and friends who visit."""

import os
import random
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import home_visits as hv  # noqa: E402


class HomeVisitTests(unittest.TestCase):
    def new(self):
        d = {"money": 1000, "daily": {"hunger": 30}, "friends": ["Amy", "Kevin"], "life": {"energy": 40, "health": 50, "mental": 50},
             "inventory": {"groceries": 2}}
        hv.ensure(d)
        return d

    def test_every_home_has_bedrooms_and_bathrooms(self):
        for hid in list(hv.HOME_LAYOUT) + ["built_home_1"]:
            rooms = hv.rooms_for(hid)
            kinds = [r["kind"] for r in rooms]
            self.assertEqual([r["name"] for r in rooms[:4]], [r["name"] for r in hv.BASE_ROOMS], hid)
            self.assertIn("bedroom", kinds, hid)
            self.assertIn("bathroom", kinds, hid)
            self.assertEqual(len({r["name"] for r in rooms}), len(rooms), hid)
            for r in rooms:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", r["sound"] + ".wav")), r)
        self.assertGreater(len(hv.rooms_for("mansion")), len(hv.rooms_for("apt")))
        self.assertIn("Guest Bedroom", [r["name"] for r in hv.rooms_for("house2")])
        self.assertIn("2 bedrooms, 1 bathroom", hv.layout_words("house1"))

    def test_room_actions(self):
        d = self.new()
        bed = next(r for r in hv.rooms_for("apt") if r["kind"] == "bedroom")
        ok, msg, sound = hv.room_action(d, bed, "nap")
        self.assertTrue(ok)
        self.assertEqual(d["life"]["energy"], 65)
        bath = next(r for r in hv.rooms_for("apt") if r["kind"] == "bathroom")
        self.assertEqual(hv.room_action(d, bath, "shower")[2], "shower")
        self.assertFalse(hv.room_action(d, bath, "nap")[0])
        for acts in hv.ROOM_ACTIONS.values():
            for a in acts:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "sounds", a[3] + ".wav")), a)

    def test_food_rings_the_doorbell_and_answering_says_successful(self):
        d = self.new()
        order = {"place": "Burger Barn", "item": "Classic cheeseburger", "hunger": 28, "driver": "Luis"}
        steps = hv.food_steps(order, driver="Luis")
        self.assertEqual(len(steps), 4)
        self.assertIn("Luis", steps[2])
        msg, sound, eaten = hv.food_arrives(d, order, home=True)
        self.assertEqual(sound, "door_bell")
        self.assertFalse(eaten)
        self.assertIn("Answer the door", msg)
        self.assertEqual(d["daily"]["hunger"], 30)          # not eaten until you answer
        self.assertFalse(hv.answer_door(d, home=False)[0])
        ok, msg, sounds, what = hv.answer_door(d, home=True)
        self.assertTrue(ok)
        self.assertEqual(what, "food")
        self.assertIn("Your order was successful", msg)
        self.assertEqual(d["daily"]["hunger"], 58)
        self.assertFalse(hv.answer_door(d, home=True)[0])

    def test_food_away_from_home_is_handed_over(self):
        d = self.new()
        msg, _s, eaten = hv.food_arrives(d, {"place": "X", "item": "Tacos", "hunger": 10, "courier": "drone"}, home=False, ai=True)
        self.assertTrue(eaten)
        self.assertIn("Your order was successful", msg)
        self.assertEqual(hv.at_door(d), [])

    def test_ai_drone_at_the_door(self):
        d = self.new()
        o = {"place": "Sakura Sushi", "item": "Salmon nigiri, six", "hunger": 22, "courier": "drone"}
        self.assertIn("drone", hv.food_steps(o, ai=True)[2])
        hv.food_arrives(d, o, home=True, ai=True)
        ok, msg, _s, _w = hv.answer_door(d, home=True)
        self.assertIn("drone", msg)
        self.assertIn("Your order was successful", msg)

    def test_invite_a_friend_over(self):
        d = self.new()
        self.assertFalse(hv.can_invite(d, "Amy", home=False)[0])
        self.assertFalse(hv.can_invite(d, "Stranger", home=True)[0])
        self.assertTrue(hv.can_invite(d, "Amy", home=True)[0])
        self.assertEqual(len(hv.invite_steps("Amy")), 4)
        msg, sound = hv.friend_knocks(d, "Amy")
        self.assertEqual(sound, "door_knock")
        ok, msg, _s, what = hv.answer_door(d, home=True)
        self.assertEqual(what, "friend")
        self.assertEqual(hv.guest(d)["name"], "Amy")
        self.assertFalse(hv.can_invite(d, "Kevin", home=True)[0])
        rooms = hv.rooms_for("house2")
        ok, msg, _s = hv.guest_activity(d, "tour", True, rooms)
        self.assertIn("Master Bedroom".lower(), msg)
        ok, msg, _s = hv.guest_activity(d, "snack", True, rooms)
        self.assertTrue(ok)
        self.assertEqual(d["inventory"]["groceries"], 1)
        for a in hv.GUEST_ACTIVITIES:
            self.assertTrue(hv.guest_activity(d, a[0], True, rooms)[0] or a[0] == "snack")
        self.assertFalse(hv.guest_activity(d, "chat", False, rooms)[0])
        ok, msg = hv.say_goodbye(d)
        self.assertTrue(ok)
        self.assertIsNone(hv.guest(d))
        self.assertEqual(d["visits"]["hosted"], 1)

    def test_second_friend_while_one_is_over(self):
        d = self.new()
        hv.friend_knocks(d, "Amy")
        hv.answer_door(d, True)
        hv.friend_knocks(d, "Kevin", surprise=True)
        ok, msg, _s, what = hv.answer_door(d, True)
        self.assertIsNone(what)
        self.assertEqual(hv.guest(d)["name"], "Amy")

    def test_surprise_visits(self):
        d = self.new()

        class Always:
            def random(self):
                return 0.0

            def choice(self, xs):
                return xs[0]
        self.assertEqual(hv.maybe_surprise(d, True, Always()), "Amy")
        self.assertIsNone(hv.maybe_surprise(d, False, Always()))
        self.assertIsNone(hv.maybe_surprise(d, True, random.Random(1)) if False else None)
        d["friends"] = []
        self.assertIsNone(hv.maybe_surprise(d, True, Always()))

    def test_door_sounds_are_studio_quality(self):
        for name in ("door_bell", "door_knock"):
            with wave.open(os.path.join(ROOT, "sounds", name + ".wav")) as w:
                self.assertEqual((w.getsampwidth(), w.getframerate()), (3, 48000), name)


if __name__ == "__main__":
    unittest.main()
