#!/usr/bin/env python3
"""Opens the real Open World window on a hidden screen and uses the 2.12.0 city life features.

Run only through tests/gui_city_check.sh, which gives it a private home folder,
a hidden display and no accessibility bus, and silent speech and sound."""
import array
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
assert os.environ["HOME"].startswith("/tmp/"), "refusing to run with the real home folder"
import open_world as ow  # noqa: E402
import city_life as cl  # noqa: E402
import fun_world as fw  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402

assert ow.DATA_DIR.startswith("/tmp/"), ow.DATA_DIR
assert ow.MESSAGES_FILE.startswith("/tmp/"), ow.MESSAGES_FILE


class Quiet:
    rate = 175

    def __getattr__(self, _name):
        return lambda *a, **k: None


RealSound = ow.Sound
ow.Speaker = Quiet
ow.Sound = Quiet
ow.MusicPlayer = Quiet
os.makedirs(ow.DATA_DIR, exist_ok=True)
save = ow.new_save()
save.update({"driver": "Tester", "grant": True, "money": 50000})
save["home"]["apt_rented"] = True
save["employment"].update({"hired": True, "role_id": "courier", "role_title": "Local Parcel Courier",
                           "employer": "Maple Ridge Express", "pay": 180})
save["bank"].update({"opened": True, "account_no": "OW-123456", "checking": 1000})
save["phone"].update({"model": "phone_smart", "model_name": "City Smartphone", "tier": 2, "number": "555-1234"})
save["children"] = [{"name": "Emma", "sex": "girl", "born": "2026-12-01", "days": 200, "care": 50}]
with open(ow.SAVE_FILE, "w") as f:
    json.dump(save, f)
with open(ow.PLAYERS_FILE, "w") as f:
    json.dump([{"name": "Mia", "city": "Sunvale", "vehicle": "Ford F-150", "status": "Shopping", "joined": "2026-12-01",
                "last_seen": time.time() - 60}], f)

errors = []
answers = []      # what the stand-in dialogs will answer, in order
fingers = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def labels(lst):
    return [r.get_child().get_text() for r in lst.get_children()]


def status(win):
    return win.status.get_text()


def run(win):
    try:
        # Stand-ins for the question and fingerprint dialogs.
        asked = []

        def fake_choice(title, question, options, intro=""):
            asked.append((title, question, options))
            pick = answers.pop(0) if answers else 0
            return pick(question, options) if callable(pick) else pick
        win._ask_choice = fake_choice
        win._ask_finger = lambda what, amount: fingers.pop(0) if fingers else None

        tabs = [win.notebook.get_tab_label(win.notebook.get_nth_page(i)).get_text() for i in range(win.notebook.get_n_pages())]
        for word in ("Restaurants", "Airport", "Music & Movies"):
            check(any(word in t for t in tabs), f"{word} tab missing: {tabs}")

        # Bank: deposit and withdraw any amount.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["bank_phone"]))
        cash0, chk0 = win.data["money"], win.data["bank"]["checking"]
        win.bank_amount.set_text("123.45")
        check(win.bank_any("deposit"), "deposit: " + status(win))
        check(abs(win.data["bank"]["checking"] - (chk0 + 123.45)) < 0.001, "checking after deposit")
        win.bank_amount.set_text("$1,000")
        check(win.bank_any("withdraw"), "withdraw: " + status(win))
        check(abs(win.data["money"] - (cash0 - 123.45 + 1000)) < 0.001, "cash after withdraw")
        win.bank_amount.set_text("999999")
        check(not win.bank_any("withdraw"), "too much should fail")
        win.bank_amount.set_text("50")
        check(win.bank_any("save") and win.data["bank"]["savings"] == 50, "save")

        # Bank card with fingerprint PIN.
        win.card_finger_combo.set_active(6)  # Left index finger
        check(win.bank_get_card(), "get card: " + status(win))
        check(win.data["city_life"]["pay_with"] == "card", "pay with card after getting it")
        check("ending in" in win.card_info.get_text(), "card info: " + win.card_info.get_text())

        # Mall: buy a toy by card with the right finger, then try the wrong finger.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["mall"]))
        stores, combo, lst = (lambda st: (st["shown"], st["combo"], st["lst"]))(win._shop_mall)
        toys = next(i for i, s in enumerate(stores) if s["id"] == "toys")
        combo.set_active(toys)
        lst.select_row(lst.get_row_at_index(0))
        chk = win.data["bank"]["checking"]
        cash = win.data["money"]
        fingers.append("Left index finger")
        check(win._shop_buy("mall"), "buy toy by card: " + status(win))
        check(abs(win.data["bank"]["checking"] - (chk - 25)) < 0.001 and win.data["money"] == cash, "card paid, not cash")
        check(win.data["children"][0]["care"] > 50, "toy made Emma happier")
        fingers.append("Right thumb")
        check(not win._shop_buy("mall"), "wrong finger should fail")
        check("not recognized" in status(win), "wrong finger message: " + status(win))
        names = [s["name"] for s in stores]
        for want in ("Furniture", "Jewelers", "Books", "Lingerie", "Bath and Body", "Toy", "Baby"):
            check(any(want in n for n in names), f"mall has {want}")

        # Store tab: Main Street shops, paying cash.
        win._pay_combos[0].set_active(0)
        check(win.data["city_life"]["pay_with"] == "cash", "switch to cash")
        stores, combo, lst = (lambda st: (st["shown"], st["combo"], st["lst"]))(win._shop_store)
        combo.set_active(next(i for i, s in enumerate(stores) if s["id"] == "pharmacy"))
        lst.select_row(lst.get_row_at_index(0))
        cash = win.data["money"]
        check(win._shop_buy("store"), "buy first aid kit: " + status(win))
        check(abs(win.data["money"] - (cash - 30)) < 0.001, "cash paid at pharmacy")

        # Restaurants, bars and clubs.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["restaurants"]))
        check(len(cl.RESTAURANTS) == len(win.rest_combo.get_model()), "every venue listed")
        bar = next(i for i, v in enumerate(cl.RESTAURANTS) if v["kind"] == "bar")
        win.rest_combo.set_active(bar)
        win.rest_menu.select_row(win.rest_menu.get_row_at_index(0))
        check(win.rest_order(), "order at bar: " + status(win))
        check("do not drive" in status(win), "drink warning: " + status(win))
        check(win.rest_taxi() and win.data["inventory"]["buzz"] == 0, "taxi home")

        # Travel: bus from Maple Ridge to Granite City, then fly to Ocean Bay.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["travel"]))
        win.travel_combo.set_active(2)
        dests = win._travel_dests()
        win.travel_list.select_row(win.travel_list.get_row_at_index(dests.index("Granite City")))
        check(win.travel_go() and win.data["city"] == "Granite City", "bus trip: " + status(win))
        win.travel_combo.set_active(0)
        dests = win._travel_dests()
        win.travel_list.select_row(win.travel_list.get_row_at_index(dests.index("Ocean Bay")))
        check(win.travel_go() and win.data["city"] == "Ocean Bay", "flight: " + status(win))
        check(len(win.data["city_life"]["trips"]) == 2, "trips recorded")

        # Music and movies.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["fun"]))
        win.concert_list.select_row(win.concert_list.get_row_at_index(3))
        check(win.fun_concert() and "encore" in status(win), "concert: " + status(win))
        win.movie_list.select_row(win.movie_list.get_row_at_index(2))
        win.snack_combo.set_active(1)
        check(win.fun_movie() and "popcorn" in status(win), "movie: " + status(win))

        # Jobs: categories, and the 4-question interview (3 right to be hired).
        win.notebook.set_current_page(win.notebook.page_num(win.pages["jobs"]))
        hosp = next(i for i, c in enumerate(cl.JOB_CATEGORIES) if c[0] == "hospital")
        win.job_cat_combo.set_active(hosp)
        check(all(cl.role_category(r) == "hospital" for r in win._emp_roles) and win._emp_roles, "hospital filter")
        idx = next(i for i, r in enumerate(win._emp_roles) if r["id"] == "hospital_receptionist")
        win.emp_list.select_row(win.emp_list.get_row_at_index(idx))

        def right(question, options):
            q = next(q for qs in cl.INTERVIEW.values() for q in qs if q[0] in question)
            return options.index(q[1])

        def wrong(question, options):
            return (right(question, options) + 1) % len(options)
        answers.extend([wrong, wrong, right, right])
        check(not win.apply_career_job(), "2 of 4 should not be hired")
        check(win.data["employment"]["role_id"] == "courier", "still a courier")
        answers.extend([right, right, wrong, right])
        check(win.apply_career_job(), "3 of 4 hired: " + status(win))
        check(win.data["employment"]["role_id"] == "hospital_receptionist", "now hospital front desk")
        check("3 of 4" in status(win), "score told: " + status(win))
        n = len(asked)
        doc = next(i for i, r in enumerate(win._emp_roles) if r["id"] == "er_doctor")
        win.emp_list.select_row(win.emp_list.get_row_at_index(doc))
        check(not win.apply_career_job() and len(asked) == n, "a degree job without the degree asks no questions")
        check("Doctor of Medicine" in status(win), "degree needed: " + status(win))
        win.job_cat_combo.set_active(0)
        check(len(win._emp_roles) == len(ow.EMPLOYMENT_ROLES), "all jobs")

        # Journal: 8 multiple-choice questions.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["journal"]))
        n = len(asked)
        answers.extend([0, 0, 1, 0, 0, 1, 2, 3])
        check(win.journal_answer_questions(), "journal questions: " + status(win))
        check(len(asked) - n == 8, f"8 questions asked, got {len(asked) - n}")
        check(len(labels(win.journal_answers)) == 8, "answers listed: " + str(labels(win.journal_answers)))
        check("Hospital Front Desk Clerk" in asked[n + 1][2][0], "job question uses the job: " + str(asked[n + 1]))

        # Map: places to live and work, and renting.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["map"]))
        live = next(i for i, k in enumerate(cl.PLACE_KINDS) if k[0] == "live")
        win.place_combo.set_active(live)
        rows = labels(win.place_list)
        check(rows and "here in Ocean Bay" in rows[0], f"nearest first: {rows[:2]}")
        idx = next(i for i, p in enumerate(win._places) if p.get("rental") == "r_ocean")
        win.place_list.select_row(win.place_list.get_row_at_index(idx))
        check(win.map_rent(), "rent: " + status(win))
        check(win.data["home"]["rent_due"] == 1100 and win.data["city_life"]["rental"] == "r_ocean", "rented")
        work = next(i for i, k in enumerate(cl.PLACE_KINDS) if k[0] == "work")
        win.place_combo.set_active(work)
        check(any("Maple Ridge General Hospital" in r for r in labels(win.place_list)), "hospital is a place to work")
        eat = next(i for i, k in enumerate(cl.PLACE_KINDS) if k[0] == "eat")
        win.place_combo.set_active(eat)
        win.place_list.select_row(win.place_list.get_row_at_index(0))
        win.map_open_place()
        check(win.notebook.get_current_page() == win.notebook.page_num(win.pages["restaurants"]), "map opens restaurants")

        # Texting players.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["bank_phone"]))
        win.refresh_bank_phone()
        model = [r[0] for r in win.text_to_combo.get_model()]
        check("Mia" in model and "Ray" in model and "Tester" not in model, f"text list: {model}")
        win.text_to_combo.set_active(model.index("Ray"))
        win.text_entry.set_text("Want to get tacos?")
        check(win.text_player() and "texted back" in status(win), "text a regular: " + status(win))
        win.text_to_combo.set_active(model.index("Mia"))
        win.text_entry.set_text("See you at the movies!")
        check(win.text_player(), "text a player: " + status(win))
        check(cl.unread_count(ow.MESSAGES_FILE, "Mia") == 1, "Mia has a text waiting")
        cl.send_text(ow.MESSAGES_FILE, "Mia", "Tester", "Sounds great!")
        win.life_checks()
        check(any("new text" in n["text"] for n in win.data["notifications"]), "notified of a text")
        win.read_player_texts()
        check("Sounds great" in status(win), "read texts: " + status(win))

        # The background player turns older 22050 Hz sounds into 44100 Hz without changing their length.
        fake = type("S", (), {"AMB_RATE": 44100})()
        fake._samples = {"old": (22050, 2, array.array("h", [0, 0, 100, -100, 200, -200]), b""),
                         "mono": (44100, 1, array.array("h", [5, 6]), b"")}
        up = RealSound._amb_raw_for(fake, "old")
        check(list(array.array("h", up)) == [0, 0, 50, -50, 100, -100, 150, -150, 200, -200, 100, -100], "upsample")
        check(list(array.array("h", RealSound._amb_raw_for(fake, "mono"))) == [5, 5, 6, 6], "mono to stereo")

        # 2.13.0: Livestock Market on the Store tab starts a farm.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["store"]))
        win.data["builds"] = []
        win.data["city_life"]["pay_with"] = "cash"
        win.refresh_all()
        pig = next(i for i, a in enumerate(ow.FARM_ANIMALS) if a["id"] == "pig")
        win.livestock_list.select_row(win.livestock_list.get_row_at_index(pig))
        answers.append(1)
        check(not win.livestock_buy() and not win.data["builds"], "saying no starts no farm")
        cash = win.data["money"]
        answers.append(0)
        check(win.livestock_buy(), "buy a pig and start a farm: " + status(win))
        check(abs(win.data["money"] - (cash - 900 - cl.STARTER_FARM["price"])) < 0.001, "paid pig and starter farm")
        farm = win.data["builds"][0]
        check(farm["done"] and farm["animals"]["pig"] == 1, f"farm: {farm}")
        n = len(asked)
        check(win.livestock_buy() and len(asked) == n and farm["animals"]["pig"] == 2, "second pig, no question")
        check("Starter Farm" in win.livestock_info.get_text(), win.livestock_info.get_text())

        # 2.14.0: written license tests, library, marina, arcade, liquor store and spa.
        def right_answer(question, options):
            for t in fw.LICENSE_TESTS.values():
                for q in t["questions"]:
                    if q[0] in question:
                        return options.index(q[1])
            return 0
        # 2.24.0: no Driving School tab; everyone has a Driver's License and a CDL.
        check("school" not in win.pages and fw.has_license(win.data, "drivers") and win.data["school"]["cdl"],
              "everyone has a driver's license and a CDL")
        win.data["money"] = 5000000
        # 2.24.0: Food Delivery, Uber and Lyft (timers run at once here).
        win.notebook.set_current_page(win.notebook.page_num(win.pages["delivery"]))
        real_timeout = ow.GLib.timeout_add
        ow.GLib.timeout_add = lambda ms, fn, *a: fn(*a)
        try:
            win._daily()["hunger"] = 10
            win.food_place_combo.set_active(3)
            win.food_list.select_row(win.food_list.get_row_at_index(0))
            win._daily()["commute"].update({"place": "home", "stage": "inside"})
            # 2.33.0: the food waits at the front door until you answer it.
            check(win.order_food() and win._daily()["hunger"] == 10 and "Ding dong" in status(win), "food delivery: " + status(win))
            win.answer_door()
            check(win._daily()["hunger"] > 10 and "Burger Barn" in status(win) and "successful" in status(win),
                  "food at the door: " + status(win))
            win.data["home"]["inside"] = False
            win.data["home"]["locked"] = True
            win._daily()["commute"].update({"place": "home", "stage": "inside"})
            win.ride_combo.set_active(3)
            win.ride_dest_combo.set_active(2)
            check(win.book_ride() and win._daily()["commute"]["place"] == "gym", "Lyft ride to the gym: " + status(win))
            m = win.data["money"]
            win.gig_combo.set_active(0)
            check(win.start_gig(True) and win.data["money"] > m and win.trip is None, "quick Uber trip pays: " + status(win))
        finally:
            ow.GLib.timeout_add = real_timeout
        win.gig_combo.set_active(2)
        check(win.start_gig(False) and win.trip and win.trip.job.get("gig") == "ubereats", "Uber Eats trip starts")
        m = win.data["money"]
        for _ in range(60000):
            if win.trip is None:
                break
            events = []
            win.trip.update(0.1, events)
            win.handle_events(events)
        check(win.trip is None and win.data["money"] > m and win.data["rides_food"]["gigs"].get("ubereats") == 1,
              "the car drives the Uber Eats order itself and you are paid: " + status(win))
        owned = {ow.TRUCKS[i][0] for i in win.data["owned"]}
        check({"Chevy Camaro", "Cadillac DeVille", "Dodge Viper", "1967 Chevy Impala", "Chevy Nova"} <= owned,
              "free cars in the garage")
        # 2.24.1 and 2.25.0: buy a home, get a navy blue 1968 Corvette with its V8; convert it to electric.
        import rides_food as rf
        import market as mk
        cv = rf.corvette_index(ow.TRUCKS)
        house = next(x for x in ow.all_homes(win.data) if x["id"] != "apt" and x["id"] not in win.data["home"]["owned"])
        win.data["money"] = max(win.data["money"], house["price"] + 200000)
        win.buy_or_switch_home(house["id"])
        check(win.data["owned"][0] == cv and "1968" in status(win), "a home comes with the Corvette: " + status(win))
        win.notebook.set_current_page(win.notebook.page_num(win.pages["garage"]))
        check(win.corvette_btn.get_visible() and "electric" in win.corvette_btn.get_label(), "the convert button shows")
        before = win.data["truck"]
        win.buy_truck(cv)
        check(win.data["truck"] == cv and win.active_sound_kind() == "veh_corvette68", "it comes with its V8: " + status(win))
        win.corvette_convert_step()
        check("different vehicle" in status(win), "no converting while you drive it: " + status(win))
        win.buy_truck(before)
        for _ in rf.TO_ELECTRIC_STEPS:
            win.corvette_convert_step()
        check(rf.is_electric(win.data) and "electric now" in status(win), "converted: " + status(win))
        win.buy_truck(cv)
        check(win.is_electric_now() and win.active_sound_kind() == "veh_corvette68_ev"
              and win.truck_stats()["lpk"] == rf.CORVETTE_EV["lpk"], "drive the electric Corvette")
        win.data["fuel"] = 10
        m = win.data["money"]
        win.town_refuel()
        check("charging station" in status(win) and win.data["money"] > m - 100 * mk.CHARGE_PRICE, "charge it: " + status(win))
        win.buy_truck(before)
        # Electric Vehicles and Marketplace (Ctrl+E)
        win.notebook.set_current_page(win.notebook.page_num(win.pages["market"]))
        win.ev_list.select_row(win.ev_list.get_row_at_index(2))
        bolt = next(i for i, t in enumerate(ow.TRUCKS) if t[0] == "Chevy Bolt EV")
        m = win.data["money"]
        check(win.ev_buy_or_drive() and win.data["truck"] == bolt and win.data["money"] < m, "buy a Chevy Bolt: " + status(win))
        check(not win.ev_sell() and bolt in win.data["owned"], "cannot sell the car you drive")
        win.buy_truck(before)
        win.refresh_market()
        win.ev_list.select_row(win.ev_list.get_row_at_index(2))
        m = win.data["money"]
        check(win.ev_sell() and bolt not in win.data["owned"] and win.data["money"] > m, "sell the Bolt: " + status(win))
        win.refresh_market()
        n = len(win._mkt_shown)
        win.mkt_list.select_row(win.mkt_list.get_row_at_index(0))
        m = win.data["money"]
        check(win.market_sell() and win.data["money"] > m and len(win._mkt_shown) == n - 1, "sell something: " + status(win))
        # Library, with a pretend internet connection.
        meta = {"metadata": {"identifier": fw.SHELF[0]["id"]}, "files": [
            {"name": f"c{i}.mp3", "format": "VBR MP3", "title": f"Chapter {i}", "track": f"{i}/3", "length": "300"} for i in (1, 2, 3)]}
        played = []
        ow.fetch_json = lambda url, done: done(meta if "metadata" in url else
                                                {"response": {"docs": [{"identifier": "holmes", "title": "Sherlock", "creator": "Doyle"}]}})

        class FakePlayer:
            playing = False
            pipe = None
            def play(self, url, start=0):
                played.append((url, start)); self.playing = True; self.pipe = 1; return True
            def pause(self): self.playing = False
            def resume(self): self.playing = True
            def stop(self): self.playing = False; self.pipe = None
            def position(self): return 42
            def skip(self, s): return 42 + s
        win.book_player = FakePlayer()
        win.notebook.set_current_page(win.notebook.page_num(win.pages["library"]))
        win.lib_books.select_row(win.lib_books.get_row_at_index(0))
        win.library_open()
        check(len(labels(win.lib_chapters)) == 3, "chapters listed: " + str(labels(win.lib_chapters)))
        win.lib_chapters.select_row(win.lib_chapters.get_row_at_index(1))
        win.library_play_selected()
        check(played and played[-1][0].endswith("/c2.mp3"), f"played: {played}")
        win.library_stop()
        bm = win.data["library"]["bookmarks"][fw.SHELF[0]["id"]]
        check(bm["chapter"] == 1 and bm["seconds"] == 42, f"bookmark: {bm}")
        win.library_resume()
        check(played[-1] == (played[-2][0], 42), f"resumed: {played}")
        win._library_chapter_ended(False)
        check(played[-1][0].endswith("/c3.mp3"), "next chapter starts by itself")
        win.lib_search.set_text("sherlock")
        win.library_search()
        check(labels(win.lib_books)[0].startswith("Sherlock by Doyle"), "search results")
        # Marina.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["marina"]))
        fish = next(i for i, b in enumerate(fw.BOATS) if b["id"] == "fishing")
        win.boat_shop.select_row(win.boat_shop.get_row_at_index(fish))
        check(win.marina_buy() and "fishing" in win.data["marina"]["boats"], "buy a fishing boat: " + status(win))
        win.my_boats.select_row(win.my_boats.get_row_at_index(0))
        win.boat_trip_combo.set_active(0)
        check(not win.marina_trip() and "Boating License" in status(win), "needs a license: " + status(win))
        answers.extend([right_answer] * 6)
        win.run_license_test("boating")
        cash = win.data["money"]
        check(win.marina_trip() and win.data["marina"]["earned"] > 0, "work trip: " + status(win))
        win.boat_trip_combo.set_active(5)
        check(win.marina_trip() and "dolphins" in status(win).lower(), "fun trip: " + status(win))
        # Arcade: Skee-Ball, played straight through.
        win.notebook.set_current_page(win.notebook.page_num(win.pages["arcade"]))
        check(win.arcade_tokens(10, 10) and win.data["arcade"]["tokens"] == 10, "tokens")
        skee = next(i for i, g in enumerate(fw.ARCADE_GAMES) if g["id"] == "skee")
        win.arcade_list.select_row(win.arcade_list.get_row_at_index(skee))
        win.arcade_start()
        win._arcade_clear()
        win._skee_prompt()
        for _ in range(9):
            win._arcade_clear()
            win.arcade_input(2)
            win._arcade_clear()
            win._skee_prompt()
        check(win._game is None and win.data["arcade"]["tickets"] > 0, "skee-ball pays tickets: " + status(win))
        win.data["arcade"]["tickets"] = 100
        win.refresh_arcade()
        win.prize_list.select_row(win.prize_list.get_row_at_index(0))
        check(win.arcade_redeem() and "Sticker sheet" in win.data["arcade"]["prizes"], "prize")
        win.arcade_list.select_row(win.arcade_list.get_row_at_index(0))
        win.arcade_start()
        win._arcade_clear()
        win._whack_next()
        side = win._game["wait"]
        win._arcade_clear()
        win.arcade_input(side)
        check(win._game["score"] == 1, "whack a mole")
        win._arcade_clear()
        win._game = None
        # Mall: liquor store and spa.
        stores, combo, lst = (lambda st: (st["shown"], st["combo"], st["lst"]))(win._shop_mall)
        combo.set_active(next(i for i, s in enumerate(stores) if s["id"] == "spa"))
        lst.select_row(lst.get_row_at_index(0))
        win.data["city_life"]["pay_with"] = "cash"
        check(win._shop_buy("mall"), "spa massage: " + status(win))
        combo.set_active(next(i for i, s in enumerate(stores) if s["id"] == "liquor"))
        lst.select_row(lst.get_row_at_index(0))
        drinks = win.data["inventory"].get("drinks", 0)
        check(win._shop_buy("mall") and win.data["inventory"]["drinks"] == drinks + 4, "liquor store wine")

        # Accessibility: every control on every tab has a name a screen reader can read.
        unnamed = []

        def walk(w, tab):
            if isinstance(w, (Gtk.Button, Gtk.ComboBox, Gtk.Entry, Gtk.ListBox, Gtk.CheckButton, Gtk.SpinButton)):
                acc = w.get_accessible()
                name = acc.get_name() if acc else ""
                if not name and isinstance(w, Gtk.Button):
                    name = w.get_label() or ""
                if not (name or "").strip():
                    unnamed.append(f"{tab}: {type(w).__name__}")
            if isinstance(w, Gtk.Container):
                for c in w.get_children():
                    walk(c, tab)
        for i in range(win.notebook.get_n_pages()):
            page = win.notebook.get_nth_page(i)
            walk(page, win.notebook.get_tab_label(page).get_text())
        check(not unnamed, f"controls without a name: {unnamed[:15]} ({len(unnamed)})")

        win.save()
        with open(ow.SAVE_FILE) as f:
            saved = json.load(f)
        check(saved["city_life"]["card"]["has"] and saved["city_life"]["journal_answers"], "city life saved")
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        errors.append(repr(e))
    print("ERRORS:", errors if errors else "none", flush=True)
    os._exit(1 if errors else 0)


app = Gtk.Application(application_id="org.sona.OpenWorldCityTest")


def on_activate(a):
    win = ow.TruckWindow(a)
    GLib.timeout_add(1500, lambda: run(win))


app.connect("activate", on_activate)
app.run([])
