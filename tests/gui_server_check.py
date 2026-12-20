#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
"""2.30.0: opens the real Open World window on a hidden screen, hosts a server on the
Server tab, and plays with a second player (Bo) who joins it over the network.

Run only through tests/gui_server_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import json
import os
import socket
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import city_life as cl  # noqa: E402
import ow_net  # noqa: E402
import ow_server  # noqa: E402
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR


class Quiet:
    rate = 175

    def __getattr__(self, _name):
        return lambda *a, **k: None


class LocalHost(ow_server.Host):
    """The test server only listens on this computer."""
    def __init__(self, data_dir, port, name):
        super().__init__(data_dir, port, name, host="127.0.0.1")


ow.Speaker = Quiet
ow.Sound = Quiet
ow.MusicPlayer = Quiet
ow.ow_server.Host = LocalHost
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["phone"].update({"model": "phone_smart", "model_name": "City Smartphone", "tier": 2, "number": "555-1234"})
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)

errors = []
said = []


def check(cond, msg):
    if not cond:
        errors.append(msg)
        print("FAILED:", msg, flush=True)


def wait(cond, secs=8):
    end = time.time() + secs
    while time.time() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if cond():
            return True
        time.sleep(0.02)
    return False


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def labels(lst):
    return [r.get_child().get_text() for r in lst.get_children()]


def run(win):
    try:
        real_say = win.say
        win.say = lambda text, *a, **k: (said.append(text), real_say(text, *a, **k))
        tabs = [win.notebook.get_tab_label(win.notebook.get_nth_page(i)).get_text()
                for i in range(win.notebook.get_n_pages())]
        check("Server: Play Together (Ctrl+H)" in tabs, f"Server tab missing: {tabs}")
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.keyval, ev.state = Gdk.KEY_h, Gdk.ModifierType.CONTROL_MASK
        win.on_key(None, ev)
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["server"]), "Ctrl+H opens Server")
        check("not running" in win.server_host_label.get_text(), win.server_host_label.get_text())
        check("Tester's Open World Server" == win.server_name_entry.get_text(), win.server_name_entry.get_text())

        # 1. Host.
        port = free_port()
        win.server_port_spin.set_value(port)
        win.start_hosting()
        check(wait(lambda: win.server_link is not None), "joined own server: " + win.status.get_text())
        url = f"http://127.0.0.1:{port}"
        check(win.server_link.url == url, win.server_link.url)
        check("is running" in win.server_host_label.get_text(), win.server_host_label.get_text())
        check(win.data["server"]["host"] and win.data["server"]["port"] == port, "hosting saved")
        win.say_server_address()
        check("port " + str(port) in said[-1], said[-1])

        # 2. Bo joins from another computer.
        bo = ow_net.Link(url, "Bo", ow_net.new_key(), lambda fn, *a: fn(*a))
        bo._call("/api/hello", {"city": "Sunvale", "vehicle": "Ford F-150", "status": "Shopping"})
        win.server_sync()
        check(wait(lambda: any(p["name"] == "Bo" and p["online"] for p in ow.SERVER_PLAYERS)), "Bo seen")
        check(any(t.startswith("Bo (Online player, online)") for t in labels(win.friends_list)),
              f"Bo on Friends: {labels(win.friends_list)}")
        check(any("Bo, online, in Sunvale" in t for t in labels(win.server_list)), labels(win.server_list))
        check(any(n["text"] == "Bo came online." for n in win.data["notifications"]), "came online notification")
        check(win.is_server_player("Bo") and not win.is_server_player("Chase"), "server player check")

        # 3. Bo texts and sends a friend request; no fake friend request from Bo.
        bo._call("/api/text", {"to": "Tester", "text": "Want to race?"})
        bo._call("/api/friend", {"to": "Tester", "action": "request"})
        win.server_sync()
        check(wait(lambda: "Bo" in win.data["friend_requests"]["received"]), "Bo's request arrived")
        check(wait(lambda: any(m["from"] == "Bo" for m in cl.load_messages(ow.MESSAGES_FILE))), "Bo's text arrived")
        check(any("New text from Bo: Want to race?" in s for s in said), said[-5:])
        check(cl.unread_count(ow.MESSAGES_FILE, "Tester") == 1, "one unread text")
        check(win.data["friend_requests"]["received"].count("Bo") == 1, "request only once")

        # 4. Accept Bo's request; Bo hears about it.
        row = next(i for i, t in enumerate(labels(win.friends_list)) if t.startswith("Bo "))
        win.friends_list.select_row(win.friends_list.get_row_at_index(row))
        win.accept_friend_request()
        check("Bo" in win.data["friends"], "Bo is a friend")
        check(wait(lambda: any(f["action"] == "accept" for f in bo._call("/api/sync", {"since": 0})["friends"])),
              "Bo got the accept")

        # 5. Text Bo back from the phone.
        win.refresh_bank_phone()
        names = [r[0] for r in win.text_to_combo.get_model()]
        check("Bo" in names, f"Bo in Text to: {names}")
        win.text_to_combo.set_active(names.index("Bo"))
        win.text_entry.set_text("Yes! Meet at the gas station.")
        win.text_player()
        check("on its way to Bo" in said[-1], said[-1])
        check(wait(lambda: any(t["text"] == "Yes! Meet at the gas station."
                               for t in bo._call("/api/sync", {"since": 0})["texts"])), "Bo got the text")

        # 6. A friend request to Cy waits for Cy, who says no.
        cy = ow_net.Link(url, "Cy", ow_net.new_key(), lambda fn, *a: fn(*a))
        cy._call("/api/hello", {})
        win.server_sync()
        check(wait(lambda: any(p["name"] == "Cy" for p in ow.SERVER_PLAYERS)), "Cy seen")
        win.refresh_friends()
        row = next(i for i, t in enumerate(labels(win.friends_list)) if t.startswith("Cy "))
        win.friends_list.select_row(win.friends_list.get_row_at_index(row))
        win.send_friend_request()
        check(wait(lambda: any(f["action"] == "request" for f in cy._call("/api/sync", {"since": 0})["friends"])),
              "Cy got the request")
        win.finish_pending_requests()
        check("Cy" in win.data["friend_requests"]["sent"], "no pretend answer for a real player")
        wait(lambda: False, 1)
        check("Cy" not in win.data["friends"], "Cy did not auto-accept")
        cy._call("/api/friend", {"to": "Tester", "action": "decline"})
        win.server_sync()
        check(wait(lambda: "Cy" not in win.data["friend_requests"]["sent"]), "decline arrived")
        check(any("Cy said no" in n["text"] for n in win.data["notifications"]), "decline notification")

        # 7. The web page shows everyone.
        page = urllib.request.urlopen(url + "/").read().decode()
        check("Tester&#x27;s Open World Server" in page or "Tester's Open World Server" in page, "server name on page")
        for name in ("Tester", "Bo", "Cy"):
            check(f"<li>{name} " in page, f"{name} on the web page")

        # 8. Every control on the Server tab has a name for screen readers.
        unnamed = []

        def walk(w):
            if isinstance(w, (Gtk.Button, Gtk.Entry, Gtk.SpinButton, Gtk.ListBox)):
                acc = w.get_accessible()
                if not (acc and acc.get_name()):
                    unnamed.append(type(w).__name__)
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c)
        walk(win.pages["server"])
        check(not unnamed, f"unnamed controls: {unnamed}")

        # 9. Leave, stop, a bad address, and starting again with the game.
        win.leave_server()
        check(not ow.SERVER_PLAYERS and win.server_link is None, "left")
        check(not any(t.startswith("Bo ") for t in labels(win.friends_list)), "Bo gone from Friends")
        win.stop_hosting()
        check(win.server_host is None and not win.data["server"]["host"], "stopped")
        try:
            urllib.request.urlopen(url + "/api/info", timeout=2)
            check(False, "server still answers after stop")
        except OSError:
            pass
        win.server_addr_entry.set_text("127.0.0.1:1")
        win.join_server()
        check(wait(lambda: any("Could not join" in s for s in said)), said[-2:])
        win.data["server"]["host"] = True
        win.server_resume()
        check(wait(lambda: win.server_link is not None), "server came back with the game")
        win.server_shutdown()
        check(win.server_host is None, "shut down")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldServerTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
