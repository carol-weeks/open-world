#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and walks into tabs to hear the 2.21.0 greetings.

Run only through tests/gui_greetings_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import greetings  # noqa: E402
from greetings_data import GREETINGS  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402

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
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)

errors = []
greetings.DELAY_MS = 200


def check(cond, msg):
    if not cond:
        errors.append(msg)


def go(win, tab):
    win.notebook.set_current_page(win.notebook.page_num(win.pages[tab]))


def wait(ms):
    end = GLib.get_monotonic_time() + ms * 1000
    while GLib.get_monotonic_time() < end:
        Gtk.main_iteration_do(False)


def steps(win):
    try:
        said = []
        real_say = win.say
        win.say = lambda text, speak=True, urgent=True: (said.append(text), real_say(text, speak, urgent))
        go(win, "store"); wait(500)
        check(any(t in GREETINGS["store"] for t in said), f"store greeting: {said}")
        said.clear()
        go(win, "mall"); go(win, "bank_phone"); wait(500)
        check(not any(t in GREETINGS["mall"] for t in said), f"quick move skips the mall: {said}")
        check(any(t in GREETINGS["bank"] for t in said), f"bank greeting: {said}")
        said.clear()
        go(win, "store"); wait(500)
        check(not any(t in GREETINGS["store"] for t in said), f"no repeat in the store: {said}")
        win.set_setting("greetings", False)
        go(win, "home"); wait(500)
        check(not any(t in GREETINGS["home"] for t in said), f"greetings off: {said}")
        labels = []

        def walk(w):
            if isinstance(w, Gtk.CheckButton):
                labels.append(w.get_label())
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c)
        walk(win.pages["settings"])
        check(any("Greetings when you walk into a tab" in (x or "") for x in labels), f"settings switch: {labels}")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldGreetingsTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: steps(win))


app.connect("activate", on_activate)
app.run([])
