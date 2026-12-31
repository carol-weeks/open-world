#!/usr/bin/env python3
"""2.42.0: worker bots that do your daily missions, daily achievements, or the mission you started.
A bot on this job does one thing from your list every five minutes, also while the game is closed. It counts just as if
you did it, so you get the rewards. While it does this it earns no shift pay. There are two things only you can do:
make a friend, and collect your Daily Streak. The phone and Windows game has the same rules (www/ai_missions.js).
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import time

import bots
import goals_story as gs

STEP = 300                  # one thing takes a bot five real minutes
MOST = 12                   # the most one bot does while you are away
ONLY_YOU = ["friend", "streak"]
JOBS = [("both", "Daily missions and daily achievements"), ("missions", "Daily missions"),
        ("ach", "Daily achievements"), ("mission", "The mission I started")]
JOB_WORDS = {"both": "your daily missions and daily achievements", "missions": "your daily missions",
             "ach": "your daily achievements", "mission": "the mission you started"}


# ---- what to do next ------------------------------------------------------------------------------------
def _goal_event(g):
    dl = g["daily"]
    for i, idx in enumerate(dl["picks"]):
        if not dl["done"][i] and gs.DAILY_POOL[idx][0] not in ONLY_YOU:
            return gs.DAILY_POOL[idx][0]
    return None


def _doable(g, ev):
    """The thing a bot does to get one more of ev, or None if only you can."""
    if ev == "daily_goal":
        return _goal_event(g)
    if ev == "daily_mission":
        return _mission_event(g)
    return None if ev in ONLY_YOU else ev


def _part_event(g, parts, base):
    for ev, n in parts:
        if g["counts"].get(ev, 0) - base.get(ev, 0) < n:
            do = _doable(g, ev)
            if do:
                return do
    return None


def _mission_event(g):
    dm = g["dmissions"]
    for i, idx in enumerate(dm["picks"]):
        if not dm["done"][i]:
            do = _part_event(g, gs.DAILY_MISSION_POOL[idx]["parts"], dm["base"])
            if do:
                return do
    return None


def _ach_event(g):
    da = g["dach"]
    for i, idx in enumerate(da["picks"]):
        if da["done"][i]:
            continue
        a = gs.DAILY_ACH_POOL[idx]
        if a[3] == "variety":
            do = next((e for e in gs.VARIETY_EVENTS if e not in ONLY_YOU
                       and g["counts"].get(e, 0) - da["base"].get(e, 0) <= 0), None)
        else:
            do = _doable(g, a[4])
        if do:
            return do
    return None


def next_thing(d, what, day=None):
    """What a bot does next for this job, or None when there is nothing left that a bot can do."""
    g = gs.roll_day(d, day)
    if what == "mission":
        cur = g["mission"]
        return _part_event(g, gs.MISSION_BY_ID[cur["id"]]["parts"], cur["base"]) if cur else None
    return (_mission_event(g) if what in ("both", "missions") else None) or (_ach_event(g) if what in ("both", "ach") else None)


def all_done(d, what, day=None):
    g = gs.roll_day(d, day)
    if what == "mission":
        return not g["mission"]
    return ((what == "ach" or all(g["dmissions"]["done"])) and (what == "missions" or all(g["dach"]["done"])))


def _why_none(d, what, day):
    if what == "mission" and not gs.ensure(d)["mission"]:
        return "You have no mission running. Start one on the Goals, Missions and Story tab first."
    if all_done(d, what, day):
        return "Everything on that list is done for today. New ones come at midnight."
    return "A bot can do nothing more on that list today. Only you can make friends and collect your Daily Streak."


# ---- sending a bot, and calling it back -------------------------------------------------------------------
def _to_work(rec, now):
    rec.pop("job", None)
    rec["sent"], rec["told"] = now, False


def send(d, bid, what, now=None, day=None):
    now = now or time.time()
    b, rec = bots.find(bid), bots.have(d, bid)
    if not b or bots.is_cleaner(bid) or what not in JOB_WORDS:
        return False, "Choose a worker bot and what it should do."
    if not rec:
        return False, f"{b['name']} does not work for you yet. Hire or buy it first, under Worker Bots."
    if rec.get("job") and rec["job"]["what"] == what:
        return False, f"{b['name']} is already doing {JOB_WORDS[what]}."
    if next_thing(d, what, day) is None:
        return False, _why_none(d, what, day)
    paid = ""
    if bots.shifts_done(rec, now):
        n, pay = bots._bank_pay(d, bid, now)
        paid = f" It first brings you {bots.money(pay)} for {bots._shifts(n)}."
    rec["job"] = {"what": what, "last": now, "done": 0}
    return True, (f"{b['name']} now does {JOB_WORDS[what]}: one thing every {STEP // 60} minutes, also while the game is "
                  f"closed. You get the rewards. It earns no shift pay until it is finished.{paid}")


def call_back(d, bid, now=None):
    b, rec = bots.find(bid), bots.have(d, bid)
    if not rec or not rec.get("job"):
        return False, f"{b['name']} is not doing missions." if b else "Choose a worker bot first."
    _to_work(rec, now or time.time())
    return True, f"{b['name']} stops doing missions and goes back to its own work for pay."


# ---- once a minute, and when the game starts --------------------------------------------------------------
def update(d, now=None, day=None, voices=None):
    """Bots do things from your lists. Returns (sentences, rewards): rewards are (message, sound) from goals_story."""
    now = now or time.time()
    voices = [] if voices is None else voices
    out, rewards = [], []
    for b in bots.WORKERS:
        rec = bots.have(d, b["id"])
        job = rec.get("job") if rec else None
        if not job:
            continue
        end = min(now, rec["until"]) if rec["until"] else now
        n = int(max(0, end - job["last"]) // STEP)
        job["last"] += n * STEP
        did = {}
        for _ in range(min(n, MOST)):
            ev = next_thing(d, job["what"], day)
            if ev is None:
                break
            did[ev] = did.get(ev, 0) + 1
            job["done"] += 1
            rewards += gs.record(d, ev, 1, day)
        if did:
            out.append(f"{b['name']} did this for you: " + ", ".join(gs.count_words(ev, k) for ev, k in did.items()) + ".")
    for b in bots.WORKERS:                          # after all of them, because bots can share a list
        rec = bots.have(d, b["id"])
        job = rec.get("job") if rec else None
        if job and next_thing(d, job["what"], day) is None:
            done = all_done(d, job["what"], day)
            out.append(f"{b['name']} has finished {JOB_WORDS[job['what']]}, and goes back to its own work for pay." if done else
                       f"{b['name']} has done all it can of {JOB_WORDS[job['what']]} today, and goes back to its own work for "
                       "pay. Only you can make friends and collect your Daily Streak.")
            voices.append(bots.voice(b["id"], "work"))
            _to_work(rec, now)
    return out, rewards


# ---- words ------------------------------------------------------------------------------------------------
def line(d, b, now=None):
    now = now or time.time()
    rec = bots.have(d, b["id"])
    if not rec:
        return f"{b['name']}. Not working for you yet. Hire or buy it under Worker Bots."
    job = rec.get("job")
    if not job:
        return f"{b['name']}. Free to do missions. Now at its own work for pay."
    left = max(1, int((job["last"] + STEP - now + 59) // 60))
    return (f"{b['name']}. Doing {JOB_WORDS[job['what']]}. {bots.things(job['done'])} done. "
            f"Next one in {left} minute{'' if left == 1 else 's'}.")


def summary(d, day=None):
    g = gs.roll_day(d, day)
    busy = sum(1 for b in bots.WORKERS if (bots.have(d, b["id"]) or {}).get("job"))
    return (f"Send a worker bot to do your daily missions and achievements. It does one thing every {STEP // 60} minutes, "
            "also while the game is closed, and it counts just as if you did it. "
            f"Daily missions: {sum(g['dmissions']['done'])} of {gs.DAILY_MISSION_COUNT} done. "
            f"Daily achievements: {sum(g['dach']['done'])} of {gs.DAILY_ACH_COUNT} earned. "
            f"Bots doing missions now: {busy}.")
