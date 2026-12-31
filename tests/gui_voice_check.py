#!/usr/bin/env python3
"""2.41.0: opens the real window on a hidden screen and checks what self-voicing says, the speech switches, touch
events and the robots' voices. Run only through tests/gui_voice_check.sh. Speech and sound are written down, not heard.
Copyright (C) 2026 Carol and Josh (jhdrummer3). GNU AGPL v3 or later."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import self_voice  # noqa: E402
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR
said, played, errors = [], [], []


class Quiet:
    rate, exe, ok = 175, "none", True

    def __getattr__(self, _name):
        return lambda *a, **k: None


class Voice(Quiet):
    def say(self, text, urgent=True):
        said.append(text)

    def busy(self):
        return False


class Sounds(Quiet):
    def effect_named(self, name, *_a):
        played.append(name)


ow.Speaker, ow.Sound, ow.MusicPlayer = Voice, Sounds, Quiet
ow.screen_reader_running = lambda: False
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["home"].update({"apt_rented": True, "owned": ["apt"], "active": "apt", "inside": True, "locked": False})
save["settings"].update({"self_voice": True, "greetings": False, "everyday": False, "door_visitors": False})
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([], f)


def check(cond, msg):
    print("ok  " if cond else "FAIL", msg if cond else f"{msg}: {said[-6:]}", flush=True)
    if not cond:
        errors.append(msg)


def wait(secs=0.15):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        Gtk.main_iteration_do(False)
        time.sleep(0.004)


def heard(what, secs=0.2):
    wait(secs)
    text = " | ".join(said)
    said.clear()
    return what.lower() in text.lower() or print("   heard:", text[:400]) or False


def key(win, k, state=0):
    ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
    ev.keyval, ev.state = k, Gdk.ModifierType(state)
    return win.on_key(None, ev)


def finger(win, kind, x, y):
    ev = Gdk.Event.new(kind)
    ev.touch.window = win.get_window()
    _ok, ox, oy = win.get_window().get_origin()
    ev.touch.x = ev.touch.x_root = 0
    ev.touch.x_root, ev.touch.y_root = x + ox, y + oy
    ev.set_device(Gdk.Display.get_default().get_default_seat().get_pointer())
    ev.put()
    wait(0.03)


def tap(win, w, times=1):
    x, y, wd, ht = self_voice._box_in(w, win)
    for _ in range(times):
        finger(win, Gdk.EventType.TOUCH_BEGIN, x + wd / 2, y + ht / 2)
        finger(win, Gdk.EventType.TOUCH_END, x + wd / 2, y + ht / 2)


def swipe(win, dx, dy):
    finger(win, Gdk.EventType.TOUCH_BEGIN, 300, 300)
    finger(win, Gdk.EventType.TOUCH_UPDATE, 300 + dx, 300 + dy)
    finger(win, Gdk.EventType.TOUCH_END, 300 + dx, 300 + dy)


def go(win, name):
    win.notebook.set_current_page(win.notebook.page_num(win.pages[name]))


def run(win):
    try:
        v, s = win.voice, win.data["settings"]
        v.window = lambda: win                  # no window manager here, so no window is ever in front
        wait(1)
        said.clear()
        go(win, "settings")
        check(heard("Settings, tab"), "a new tab is named")
        box = win.setting_checks["large"]
        box.grab_focus()
        check(heard("Large text. check box. off, not checked"), "a check box says its name, kind and state")
        box.set_active(True)
        check(heard("on, checked", 1.5), "a change is spoken")
        spin = next(w for w in self_voice._all(win.pages["settings"]) if isinstance(w, Gtk.SpinButton)
                    and "Music volume" in self_voice.name_of(w))
        spin.grab_focus()
        check(heard("Music volume. number box. 30"), "a number box")
        spin.spin(Gtk.SpinType.STEP_FORWARD, 0)
        check(heard("35"), "its new number")
        win.xmas_setting_combo.grab_focus()
        check(heard("Holiday at the mall"), "a list of choices")
        win.xmas_setting_combo.set_active(1)
        check(heard("2 of"), "its new choice")
        win.xmas_setting_combo.popup()
        wait(0.5)
        check(v.menu_choice() is not None, "an open list of choices is found")
        win.xmas_setting_combo.popdown()
        wait(0.3)

        go(win, "aiwork")
        said.clear()
        win.worker_bots.get_row_at_index(1).grab_focus()
        check(heard("Penny the Shop Bot"), "a list row")
        win.worker_bots.get_row_at_index(2).grab_focus()
        check(heard("3 of 6"), "the place in the list")
        go(win, "friends")
        wait()
        said.clear()
        win.player_search.set_text("")
        win.player_search.grab_focus()
        check(heard("text box. blank"), "a text box")
        win.player_search.insert_text("a", 0)
        win.player_search.set_position(1)
        check(heard("a"), "a typed letter")

        # keys
        key(win, Gdk.KEY_F3)
        check(heard("Friends, tab"), "F3 reads the screen")
        win.say("Hello there")
        said.clear()
        key(win, Gdk.KEY_F4)
        check(heard("Hello there"), "F4 repeats the last message")
        key(win, Gdk.KEY_F7)
        check(not s["self_voice"] and not win.setting_checks["self_voice"].get_active(), "F7 turns it off, on Settings too")
        check(heard("Self-voicing is off"), "and says so")
        go(win, "gym")
        wait()
        check(not said, "nothing is read when it is off")
        win.setting_checks["speech"].set_active(False)
        said.clear()
        win.say("Quiet")
        check(not said and win.status.get_text() == "Quiet", "no speech at all when both are off")
        key(win, Gdk.KEY_F7)
        check(s["self_voice"] and heard("Self-voicing is on"), "F7 turns it on again")

        # screen reader speech
        got = []
        win.status.get_accessible().connect("notification", lambda _a, text, _live: got.append(text))
        win.say("For the reader")
        check(got == ["For the reader"], f"messages go to the screen reader {got}")
        win.setting_checks["reader_messages"].set_active(False)
        got.clear()
        win.say("Not for the reader")
        check(not got and not win.status.get_accessible().get_description(), "and not when that is off")
        win.setting_checks["reader_messages"].set_active(True)

        # robots
        go(win, "aiwork")
        played.clear()
        win.worker_bots.select_row(win.worker_bots.get_row_at_index(0))
        win.bot_get("worker", False)
        wait(1.6)
        check("bot_dash_hi" in played, f"Dash talks when hired {played}")
        check("Dash says" in win.captions.get_text(), "and the words are in Recent messages")
        win.setting_checks["bot_voices"].set_active(False)
        played.clear()
        win.bot_get("worker", True)
        wait(1.6)
        check(not any(p.startswith("bot_") for p in played), "robots are silent when that is off")
        win.setting_checks["bot_voices"].set_active(True)

        # touch
        check(not v.touch_event(_touch(win)), "without touch reading, touches reach the buttons")
        win.voice.gestures.cancel()
        v.gesture("tap", 3, 0, 0)
        check(s["touch_reading"] and heard("Touch reading is on"), "three fingers turn touch reading on")
        btn = next(w for w in self_voice.items(win.ai_pages["workers"]) if isinstance(w, Gtk.Button) and "Collect pay" == self_voice.name_of(w))
        pressed = []
        btn.connect("clicked", lambda _b: pressed.append(1))
        tap(win, btn)
        check(heard("Collect pay. button", 0.6) and not pressed, "one tap reads a button")
        tap(win, btn, 2)
        wait(0.3)
        check(len(pressed) == 1, f"a double tap presses it once {pressed}")
        said.clear()
        swipe(win, 200, 0)
        check(heard("Collect pay from all bots. button"), "swipe right goes to the next thing")
        swipe(win, -200, 0)
        check(heard("Collect pay. button"), "swipe left goes back")
        page = win.notebook.get_current_page()
        v.gesture("left", 2, 0, 0)
        check(win.notebook.get_current_page() == page + 1, "two fingers go to the next tab")
        go(win, "settings")
        wait()
        v._go(spin)
        said.clear()
        swipe(win, 0, -200)
        check(spin.get_value() == 40 and heard("40"), "swipe up changes a number")
        v._go(win.setting_checks["touch_reading"])
        v.gesture("double", 1, 0, 0)
        check(not s["touch_reading"], "and touch reading turns off from Settings")
        lens = [len(self_voice.items(p)) for p in (win.notebook,)]
        check(lens[0] > 10, "things on the screen are found")
        t = time.perf_counter()
        for _ in range(100):
            v.tick()
        check(time.perf_counter() - t < 0.2, "watching costs almost nothing")
        # every tab: nothing to land on may be nameless
        nameless = []
        for name in win.pages:
            go(win, name)
            wait(0.05)
            for w in self_voice.items(win.pages[name]):
                if len(self_voice.describe(w).strip(". ")) < 1 or (not isinstance(w, Gtk.Label) and not self_voice.name_of(w)):
                    nameless.append((name, type(w).__name__, self_voice.describe(w)[:50]))
        check(not nameless, f"everything has a name {nameless[:12]}")
        check(not getattr(win, "_voice_error", None), f"no hidden errors {getattr(win, '_voice_error', None)}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors or "none", flush=True)
    app.quit()
    os._exit(1 if errors else 0)


def _touch(win):
    ev = Gdk.Event.new(Gdk.EventType.TOUCH_BEGIN)
    ev.touch.window = win.get_window()
    return ev


app = Gtk.Application(application_id="org.test.owvoice")
app.connect("activate", lambda a: (lambda w: (w.show_all(), GLib.timeout_add(500, run, w)))(ow.TruckWindow(a)))
app.run([])
