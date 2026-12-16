#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.22.0 mall and Christmas features.

Run only through tests/gui_mall_check.sh, which gives it a private home folder,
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
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def pump(n=20):
    for _ in range(n):
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)


def run(win):
    try:
        import christmas
        import mall_world
        said = []
        win.say = lambda text, *a, **k: said.append(text)
        win.notebook.set_current_page(win.notebook.page_num(win.pages["mall"]))
        pump()
        check(win.data["settings"].get("christmas") == "auto", "christmas setting defaults to auto")
        on = christmas.in_season()
        check(all(b.get_visible() == on for b in win.xmas_buttons), "Christmas buttons follow the season")
        check(("decorated for Christmas" in win.xmas_label.get_text()) == on, "Christmas greeting on the Mall tab")
        win.mall_walk_sound()
        check(said and said[-1] == christmas.MALL_WALK[0][0], f"walk around the mall: {said[-1:]}")
        win.set_setting("christmas", "on")
        pump()
        check(all(b.get_visible() for b in win.xmas_buttons), "Christmas buttons shown when set to Always")
        win.xmas_decoration()
        check("Center court" in said[-1], "first decoration is the tree")
        m0 = win.data["money"]
        win.xmas_santa()
        check(win.data["money"] == m0 - christmas.SANTA_PHOTO and "Ho ho ho" in said[-1], "visit Santa")
        win.xmas_give(5)
        check(win.data["christmas"]["given"] == 5, "bell ringer")
        win.xmas_wrap()
        check(win.data["christmas"]["wrapped"] == 1, "gift wrap")
        win.xmas_which_carol()
        check(said[-1], "which carol answers")
        win.set_setting("christmas", "off")
        pump()
        check(not any(b.get_visible() for b in win.xmas_buttons), "Christmas buttons hidden when set to Never")
        st = win._shop_mall
        labels = [r[0] for r in st["combo"].get_model()]
        check(len(labels) == len(st["all"]), "shop chooser lists every store")
        spec = [s for s in st["all"] if s.get("specialty")]
        check(len(spec) == 160, f"160 stores with a specialty, got {len(spec)}")
        check(any("couture and luxury" in t for t in labels), "specialty in the shop chooser")
        # pick the designer women's store and check its 40 products are its own
        idx = next(i for i, s in enumerate(st["shown"]) if s["id"] == "womens_designer")
        st["combo"].set_active(idx)
        pump()
        rows = st["lst"].get_children()
        check(len(rows) == 40, f"40 products listed, got {len(rows)}")
        unnamed = []

        def walk(w, where):
            if isinstance(w, (Gtk.Button, Gtk.ComboBox, Gtk.ListBox)) and w.get_visible():
                name = w.get_accessible().get_name() if w.get_accessible() else ""
                if not name:
                    unnamed.append(f"{where}:{type(w).__name__}")
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c, where)
        walk(win.pages["mall"], "Mall")
        walk(win.pages["settings"], "Settings")
        check(not unnamed, f"controls without a name: {unnamed[:15]}")
        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["settings"]["christmas"] == "off" and saved["christmas"]["santa_visits"] == 1, "christmas saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldMallTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
