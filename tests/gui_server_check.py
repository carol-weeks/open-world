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
import ow_apps  # noqa: E402
import ow_net  # noqa: E402
import threading  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402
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

    def share_program(self, prog, host="127.0.0.1"):
        return super().share_program(prog, host="127.0.0.1")


# 2.31.0: two pretend apps in the private ~/Projects, one in another folder, and a pretend
# program with its own server (standing in for Always Talking With Sona).
def make_app(folder, title):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "index.html"), "w") as f:
        f.write(f"<!doctype html><html><head><title>{title}</title></head><body></body></html>")


make_app(os.path.expanduser("~/Projects/cafe/www"), "Pretend Cafe")
make_app(os.path.expanduser("~/Projects/bible/mobile/www"), "Pretend Bible")
EXTRA = os.path.expanduser("~/elsewhere/quiz")
make_app(EXTRA, "Pretend Quiz")


class Echo(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "4")
        self.end_headers()
        self.wfile.write(b"echo")

    def log_message(self, *a):
        pass


prog_srv = ThreadingHTTPServer(("127.0.0.1", 0), Echo)
threading.Thread(target=prog_srv.serve_forever, daemon=True).start()
ow_apps.PROGRAMS[:] = [{"id": "echo", "name": "Pretend Talk", "local": prog_srv.server_address[1],
                        "share": 0, "command": "no-such-program", "about": "A pretend program."}]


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

        # 0. Apps to host (2.31.0).
        rows = [r.get_child() for r in win.server_apps_list.get_children()]
        check([c.get_label() for c in rows] == ["Pretend Bible", "Pretend Cafe"], [c.get_label() for c in rows])
        check(all(c.get_active() for c in rows), "new apps are checked")
        check(win.server_apps_info.get_text().startswith("2 of 2"), win.server_apps_info.get_text())
        progs = win.server_progs_box.get_children()
        check(len(progs) == 1 and progs[0].get_label().startswith("Share Pretend Talk too"), "program check box")
        share = free_port()
        ow_apps.PROGRAMS[0]["share"] = share

        # 1. Host.
        port = free_port()
        win.server_port_spin.set_value(port)
        win.start_hosting()
        check(wait(lambda: win.server_link is not None), "joined own server: " + win.status.get_text())
        url = f"http://127.0.0.1:{port}"
        check(win.server_link.url == url, win.server_link.url)
        check("is running" in win.server_host_label.get_text(), win.server_host_label.get_text())
        check(win.data["server"]["host"] and win.data["server"]["port"] == port, "hosting saved")
        page = urllib.request.urlopen(url + "/").read().decode()
        for name in ("Pretend Cafe", "Pretend Bible", "Pretend Talk"):
            check(name in page, f"{name} on the server page")
        check(urllib.request.urlopen(f"http://127.0.0.1:{share}/").read() == b"echo", "program shared")
        check("hosts 2 apps and games, and shares Pretend Talk" in win.server_host_label.get_text(),
              win.server_host_label.get_text())
        rows[1].set_active(False)          # uncheck Pretend Cafe
        page = urllib.request.urlopen(url + "/").read().decode()
        check("Pretend Cafe" not in page and "Pretend Bible" in page, "unchecked app left the page")
        check("no longer on your server" in said[-1], said[-1])
        win.server_apps_all(False)
        check(len(win.server_host.httpd.apps.list()) == 0, "no apps hosted")
        win.server_apps_all(True)
        check(len(win.server_host.httpd.apps.list()) == 2, "all apps hosted")
        check(win.server_add_folder_path(EXTRA), "add folder: " + said[-1])
        check(len(win.server_host.httpd.apps.list()) == 3 and win.data["server"]["app_folders"], "added folder hosted")
        check("Pretend Quiz" in urllib.request.urlopen(url + "/apps/pretend-quiz/").read().decode(), "quiz served")
        win.server_progs_box.get_children()[0].set_active(False)
        check(not win.server_host.httpd.programs, "program unshared")
        win.server_progs_box.get_children()[0].set_active(True)
        check(win.server_host.httpd.programs, "program shared again")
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
            if isinstance(w, (Gtk.Button, Gtk.Entry, Gtk.SpinButton, Gtk.ListBox, Gtk.CheckButton)):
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
        win.data["server"]["mode"] = "host"
        win.server_resume()
        check(wait(lambda: win.server_link is not None), "server came back with the game")
        check(win.data["server"]["mode"] == "host" and win.server_mode_radios["host"].get_active(), "mode host")

        # 10. 2.32.0: How do you want to play?
        labels4 = [win.server_mode_radios[m].get_label() for m, _l, _t in win.PLAY_MODES]
        check(labels4 == ["Play on my own", "Host a server on my computer",
                          "Connect to the central Open World server", "Join a friend's server"], labels4)
        win.server_mode_radios["alone"].set_active(True)          # like pressing it
        check(win.server_host is None and win.server_link is None, "alone stops everything")
        check(win.server_mode_label.get_text() == "You play on your own. No server.", win.server_mode_label.get_text())
        win.central_entry.set_text("")
        win.server_mode_radios["central"].set_active(True)
        check("No central server address is set yet" in said[-1], said[-1])
        central = LocalHost(os.path.join(os.environ["HOME"], "central"), free_port(), "Central Town")
        curl = f"http://127.0.0.1:{central.port}"
        win.central_entry.set_text(curl)
        win.use_central_address()
        check(wait(lambda: win.server_link is not None and win.server_link.url == curl), "joined central")
        check(win.data["server"]["mode"] == "central" and win.data["server"]["central"] == curl, "central saved")
        check(win.server_mode_label.get_text() == f"You are connected to the central server at {curl}.",
              win.server_mode_label.get_text())
        check(any(p["name"] == "Tester" for p in central.store.players()), "on the central server")
        win.server_resume()            # the game starting again: stays on the central server
        check(wait(lambda: win.server_link is not None and win.server_link.url == curl), "central after restart")
        win.server_mode_radios["host"].set_active(True)
        check(wait(lambda: win.server_host is not None and win.server_link is not None
                   and win.server_link.url.startswith("http://127.0.0.1:" + str(win.server_host.port))), "host again")
        check(not any(p["name"] == "Tester" and p["online"] for p in central.store.players()), "left central")
        central.stop()
        win.server_mode_radios["central"].set_active(True)
        check(win.server_host is None, "central stops your own server")
        check(wait(lambda: any("tries again every minute" in x for x in said)), said[-2:])
        check(win.server_link is None and "not connected" in win.server_mode_label.get_text(),
              win.server_mode_label.get_text())
        win.server_addr_entry.set_text("")
        win.server_mode_radios["friend"].set_active(True)
        check("Type your friend's server address" in said[-1], said[-1])
        win.set_play_mode("alone")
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
