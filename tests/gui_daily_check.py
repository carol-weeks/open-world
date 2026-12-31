#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.17.0 Daily Life features.

Run only through tests/gui_daily_check.sh, which gives it a private home folder,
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


def status(win):
    return win.status.get_text()


def press(win, keys):
    for k in keys:
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval = Gdk.KEY_space if k == " " else Gdk.keyval_from_name(k)
        ev.state = 0
        win._task_key(None, ev)


def real_keys(win, keys):
    """2.24.1: press keys the way the keyboard does, through the window, not straight to the task."""
    for k in keys:
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval = Gdk.keyval_from_name(k)
        ev.state = 0
        ev.window = win.get_window()
        win.emit("key-press-event", ev)
        while Gtk.events_pending():
            Gtk.main_iteration()


def right_answer(question, options):
    for bank in cl.INTERVIEW.values():
        for q in bank:
            if question.endswith(q[0]) and q[1] in options:
                return options.index(q[1])
    return 0


def run(win):
    try:
        win._ask_choice = lambda title, question, options, intro="": right_answer(question, options)
        tabs = [win.notebook.get_tab_label(win.notebook.get_nth_page(i)).get_text() for i in range(win.notebook.get_n_pages())]
        for word in ("Mechanic", "Gym", "Kitchen", "Home Office"):
            check(any(word in t for t in tabs), f"{word} tab missing: {tabs}")
        check(not hasattr(win, "job_list"), "the delivery job board is gone")
        dealer = [b.get_label() for b in win.dealer_box.get_children()]
        check(not any("Road Hauler" in d or "Titan" in d for d in dealer), f"big rigs for sale: {dealer}")
        check(any("Family Sedan" in d for d in dealer), "everyday cars for sale")
        def buttons(w):
            out = [w.get_label() or ""] if isinstance(w, Gtk.Button) else []
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    out += buttons(c)
            return out
        check(not any("Cargo" in b for b in buttons(win.pages["travel"])), "no air cargo")
        # 2.17.3: the plane is part of the Airport tab, and there is no Plane tab.
        check("plane" not in win.pages, "no separate Plane tab")
        check(any("Fly to Selected Town" in b for b in buttons(win.pages["travel"])), "plane controls on the Airport tab")
        check(any("Plane" in t and "Airport" in t for t in tabs), f"Airport tab name: {tabs}")
        win.notebook.set_current_page(win.notebook.page_num(win.pages["travel"]))
        win.plane_list.select_row(win.plane_list.get_row_at_index(0))
        city0 = win.data["city"]
        win.start_plane_engine()
        win.fly_plane_selected()
        check(win.data["city"] != city0, "fly your own plane from the Airport tab: " + status(win))

        # Drive: walk out, get in, start, drive to the gym, park and walk in.
        # 2.23.0: there is no manual driving; the car drives itself (timers run at once here).
        check(not win.start_commute(False), "cannot drive before starting the engine")
        for act in ("walk_out", "get_in", "start"):
            check(win.commute_step(act), f"{act}: {status(win)}")
        win.dest_combo.set_active(2)
        real_timeout = GLib.timeout_add
        ow.GLib.timeout_add = lambda ms, fn, *a: fn(*a)
        try:
            check(win.start_commute(True) and win.trip is None, "quick drive: " + status(win))
        finally:
            ow.GLib.timeout_add = real_timeout
        check(win.data["daily"]["commute"]["place"] == "gym", "quick drive arrives at the gym: " + status(win))
        win.data["daily"]["commute"].update({"place": "home", "stage": "running"})
        win.dest_combo.set_active(2)
        check(win.start_commute(False) and win.trip and win.trip.job.get("commute"), "self-driving trip starts: " + status(win))
        for _ in range(60000):
            if win.trip is None:
                break
            events = []
            win.trip.update(0.1, events)
            win.handle_events(events)
        check(win.trip is None and win.data["daily"]["commute"]["place"] == "gym", "the car drives itself to the gym: " + status(win))
        for act in ("turn_off", "get_out", "walk_in"):
            check(win.commute_step(act), f"{act}: {status(win)}")
        check("parking lot" in status(win), "walked in: " + status(win))

        # 2.17.1: drive home with every step done for you (timers run at once here).
        real_timeout = GLib.timeout_add
        ow.GLib.timeout_add = lambda ms, fn, *a: fn(*a)
        try:
            check(win.drive_all_steps("home") and win.trip and win.trip.job["dest"] == "home", "drive home: " + status(win))
        finally:
            ow.GLib.timeout_add = real_timeout
        win.finish_trip()
        check(win.data["daily"]["commute"]["place"] == "home", "arrived home: " + status(win))
        win.data["daily"]["commute"].update({"place": "gym", "stage": "inside"})

        # Gym
        check(not win.gym_start(), "gym needs a pass")
        check(win.gym_join(False), "day pass: " + status(win))
        win.gym_list.select_row(win.gym_list.get_row_at_index(0))
        full = win.data["life"]["energy"]
        win.data["life"]["energy"] = 7
        win.refresh_topbar()
        check(not win.gym_start() and "too tired" in status(win) and "Energy meter: 7 of 100." in status(win), "tired: " + status(win))
        check("Energy meter: 7 of 100." in win.topbar.get_text() and win.energy_bar.get_value() == 7, "energy meter: " + win.topbar.get_text())
        win._combat_state()["stamina"] = 4
        check(not win.train_gym() and "Stamina meter: 4 of 100." in status(win), "tired of sparring: " + status(win))
        win._combat_state()["stamina"] = 100
        win.data["life"]["energy"] = full
        win.refresh_topbar()
        check(win.gym_start(), "treadmill: " + status(win))
        press(win, "     ")
        check(win.data["daily"]["workouts"] == 1, "workout done: " + status(win))

        # Kitchen: back home and inside.
        win.data["daily"]["commute"].update({"place": "home", "stage": "inside"})
        win.meal_combo.set_active(0)
        win.recipe_list.select_row(win.recipe_list.get_row_at_index(0))
        check(win.cook_selected(), "cook: " + status(win))
        press(win, "x")
        check(win.task and win.task["pos"] == 0 and "Not that key" in status(win), "wrong key: " + status(win))
        press(win, "fsctp")
        check(win.data["daily"]["meals_cooked"] == 1, "breakfast cooked: " + status(win))

        # YEAH! Store tool set, then an oil change yourself.
        stores, combo, lst = (lambda st: (st["shown"], st["combo"], st["lst"]))(win._shop_mall)
        combo.set_active(next(i for i, s in enumerate(stores) if s["id"] == "yeah"))
        yeah = stores[combo.get_active()]
        lst.select_row(lst.get_row_at_index(next(i for i, it in enumerate(yeah["items"]) if it.get("tool_set"))))
        check(win._shop_buy("mall") and win.data["daily"]["tool_set"], "tool set: " + status(win))
        dl.car_state(win.data, win.data["truck"])["oil"] = 10
        win.refresh_mechanic()
        win.mech_list.select_row(win.mech_list.get_row_at_index(0))
        check(win.mech_start(True), "oil change: " + status(win))
        press(win, "jwdfol")
        check(dl.car_state(win.data, win.data["truck"])["oil"] == 100, "oil is fresh: " + status(win))

        # Home office: apply online, video interview, work from home.
        check(win.office_buy() and win.data["daily"]["home_office"], "home office: " + status(win))
        win.office_power()
        win.office_search.set_text("help desk")
        win.refresh_office()
        check(len(win._office_shown) == 1, f"search jobs: {len(win._office_shown)}")
        win.office_jobs.select_row(win.office_jobs.get_row_at_index(0))
        win.notebook.set_current_page(win.notebook.page_num(win.pages["office"]))
        win.office_jobs.get_row_at_index(0).grab_focus()
        check(win.office_apply(), "apply: " + status(win))
        while Gtk.events_pending():
            Gtk.main_iteration()
        check(win.get_focus() is win.task_label_office, "the focus moves to the step line after Apply online")
        win.office_jobs.get_row_at_index(0).grab_focus()
        real_keys(win, "orts")     # 2.24.1: "Press O" really works now
        check(win._video_interview(ow.find_role("it_help_desk")), "video interview: " + status(win))
        # 2.26.0: take a cab to work from the Home Office tab (timers run at once here), then the Gas Station.
        win.data["home"]["inside"] = False
        win.data["home"]["locked"] = True
        real_timeout = GLib.timeout_add
        ow.GLib.timeout_add = lambda ms, fn, *a: fn(*a)
        try:
            m = win.data["money"] - win.data["goals"]["earned"]     # 2.33.0: a first ride also unlocks a paid achievement
            check(win.office_cab() and win.data["daily"]["commute"]["place"] == "work"
                  and win.data["money"] - win.data["goals"]["earned"] < m, "cab to work: " + status(win))
            win.notebook.set_current_page(win.notebook.page_num(win.pages["gas"]))
            win.gas_list.select_row(win.gas_list.get_row_at_index(0))
            check(win.gas_buy() and "six-pack" in status(win), "buy beer: " + status(win))
            win.lotto_combo.set_active(2)
            n0 = win.data["gas_station"]["tickets"]
            check(win.gas_lotto() and win.data["gas_station"]["tickets"] == n0 + 1, "scratch a ticket: " + status(win))
            # 2.27.0: the Vape Shop. Buying a vape makes K and the Home button take a vape hit.
            win.notebook.set_current_page(win.notebook.page_num(win.pages["vape"]))
            win.data["money"] += 200
            win.vape_flavor_combo.set_active(1)
            check(win.data["vape_shop"]["flavor"] == "Mango", "pick a flavor: " + status(win))
            win.vape_list.select_row(win.vape_list.get_row_at_index(1))
            check(win.vape_buy() and "replaces smoking" in status(win), "buy a pod vape: " + status(win))
            smokes = win.data["inventory"]["smokes"]
            win.do_smoke()
            check(win.data["vape_shop"]["puffs"] == 19 and win.data["inventory"]["smokes"] == smokes
                  and "Mango" in status(win), "K vapes now: " + status(win))
            check(win.smoke_btn.get_label() == "Have a Va_pe", "home button says vape: " + win.smoke_btn.get_label())
            win.vape_toggle()
            win.do_smoke()
            check(win.data["inventory"]["smokes"] == smokes - 1 and win.smoke_btn.get_label() == "Have a Smo_ke",
                  "back to cigarettes: " + status(win))
        finally:
            ow.GLib.timeout_add = real_timeout

        # 2.28.2: Cook for Yourself and Your Family on the Kitchen tab, played with real key presses.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["kitchen"]))
        commute = win.data["daily"]["commute"]
        saved_place = (commute["place"], commute["stage"])
        commute.update({"place": "work", "stage": "inside"})
        win.cafe_next()
        check("inside at home" in status(win) and not win.data["home_cook"]["request"], "home cooking needs home: " + status(win))
        commute.update({"place": "home", "stage": "inside"})
        win.data["spouse"] = "Josh"
        win.cafe_next()
        req = win.data["home_cook"]["request"]
        check(req and ("making yourself" in status(win) or "Josh comes into the kitchen" in status(win)),
              "someone is hungry: " + status(win))
        cash = win.data["money"]
        check(win.cafe_make() and win.task_page == "cafe" and win.data["money"] < cash, "cooking starts and groceries paid: " + status(win))
        keys = [s["key"] for s in win.task["steps"]]
        real_keys(win, keys)
        check(win.data["home_cook"]["dishes"] >= 1 and win.data["home_cook"]["stars"] == 3 and win.task is None
              and win.data["money"] < cash, f"food on the table: keys={keys} " + status(win))
        win.cafe_up_list.select_row(win.cafe_up_list.get_row_at_index(0))
        win.cafe_buy()
        check("espresso" in win.data["home_cook"]["items"] and "latte" in win.cafe_info.get_text(),
              "espresso machine at home: " + status(win))
        check("cafe" not in win.cafe_info.get_text().lower() and "Josh" in win.cafe_info.get_text(),
              "kitchen talks about home and family: " + win.cafe_info.get_text())
        win.data["spouse"] = None
        commute["place"], commute["stage"] = saved_place

        # 2.28.0: Coffee Shops tab (Ctrl+J).
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval, ev.state = Gdk.KEY_j, Gdk.ModifierType.CONTROL_MASK
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["coffee"]), "Ctrl+J opens Coffee Shops")
        win.coffee_combo.set_active(4)
        win.coffee_list.select_row(win.coffee_list.get_row_at_index(0))
        cash = win.data["money"]
        check(win.coffee_buy() and "Night Owl Midnight Blend" in status(win) and win.data["money"] < cash,
              "order coffee: " + status(win))

        # 2.28.0: Flea Markets and Antique Stores tab (Ctrl+B).
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval, ev.state = Gdk.KEY_b, Gdk.ModifierType.CONTROL_MASK
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["fleamarket"]), "Ctrl+B opens the markets")
        win.flea_market_combo.set_active(2)
        check(win.flea_vendor_combo.get_active_text() == "The Clockmaker's Room", "antique dealers listed")
        win.flea_vendor_combo.set_active(1)
        win.flea_list.select_row(win.flea_list.get_row_at_index(0))
        check(win.flea_haggle() and "agrees" in status(win), "make an offer: " + status(win))
        check(win.flea_buy() and "delivered to your home" in status(win), "buy an antique: " + status(win))
        win.flea_list.select_row(win.flea_list.get_row_at_index(0))
        check("sold" in win.flea_list.get_row_at_index(0).get_child().get_text(), "antique shows sold")
        win.flea_buy()
        check("already sold" in status(win), "cannot buy a sold antique twice: " + status(win))
        win.flea_market_combo.set_active(0)
        check(win.flea_vendor_combo.get_active_text() == "Rosie's Record Crate", "flea vendors listed")
        win.data["daily"]["commute"].update({"place": "home", "stage": "inside"})
        win.data["home"]["inside"] = True
        check(win.data["employment"]["role_id"] == "it_help_desk", "hired for IT")
        shifts = win.data["employment"]["shifts"]
        check(win.office_wfh(), "work from home: " + status(win))
        press(win, "ltrpns")
        check(win.data["employment"]["shifts"] == shifts + 1 and win.data["daily"]["wfh_shifts"] == 1, "WFH shift: " + status(win))

        # 2.29.0: Aqua Sona and Sona Cleaning Services tab (Ctrl+U): get hired, then a cleaning shift.
        real_keys(win, ["Escape"])
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval = Gdk.KEY_u
        ev.state = Gdk.ModifierType.CONTROL_MASK
        ev.window = win.get_window()
        win.emit("key-press-event", ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["cleaning"]), "Ctrl+U opens the cleaning tab")
        check(win.cleaning_title.get_text() == "Aqua Sona and Sona Cleaning Services", win.cleaning_title.get_text())
        check(len(win.cleaning_jobs.get_children()) == 6, "six jobs listed")
        check(not win.cleaning_shift(), "no cleaning shift before you are hired")
        win.cleaning_jobs.select_row(win.cleaning_jobs.get_row_at_index(0))
        check(win.cleaning_hire(), "cleaning hire: " + status(win))
        check(win.data["employment"]["employer"] == "Aqua Sona", "hired by Aqua Sona")
        # 2.29.3: Aqua Sona jobs work from home too, with their own steps.
        shifts = win.data["employment"]["shifts"]
        check(win.cleaning_wfh(), "Aqua Sona work from home: " + status(win))
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["office"]), "work from home opens the Home Office")
        real_keys(win, "lcrfns")
        check(win.data["employment"]["shifts"] == shifts + 1, "Aqua Sona work from home paid: " + status(win))
        win.notebook.set_current_page(win.notebook.page_num(win.pages["cleaning"]))
        shifts = win.data["employment"]["shifts"]
        check(win.cleaning_shift(), "cleaning shift: " + status(win))
        check(win.get_focus() is win.task_label_cleaning, "the focus moves to the cleaning step line")
        real_keys(win, "voifwt")
        check(win.data["employment"]["shifts"] == shifts + 1, "cleaning shift paid: " + status(win))
        win.cleaning_jobs.select_row(win.cleaning_jobs.get_row_at_index(3))
        check(win.cleaning_hire() and win.data["employment"]["employer"] == "Sona Cleaning Services", "Sona Cleaning hire")
        check(win.cleaning_shift(), "Sona cleaning shift: " + status(win))
        real_keys(win, "vktwbsu")
        check(win.data["employment"]["shifts"] == shifts + 2, "Sona cleaning shift paid: " + status(win))

        # 2.29.4: work at the Vape Shop right on its own tab.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["vape"]))
        check(len(win.vape_jobs.get_children()) == 2, "two Vape Shop jobs listed on the Vape Shop tab")
        check(not win.vape_shift(), "no Vape Shop shift before you are hired")
        win.vape_jobs.select_row(win.vape_jobs.get_row_at_index(0))
        check(win.vape_hire() and win.data["employment"]["employer"] == "The Vape Shop", "Vape Shop hire: " + status(win))
        check("(your job)" in win.vape_jobs._ow_texts[0], "your job is marked")
        shifts = win.data["employment"]["shifts"]
        check(win.vape_shift(), "Vape Shop shift: " + status(win))
        check(win.get_focus() is win.task_label_vape, "the focus moves to the Vape Shop step line")
        real_keys(win, "kbifrsc")
        check(win.data["employment"]["shifts"] == shifts + 1, "Vape Shop shift paid: " + status(win))

        # Clock, captions and online alerts.
        win.clock_custom.set_active(True)
        win.clock_hour.set_value(7)
        win.clock_min.set_value(30)
        win.set_clock()
        check(dl.game_now(win.data).hour == 7, "custom clock")
        check("7:3" in win.topbar.get_text(), "top bar clock: " + win.topbar.get_text())
        win.set_setting("captions", True)
        win.say("Caption test")
        check(win.captions.get_visible() and "Caption test" in win.captions.get_text(), "captions")
        win._online_seen = set()
        with open(ow.PLAYERS_FILE, "w") as f:
            json.dump([{"name": "Nova", "city": "Sunvale", "vehicle": "Family Sedan", "status": "Playing",
                        "joined": "2026-12-14", "last_seen": time.time()}], f)
        win.check_online_players()
        check(any("Nova came online" in n.get("text", "") for n in win.data.get("notifications", [])),
              f"online notification: {win.data.get('notifications', [])[:2]}")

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
        check(saved["daily"]["meals_cooked"] == 1 and saved["daily"]["home_office"], "daily life saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldDailyTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
