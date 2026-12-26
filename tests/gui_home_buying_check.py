#!/usr/bin/env python3
"""2.39.0: opens the real Open World window on a hidden screen and buys homes: the Starter Apartment with a
payment plan and outright, and a house with a payment plan; makes payments, an automatic payment and a payoff.

Run only through tests/gui_home_buying_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import home_buying as hb  # noqa: E402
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
save.update({"driver": "Tester", "grant": True, "money": 100000})
save["employment"].update({"hired": True, "role_id": "courier", "role_title": "Local Parcel Courier",
                           "employer": "Maple Ridge Express", "pay": 180})
save["bank"].update({"opened": True, "account_no": "OW-123456", "checking": 5000})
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


def buttons(win):
    win.refresh_home()
    return {b.get_label(): b for b in win.houses_box.get_children()}


def press(win, start):
    bs = buttons(win)
    b = next((b for lab, b in bs.items() if lab.startswith(start)), None)
    check(b is not None, f"no button starting {start!r}: {list(bs)[:6]}")
    if b is not None:
        check(b.get_sensitive(), f"button {start!r} is greyed out")
        b.clicked()
    return b is not None


def run(win):
    try:
        win._ask_choice = lambda *a, **k: 0
        win._ask_finger = lambda what, amount: None
        win.notebook.set_current_page(win.notebook.page_num(win.pages["home"]))
        h = win.data["home"]

        labs = list(buttons(win))
        check(any(l.startswith("Rent Starter Apartment") for l in labs), f"rent button still there: {labs[:4]}")
        check(any(l.startswith("Buy Starter Apartment in Maple Ridge for $25,000") for l in labs), "buy apartment outright")
        check(any(l.startswith("Buy Lakeside Cottage with a payment plan: $650 down") for l in labs), "house payment plan")

        # The apartment with a payment plan: $2,500 down in cash, then payments.
        cash = win.data["money"]
        press(win, "Buy Starter Apartment with a payment plan")
        check(hb.apartment_owned(win.data) and h.get("apt_rented"), "apartment owned: " + status(win))
        check(abs(win.data["money"] - (cash - 2500)) < 0.01, f"down payment taken: {win.data['money']}")
        check(h["active"] == "apt" and h["inside"], "moved into the apartment")
        check("is yours" in status(win), "said: " + status(win))
        plan = hb.plans(win.data)["apt"]
        check(plan["payments_left"] == 24, f"24 payments: {plan}")
        chk = win.data["bank"]["checking"]
        press(win, "Make a payment on Starter Apartment")
        check(plan["payments_left"] == 23 and abs(win.data["bank"]["checking"] - (chk - plan["payment"])) < 0.01,
              f"payment from checking: {plan} {win.data['bank']['checking']}")
        win.bank_pay_rent()
        check("no rent" in status(win), "no rent once owned: " + status(win))
        check(not win.rent_apartment(), "renting refused once owned")

        # A house with a payment plan, then an automatic payment when one is due.
        press(win, "Buy Lakeside Cottage with a payment plan")
        check("house1" in h["owned"] and h["active"] == "house1", "cottage owned and moved in: " + status(win))
        check(win.data["city"] == "Lakeshore", "moved to Lakeshore")
        hb.plans(win.data)["house1"]["next_due"] = (ow.datetime.date.today() - ow.datetime.timedelta(days=1)).isoformat()
        before = hb.plans(win.data)["house1"]["payments_left"]
        win.life_checks()
        check(hb.plans(win.data)["house1"]["payments_left"] == before - 1, "automatic payment made")
        press(win, "Pay off Lakeside Cottage")
        check(not hb.has_plan(win.data, "house1"), "cottage paid off: " + status(win))
        check("paid off" in status(win), "said paid off: " + status(win))

        # Moving back to the apartment you own, then buying it outright on a fresh start.
        press(win, "Move to Starter Apartment")
        check(h["active"] == "apt", "moved back to the apartment")
        h["owned"].remove("apt")
        h["apt_owned"] = False
        h["apt_rented"] = False
        hb.plans(win.data).pop("apt", None)
        cash = win.data["money"]
        press(win, "Buy Starter Apartment in Maple Ridge for $25,000")
        check(hb.apartment_owned(win.data) and not hb.has_plan(win.data, "apt"), "bought outright: " + status(win))
        check(abs(win.data["money"] - (cash - 25000)) < 0.01, "paid $25,000")
        check(not any(l.startswith("Rent Starter Apartment") for l in buttons(win)), "no rent button once owned")

        # Every new button has a name for screen readers.
        for lab, b in buttons(win).items():
            check(bool(b.get_accessible().get_name()), f"button without a name: {lab}")

        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["home"].get("apt_owned") and "plans" in saved["home"], "saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldHomeBuyingTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
