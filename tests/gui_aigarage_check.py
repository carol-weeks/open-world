#!/usr/bin/env python3
"""2.41.0: opens the real window on a hidden screen, flies an AI helicopter, and buys, tries, picks up and returns vehicles.
Run only through tests/gui_aigarage_check.sh, which gives it a private home folder, a hidden display and no
accessibility bus, and silent speech and sound.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import json
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import ai_garage  # noqa: E402
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR


class Quiet:
    rate = 175

    def __getattr__(self, _name):
        return lambda *a, **k: None


ow.Speaker = ow.Sound = ow.MusicPlayer = Quiet
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 5000000})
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
        for w in ai_garage.WAYS:
            w["seconds"] = 0
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval, ev.state = Gdk.KEY_H, Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
        win.on_key(None, ev)
        check(win._tab_key() == "aiwork" and win.ai_nb.get_current_page() == 2, "Ctrl+Shift+H opens AI Helicopters")
        names = [w.get_accessible().get_name() for part in ("helis", "vehicles") for w in widgets(win.ai_pages[part])
                 if isinstance(w, (Gtk.Button, Gtk.ListBox, Gtk.ComboBoxText)) and not isinstance(w, Gtk.ToggleButton)]
        check(all(names) and len(names) >= 16, names)
        pick(win.heli_list, 0)
        win.heli_enter()
        check("You bought Hopper" in said(), said())
        win.data["city"] = "Maple Ridge"
        win.heli_city_combo.set_active(sorted(ow.CITIES).index("Ironport"))
        win.heli_enter()
        check(win.data["city"] == "Ironport" and "Hopper flew you" in said(), said())
        check(not win.data["home"]["inside"], "you left your home in the other city")
        before = win.data["money"]
        win.heli_city_combo.set_active(sorted(ow.CITIES).index("Maple Ridge"))
        win.heli_fly(True)
        check(win.data["money"] > before, said())
        win.heli_charge()
        check("fully charged" in said(), said())
        win.trip = types.SimpleNamespace(fuel=1)
        win.heli_fly()
        check("Finish your drive" in said(), said())
        win.trip = None
        win.heli_sell()
        check("You sold Hopper" in said(), said())
        # vehicles
        for way in range(3):
            pick(win.aig_cars, 0)
            name = win._aig_shown[0][0]
            win.aig_deal_combo.set_active(way % 2)
            win.aig_way_combo.set_active(way)
            check(win.aig_order(), said())
            win.check_aigarage()
            if way == 2:
                check("is ready" in said(), said())
                win.aig_pick_up()
            check(ai_garage.owns(win.data, win._aig_cars()[1], name), f"{name} has come: {said()}")
        check(len(win._aig_rows) == 3, win._aig_rows)
        trial = next(i for i, r in enumerate(win._aig_rows) if "trying" in r[1])
        pick(win.aig_mine, trial)
        win.aig_drive()
        check("active vehicle" in said(), said())
        win.aig_keep()
        check("is yours" in said(), said())
        before, n = win.data["money"], len(win.data["owned"])
        win.aig_return()
        check("back" in said() and win.data["money"] > before and len(win.data["owned"]) == n - 1, said())
        check(win.data["truck"] in win.data["owned"], "you drive another vehicle now")
        ow.write_save(win.data)
        check(ow.load_save()["ai_garage"] == win.data["ai_garage"], "saved")
        check([c["id"] for c in ow.goals_story.AI_COURIERS][-1] == "heli" and
              "helicopter" in win.ai_courier_combo.get_model()[2][0], "food by helicopter")
    except Exception as e:
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors or "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldBotsTest")
app.connect("activate", lambda a: GLib.timeout_add(1500, run, ow.TruckWindow(a)))
app.run([])
