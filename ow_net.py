# Primary owners: Carol Weeks and Joshua Hildebrand
"""Open World: the game's side of playing on a server (see ow_server.py).

No GTK here. Every network call runs on a worker thread, and its answer is
handed back through `deliver` (the game passes GLib.idle_add), so the game
window never waits for the network.

Copyright (C) 2026 Carol and Josh (jhdrummer3). Licensed under the GNU AGPL
version 3 or later.
"""
import json
import os
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 8
# 2.32.0: the central Open World server, for players who do not want to host one themselves.
# Empty until someone runs one on the internet with the program Open World Central Server
# (github.com/sona-groop/open-world-central-server);
# then put its address here, or set OPEN_WORLD_CENTRAL_SERVER, or type it on the Server tab.
CENTRAL_SERVER = os.environ.get("OPEN_WORLD_CENTRAL_SERVER", "")


def new_key():
    return secrets.token_hex(16)


def normalize(address):
    """Turn what a person typed into a server address: '192.168.1.5' -> 'http://192.168.1.5:8475'."""
    a = "".join(str(address or "").split())
    if not a:
        return ""
    if "://" not in a:
        a = "http://" + a
    u = urllib.parse.urlsplit(a)
    if u.scheme not in ("http", "https") or not u.hostname:
        return ""
    host = u.hostname
    if ":" in host:
        host = f"[{host}]"
    try:
        port = u.port
    except ValueError:
        return ""
    if port is None and u.scheme == "http":
        port = 8475
    return f"{u.scheme}://{host}" + (f":{port}" if port else "") + u.path.rstrip("/")


def spoken_address(address):
    """'http://192.168.1.5:8475' -> '192 dot 168 dot 1 dot 5, port 8475', easier to hear."""
    u = urllib.parse.urlsplit(address)
    host = (u.hostname or address).replace(".", " dot ")
    return host + (f", port {u.port}" if u.port else "")


class Link:
    """A connection from this game to one server."""

    def __init__(self, url, name, key, deliver):
        self.url = normalize(url)
        self.name = name
        self.key = key
        self.deliver = deliver
        self.busy = threading.Lock()

    def _call(self, path, body=None):
        data = None
        headers = {"Accept": "application/json", "User-Agent": "OpenWorld"}
        if body is not None:
            body = dict(body, name=self.name, key=self.key)
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.url + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error")
            except (ValueError, AttributeError):
                msg = None
            finally:
                e.close()
            raise ConnectionError(msg or f"The server answered with error {e.code}.") from None
        except (urllib.error.URLError, OSError, ValueError) as e:
            reason = getattr(e, "reason", e)
            raise ConnectionError(f"Could not reach the server at {self.url}. Check the address, and that "
                                  f"the server is running. ({reason})") from None

    def call(self, path, body=None, done=None):
        """Run a call on a worker thread; done(result, error_text) is delivered on the main thread."""
        def work():
            try:
                res, err = self._call(path, body), None
            except ConnectionError as e:
                res, err = None, str(e)
            if done:
                self.deliver(done, res, err)
        threading.Thread(target=work, daemon=True).start()

    def call_now(self, path, body=None):
        """Blocking call, for closing the game. Errors are ignored."""
        try:
            return self._call(path, body)
        except ConnectionError:
            return None

    def sync(self, body, done):
        """Like call, but skips a check-in if the last one is still running."""
        if not self.busy.acquire(blocking=False):
            return

        def finished(res, err):
            self.busy.release()
            done(res, err)
        self.call("/api/sync", body, finished)
