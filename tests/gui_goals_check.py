#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.33.0 goals, missions, stories and Sona AI food delivery.

Run only through tests/gui_goals_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import city_life as cl  # noqa: E402
import daily_life as dl  # noqa: E402
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR


class Quiet:
    rate = 175
    ok = True

    def __getattr__(self, _name):
        return lambda *a, **k: None


ow.Speaker = Quiet
ow.Sound = Quiet
ow.MusicPlayer = Quiet
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["home"].update({"apt_rented": True, "inside": False, "locked": True, "fingerprint_enrolled": True})
save["employment"].update({"hired": True, "role_id": "clerk", "role_title": "Depot & Store Clerk",
                           "employer": "Sunvale Depot & Mart", "pay": 220})
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
save["daily"] = dict(save.get("daily", {}), hunger=40)
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def pump(seconds=0.2):
    end = time.time() + seconds
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.01)


def ctrl_key(win, name):
    ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    ev.keyval = Gdk.keyval_from_name(name)
    ev.state = Gdk.ModifierType.CONTROL_MASK
    ev.window = win.get_window()
    win.emit("key-press-event", ev)
    pump()


def ctrl_shift_key(win, name):
    ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    ev.keyval = Gdk.keyval_from_name(name)
    ev.state = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
    ev.window = win.get_window()
    win.emit("key-press-event", ev)
    pump()


def heard(said, text, n=6):
    return any(text in s for s in said[-n:])


def rows(lst):
    return [r.get_child().get_text() for r in lst.get_children()]


def run(win):
    try:
        said = []
        orig_say = win.say
        win.say = lambda text, *a, **k: (said.append(text), orig_say(text, *a, **k))[1]
        win.FOOD_STEP_MS = 60
        win._daily()["commute"].update({"place": "home", "stage": "inside"})
        ctrl_key(win, "d")
        check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages["goals"], "Ctrl+D opens Goals")
        check(len(rows(win.goals_daily)) == 3, f"three daily goals: {rows(win.goals_daily)}")
        check(len(rows(win.goals_ach)) == len(ow.goals_story.ACHIEVEMENTS), "achievement board filled")
        check(len(rows(win.goals_missions)) == len(ow.goals_story.MISSIONS), "missions listed")
        # start Hungry City
        win.goals_missions.select_row(win.goals_missions.get_row_at_index(0))
        win.goals_start_mission()
        check("Hungry City" in win.goals_mission_label.get_text(), win.goals_mission_label.get_text())
        # follow New in Town
        win.goals_stories.select_row(win.goals_stories.get_row_at_index(0))
        win.goals_follow()
        check("Moving Day" in win.goals_story_label.get_text(), win.goals_story_label.get_text())
        # order normal food: counts for the story, the mission and First Bite
        win.food_list.select_row(win.food_list.get_row_at_index(0))
        money0 = win.data["money"]
        win.order_food()
        pump(10)
        check(win.data["goals"]["counts"]["food_order"] == 1, "food order counted")
        check("first_bite" in win.data["goals"]["unlocked"], "First Bite unlocked")
        check(win.data["goals"]["story"]["chapter"] == "first_job", "story moved to chapter 2")
        check(any("Achievement unlocked: First Bite" in s for s in said), f"achievement spoken: {said[-4:]}")
        win.answer_door()          # the first order waits at the door until you answer
        check(heard(said, "Your order was successful"), said[-6:])
        # Sona AI
        win.ai_craving.set_text("something spicy")
        win.ai_suggest()
        check("Sona AI suggests" in win.ai_label.get_text() and "spicy" in win.ai_label.get_text(), win.ai_label.get_text())
        win.ai_courier_combo.set_active(1)
        win.ai_order()
        check(win.data["goals"]["counts"]["ai_food"] == 1, "AI order counted")
        check("drone" in win.ai_label.get_text(), win.ai_label.get_text())
        pump(1.5)
        check(any("is cooking your" in s for s in said), f"told what is happening: {said[-6:]}")
        check(any("Ding dong" in s for s in said) and ow.home_visits.at_door(win.data), f"doorbell: {said[-3:]}")
        hunger = win._daily()["hunger"]
        ctrl_key(win, "r")          # Ctrl+R answers the door
        check(any("Your order was successful" in s and "drone" in s for s in said[-6:]), said[-6:])
        check(win._daily()["hunger"] > hunger or win._daily()["hunger"] == 100, "food eaten at the door")
        while ow.home_visits.at_door(win.data):
            win.answer_door()
        win.data["rides_food"]["orders"] >= 2 or errors.append("orders total")
        # the mission needs one more normal order
        win.order_food()
        pump(1.5)
        win.answer_door()
        check(heard(said, "Your order was successful"), said[-6:])
        check("hungry_city" in win.data["goals"]["missions_done"], "Hungry City finished")
        check(win.data["money"] > money0, "rewards paid more than the food cost")
        # automatic ordering
        win.ai_auto_toggle()
        win._daily()["hunger"] = 5
        win._ai_busy_until = 0
        n = win.data["goals"]["counts"]["ai_food"]
        win.ai_auto_watch()
        check(win.data["goals"]["counts"]["ai_food"] == n + 1, "Sona AI ordered by itself")
        win.ai_auto_watch()
        check(win.data["goals"]["counts"]["ai_food"] == n + 1, "only one automatic order at a time")
        # your own story, without dialogs
        ok, _m, s = ow.goals_story.new_story(win.data, "Test Tale")
        ow.goals_story.add_chapter(win.data, s["id"], "One", "Go for a ride.", "ride", 1)
        win.refresh_goals()
        names = rows(win.goals_stories)
        check(any("Test Tale" in n for n in names), names)
        win.goals_stories.select_row(win.goals_stories.get_row_at_index(len(names) - 1))
        win.goals_read_story()
        check("Chapter 1, One" in said[-1], said[-1])
        win.goals_follow()
        check(win.data["goals"]["story"]["kind"] == "own", "own story followed")
        # 2.33.0: rooms, and a friend who visits
        ctrl_key(win, "r")
        check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages["rooms"], "Ctrl+R opens Rooms")
        rooms = win._rooms()
        bed = next(i for i, r in enumerate(rooms) if r["kind"] == "bedroom")
        win.go_to_room(bed)
        check(heard(said, "Walked into the Master Bedroom"), said[-6:])
        labels = [c.get_child().get_label() for c in win.room_actions.get_children()]
        check("Take a nap" in labels, labels)
        win.room_do("nap")
        check(heard(said, "nap"), said[-6:])
        pump(1.5)
        while ow.home_visits.at_door(win.data):      # the automatic order arrived meanwhile
            win.answer_door()
        win.data["friends"] = ["Amy"]
        win.refresh_rooms()
        win.visit_friends.select_row(win.visit_friends.get_row_at_index(0))
        win.invite_friend()
        check(heard(said, "You text Amy"), said[-6:])
        pump(1.5)
        check(any("Knock knock! Amy" in s for s in said), said[-3:])
        win.answer_door()
        check((ow.home_visits.guest(win.data) or {}).get("name") == "Amy" and win.data["goals"]["counts"]["visit"] == 1, said[-6:])
        win.guest_do("tour")
        check(heard(said, "master bedroom"), said[-6:])
        win.guest_goodbye()
        check(ow.home_visits.guest(win.data) is None, said[-1])
        # 2.34.0: the Craft Center
        ctrl_key(win, "i")
        check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages["crafts"], "Ctrl+I opens the Craft Center")
        check(len(rows(win.crafts_list)) == 15, rows(win.crafts_list))
        win.crafts_list.select_row(win.crafts_list.get_row_at_index(2))     # woodworking
        pump(0.2)
        win.craft_class()
        check(win.task is not None and win.task_page == "crafts", said[-3:])
        for st in list(win.task["steps"]):
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.keyval = Gdk.keyval_from_name(st["key"])
            ev.state = 0
            win._task_key(None, ev)
        check(ow.crafts.level(win.data, "woodworking") == 1, said[-3:])
        check(heard(said, "passed the Beginner Woodworking"), said[-4:])
        win.refresh_crafts()
        win.craft_projects.select_row(win.craft_projects.get_row_at_index(0))
        win.craft_make()
        for st in list(win.task["steps"]):
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.keyval = Gdk.keyval_from_name(st["key"])
            ev.state = 0
            win._task_key(None, ev)
        check(len(win.data["crafts"]["shelf"]) == 1 and "birdhouse" in rows(win.craft_shelf)[0].lower(), rows(win.craft_shelf))
        win.craft_sell()
        check(heard(said, "craft fair") and not win.data["crafts"]["shelf"], said[-3:])
        check(win.data["goals"]["counts"]["craft"] == 2, win.data["goals"]["counts"])
        # 2.35.0: cooking classes on the Kitchen tab
        win.notebook.set_current_page(win.notebook.page_num(win.pages["kitchen"]))
        check(len(rows(win.cook_classes)) == 5, rows(win.cook_classes))
        win.cook_classes.select_row(win.cook_classes.get_row_at_index(0))     # Baking
        win.cookschool_class()
        check(win.task is not None and win.task_page == "cookschool", said[-3:])
        for st in list(win.task["steps"]):
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.keyval = Gdk.keyval_from_name(st["key"])
            ev.state = 0
            win._task_key(None, ev)
        check(ow.crafts.level(win.data, "cook_baking") == 1 and heard(said, "Chef Marie"), said[-3:])
        win.refresh_kitchen()
        hunger = win._daily()["hunger"] = 10
        win.cookschool_cook()
        for st in list(win.task["steps"]):
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.keyval = Gdk.keyval_from_name(st["key"])
            ev.state = 0
            win._task_key(None, ev)
        check(win._daily()["hunger"] > hunger and heard(said, "leftovers"), said[-3:])
        # 2.35.1: Social Butterfly counts every new friend, not only requests you accept
        win.goals_missions.select_row(win.goals_missions.get_row_at_index(
            [m["id"] for m in ow.goals_story.MISSIONS].index("social_butterfly")))
        win.goals_start_mission()
        n = win.data["goals"]["counts"]["friend"]
        win.data["friend_requests"]["sent"].append("Kevin")
        win.accept_sent_request("Kevin", quiet=True)
        check(win.data["goals"]["counts"]["friend"] == n + 1, "a friend who accepts your request counts")
        win.data["friend_requests"]["sent"].append("Chase")
        win._server_friend_news("Chase", "accept")
        check(win.data["goals"]["counts"]["friend"] == n + 2, "a server friend who accepts counts")
        check("social_butterfly" in win.data["goals"]["missions_done"], "Social Butterfly finished")
        # 2.35.1: Road Warrior counts the quick drive too
        win.goals_missions.select_row(win.goals_missions.get_row_at_index(
            [m["id"] for m in ow.goals_story.MISSIONS].index("road_warrior")))
        win.goals_start_mission()
        win.data["fuel"] = 200
        win._daily()["commute"].update({"place": "home", "stage": "running"})
        win.dest_combo.set_active([k for k, _n in ow.daily_life.DESTINATIONS].index("gym"))
        n = win.data["goals"]["counts"]["trip"]
        check(win.start_commute(True), said[-2:])
        pump(7.5)
        check(win.data["goals"]["counts"]["trip"] == n + 1, f"quick drive counted: {said[-3:]}")
        check("3 drives (1 done)" in win.goals_mission_label.get_text(), win.goals_mission_label.get_text())
        # 2.36.0: Daily Goals, Daily Missions and Daily Achievements tabs
        for key, page in (("G", "dailygoals"), ("M", "dailymissions"), ("A", "dailyach")):
            ctrl_shift_key(win, key)
            check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages[page], f"Ctrl+Shift+{key} opens {page}")
        check(len(rows(win.dgoals_list)) == 3 and rows(win.dgoals_list) == rows(win.goals_daily), rows(win.dgoals_list))
        check(len(rows(win.dgoals_hist)) >= 1 and "goals" in rows(win.dgoals_hist)[0], rows(win.dgoals_hist))
        check("Goal streak" in win.dgoals_info.get_text(), win.dgoals_info.get_text())
        check(len(rows(win.dmissions_list)) == 3, rows(win.dmissions_list))
        check(len(rows(win.dach_list)) == 4, rows(win.dach_list))
        # 2.38.0: Must Do Today
        ctrl_shift_key(win, "D")
        check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages["mustdo"], "Ctrl+Shift+D opens mustdo")
        check(len(rows(win.must_list)) == 6, rows(win.must_list))
        check("Must Do streak" in win.must_info.get_text(), win.must_info.get_text())
        win.track("streak")
        pump(3)
        check(win.data["goals"]["musts"]["done"][0] and "done." in rows(win.must_list)[0], rows(win.must_list))
        g = win.data["goals"]
        dm = g["dmissions"]
        m = ow.goals_story.DAILY_MISSION_POOL[dm["picks"][0]]
        for ev, n in m["parts"]:
            have = g["counts"][ev] - dm["base"].get(ev, 0)
            if have < n:
                win.track(ev, n - have)
        pump(3)
        check(dm["done"][0] and any(f"Daily mission complete: {m['name']}" in s for s in said), said[-4:])
        check(rows(win.dmissions_list)[0].count("Done") == 1, rows(win.dmissions_list))
        check("1 of 3 done" in win.dmissions_info.get_text() or sum(dm["done"]) > 1, win.dmissions_info.get_text())
        # every control on the Goals tab has a name for the screen reader
        unnamed = []

        def walk(w):
            if isinstance(w, (Gtk.Button, Gtk.ListBox, Gtk.ComboBox, Gtk.Entry)):
                if not (w.get_accessible().get_name() or "").strip():
                    unnamed.append(type(w).__name__)
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c)
        walk(win.pages["goals"])
        walk(win.pages["dailygoals"])
        walk(win.pages["dailymissions"])
        walk(win.pages["dailyach"])
        walk(win.pages["mustdo"])
        walk(win.pages["delivery"])
        walk(win.pages["rooms"])
        walk(win.pages["crafts"])
        walk(win.pages["kitchen"])
        check(not unnamed, f"controls without a name: {unnamed}")
        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["goals"]["counts"]["food_order"] == 2, "goals saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldGoalsTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
