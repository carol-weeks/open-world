# Primary owners: Carol Weeks and Joshua Hildebrand
"""2.31.0: the Open World server hosts other apps and games (ow_apps.py)."""
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ow_apps  # noqa: E402
import ow_server  # noqa: E402


def make_app(root, project, sub, title, files=None):
    folder = os.path.join(root, project, sub)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "index.html"), "w") as f:
        f.write(f"<!doctype html><html lang='en'><head><title>{title}</title></head><body>hi</body></html>")
    for name, data in (files or {}).items():
        with open(os.path.join(folder, name), "wb") as f:
            f.write(data)
    return folder


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        with e:
            return e.code, dict(e.headers), e.read()


class AppsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = os.path.join(self.tmp.name, "Projects")
        self.cafe = make_app(root, "sona-cafe", "www", "Sona Cafe", {"song.wav": bytes(range(100)), "app.js": b"go()"})
        self.bible = make_app(root, "bible", "mobile/www", "Time For &amp; Gold")
        make_app(root, "social", "web", "Always Talking")
        make_app(root, "sona-social", "web", "Needs its own server")
        os.makedirs(os.path.join(root, "empty", "www"))
        with open(os.path.join(self.tmp.name, "secret.txt"), "w") as f:
            f.write("secret")
        os.symlink(os.path.join(self.tmp.name, "secret.txt"), os.path.join(self.cafe, "link.txt"))
        self.root = root
        self.host = ow_server.Host(os.path.join(self.tmp.name, "data"), 0, "Hub", host="127.0.0.1")
        self.url = f"http://127.0.0.1:{self.host.port}"

    def tearDown(self):
        self.host.stop()
        self.tmp.cleanup()

    def test_find_apps(self):
        found = ow_apps.find_apps([self.root])
        self.assertEqual([a["name"] for a in found], ["Always Talking", "Sona Cafe", "Time For & Gold"])
        self.assertEqual(ow_apps.find_apps([self.cafe])[0]["folder"], os.path.realpath(self.cafe))

    def test_hosting(self):
        hosted = self.host.set_apps(ow_apps.find_apps([self.root]))
        self.assertEqual([a["id"] for a in hosted], ["always-talking", "sona-cafe", "time-for-gold"])
        st, _h, body = get(self.url + "/")
        page = body.decode()
        self.assertIn('<h2 id="h-apps">Apps and games on this server: 3', page)
        self.assertIn('<a href="/apps/sona-cafe/">Sona Cafe</a>', page)
        self.assertIn("Time For &amp; Gold", page)
        st, h, body = get(self.url + "/apps/sona-cafe/")
        self.assertEqual(st, 200)
        self.assertIn(b'<head><script src="__hub_storage.js"></script><title>', body)
        st, h, js = get(self.url + "/apps/sona-cafe/__hub_storage.js")
        self.assertIn(b'"app:sona-cafe:"', js)
        self.assertIn("javascript", h["Content-Type"])
        st, h, body = get(self.url + "/apps/sona-cafe/app.js")
        self.assertEqual((st, body), (200, b"go()"))
        st, h, _ = get(self.url + "/apps/sona-cafe")
        self.assertEqual(st, 200)              # followed the redirect to /apps/sona-cafe/
        apps = json.loads(get(self.url + "/api/apps")[2])
        self.assertEqual(len(apps["apps"]), 3)

    def test_ranges_for_sounds(self):
        self.host.set_apps(ow_apps.find_apps([self.root]))
        st, h, body = get(self.url + "/apps/sona-cafe/song.wav", {"Range": "bytes=10-19"})
        self.assertEqual((st, body, h["Content-Range"]), (206, bytes(range(10, 20)), "bytes 10-19/100"))
        self.assertEqual(h["Content-Type"], "audio/wav")
        st, h, body = get(self.url + "/apps/sona-cafe/song.wav", {"Range": "bytes=-5"})
        self.assertEqual(body, bytes(range(95, 100)))
        st, h, body = get(self.url + "/apps/sona-cafe/song.wav", {"Range": "bytes=500-"})
        self.assertEqual(st, 416)
        st, h, body = get(self.url + "/apps/sona-cafe/song.wav")
        self.assertEqual((st, len(body), h["Accept-Ranges"]), (200, 100, "bytes"))

    def test_nothing_outside_the_app(self):
        self.host.set_apps(ow_apps.find_apps([self.root]))
        port = self.host.port
        for path in ("/apps/sona-cafe/link.txt", "/apps/sona-cafe/..%2f..%2fsecret.txt",
                     "/apps/sona-cafe/../../secret.txt", "/apps/nope/", "/apps/nope/__hub_storage.js"):
            s = socket.create_connection(("127.0.0.1", port))
            s.sendall(f"GET {path} HTTP/1.0\r\n\r\n".encode())
            reply = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    break
                reply += chunk
            s.close()
            self.assertTrue(reply.startswith(b"HTTP/1.0 404"), (path, reply[:40]))
            self.assertNotIn(b"secret", reply.split(b"\r\n\r\n", 1)[1])

    def test_program_is_shared(self):
        class Echo(BaseHTTPRequestHandler):
            def do_GET(self):
                body = f"program saw {self.path}".encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        prog_srv = ThreadingHTTPServer(("127.0.0.1", 0), Echo)
        threading.Thread(target=prog_srv.serve_forever, daemon=True).start()
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        share = s.getsockname()[1]
        s.close()
        prog = {"id": "echo", "name": "Echo", "local": prog_srv.server_address[1], "share": share,
                "command": "no-such-program-here", "about": "Says what it saw."}
        try:
            ok, msg = self.host.share_program(prog, host="127.0.0.1")
            self.assertTrue(ok, msg)
            st, _h, body = get(f"http://127.0.0.1:{share}/api/info")
            self.assertEqual(body, b"program saw /api/info")
            page = get(self.url + "/", {"Host": "192.168.1.9:" + str(self.host.port)})[2].decode()
            self.assertIn(f'<a href="http://192.168.1.9:{share}/">Echo</a>', page)
            self.host.unshare_program("echo")
            with self.assertRaises(OSError):
                urllib.request.urlopen(f"http://127.0.0.1:{share}/", timeout=2)
            prog_srv.shutdown()
            prog_srv.server_close()
            ok, msg = self.host.share_program(dict(prog, local=1))
            self.assertFalse(ok)
            self.assertIn("not installed", msg)
        finally:
            prog_srv.server_close()


if __name__ == "__main__":
    unittest.main()
