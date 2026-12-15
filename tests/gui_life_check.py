#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.11.0 tabs.

Run only through tests/gui_life_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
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
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["builds"] = [{"id": "b1", "kind": "farm", "name": "Tester's Farm", "size": "Small", "city": "Westbrook", "stage": 6,
                   "done": True, "fields": [None, None], "animals": {a["id"]: 0 for a in ow.FARM_ANIMALS}, "collected": 0}]
save["spouse"] = "Josh"
save["children"] = [{"name": "Emma", "sex": "girl", "born": "2026-12-01", "days": 200}]
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([{"name": "Mia", "city": "Sunvale", "vehicle": "Ford F-150", "status": "Shopping", "joined": "2026-12-01",
                "last_seen": time.time() - 60},
               {"name": "Leo", "city": "Lakeshore", "vehicle": "Titan XL", "status": "Asleep", "joined": "2026-12-02",
                "last_seen": time.time() - 7200}], f)

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def labels(lst):
    return [r.get_child().get_text() for r in lst.get_children()]


def run(win):
    try:
        tabs = [win.notebook.get_tab_label(win.notebook.get_nth_page(i)).get_text() for i in range(win.notebook.get_n_pages())]
        check(any("Journal" in t for t in tabs) and any("Town Plaza" in t for t in tabs), f"tabs: {tabs}")
        # Journal: things that happen are written down, with money.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["journal"]))
        win.data["money"] -= 100
        win.say("You bought a big bag of groceries at the mall for one hundred dollars.")
        win.refresh_journal()
        rows = labels(win.journal_list)
        check(any("groceries" in r for r in rows), f"journal rows: {rows}")
        check("Spent today: $100" in win.journal_info.get_text(), "spent: " + win.journal_info.get_text())
        check("Quote of the day" in win.journal_info.get_text(), "quote")
        win.life_rest("nap")
        win.life_end_day()
        check("Good night" in win.status.get_text() and "Josh added" in win.status.get_text(), "end of day: " + win.status.get_text())
        check(win.data["life"]["joint"] > 0, "joint account")
        win.life_joint_to_bank()
        # Town Plaza: hospital, schools, adult classes.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["town"]))
        win.data["combat"]["hp"] = 10
        win.hospital_combo.set_active(1)
        win.town_hospital()
        check(win.data["combat"]["hp"] == win.data["combat"]["max_hp"], "emergency room healed")
        win.town_enroll()
        check(win.data["life"]["school"].get("Emma") == "elementary", "Emma enrolled: " + win.status.get_text())
        check(any("Your children here: Emma" in r for r in labels(win.school_list)), "school list")
        win.adult_combo.set_active(2)
        win.town_adult_class()
        check("budgeting" in win.data["life"]["classes_taken"], "class taken")
        # Friends: online list and search.
        win.refresh_friends()
        online = labels(win.online_list)
        check(any(r.startswith("Mia") for r in online) and not any(r.startswith("Leo") for r in online), f"online: {online}")
        win.player_search.set_text("lake")
        win.refresh_friends()
        rows = labels(win.friends_list)
        check(rows and all("Lake" in r for r in rows), f"search rows: {rows}")
        check(win._selected_player()["city"] == "Lakeshore", "selected player follows the search")
        win.player_search.set_text("")
        # Farm Animal Market.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["build"]))
        win.refresh_build()
        horse = next(i for i, a in enumerate(ow.FARM_ANIMALS) if a["id"] == "horse")
        win.animal_combo.set_active(horse)
        check("riding lessons" in win.animal_about.get_text(), "animal description")
        win.buy_farm_animal()
        check(win.data["builds"][0]["animals"]["horse"] == 1, "horse bought: " + win.status.get_text())
        check("1 Horse" in win.herd_info.get_text(), "herd: " + win.herd_info.get_text())
        # Jobs: a starter job that is not trucking, and a degree job.
        win.refresh_all()
        check(ow.find_role("barista") is not None and ow.find_role("civil_engineer") is not None, "new jobs")
        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["life"]["classes_taken"] == ["budgeting"] and saved["journal"]["days"], "saved life and journal")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
