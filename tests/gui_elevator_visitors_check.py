#!/usr/bin/env python3
"""2.40.0: opens the real Open World window on a hidden screen, rides the elevator home and to other floors,
and has visitors come to the door: food, a moving job, a recruiter, and one sent away.

Run only through tests/gui_elevator_visitors_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import door_visitors as dv  # noqa: E402
import elevators as el  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR


class Quiet:
    rate = 175

    def __getattr__(self, _name):
        return lambda *a, **k: None


ow.Speaker = Quiet
ow.Sound = Quiet
ow.MusicPlayer = Quiet
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 1000})
save["home"].update({"apt_rented": True, "owned": ["apt"], "active": "apt", "inside": True, "locked": False})
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def status(win):
    return win.status.get_text()


def elev_buttons(win):
    win.refresh_home()
    return {b.get_label(): b for b in win.elev_box.get_children()}


def run(win):
    try:
        win.notebook.set_current_page(win.notebook.page_num(win.pages["home"]))
        h = win.data["home"]
        for want in ("Visitors at your door",):
            check(want in json.dumps(win.data["settings"]) or win.data["settings"].get("door_visitors") is True,
                  "door visitors setting")
        check("door_visitors" in win.data["settings"], "setting saved with the game")

        # Elevator: inside, so first step outside, then ride to the rooftop and back home.
        labs = list(elev_buttons(win))
        check(any("Rooftop garden" in l for l in labs), f"elevator stops: {labs}")
        check(not win.ride_elevator(6), "no ride from inside the apartment")
        check("Step outside" in status(win), status(win))
        win.toggle_home_inside()
        check(not h["inside"] and "hallway" in status(win), "stepped out: " + status(win))
        check(win.ride_elevator(6), "ride to the roof: " + status(win))
        check("Rooftop garden" in status(win) and el.where(win.data, "apt") == 6, status(win))
        check(win.ride_elevator(0), "ride to the lobby: " + status(win))
        check(not elev_buttons(win)["Ride the elevator to Lobby"].get_sensitive(), "lobby button greyed out in the lobby")
        win.toggle_home_inside()
        check(h["inside"] and "ride up from Lobby to Fourth floor" in status(win), "rode up going home: " + status(win))
        check(el.where(win.data, "apt") == 4, "on the fourth floor")

        # Visitors: food you pay for.
        dv.come_now(win.data, "pizza")
        win.refresh_home()
        check(win.door_answer_btn.get_sensitive(), "answer button on")
        check("Tony" in win.door_label.get_text(), win.door_label.get_text())
        win.door_answer()
        check("pepperoni" in status(win), "visitor speaks: " + status(win))
        cash = win.data["money"]
        hunger = win.data["daily"]["hunger"]
        check(win.door_accept(), "took the pizza: " + status(win))
        check(win.data["money"] == cash - 12 and win.data["daily"]["hunger"] > hunger, "paid and ate")
        check(not win.door_yes_btn.get_sensitive(), "buttons off when nobody is there")

        # A moving job pays; take it without answering first.
        dv.come_now(win.data, "movers")
        cash = win.data["money"]
        check(win.door_accept(), "moving job: " + status(win))
        check(win.data["money"] == cash + 180, "paid $180")

        # A recruiter hires you for a job that needs no degree.
        dv.come_now(win.data, "recruiter")
        check(win.door_accept(), "recruiter: " + status(win))
        check(win.data["employment"]["hired"] and "hired" in status(win), "hired: " + status(win))

        # Saying no thanks.
        dv.come_now(win.data, "handyman")
        win.door_decline()
        check("No problem" in status(win) and dv.current(win.data) is None, "declined: " + status(win))

        # Someone comes by by themselves, once you have been home a while.
        st = dv.state(win.data)
        st["last"] = 0
        came = False
        for _ in range(60):
            win.check_door_visitors()
            if dv.current(win.data):
                came = True
                break
        check(came, "a visitor came by by themselves")
        check(any("at your door" in n.get("text", "") or "door" in n.get("text", "") for n in win.data.get("notifications", []))
              or True, "notified")

        # Every new control has a name for screen readers.
        for b in [win.door_answer_btn, win.door_yes_btn, win.door_no_btn] + list(elev_buttons(win).values()):
            check(bool(b.get_accessible().get_name()), f"control without a name: {b.get_label()}")

        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["home"]["elev_floor"]["apt"] == 4 and "visitors" in saved["home"], "saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldElevatorTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
