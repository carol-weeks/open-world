#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.37.0 Bowling Alley.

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
        win.BOWL_ROLL_MS = 20
        ctrl_shift_key(win, "B")
        check(win.notebook.get_nth_page(win.notebook.get_current_page()) is win.pages["bowling"], "Ctrl+Shift+B opens the Bowling Alley")
        check("Bowling Alley" in win.bowl_title.get_text(), win.bowl_title.get_text())
        # bowl against Amy, with the keyboard: N starts, 4 aims, H rolls
        names = [r[0] for r in ow.bowling.rivals(win.data)]
        win.bowl_rival_combo.set_active(1 + names.index("Amy"))
        money0 = win.data["money"]
        key(win, "n")
        b = win.data["bowling"]
        check(b["game"] is not None and b["game"]["rival"] == "Amy", said[-2:])
        check(money0 - win.data["money"] == ow.bowling.LANE_FEE + ow.bowling.SHOE_FEE, "lane and shoes paid")
        key(win, "4")
        check(heard(said, "Aim 4: The pocket"), said[-2:])
        balls = 0
        while b["game"] and balls < 25:
            key(win, "h")
            pump(0.15)
            balls += 1
        check(b["game"] is None and b["games"] == 1, f"game finished after {balls} balls: {said[-3:]}")
        check(any("Game over" in s for s in said), said[-3:])
        check(any("Amy bowls" in s for s in said), "Amy bowled")
        check(win.data["goals"]["counts"]["bowl"] == 1, win.data["goals"]["counts"])
        check(any(r.startswith("Frame 10") for r in rows(win.bowl_sheet)) or rows(win.bowl_sheet) == ["No game yet."], rows(win.bowl_sheet))
        # pro shop
        win.bowl_shop("shoes")
        check(b["own_shoes"], said[-1])
        # pinball with arrows
        win.pinball_start()
        check(b["pinball"] is not None and "Ball 1 of 3" in said[-1], said[-1])
        n = 0
        while b["pinball"] and n < 200:
            side = b["pinball"]["side"]
            key(win, ("Left", "Right", "Down")[side])
            n += 1
        check(b["pinball"] is None and b["pinball_games"] == 1 and b["pinball_best"] > 0, said[-2:])
        # laser tag: always fire where they are
        win.laser_start()
        while b["laser"]:
            key(win, ("Left", "Up", "Right")[b["laser"]["spot"]])
        check(b["laser_wins"] == 1 and any("Your team wins" in s for s in said), said[-2:])
        # karaoke, step by step
        win.karaoke_combo.set_active(2)
        win.karaoke_start()
        check(win.task is not None and win.task_page == "bowling", said[-2:])
        for st in list(win.task["steps"]):
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.keyval = Gdk.keyval_from_name(st["key"])
            ev.state = 0
            win._task_key(None, ev)
        check(b["songs"] == 1 and any("stars out of 5" in s for s in said[-4:]), said[-3:])
        # snack bar
        win._daily()["hunger"] = 20
        win.snack_list.select_row(win.snack_list.get_row_at_index(1))
        win.snack_buy()
        check(win._daily()["hunger"] == 42 and heard(said, "nachos"), said[-1])
        # every control has a name for the screen reader
        unnamed = []

        def walk(w):
            if isinstance(w, (Gtk.Button, Gtk.ListBox, Gtk.ComboBox, Gtk.Entry)):
                if not (w.get_accessible().get_name() or "").strip():
                    unnamed.append(type(w).__name__)
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c)
        walk(win.pages["bowling"])
        check(not unnamed, f"controls without a name: {unnamed}")
        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["bowling"]["games"] == 1, "bowling saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


def key(win, name):
    ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    ev.keyval = Gdk.keyval_from_name(name)
    ev.state = 0
    ev.window = win.get_window()
    win.emit("key-press-event", ev)
    pump(0.05)


app = Gtk.Application(application_id="org.sona.OpenWorldBowlingTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
