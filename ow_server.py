#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
"""Open World Server: play Open World together, on one computer or many.

One player presses "Start hosting" on the Server tab (Ctrl+H) of the game, or
someone runs this file on a computer that is always on:

    open-world-server --port 8475 --name "Maple Ridge Server"

Other players type the server's address on their Server tab and press Join.
Everyone on the server then sees who is online, can text each other and can
send real friend requests. The server also has a web page, made for screen
readers and for sighted people, that shows who is online and how to join.

Only the standard Python library is used, and no GTK, so this also runs on a
server with no screen.

Copyright (C) 2026 Carol and Josh (jhdrummer3). Licensed under the GNU AGPL
version 3 or later.
"""
import argparse
import hashlib
import html
import json
import os
import re
import secrets
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "2.30.0"
DEFAULT_PORT = 8475
ONLINE_SECONDS = 60          # seen in the last minute = online (the game checks in every 10 s)
MAX_NAME = 24
MAX_TEXT = 300
MAX_STATUS = 80
MAX_BODY = 16 * 1024
MAX_MESSAGES = 5000
MAX_PLAYERS = 5000
MAX_REQUESTS = 5000
POSTS_PER_MINUTE = 120       # for each address; the game uses about 7 a minute
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .'_-]*$")


class ServerError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def clean(text, limit):
    return " ".join(str(text or "").split())[:limit]


def check_name(name):
    name = clean(name, MAX_NAME + 1)
    if not name:
        raise ServerError(400, "Choose your player name in the game first.")
    if len(name) > MAX_NAME or not NAME_RE.match(name):
        raise ServerError(400, f"Player names on a server can have up to {MAX_NAME} letters, numbers, "
                               "spaces, dots, dashes and apostrophes.")
    return name


def key_hash(key):
    return hashlib.sha256(str(key).encode()).hexdigest()


class Store:
    """Everything the server keeps, in one JSON file. All methods are thread safe."""

    def __init__(self, data_dir):
        self.dir = data_dir
        self.path = os.path.join(data_dir, "server.json") if data_dir else None
        self.lock = threading.Lock()
        self.data = {"players": {}, "messages": [], "requests": [], "next_id": 1}
        if self.path and os.path.exists(self.path):
            try:
                with open(self.path) as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    self.data.update(loaded)
            except (OSError, ValueError):
                pass
        for p in self.data["players"].values():
            p["last_seen"] = 0          # nobody is online right after a restart
        self._dirty = False

    def _save(self):
        if not self.path:
            return
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.path)

    def _next(self):
        n = self.data["next_id"]
        self.data["next_id"] = n + 1
        return n

    def _who(self, name, key):
        """The player, if the key is theirs."""
        name = check_name(name)
        p = self.data["players"].get(name.lower())
        if not p or p["key"] != key_hash(key):
            raise ServerError(403, "This server does not know you yet. Press Join again.")
        return p

    # ---- players ----------------------------------------------------------
    def hello(self, name, key, city="", vehicle="", status=""):
        name = check_name(name)
        if not re.fullmatch(r"[0-9a-f]{32,64}", str(key or "")):
            raise ServerError(400, "The game sent a bad key. Update Open World and try again.")
        with self.lock:
            low = name.lower()
            p = self.data["players"].get(low)
            if p and p["key"] != key_hash(key):
                raise ServerError(409, f"Someone else already plays as {p['name']} on this server. "
                                       "Choose another player name to join it.")
            if not p:
                if len(self.data["players"]) >= MAX_PLAYERS:
                    raise ServerError(503, "This server is full.")
                p = {"name": name, "key": key_hash(key), "joined": time.strftime("%Y-%m-%d")}
                self.data["players"][low] = p
                new = True
            else:
                new = False
            p.update(city=clean(city, 40) or "Open World", vehicle=clean(vehicle, 60) or "a car",
                     status=clean(status, MAX_STATUS) or "Playing Open World", last_seen=time.time())
            self._save()
            return new

    def bye(self, name, key):
        with self.lock:
            p = self._who(name, key)
            p["last_seen"] = 0
            self._save()

    def players(self, now=None):
        now = now or time.time()
        with self.lock:
            out = []
            for p in self.data["players"].values():
                ago = now - p.get("last_seen", 0)
                out.append({"name": p["name"], "city": p.get("city", ""), "vehicle": p.get("vehicle", ""),
                            "status": p.get("status", ""), "joined": p.get("joined", ""),
                            "online": ago <= ONLINE_SECONDS, "seconds_ago": round(max(0, ago))})
        return sorted(out, key=lambda p: (not p["online"], p["name"].lower()))

    # ---- texts and friend requests ---------------------------------------
    def _real(self, name):
        p = self.data["players"].get(clean(name, MAX_NAME + 1).lower())
        if not p:
            raise ServerError(404, f"{clean(name, MAX_NAME)} is not on this server.")
        return p

    def text(self, name, key, to, text):
        text = clean(text, MAX_TEXT)
        if not text:
            raise ServerError(400, "Type a message first.")
        with self.lock:
            me = self._who(name, key)
            other = self._real(to)
            if other is me:
                raise ServerError(400, "Choose another player to text.")
            self.data["messages"].append({"id": self._next(), "from": me["name"], "to": other["name"],
                                          "text": text, "time": time.time()})
            del self.data["messages"][:-MAX_MESSAGES]
            self._save()

    def friend(self, name, key, to, action):
        if action not in ("request", "accept", "decline", "unfriend"):
            raise ServerError(400, "Unknown friend action.")
        with self.lock:
            me = self._who(name, key)
            other = self._real(to)
            if other is me:
                raise ServerError(400, "You cannot friend yourself.")
            self.data["requests"].append({"id": self._next(), "from": me["name"], "to": other["name"],
                                          "action": action, "time": time.time()})
            del self.data["requests"][:-MAX_REQUESTS]
            self._save()

    def sync(self, name, key, since=0, city="", vehicle="", status=""):
        """Check in: you are online. Returns every player, and texts and friend news for you
        newer than `since` (the highest id you have already had)."""
        try:
            since = int(since)
        except (TypeError, ValueError):
            since = 0
        with self.lock:
            me = self._who(name, key)
            me["last_seen"] = time.time()
            if city:
                me["city"] = clean(city, 40)
            if vehicle:
                me["vehicle"] = clean(vehicle, 60)
            if status:
                me["status"] = clean(status, MAX_STATUS)
            mine = me["name"]
            texts = [m for m in self.data["messages"] if m["id"] > since and m["to"] == mine]
            friends = [r for r in self.data["requests"] if r["id"] > since and r["to"] == mine]
            latest = self.data["next_id"] - 1
        return {"players": self.players(), "texts": texts, "friends": friends, "latest": latest}


# ---------------------------------------------------------------------------
# The web page
# ---------------------------------------------------------------------------
PAGE_CSS = """
:root { color-scheme: light dark; --bg:#fdfcf7; --fg:#111; --box:#fff; --line:#13324a; --on:#0b6b2b; --link:#0645ad; }
@media (prefers-color-scheme: dark) { :root { --bg:#111; --fg:#f4f4f4; --box:#1d1d1d; --line:#9cc7ff; --on:#7be495; --link:#9cc7ff; } }
body { font: 1.25rem/1.6 system-ui, sans-serif; background: var(--bg); color: var(--fg); margin: 0; }
main { max-width: 52rem; margin: 0 auto; padding: 1rem 1.25rem 3rem; }
h1 { font-size: 2rem; color: var(--line); margin-bottom: .25rem; }
h2 { font-size: 1.5rem; border-bottom: 3px solid var(--line); margin-top: 2rem; }
a { color: var(--link); }
section, .box { background: var(--box); border: 2px solid var(--line); border-radius: .5rem; padding: .5rem 1rem 1rem; margin: 1rem 0; }
li { margin: .4rem 0; }
.on { color: var(--on); font-weight: bold; }
code { font-size: 1.3rem; font-weight: bold; word-break: break-all; }
button { font: inherit; padding: .5rem 1rem; border: 2px solid var(--line); border-radius: .4rem; background: var(--box); color: var(--fg); cursor: pointer; }
:focus-visible { outline: 4px solid #d9b100; outline-offset: 3px; }
.skip { position: absolute; left: -999px; }
.skip:focus { left: 1rem; top: 1rem; background: var(--box); padding: .5rem; z-index: 2; }
.meta { font-size: 1.05rem; }
"""

PAGE_JS = """
(function () {
  var known = null, live = document.getElementById('news'), timer = null;
  function esc(s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
  function line(p) {
    return '<li>' + esc(p.name) + (p.online ? ' <span class="on">online</span>' : ', offline') +
      ', in ' + esc(p.city) + ', driving ' + esc(p.vehicle) + '. ' + esc(p.status) + '</li>';
  }
  function load(say) {
    fetch('/api/players', {cache: 'no-store'}).then(function (r) { return r.json(); }).then(function (d) {
      var on = d.players.filter(function (p) { return p.online; });
      var names = on.map(function (p) { return p.name; });
      document.getElementById('online-count').textContent = on.length;
      document.getElementById('online-list').innerHTML = on.length ? on.map(line).join('') : '<li>Nobody is online right now.</li>';
      document.getElementById('all-count').textContent = d.players.length;
      document.getElementById('all-list').innerHTML = d.players.length ? d.players.map(line).join('') : '<li>Nobody has joined yet.</li>';
      if (known) {
        var msg = [];
        names.forEach(function (n) { if (known.indexOf(n) < 0) msg.push(n + ' came online.'); });
        known.forEach(function (n) { if (names.indexOf(n) < 0) msg.push(n + ' went offline.'); });
        if (msg.length) live.textContent = msg.join(' ');
        else if (say) live.textContent = 'Updated. ' + on.length + ' online.';
      }
      known = names;
    }).catch(function () { live.textContent = 'The server could not be reached. Trying again soon.'; });
  }
  document.getElementById('refresh').addEventListener('click', function () { load(true); });
  var auto = document.getElementById('auto');
  function setAuto() {
    if (timer) clearInterval(timer);
    timer = auto.checked ? setInterval(function () { load(false); }, 15000) : null;
  }
  auto.addEventListener('change', setAuto);
  load(false); setAuto();
})();
"""


def render_page(server_name, players, addresses):
    e = html.escape
    online = [p for p in players if p["online"]]

    def line(p):
        state = '<span class="on">online</span>' if p["online"] else ", offline"
        return (f"<li>{e(p['name'])} {state}, in {e(p['city'])}, driving {e(p['vehicle'])}. "
                f"{e(p['status'])}</li>")
    addr = "".join(f"<li><code>{e(a)}</code></li>" for a in addresses)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(server_name)} - Open World Server</title>
<style>{PAGE_CSS}</style></head>
<body><a class="skip" href="#main">Skip to the players online</a>
<main id="main">
<h1>{e(server_name)}</h1>
<p>An Open World server, version {VERSION}. Open World is a driving and life game made for blind and
sighted players. Everyone on this server sees who is online, can text each other and can be friends.</p>

<section aria-labelledby="h-online">
<h2 id="h-online">Players online now: <span id="online-count">{len(online)}</span></h2>
<ul id="online-list">{''.join(line(p) for p in online) or '<li>Nobody is online right now.</li>'}</ul>
<p><button id="refresh" type="button">Refresh the lists</button>
<label><input id="auto" type="checkbox" checked> Update by itself every 15 seconds</label></p>
<p id="news" role="status" aria-live="polite" class="meta"></p>
</section>

<section aria-labelledby="h-join">
<h2 id="h-join">How to join</h2>
<ol>
<li>Open Open World on your computer.</li>
<li>Press Ctrl+H to go to the Server tab.</li>
<li>In the box "Server address to join", type one of these addresses:
<ul>{addr}</ul></li>
<li>Press the Join button. You hear "You joined" when it worked.</li>
</ol>
<p class="meta">The game needs a player name first. Two people cannot use the same name on one server.</p>
</section>

<section aria-labelledby="h-all">
<h2 id="h-all">Everyone who has joined: <span id="all-count">{len(players)}</span></h2>
<ul id="all-list">{''.join(line(p) for p in players) or '<li>Nobody has joined yet.</li>'}</ul>
</section>
<p class="meta">Open World is free software under the GNU AGPL, made by Carol and Josh.</p>
</main>
<script src="/page.js"></script>
</body></html>"""


def lan_addresses(port):
    """Addresses other computers can use to reach this one."""
    found = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))     # sends nothing; only picks the network card
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    ips = [ip for ip in dict.fromkeys(found) if not ip.startswith("127.")]
    return [f"http://{ip}:{port}" for ip in ips] or [f"http://127.0.0.1:{port}"]


class Handler(BaseHTTPRequestHandler):
    server_version = "OpenWorldServer/" + VERSION

    def log_message(self, fmt, *args):
        if not self.server.quiet:
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send(self, status, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if ctype.startswith("text/html"):
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; style-src 'unsafe-inline'; script-src 'self'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        st = self.server.store
        if path == "/":
            port = self.server.server_address[1]
            self.send(200, render_page(self.server.name, st.players(), self.server.addresses or lan_addresses(port)),
                      "text/html; charset=utf-8")
        elif path == "/page.js":
            self.send(200, PAGE_JS, "text/javascript; charset=utf-8")
        elif path == "/api/info":
            ps = st.players()
            self.send(200, {"app": "Open World Server", "name": self.server.name, "version": VERSION,
                            "online": sum(p["online"] for p in ps), "players": len(ps)})
        elif path == "/api/players":
            self.send(200, {"players": st.players()})
        else:
            self.send(404, {"error": "Not found."})

    def _limited(self):
        now = time.time()
        with self.server.rate_lock:
            hits = [t for t in self.server.hits.get(self.client_address[0], []) if now - t < 60]
            hits.append(now)
            self.server.hits[self.client_address[0]] = hits
            if len(self.server.hits) > 10000:
                self.server.hits.clear()
        return len(hits) > POSTS_PER_MINUTE

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        st = self.server.store
        try:
            if self._limited():
                raise ServerError(429, "Too many requests. Wait a minute.")
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise ServerError(413, "That is too long.")
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                raise ServerError(400, "Bad request.") from None
            if not isinstance(body, dict):
                raise ServerError(400, "Bad request.")
            g = body.get
            if path == "/api/hello":
                new = st.hello(g("name"), g("key"), g("city"), g("vehicle"), g("status"))
                self.send(200, {"ok": True, "new": new, "name": self.server.name, "version": VERSION})
            elif path == "/api/sync":
                self.send(200, st.sync(g("name"), g("key"), g("since", 0), g("city"), g("vehicle"), g("status")))
            elif path == "/api/text":
                st.text(g("name"), g("key"), g("to"), g("text"))
                self.send(200, {"ok": True})
            elif path == "/api/friend":
                st.friend(g("name"), g("key"), g("to"), g("action"))
                self.send(200, {"ok": True})
            elif path == "/api/bye":
                st.bye(g("name"), g("key"))
                self.send(200, {"ok": True})
            else:
                raise ServerError(404, "Not found.")
        except ServerError as e:
            self.send(e.status, {"error": e.message})
        except (ValueError, OSError):
            self.send(400, {"error": "Bad request."})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, addr, store, name="Open World Server", quiet=True, addresses=None):
        super().__init__(addr, Handler)
        self.store = store
        self.name = clean(name, 60) or "Open World Server"
        self.quiet = quiet
        self.addresses = addresses
        self.hits = {}
        self.rate_lock = threading.Lock()


class Host:
    """A server running inside the game, on its own thread."""

    def __init__(self, data_dir, port=DEFAULT_PORT, name="Open World Server", host="0.0.0.0"):
        self.store = Store(data_dir)
        self.httpd = Server((host, int(port)), self.store, name)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def addresses(self):
        return lan_addresses(self.port)

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Open World Server: play Open World together.")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port to listen on (default {DEFAULT_PORT})")
    ap.add_argument("--host", default="0.0.0.0", help="address to listen on (default: every network)")
    ap.add_argument("--name", default="Open World Server", help="the server's name, shown to players")
    ap.add_argument("--data", default=os.path.join(os.environ.get("XDG_DATA_HOME") or
                                                   os.path.expanduser("~/.local/share"), "open-world", "server"),
                    help="folder for the server's players and messages")
    ap.add_argument("--address", action="append",
                    help="the address players should type, like http://ow.example.com:8475 (can repeat)")
    ap.add_argument("--quiet", action="store_true", help="do not log each request")
    a = ap.parse_args(argv)
    httpd = Server((a.host, a.port), Store(a.data), a.name, a.quiet, a.address)
    port = httpd.server_address[1]
    print(f"Open World Server {VERSION} \"{httpd.name}\" is running.", flush=True)
    for addr in a.address or lan_addresses(port):
        print(f"Players join with: {addr}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    httpd.server_close()


if __name__ == "__main__":
    main()
