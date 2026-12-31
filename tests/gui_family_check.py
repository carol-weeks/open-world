#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.18.0 Work Day, Children, Friends and music features.

Run only through tests/gui_daily_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import datetime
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


def status(win):
    return win.status.get_text()


def run(win):
    try:
        tabs = [win.notebook.get_tab_label(win.notebook.get_nth_page(i)).get_text() for i in range(win.notebook.get_n_pages())]
        check(any("Work Day" in t for t in tabs), f"Work Day tab: {tabs}")
        check(any(t.startswith("Children") for t in tabs), f"Children tab: {tabs}")
        check(not win.pages["children"].get_visible(), "Children tab hidden before you start a family")
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval = Gdk.KEY_k
        ev.state = Gdk.ModifierType.CONTROL_MASK
        win.on_key(None, ev)
        check("start your family" in status(win), "Ctrl+K explains: " + status(win))

        # Children: the tab opens when a baby is on the way, then care for a toddler.
        win.data["pregnancy"].update({"active": True, "mode": "days", "start": datetime.date.today().isoformat(), "partner": "Josh"})
        win.refresh_all()
        check(win.pages["children"].get_visible(), "Children tab shows when a baby is on the way")
        win.data["pregnancy"]["active"] = False
        born = (datetime.date.today() - datetime.timedelta(days=800)).isoformat()
        win.data["children"] = [{"name": "Ava", "sex": "girl", "born": born, "days": 60, "care": 50}]
        win.refresh_all()
        check(win.pages["children"].get_visible(), "Children tab shows with a child")
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["children"]), "Ctrl+K opens Children")
        check(win.child_care("feed") and win.data["children"][0]["care"] == 56, "feed Ava: " + status(win))
        check(win.child_care("park"), "playground: " + status(win))
        check(not win.child_care("homework"), "no homework for a toddler: " + status(win))
        check("Ava" in win.child_details.get_text(), win.child_details.get_text())

        # Work Day: drive to work, start shift, end shift, drive home (timers run at once here).
        win.notebook.set_current_page(win.notebook.page_num(win.pages["workday"]))
        check(not win.workday_start_shift(), "cannot start a shift from home: " + status(win))
        real_timeout = GLib.timeout_add
        ow.GLib.timeout_add = lambda ms, fn, *a: fn(*a)
        try:
            check(win.workday_drive("work"), "drive to work: " + status(win))
            c = win.data["daily"]["commute"]
            check(c["place"] == "work" and c["stage"] == "inside", f"inside at work: {c} {status(win)}")
            check(win.workday_start_shift() and win.data["workday"]["on_shift"], "start shift: " + status(win))
            check(not win.workday_drive("home"), "end the shift before driving home: " + status(win))
            before = win.data["money"] + win.data["bank"].get("checking", 0)
            check(win.workday_end_shift(), "end shift: " + status(win))
            after = win.data["money"] + win.data["bank"].get("checking", 0)
            check(after > before, f"paid for the shift: {before} -> {after}")
            check(win.data["workday"]["shifts_today"] == 1, "shift counted")
            check(win.workday_drive("home"), "drive home: " + status(win))
            check(c["place"] == "home" and c["stage"] == "inside", f"inside at home: {c}")
        finally:
            ow.GLib.timeout_add = real_timeout
        check("Shifts today: 1" in win.workday_info.get_text(), win.workday_info.get_text())

        # Friends: every player, online and offline.
        with open(ow.PLAYERS_FILE, "w") as f:
            json.dump([{"name": "Tester", "joined": "2026-12-01", "last_seen": time.time(), "city": "Maple Ridge", "vehicle": "Family Sedan", "status": "Playing"},
                       {"name": "Josh", "joined": "2026-12-02", "last_seen": time.time() - 7200, "city": "Ironport", "vehicle": "Pickup", "status": "Away"}], f)
        win.refresh_friends()
        rows = [r.get_child().get_text() for r in win.all_players_list.get_children()]
        check(any(r.startswith("Josh") and "offline, last seen 2 hours ago" in r for r in rows), f"Josh offline: {rows[:5]}")
        check(any("online now" in r for r in rows), "online players listed too")
        win.players_filter_combo.set_active(2)
        rows = [r.get_child().get_text() for r in win.all_players_list.get_children()]
        check(rows and all("offline" in r for r in rows), f"offline only: {rows}")

        # Music: Ctrl+M, the Settings box, concert previews.
        check(win.data["settings"]["music"] is True and win.data["settings"]["sounds"] is True, "sound effects and music on by default")
        labels = []

        def find(w):
            if isinstance(w, Gtk.CheckButton):
                labels.append((w.get_label() or "").replace("_", ""))
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    find(c)
        find(win.pages["settings"])
        check(labels[0] == "Sound effects: on or off" and "Music: on or off (Ctrl+M)" in labels[:4],
              f"settings switches: {labels[:4]}")   # 2.21.0 Greetings and 2.40.0 Visitors come between them
        win.toggle_music()
        check(win.data["settings"]["music"] is False and not win.music_check.get_active(), "Ctrl+M turns music off")
        win.toggle_music()
        check(win.data["settings"]["music"] is True and win.music_check.get_active(), "and on again")
        win.concert_list.select_row(win.concert_list.get_row_at_index(1))
        check(win.concert_preview() and "country" in status(win), "country preview: " + status(win))
        check(win.leave_concert(), "leave the preview")
        win._combo_changed(win.animal_combo, "animal_combo")

        # 2.19.0: Closet and Put Things Away inside the Home tab.
        sub = [win.home_nb.get_tab_label(win.home_nb.get_nth_page(i)).get_text() for i in range(win.home_nb.get_n_pages())]
        check(sub[0] == "My Home" and sub[1].startswith("Closet") and sub[2].startswith("Put Things Away"), f"home tabs: {sub}")
        ev.keyval = Gdk.KEY_l
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["home"]) and win.home_nb.get_current_page() == 1,
              "Ctrl+L opens the Closet")
        win.outfit_combo.set_active(2)
        win.shoe_combo.set_active(2)
        check(win.closet_dress() and "sunday best" in status(win).lower(), "get dressed: " + status(win))
        win.data["money"] += 5000
        store = cl.find_store("clothing")
        cl.apply_item(win.data, store, store["items"][3])
        win._buy_mall_item(next(x for x in ow.MALL_ITEMS if x["id"] == "milk_eggs"))
        win.refresh_all()
        ev.keyval = Gdk.KEY_p
        win.on_key(None, ev)
        check(win.home_nb.get_current_page() == 2 and "2 things" in status(win), "Ctrl+P: " + status(win))
        rows = [r.get_child().get_text() for r in win.bags_list.get_children()]
        check(any("Winter Coat" in r and "closet" in r for r in rows) and any("fridge" in r for r in rows), f"bags: {rows}")
        win.bags_list.select_row(win.bags_list.get_row_at_index(1))
        check(win.putaway_selected(False) and "fridge" in status(win), "put the milk in the fridge: " + status(win))
        check(win.putaway_all() and "empty" in win.putaway_info.get_text(), "put everything away: " + status(win))
        check(any("Winter Coat" in win.outfit_combo.get_model()[i][0] for i in range(len(win.outfit_combo.get_model()))),
              "the new coat is in the closet list")
        win.look_place_combo.set_active([p[0] for p in ow.home_life.PLACES].index("fridge"))
        win.putaway_look()
        check("Milk" in status(win), "look in the fridge: " + status(win))

        # 2.20.0: Dealership, Playground and Park, Day Care, Nursery, Playroom, School for the Blind, guide dogs, twins.
        win.data["money"] += 500000
        win.notebook.set_current_page(win.notebook.page_num(win.pages["dealership"]))
        win.dealer_cat_combo.set_active(4)        # four wheelers and off-road
        win.dealer_list.select_row(win.dealer_list.get_row_at_index(0))
        win.dealer_color_combo.set_active(4)
        check(win.dealer_buy() and "Red Trail Boss" in status(win), "buy a red four wheeler: " + status(win))
        check(win.dealer_use() and win.active_sound_kind() == "veh_trailboss", "drive it, with its own engine: " + status(win))
        win.notebook.set_current_page(win.notebook.page_num(win.pages["playground"]))
        win.pg_list.select_row(win.pg_list.get_row_at_index(6))
        check(win.pg_play() and "Seesaw" in status(win), "seesaw: " + status(win))
        check(win.pg_listen() and "Ava is laughing" in status(win), "listen to my children: " + status(win))
        check(not win.bike_ride(), "no bike yet")
        check(win.bike_rent() and win.bike_ride() and "bike path" in status(win), "rent and ride: " + status(win))
        check(win.dc_drop() and win.dc_pick() and "Ava" in status(win), "day care: " + status(win))
        win.home_nb.set_current_page(3)
        check(win.nursery_paint() and win.nursery_add(), "nursery: " + status(win))
        win.nursery_clean("vacuum")
        check("percent clean" in status(win), "clean the nursery: " + status(win))
        win.home_nb.set_current_page(4)
        check(win.playroom_build() and win.playroom_add() and win.playroom_play(), "playroom: " + status(win))
        import world_more as wmod
        win._ask_choice = lambda title, q, options, intro="": options.index(wmod.course_lesson(win.data, "braille")[2])
        check(win.bs_lesson() and "Right" in status(win), "braille lesson: " + status(win))
        check(win.gd_apply() and win.gd_choose(), "guide dog: " + status(win))
        for _ in wmod.GUIDE_TRAINING:
            win.gd_lesson()
        check(win.gd_walk(), "walk with the guide dog: " + status(win))
        win.data["spouse"] = "Josh"
        win.data["pregnancy"] = ow.new_pregnancy()
        win.babies_combo.set_active(1)
        win.start_pregnancy("days")
        check(win.data["pregnancy"]["babies"] == 2 and "twins" in status(win), "twins: " + status(win))
        ms = win._shop_mall
        ms["dept"].set_active(1 + ow.mall_world.departments(ms["all"]).index("Shoes"))
        check(all(s["kind"] == "Shoes" for s in ms["shown"]) and len(ms["shown"]) >= 5, "shoe department")
        ms["lst"].select_row(ms["lst"].get_row_at_index(0))
        ms["color"].set_active(8)
        check(win._shop_buy("mall") and "Pink" in status(win), "buy pink shoes: " + status(win))

        unnamed = []

        def walk(w, tab):
            if isinstance(w, (Gtk.Button, Gtk.ComboBox, Gtk.Entry, Gtk.ListBox, Gtk.CheckButton, Gtk.SpinButton)):
                acc = w.get_accessible()
                name = acc.get_name() if acc else ""
                if not name and isinstance(w, Gtk.Button):
                    name = w.get_label() or ""
                if not (name or "").strip():
                    unnamed.append(f"{tab}: {type(w).__name__}")
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c, tab)
        for i in range(win.notebook.get_n_pages()):
            page = win.notebook.get_nth_page(i)
            walk(page, win.notebook.get_tab_label(page).get_text())
        check(not unnamed, f"controls without a name: {unnamed[:15]} ({len(unnamed)})")
        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["workday"]["total_shifts"] == 1 and saved["children"][0]["care_done"]["list"], "saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldFamilyTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
