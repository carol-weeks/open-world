#!/usr/bin/env python3
"""2.41.0: worker bots and cleaner bots. Worker bots earn money for you: hire one for a day, or buy it to keep.
Cleaner bots look after your apartment or a house, and are hired or bought the same way. Homes slowly get dusty;
a cleaner bot keeps them clean. Bots go on while the game is closed, until a worker bot's battery is empty.
The phone and Windows game has the same rules (www/bots.js).
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import time

TAB_TITLE = "AI Work"              # 2.42.0: one tab for everything the bots and Sona AI do
DAY = 86400                 # a hired bot stays this long, in real seconds
SHIFT = 900                 # one bot shift is 15 real minutes
BATTERY = 8                 # shifts a worker bot does before it waits for you to collect the pay
CLEAN_EVERY = 1800          # a cleaner bot goes round the home every half hour
DIRT_PER_HOUR = 5           # how much cleaner than this a home is after an hour without cleaning
MESSY = 20                  # below this you are told that the home needs cleaning
GOOD_MOOD = 3               # a freshly cleaned home lifts your mood, at most once an hour

WORKERS = [
    {"id": "dash", "name": "Dash the Delivery Bot", "price": 4000, "hire": 60, "pay": 30, "sound": "bike_bell",
     "desc": "Rolls around town and delivers packages and hot meals."},
    {"id": "penny", "name": "Penny the Shop Bot", "price": 6000, "hire": 80, "pay": 42, "sound": "shop_bell",
     "desc": "Greets customers, stocks shelves and runs the register."},
    {"id": "sprout", "name": "Sprout the Farm Bot", "price": 7500, "hire": 100, "pay": 52, "sound": "farm_chicken",
     "desc": "Waters the crops, feeds the animals and picks the harvest."},
    {"id": "lifty", "name": "Lifty the Warehouse Bot", "price": 9000, "hire": 120, "pay": 62, "sound": "impact_wrench",
     "desc": "Lifts heavy boxes and loads trucks all day long."},
    {"id": "byte", "name": "Byte the Office Bot", "price": 15000, "hire": 200, "pay": 105, "sound": "typing_fast",
     "desc": "Answers email, types reports and fixes computers."},
    {"id": "rivet", "name": "Rivet the Builder Bot", "price": 25000, "hire": 320, "pay": 170, "sound": "build_hammer",
     "desc": "Builds and repairs houses with a very steady hammer."},
]
# power: how much cleaner a home gets each time the bot goes round. everywhere: looks after all your homes at once.
CLEANERS = [
    {"id": "dusty", "name": "Dusty the Floor Bot", "price": 600, "hire": 15, "power": 20, "sound": "vacuum",
     "desc": "Vacuums and sweeps the floors.", "did": "vacuums every carpet and sweeps the floors"},
    {"id": "suds", "name": "Suds the Kitchen and Bathroom Bot", "price": 1500, "hire": 30, "power": 40, "sound": "dishes",
     "desc": "Washes the dishes and scrubs the kitchen and bathroom.",
     "did": "washes the dishes and scrubs the kitchen and bathroom"},
    {"id": "polly", "name": "Polly the Whole-Home Bot", "price": 5000, "hire": 75, "power": 100, "sound": "pg_broom",
     "everywhere": True, "desc": "Cleans every room, and looks after all of your homes at once.",
     "did": "cleans every room from top to bottom"},
]


def money(v):
    v = round(float(v), 2)
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def find(bid):
    return next((b for b in WORKERS + CLEANERS if b["id"] == bid), None)


def is_cleaner(bid):
    return any(b["id"] == bid for b in CLEANERS)


def short(b):
    return b["name"].split(" ")[0]


def state(data):
    st = data.setdefault("bots", {})
    for k, v in (("mine", {}), ("clean", {}), ("earned", 0), ("cleanings", 0), ("mood", 0)):
        st.setdefault(k, v)
    return st


def have(data, bid):
    """The record of a bot that works for you now, or None."""
    return state(data)["mine"].get(bid)


# ---- hiring and buying --------------------------------------------------------------------------
def _pay_for(data, what, price):
    if data.get("money", 0) < price:
        return f"{what} costs {money(price)}, and you have {money(data.get('money', 0))} in cash."
    data["money"] = round(data["money"] - price, 2)
    return None


def _start(data, bid, home, now):
    rec = {"own": False, "until": None}
    if is_cleaner(bid):
        rec.update({"home": home, "last": now})
    else:
        rec.update({"sent": now, "told": False})
    state(data)["mine"][bid] = rec
    return rec


def _starts_words(b, home_name):
    if not is_cleaner(b["id"]):
        return f"{short(b)} goes to work right away and earns {money(b['pay'])} a shift."
    return f"{short(b)} looks after " + ("all of your homes." if b.get("everywhere") else f"{home_name}.")


def get_bot(data, bid, buy, homes, active, now=None):
    """Hire a bot for a day (again: one more day), or buy it. homes: [(id, name)] you live in or own;
    active: the home a new cleaner bot starts in. Returns (ok, message)."""
    now = now or time.time()
    b, rec = find(bid), have(data, bid)
    names = dict(homes)
    if not b:
        return False, "There is no such bot."
    if rec and rec["own"]:
        return False, f"{b['name']} is already yours."
    if is_cleaner(bid) and not homes:
        return False, "Rent the apartment or buy a home first, so the cleaner bot has something to clean."
    problem = _pay_for(data, ("Buying " if buy else "Hiring ") + b["name"], b["price"] if buy else b["hire"])
    if problem:
        return False, problem
    for hid in names:
        _clean_rec(data, hid, now)              # from now on the game knows how clean each home is
    home = active if active in names else (homes[0][0] if homes else None)
    again = bool(rec)
    if not rec:
        rec = _start(data, bid, home, now)
    if buy:
        rec.update({"own": True, "until": None})
        said = f"You bought {b['name']} for {money(b['price'])}. It is yours to keep."
    else:
        rec["until"] = (rec["until"] or now) + DAY
        if again:
            return True, f"You paid {money(b['hire'])}. {b['name']} stays one more day."
        said = f"You hired {b['name']} for one day, for {money(b['hire'])}."
    return True, said + ("" if again else " " + _starts_words(b, names.get(rec.get("home"), "your home")))


# ---- voices: every robot talks (2.41.0) -----------------------------------------------------------
# hi: hired, or sent to another home. mine: bought. work: pay collected, or a home cleaned. wait: not ready yet, or an
# empty battery. bye: its day is over. The recordings are sounds/bot_NAME_WHAT.wav, made by tools/make_bot_voices.py.
VOICES = {
    "dash": {"hi": "My name is Dash! My boxes are loaded. Let's roll!", "mine": "Yours for good? Best boss ever! Vroom!",
             "work": "Delivered with a smile. Here is your cash!", "wait": "Hey boss, my battery needs a quick charge.",
             "bye": "My day is done. Call me any time!"},
    "penny": {"hi": "Hi there! My name is Penny, and the shop is open.", "mine": "How lovely! I will polish the register every day.",
              "work": "The till is full. Here is your share!", "wait": "One moment, dear. I am still counting.",
              "bye": "Closing time! It was a pleasure."},
    "sprout": {"hi": "Howdy! Sprout is off to feed the chickens.", "mine": "Well, shucks! I have a home on your farm.",
               "work": "Good harvest today. Here is your pay!", "wait": "Hold your horses. Things take time to grow.",
               "bye": "The sun is setting. So long, partner!"},
    "lifty": {"hi": "My name is Lifty. Give me something heavy.", "mine": "I am yours. I will carry everything.",
              "work": "Heavy boxes. Heavy wallet. Here.", "wait": "Lifty must rest. Arms are tired.",
              "bye": "My work is done. Goodbye."},
    "byte": {"hi": "Byte online. Your inbox is already empty.", "mine": "Ownership confirmed. I have made a spreadsheet about it.",
             "work": "Report finished. Payment attached.", "wait": "Please wait. Loading. Still loading.",
             "bye": "Logging off. Have a productive evening."},
    "rivet": {"hi": "Rivet here! My hammer is ready, and so am I.", "mine": "You just bought the best builder in town!",
              "work": "Nailed it! Here is what I built for you.", "wait": "Measure twice, cut once. Not done yet!",
              "bye": "Tools down. See you on the next job!"},
    "dusty": {"hi": "Dusty here! I can smell the crumbs already.", "mine": "My very own floors! I am so happy!",
              "work": "All finished! The floors are clean.", "wait": "There is no dust left for me here.",
              "bye": "The cleaning is done. Bye bye!"},
    "suds": {"hi": "My name is Suds! I love bubbles, bubbles, bubbles!", "mine": "Wonderful! Your kitchen and I will be great friends.",
             "work": "Splish, splash! Everything sparkles.", "wait": "It already sparkles. Nothing to scrub!",
             "bye": "Drying my hands now. Goodbye!"},
    "polly": {"hi": "Good day. Polly will look after every room.", "mine": "I am honored. Your homes are in good hands.",
              "work": "Every room is spotless. Do take your shoes off.", "wait": "It is already perfect. I checked twice.",
              "bye": "My work here is finished. Farewell."},
    # The robots that bring food ordered with Sona AI (home_visits.py).
    "heli": {"hi": "Helicopter at your door! Hold on to your hat!", "work": "Special delivery from the sky. Have a good day!"},
    # The AI helicopters you can buy, and the vehicles that drive themselves to you (ai_garage.py).
    "hopper": {"mine": "Hi! My name is Hopper. Small helicopter, big adventures!", "work": "We have landed. That was fun!",
               "wait": "I can not fly there yet. Please charge my battery."},
    "skye": {"mine": "Welcome aboard. My name is Skye, your family pilot.", "work": "We have landed safely. Please watch your step.",
             "wait": "I need more power before we can take off."},
    "atlas": {"mine": "My name is Atlas. I can lift anything.", "work": "The load is on the ground. Good flight.",
              "wait": "My battery is too low for this trip."},
    "nova": {"mine": "Good evening. My name is Nova. Your luxury seat is ready.", "work": "We have arrived. It was a pleasure to fly with you.",
             "wait": "I am sorry, but I must be charged first."},
    "valet": {"hi": "Hello! I drove here all by myself. My keys are on the seat.", "ready": "I am clean and ready. Come and pick me up!",
              "bye": "Thank you for the ride. I am driving home now."},
    "car": {"hi": "Beep beep! Your food is here. Please open the door.", "work": "The door is open. Enjoy your meal!"},
    "drone": {"hi": "Delivery drone, at your door. Mind the wind!", "work": "Package released. Flying home now!"},
}
COURIERS = {"car": "The robot car", "drone": "The drone", "heli": "The helicopter", "hopper": "Hopper", "skye": "Skye",
            "atlas": "Atlas", "nova": "Nova", "valet": "Your vehicle"}


def courier(order):
    """Which food robot brings a Sona AI order."""
    return order.get("courier") if order.get("courier") in ("drone", "heli") else "car"


def voice(bid, what):
    """What a robot says: (sound name, words for Recent messages, the words alone), or None."""
    words = VOICES.get(bid, {}).get(what)
    if not words:
        return None
    b = find(bid)
    return f"bot_{bid}_{what}", f"{short(b) if b else COURIERS[bid]} says: {words}", words


def voice_for(data, bid, did, ok):
    """The line that fits what you just did. did: get, collect, clean or assign."""
    rec = have(data, bid)
    if not rec:
        return None                                 # it does not work for you, so it says nothing
    if did == "get":
        return voice(bid, "mine" if rec["own"] else "hi") if ok else None
    if did == "assign":
        return voice(bid, "hi") if ok else None
    return voice(bid, "work" if ok else "wait")


# ---- worker bots ----------------------------------------------------------------------------------
def shifts_done(rec, now):
    if rec.get("job"):
        return 0                                    # 2.42.0: doing missions, not shifts
    end = min(now, rec["until"]) if rec["until"] else now
    return max(0, min(BATTERY, int((end - rec["sent"]) // SHIFT)))


def waiting_pay(data, bid, now=None):
    rec = have(data, bid)
    return shifts_done(rec, now or time.time()) * find(bid)["pay"] if rec else 0


def _bank_pay(data, bid, now):
    """Move a worker bot's pay to your cash, and send it out again. Returns (shifts, pay)."""
    rec = have(data, bid)
    n = shifts_done(rec, now)
    pay = n * find(bid)["pay"]
    rec["sent"] = now if n >= BATTERY else rec["sent"] + n * SHIFT      # a shift that has begun still counts
    rec["told"] = False
    data["money"] = round(data.get("money", 0) + pay, 2)
    state(data)["earned"] += pay
    if isinstance(data.get("stats"), dict) and "earned" in data["stats"]:
        data["stats"]["earned"] = round(data["stats"]["earned"] + pay, 2)
    return n, pay


def _shifts(n):
    return f"{n} shift" + ("" if n == 1 else "s")


def things(n):
    return f"{n} thing" + ("" if n == 1 else "s")


def collect(data, bid, now=None):
    now = now or time.time()
    b, rec = find(bid), have(data, bid)
    if not b or is_cleaner(bid):
        return False, "Only worker bots earn pay."
    if not rec:
        return False, f"{b['name']} does not work for you yet. Hire or buy it first."
    if rec.get("job"):                              # 2.42.0: see ai_missions.py
        return False, (f"{b['name']} is doing missions for you, so it has no pay to collect. "
                       "Call it back under Missions and Achievements if you want it to earn pay.")
    if not shifts_done(rec, now):
        left = max(1, int((rec["sent"] + SHIFT - now + 59) // 60))
        return False, f"{b['name']} is still on its first shift. Pay is ready in {left} minute{'' if left == 1 else 's'}."
    full = shifts_done(rec, now) >= BATTERY
    n, pay = _bank_pay(data, bid, now)
    return True, (f"{b['name']} worked {_shifts(n)} and brought you {money(pay)}. "
                  + (f"{short(b)} gets a fresh battery and goes back to work." if full else f"{short(b)} keeps working."))


def collect_all(data, now=None):
    now = now or time.time()
    mine = [b for b in WORKERS if have(data, b["id"])]
    if not mine:
        return False, "You have no worker bots yet. Hire or buy one first."
    total = shifts = 0
    for b in mine:
        if shifts_done(have(data, b["id"]), now):
            n, pay = _bank_pay(data, b["id"], now)
            shifts, total = shifts + n, total + pay
    if not shifts and all(have(data, b["id"]).get("job") for b in mine):
        return False, "Your worker bots are doing missions for you, so they have no pay to collect."
    if not shifts:
        return False, "Your worker bots are still on their first shift. A shift takes 15 minutes."
    return True, f"Your worker bots did {_shifts(shifts)} and brought you {money(total)}. They go back to work."


# ---- cleaner bots and clean homes -------------------------------------------------------------------
def _clean_rec(data, hid, now):
    return state(data)["clean"].setdefault(hid, {"level": 80, "at": now, "told": False})


def level(data, hid, now=None):
    """How clean a home is now, 0 to 100."""
    now = now or time.time()
    c = _clean_rec(data, hid, now)
    return max(0.0, min(100.0, c["level"] - DIRT_PER_HOUR * max(0, now - c["at"]) / 3600))


def level_words(v):
    how = ("spotless" if v >= 90 else "clean" if v >= 70 else "a bit dusty" if v >= 45 else
           "messy" if v >= MESSY else "very messy")
    return f"{how}, {int(v)} percent clean"


def _set_level(data, hid, v, now):
    c = _clean_rec(data, hid, now)
    c.update({"level": max(0.0, min(100.0, v)), "at": now})
    if v >= MESSY:
        c["told"] = False


def cleaners_of(data, hid):
    return [b for b in CLEANERS if have(data, b["id"]) and
            (b.get("everywhere") or have(data, b["id"]).get("home") == hid)]


def assign(data, bid, hid, homes):
    b, rec, names = find(bid), have(data, bid), dict(homes)
    if not b or not is_cleaner(bid):
        return False, "Only cleaner bots look after a home."
    if not rec:
        return False, f"{b['name']} does not work for you yet. Hire or buy it first."
    if b.get("everywhere"):
        return False, f"{b['name']} already looks after all of your homes."
    if hid not in names:
        return False, "Choose one of your homes."
    if rec.get("home") == hid:
        return False, f"{b['name']} already looks after {names[hid]}."
    rec["home"] = hid
    return True, f"{b['name']} now looks after {names[hid]}."


def clean_now(data, bid, homes, active, now=None):
    """Have a cleaner bot clean right now: its own home, or for a whole-home bot all of them."""
    now = now or time.time()
    b, rec, names = find(bid), have(data, bid), dict(homes)
    if not b or not is_cleaner(bid):
        return False, "Only cleaner bots can clean a home."
    if not rec:
        return False, f"{b['name']} does not work for you yet. Hire or buy it first."
    todo = list(names) if b.get("everywhere") else [rec.get("home")]
    todo = [h for h in todo if h in names]
    if not todo:
        return False, "You have no home for it to clean."
    if all(level(data, h, now) >= 99 for h in todo):
        return False, ("All of your homes are" if len(todo) > 1 else f"{names[todo[0]]} is") + " already spotless."
    for h in todo:
        _set_level(data, h, level(data, h, now) + b["power"], now)
    st = state(data)
    st["cleanings"] += 1
    shown = active if active in todo else todo[0]
    msg = f"{b['name']} {b['did']}. " + ("All of your homes are clean. " if len(todo) > 1 else "")
    msg += f"{names[shown]} is {level_words(level(data, shown, now))}."
    if now - st["mood"] >= 3600:
        st["mood"] = now
        life = data.setdefault("life", {})
        life["mental"] = max(0, min(100, life.get("mental", 75) + GOOD_MOOD))
        msg += " It feels good to have a clean home."
    return True, msg


# ---- once a minute, and when the game starts -----------------------------------------------------------
def update(data, homes, now=None, voices=None):
    """Cleaner bots go round, hired bots leave when their day is over. Returns sentences to tell the player.
    voices: a list that gets what the bots themselves say about it (see voice)."""
    voices = [] if voices is None else voices
    now = now or time.time()
    out, names, mine = [], dict(homes), state(data)["mine"]
    for b in CLEANERS:                              # a home that is no longer yours needs no bot
        rec = mine.get(b["id"])
        if rec and rec.get("home") not in names:
            rec["home"] = homes[0][0] if homes else None
    for hid in names:
        _clean_rec(data, hid, now)
    for b in CLEANERS:
        rec = mine.get(b["id"])
        if not rec:
            continue
        end = min(now, rec["until"]) if rec["until"] else now
        rounds = int(max(0, end - rec["last"]) // CLEAN_EVERY)
        if rounds:
            rec["last"] += rounds * CLEAN_EVERY
            for hid in names:
                if b.get("everywhere") or rec["home"] == hid:
                    # As clean as the last round left it; it has been getting dusty again since then.
                    at = max(rec["last"], _clean_rec(data, hid, now)["at"])
                    _set_level(data, hid, level(data, hid, at) + b["power"] * rounds, at)
            state(data)["cleanings"] += rounds
    for b in WORKERS:
        rec = mine.get(b["id"])
        if rec and not rec["until"] and shifts_done(rec, now) >= BATTERY and not rec["told"]:
            rec["told"] = True
            voices.append(voice(b["id"], "wait"))
            out.append(f"{b['name']} has an empty battery and {money(BATTERY * b['pay'])} for you. "
                       "Collect the pay on the AI Work tab to send it out again.")
    for b in WORKERS + CLEANERS:
        rec = mine.get(b["id"])
        if rec and rec["until"] and rec["until"] <= now:
            brought = ""
            if not is_cleaner(b["id"]):
                n, pay = _bank_pay(data, b["id"], now)
                brought = "" if rec.get("job") else f" It worked {_shifts(n)} and brought you {money(pay)}."
            del mine[b["id"]]
            voices.append(voice(b["id"], "bye"))
            out.append(f"Your day with {b['name']} is over.{brought} Hire it again any time.")
    for hid, name in homes:
        c = _clean_rec(data, hid, now)
        if level(data, hid, now) < MESSY and not c["told"]:
            c["told"] = True
            out.append(f"{name} is very messy. A cleaner bot can clean it: see the AI Work tab.")
    return out


# ---- words for the lists --------------------------------------------------------------------------------
def _time_left(rec, now):
    m = max(1, int((rec["until"] - now) // 60))
    return f"{m // 60} hours left" if m >= 120 else f"{m} minutes left"


def line(data, b, homes, now=None):
    now = now or time.time()
    rec, names = have(data, b["id"]), dict(homes)
    if not rec:
        does = f"Earns {money(b['pay'])} a shift. " if not is_cleaner(b["id"]) else ""
        return f"{b['name']}. {b['desc']} {does}Hire for {money(b['hire'])} a day, or buy for {money(b['price'])}."
    whose = "Yours" if rec["own"] else f"Hired, {_time_left(rec, now)}"
    if is_cleaner(b["id"]):
        where = "all of your homes" if b.get("everywhere") else names.get(rec.get("home"), "no home")
        return f"{b['name']}. {whose}. Looks after {where}."
    if rec.get("job"):
        return f"{b['name']}. {whose}. Doing missions for you, {things(rec['job']['done'])} done."
    n = shifts_done(rec, now)
    if n >= BATTERY:
        return f"{b['name']}. {whose}. Battery empty, {money(n * b['pay'])} ready to collect."
    return f"{b['name']}. {whose}. At work, {_shifts(n)} done, {money(n * b['pay'])} ready to collect."


def home_text(data, hid, name, now=None):
    who = [short(b) for b in cleaners_of(data, hid)]
    return (f"{name} is {level_words(level(data, hid, now))}. "
            + (f"{' and '.join(who)} look{'s' if len(who) == 1 else ''} after it." if who else "No cleaner bot looks after it."))


CLEANER_INFO = ("Cleaner bots keep your apartment and houses clean. Homes slowly get dusty. Hire a bot for a day or buy it, and "
                "choose which home it looks after.")


def summary(data, homes, now=None):
    now = now or time.time()
    st = state(data)
    ready = sum(waiting_pay(data, b["id"], now) for b in WORKERS)
    head = ("Worker bots earn money for you, also while the game is closed. A shift takes 15 minutes, and after "
            f"{BATTERY} shifts the bot waits until you collect the pay. ")
    head += f"Pay ready to collect: {money(ready)}. Earned by your bots so far: {money(st['earned'])}."
    return " ".join([head] + [home_text(data, h, n, now) for h, n in homes])
