#!/usr/bin/env python3
"""2.41.0: opens the real Open World window on a hidden screen, hires, buys and uses worker and cleaner bots.
Run only through tests/gui_bots_check.sh, which gives it a private home folder, a hidden display and no
accessibility bus, and silent speech and sound.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import bots  # noqa: E402
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR


class Quiet:
    rate = 175

    def __getattr__(self, _name):
        return lambda *a, **k: None


ow.Speaker = ow.Sound = ow.MusicPlayer = Quiet
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["home"].update({"apt_rented": True, "owned": ["apt", "house1"], "active": "apt", "inside": True, "locked": False})
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)
errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def pick(lst, i):
    lst.select_row(lst.get_row_at_index(i))


def widgets(w):
    yield w
    if isinstance(w, Gtk.Container):
        for c in w.get_children():
            yield from widgets(c)


def run(win):
    try:
        said = win.status.get_text
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval, ev.state = Gdk.KEY_y, Gdk.ModifierType.CONTROL_MASK
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["aiwork"]) and win.ai_nb.get_current_page() == 0, "Ctrl+Y opens AI Work")
        check([win.ai_nb.get_tab_label_text(p) for p in win.ai_nb.get_children()] == [
            "Worker Bots", "Cleaner Bots", "AI Helicopters", "Vehicle Delivery", "Missions and Achievements"], "five tabs inside")
        check(len(win.worker_bots.get_children()) == 6 and len(win.cleaner_bots.get_children()) == 3, "nine bots listed")
        check(len(win.bot_homes.get_children()) == 2, "two homes listed")
        pick(win.worker_bots, 0)
        win.data["money"] = 50000
        check(win.bot_get("worker", False) and win.data["money"] == 49940, "hire: " + said())
        check(not win.bot_collect() and "first shift" in said(), "too early: " + said())
        bots.have(win.data, "dash")["sent"] -= 2 * bots.SHIFT
        win.refresh_bots()
        check("2 shifts done" in win.worker_bots._ow_texts[0], win.worker_bots._ow_texts[0])
        check(win.worker_bot_enter() and win.data["money"] == 50000, "collect with Enter: " + said())
        check(win.bot_get("worker", True) and win.data["money"] == 46000, "buy: " + said())
        bots.have(win.data, "dash")["sent"] -= 90000
        win.life_checks()
        check(any("empty battery" in json.dumps(n) for n in win.data["notifications"]), "empty battery notification")
        money = win.data["money"]
        check(win.bot_collect_all() and win.data["money"] == money + 240, "collect all: " + said())
        pick(win.cleaner_bots, 0)
        check(win.cleaner_bot_enter() and "Starter Apartment" in said(), "hire cleaner with Enter: " + said())
        check(win.bot_clean() and "spotless" in said(), "clean now: " + said())
        pick(win.bot_homes, 1)
        check(win.bot_assign() and "Lakeside Cottage" in said(), "move cleaner: " + said())
        win.notebook.set_current_page(win.notebook.page_num(win.pages["home"]))
        check("No cleaner bot looks after it" in win.home_clean_label.get_text(), win.home_clean_label.get_text())
        check(not win.home_clean_btn.get_sensitive(), "clean button is off without a bot")
        pick(win.cleaner_bots, 2)
        check(win.bot_get("cleaner", True), "buy Polly: " + said())
        win.open_ai_work("missions")
        check("AI Work. Missions and Achievements." in said() and win.ai_nb.get_current_page() == 4, said())
        win.refresh_ai_missions()
        pick(win.aim_bots, 0)
        check(win.aim_enter() and "now does your daily missions" in said(), "send a bot: " + said())
        check("Doing your daily missions" in win.aim_bots._ow_texts[0] and "Doing missions" in win.worker_bots._ow_texts[0], win.aim_bots._ow_texts[0])
        money = win.data["money"]
        bots.have(win.data, "dash")["job"]["last"] -= 12 * 300
        win.life_checks()
        check(any("did this for you" in json.dumps(n) for n in win.data["notifications"]) and win.data["money"] > money, "the bot did missions")
        pick(win.aim_bots, 0)
        if bots.have(win.data, "dash").get("job"):
            check(win.aim_enter() and "goes back to its own work" in said(), "call back: " + said())
        pick(win.aim_bots, 1)
        check(not win.aim_send() and "Hire or buy it first" in said(), "not your bot: " + said())
        win.data["bots"]["clean"]["apt"]["level"] = 25
        check(win.home_clean_btn.get_sensitive() and win.home_clean_now() and "every room" in said(), "clean from Home: " + said())
        for w in widgets(win.pages["aiwork"]):
            if isinstance(w, (Gtk.Button, Gtk.ListBox, Gtk.ListBoxRow)):
                check(bool(w.get_accessible().get_name()), f"control without a name: {w}")
        win.save()
        with open(ow.SAVE_FILE) as f:
            check(json.load(f)["bots"]["mine"]["dash"]["own"] is True, "saved with the game")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldBotsTest")
app.connect("activate", lambda a: GLib.timeout_add(1500, run, ow.TruckWindow(a)))
app.run([])
