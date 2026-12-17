"""2.18.0: music for every tab and concert, sounds for every tab and category, Work Day, Children, all players."""
import datetime
import os
import sys
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import family_work as fw  # noqa: E402
import music_world as mw  # noqa: E402
import city_life  # noqa: E402

SOUNDS = os.path.join(ROOT, "sounds")
TABS = ["drive", "jobs", "workday", "garage", "mechanic", "school", "home", "office", "kitchen", "gym", "store",
        "mall", "combat", "friends", "notifications", "streak", "pregnancy", "build", "pets", "classes", "journal",
        "family", "children", "church", "town", "restaurants", "travel", "fun", "library", "marina", "arcade",
        "jail", "court", "bank_phone", "map", "stats", "settings", "help"]


class MusicTest(unittest.TestCase):
    def test_every_tab_has_music_and_a_sound(self):
        for tab in TABS:
            self.assertIn(mw.TAB_MUSIC.get(tab), mw.TRACKS, tab)
            self.assertIn(tab, mw.TAB_ARRIVAL_SOUNDS, tab)

    def test_music_files_are_uncompressed_wav(self):
        # 2.22.0: every song is an uncompressed 44.1 kHz 16-bit WAV (they were Ogg Vorbis before).
        import wave
        for slug in mw.TRACKS:
            path = os.path.join(SOUNDS, mw.MUSIC_DIR_NAME, slug + ".wav")
            self.assertTrue(os.path.exists(path), path)
            with wave.open(path) as w:
                self.assertEqual((w.getframerate(), w.getsampwidth(), w.getnchannels(), w.getcomptype()),
                                 (48000, 3, 2, "NONE"), slug)
                self.assertLessEqual(w.getnframes() / 48000, 181, slug)

    def test_every_concert_plays_its_own_style(self):
        for c in city_life.CONCERTS:
            songs = mw.concert_music(c)
            self.assertTrue(songs, c["genre"])
            self.assertIn(c["genre"], mw.GENRE_MUSIC, c["genre"])
            for s in songs:
                self.assertIn(s, mw.TRACKS)
        country = next(c for c in city_life.CONCERTS if c["genre"] == "country")
        self.assertIn("country", mw.TRACKS[mw.concert_music(country)[0]][1])
        jazz = next(c for c in city_life.CONCERTS if c["genre"] == "jazz")
        self.assertIn("jazz", mw.TRACKS[mw.concert_music(jazz)[0]][1])

    def test_effects_are_uncompressed_wav(self):
        for name in mw.all_effect_names():
            path = os.path.join(SOUNDS, name + ".wav")
            self.assertTrue(os.path.exists(path), name)
            with wave.open(path) as w:
                self.assertIn(w.getsampwidth(), (2, 3, 4), name)
                self.assertEqual(w.getcomptype(), "NONE", name)
                self.assertLessEqual(w.getnframes() / w.getframerate(), 16.5, name)
        for name in ("child_laugh", "child_giggle", "toy_squeak", "playground_swing", "backpack_zip",
                     "music_box", "shift_bell", "child_bath", "child_feed"):
            with wave.open(os.path.join(SOUNDS, name + ".wav")) as w:
                self.assertEqual(w.getframerate(), 48000, name)

    def test_combo_sound_index(self):
        self.assertEqual(mw.combo_sound("animal_combo", 2), "farm_cow")
        self.assertEqual(mw.combo_sound("animal_combo", 9), "farm_cow")
        self.assertIsNone(mw.combo_sound("nope", 0))
        self.assertIsNone(mw.combo_sound("animal_combo", -1))


class WorkDayTest(unittest.TestCase):
    def save(self):
        return {"employment": {"hired": True, "role_title": "Clerk", "employer": "Sunvale Mart"}}

    def test_start_needs_a_job_and_being_there(self):
        self.assertFalse(fw.start_shift({"employment": {}}, True, False)[0])
        d = self.save()
        ok, msg = fw.start_shift(d, False, False)
        self.assertFalse(ok)
        self.assertIn("Drive to work", msg)

    def test_start_and_end(self):
        d = self.save()
        t0 = datetime.datetime(2026, 12, 15, 9, 0)
        ok, msg = fw.start_shift(d, True, False, now=t0)
        self.assertTrue(ok)
        self.assertIn("clocked in", msg)
        self.assertFalse(fw.start_shift(d, True, False, now=t0)[0])
        ok, msg, mins = fw.end_shift(d, now=t0 + datetime.timedelta(hours=8, minutes=5))
        self.assertTrue(ok)
        self.assertEqual(mins, 485)
        self.assertIn("8 hours and 5 minutes", msg)
        self.assertFalse(fw.end_shift(d)[0])
        self.assertEqual(d["workday"]["shifts_today"], 1)
        self.assertEqual(len(d["workday"]["log"]), 1)

    def test_work_from_home(self):
        d = self.save()
        ok, _msg = fw.start_shift(d, False, True)
        self.assertTrue(ok)
        self.assertEqual(d["workday"]["where"], "home")


class ChildrenTest(unittest.TestCase):
    def test_tab_shows_when_family_starts(self):
        self.assertFalse(fw.show_children_tab({"children": [], "pregnancy": {"active": False}}))
        self.assertTrue(fw.show_children_tab({"children": [], "pregnancy": {"active": True}}))
        self.assertTrue(fw.show_children_tab({"children": [{"name": "Ava"}]}))

    def test_care_once_a_day_counts(self):
        kid = {"name": "Ava", "care": 50}
        ok, msg, seq = fw.care_for_child(kid, "feed", "Newborn", "2026-12-15")
        self.assertTrue(ok)
        self.assertEqual(kid["care"], 56)
        self.assertEqual(seq[0][0], "child_feed")
        fw.care_for_child(kid, "feed", "Newborn", "2026-12-15")
        self.assertEqual(kid["care"], 56)
        fw.care_for_child(kid, "feed", "Newborn", "2026-12-16")
        self.assertEqual(kid["care"], 62)

    def test_ages(self):
        kid = {"name": "Ava", "care": 50}
        self.assertFalse(fw.care_for_child(kid, "homework", "Newborn", "2026-12-15")[0])
        self.assertTrue(fw.care_for_child(kid, "homework", "School-age child", "2026-12-15")[0])
        self.assertTrue(fw.care_for_child(kid, "park", "Toddler", "2026-12-15")[0])

    def test_every_care_sound_exists(self):
        for a in fw.CHILD_CARE:
            for name, _delay in a[5]:
                self.assertTrue(os.path.exists(os.path.join(SOUNDS, name + ".wav")), name)


class AllPlayersTest(unittest.TestCase):
    def test_online_and_offline(self):
        now = 1_000_000.0
        players = [{"name": "Zed", "joined": "2026-12-01", "last_seen": now - 3 * 3600, "city": "Ironport"},
                   {"name": "Amy", "joined": "2026-12-01", "last_seen": now - 60, "city": "Sunvale"},
                   {"name": "Bob", "joined": "2026-12-01", "city": "Lakeshore"}]
        online = lambda p: bool(p.get("last_seen")) and now - p["last_seen"] < 900  # noqa: E731
        rows, n_on, n_off = fw.all_players_rows(players, "", ["Zed"], None, online, now)
        self.assertEqual((n_on, n_off), (1, 2))
        self.assertTrue(rows[0].startswith("Amy"))
        self.assertIn("online now", rows[0])
        self.assertIn("Zed (friend) - offline, last seen 3 hours ago", rows[2])
        self.assertIn("Bob - offline, not seen yet", rows[1])
        rows, _a, _b = fw.all_players_rows(players, "", [], None, online, now, which="offline")
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
