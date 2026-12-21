# Primary owners: Carol Weeks and Joshua Hildebrand
"""2.30.0: the Open World server (ow_server.py) and the game's side of it (ow_net.py)."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ow_net  # noqa: E402
import ow_server  # noqa: E402


def now_deliver(fn, *args):
    fn(*args)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.ids, self.text = [], {}, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if "id" in a:
            self.ids[a["id"]] = (tag, a)

    def handle_data(self, data):
        self.text.append(data)


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.host = ow_server.Host(self.tmp.name, 0, "Test <Town>", host="127.0.0.1")
        self.url = f"http://127.0.0.1:{self.host.port}"
        self.amy = ow_net.Link(self.url, "Amy", ow_net.new_key(), now_deliver)
        self.bo = ow_net.Link(self.url, "Bo", ow_net.new_key(), now_deliver)

    def tearDown(self):
        self.host.stop()
        self.tmp.cleanup()

    def hello(self, link, **kw):
        return link._call("/api/hello", dict({"city": "Maple Ridge", "vehicle": "Sedan", "status": "Driving"}, **kw))

    def test_join_text_and_friends(self):
        self.assertTrue(self.hello(self.amy)["new"])
        self.assertEqual(self.hello(self.bo)["name"], "Test <Town>")
        self.assertFalse(self.hello(self.amy)["new"])          # joining again is fine
        res = self.amy._call("/api/sync", {"since": 0})
        self.assertEqual({p["name"] for p in res["players"] if p["online"]}, {"Amy", "Bo"})
        self.amy._call("/api/text", {"to": "bo", "text": "  Hi   Bo!  "})
        self.amy._call("/api/friend", {"to": "Bo", "action": "request"})
        res = self.bo._call("/api/sync", {"since": 0})
        self.assertEqual([(t["from"], t["text"]) for t in res["texts"]], [("Amy", "Hi Bo!")])
        self.assertEqual([(f["from"], f["action"]) for f in res["friends"]], [("Amy", "request")])
        again = self.bo._call("/api/sync", {"since": res["latest"]})
        self.assertEqual((again["texts"], again["friends"]), ([], []))   # nothing twice
        self.bo._call("/api/friend", {"to": "Amy", "action": "accept"})
        res = self.amy._call("/api/sync", {"since": 0})
        self.assertEqual([f["action"] for f in res["friends"]], ["accept"])
        self.assertEqual(res["texts"], [])                      # Amy's own text is not sent back to her

    def test_names_are_protected(self):
        self.hello(self.amy)
        thief = ow_net.Link(self.url, "amy", ow_net.new_key(), now_deliver)
        with self.assertRaises(ConnectionError) as e:
            self.hello(thief)
        self.assertIn("Someone else already plays as Amy", str(e.exception))
        with self.assertRaises(ConnectionError):
            thief._call("/api/text", {"to": "Amy", "text": "hi"})
        bad = ow_net.Link(self.url, "<script>", ow_net.new_key(), now_deliver)
        with self.assertRaises(ConnectionError):
            self.hello(bad)
        with self.assertRaises(ConnectionError) as e:
            self.amy._call("/api/text", {"to": "Nobody", "text": "hi"})
        self.assertIn("not on this server", str(e.exception))

    def test_bye_and_saved_across_restart(self):
        self.hello(self.amy)
        self.hello(self.bo)
        self.amy._call("/api/text", {"to": "Bo", "text": "saved?"})
        self.bo._call("/api/bye", {})
        on = {p["name"]: p["online"] for p in self.amy._call("/api/sync", {})["players"]}
        self.assertEqual(on, {"Amy": True, "Bo": False})
        self.host.stop()
        self.host = ow_server.Host(self.tmp.name, 0, "Again", host="127.0.0.1")
        self.bo.url = f"http://127.0.0.1:{self.host.port}"
        res = self.bo._call("/api/sync", {"since": 0})             # Bo's key still works
        self.assertEqual([t["text"] for t in res["texts"]], ["saved?"])
        self.assertEqual(oct(os.stat(os.path.join(self.tmp.name, "server.json")).st_mode & 0o777), "0o600")

    def test_web_page_is_accessible(self):
        self.hello(self.amy, status="At <home>")
        with urllib.request.urlopen(self.url + "/") as r:
            html = r.read().decode()
            self.assertIn("script-src 'self'", r.headers["Content-Security-Policy"])
        p = Page()
        p.feed(html)
        self.assertEqual(p.tags[0], ("html", {"lang": "en"}))
        heads = [t for t, _ in p.tags if t in ("h1", "h2")]
        self.assertEqual(heads[0], "h1")
        self.assertGreaterEqual(heads.count("h2"), 3)
        self.assertEqual(p.ids["news"][1].get("aria-live"), "polite")
        self.assertIn("main", p.ids)
        self.assertIn(("a", {"class": "skip", "href": "#main"}), p.tags)
        self.assertNotIn("<home>", html)                         # escaped
        self.assertNotIn("<Town>", html)
        self.assertIn("At &lt;home&gt;", html)
        for tag, a in p.tags:                                  # every checkbox has a label around it
            if tag == "input":
                self.assertEqual(a.get("type"), "checkbox")
        info = json.load(urllib.request.urlopen(self.url + "/api/info"))
        self.assertEqual((info["online"], info["version"]), (1, ow_server.VERSION))
        with urllib.request.urlopen(self.url + "/page.js") as r:
            self.assertIn("aria", html)
            self.assertIn("javascript", r.headers["Content-Type"])

    def test_link_runs_off_the_main_thread(self):
        got = []
        done = threading.Event()

        def deliver(fn, *args):
            got.append(threading.current_thread() is threading.main_thread())
            fn(*args)
            done.set()
        link = ow_net.Link(self.url, "Cy", ow_net.new_key(), deliver)
        link.call("/api/hello", {}, lambda res, err: got.append((bool(res and res["ok"]), err)))
        self.assertTrue(done.wait(5))
        self.assertEqual(got, [False, (True, None)])
        dead = ow_net.Link("http://127.0.0.1:1", "Cy", ow_net.new_key(), now_deliver)
        out = []
        dead.call("/api/hello", {}, lambda res, err: out.append(err))
        for _ in range(50):
            if out:
                break
            time.sleep(0.1)
        self.assertIn("Could not reach the server", out[0])

    def test_rate_limit(self):
        self.hello(self.amy)
        self.host.httpd.hits.clear()
        old = ow_server.POSTS_PER_MINUTE
        ow_server.POSTS_PER_MINUTE = 3
        try:
            for _ in range(3):
                self.amy._call("/api/sync", {})
            with self.assertRaises(ConnectionError) as e:
                self.amy._call("/api/sync", {})
            self.assertIn("Too many", str(e.exception))
        finally:
            ow_server.POSTS_PER_MINUTE = old


    def test_behind_proxy_counts_each_player(self):
        self.hello(self.amy)
        self.host.httpd.hits.clear()
        self.host.httpd.behind_proxy = True
        old = ow_server.POSTS_PER_MINUTE
        ow_server.POSTS_PER_MINUTE = 2

        def post(ip):
            req = urllib.request.Request(self.url + "/api/info", headers={"X-Forwarded-For": ip})
            req.method = "POST"
            try:
                urllib.request.urlopen(req).close()
                return 404
            except urllib.error.HTTPError as e:
                e.close()
                return e.code
        try:
            self.assertEqual([post("10.0.0.1") for _ in range(3)], [404, 404, 429])
            self.assertEqual(post("10.0.0.2"), 404)            # another player is not slowed down
        finally:
            ow_server.POSTS_PER_MINUTE = old


class AddressTest(unittest.TestCase):
    def test_normalize(self):
        n = ow_net.normalize
        self.assertEqual(n("192.168.1.5"), "http://192.168.1.5:8475")
        self.assertEqual(n(" 192.168.1.5:9000 "), "http://192.168.1.5:9000")
        self.assertEqual(n("https://ow.example.com/"), "https://ow.example.com")
        self.assertEqual(n("http://ow.example.com:8475/"), "http://ow.example.com:8475")
        self.assertEqual(n(""), "")
        self.assertEqual(n("ftp://x"), "")
        self.assertEqual(ow_net.spoken_address("http://192.168.1.5:8475"), "192 dot 168 dot 1 dot 5, port 8475")


if __name__ == "__main__":
    unittest.main()
