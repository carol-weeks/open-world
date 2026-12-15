# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.18.0: the Work Day tab (clock in and out), the Children tab, and the list of every player.

Plain functions with no GTK, so they can be tested without a window.
"""
import datetime


# ---------------------------------------------------------------------------
# Work Day: start and end your shift
# ---------------------------------------------------------------------------
def ensure_workday(d):
    w = d.setdefault("workday", {})
    w.setdefault("on_shift", False)
    w.setdefault("start", "")
    w.setdefault("where", "")
    w.setdefault("day", "")
    w.setdefault("shifts_today", 0)
    w.setdefault("minutes_today", 0)
    w.setdefault("total_shifts", 0)
    w.setdefault("log", [])
    return w


def _roll_day(w, today):
    if w["day"] != today:
        w["day"] = today
        w["shifts_today"] = 0
        w["minutes_today"] = 0


def start_shift(d, onsite, at_home_remote, now=None):
    """Clock in. onsite: inside at work today. at_home_remote: inside at home with a work-from-home job.
    Returns (ok, message)."""
    w = ensure_workday(d)
    now = now or datetime.datetime.now()
    _roll_day(w, now.date().isoformat())
    emp = d.get("employment", {})
    if not emp.get("hired"):
        return False, "You do not have a job yet. Get hired on the Jobs tab (Alt+J) first."
    if w["on_shift"]:
        return False, f"You are already on shift since {_clock(w['start'])}. Press End shift when you are done."
    if onsite:
        where = "work"
        msg = (f"You tap your badge on the time clock at {emp.get('employer', 'work')}. Beep! "
               f"You are clocked in at {now.strftime('%I:%M %p').lstrip('0')}. Your shift as {emp.get('role_title', 'a worker')} begins.")
    elif at_home_remote:
        where = "home"
        msg = (f"You sign in to work from home at {now.strftime('%I:%M %p').lstrip('0')}. "
               f"Your shift as {emp.get('role_title', 'a worker')} begins.")
    else:
        return False, ("You are not at work. Press Drive to work first. It walks you out, drives you there "
                       "and walks you inside.")
    w["on_shift"] = True
    w["start"] = now.isoformat(timespec="seconds")
    w["where"] = where
    return True, msg


def end_shift(d, now=None):
    """Clock out. Returns (ok, message, minutes worked). The pay itself is handled by the game."""
    w = ensure_workday(d)
    now = now or datetime.datetime.now()
    if not w["on_shift"]:
        return False, "You are not on shift. Press Start shift first.", 0
    try:
        began = datetime.datetime.fromisoformat(w["start"])
        minutes = max(0, int((now - began).total_seconds() // 60))
    except ValueError:
        minutes = 0
    _roll_day(w, now.date().isoformat())
    w["on_shift"] = False
    w["shifts_today"] += 1
    w["minutes_today"] += minutes
    w["total_shifts"] += 1
    w["log"].insert(0, f"{now.date().isoformat()}: shift from {_clock(w['start'])} to "
                       f"{now.strftime('%I:%M %p').lstrip('0')} ({_length(minutes)})")
    del w["log"][20:]
    msg = f"You clock out at {now.strftime('%I:%M %p').lstrip('0')} after {_length(minutes)}. Good work today!"
    return True, msg, minutes


def workday_status(d, place_text, now=None):
    w = ensure_workday(d)
    now = now or datetime.datetime.now()
    _roll_day(w, now.date().isoformat())
    emp = d.get("employment", {})
    if not emp.get("hired"):
        job = "You do not have a job yet. Get hired on the Jobs tab (Alt+J)."
    else:
        job = f"Your job: {emp.get('role_title')} at {emp.get('employer')}."
    shift = (f"On shift since {_clock(w['start'])}." if w["on_shift"] else "Not on shift.")
    today = f"Shifts today: {w['shifts_today']}, {_length(w['minutes_today'])} worked."
    return f"{job} {place_text} {shift} {today}"


def _clock(iso):
    try:
        return datetime.datetime.fromisoformat(iso).strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return "earlier"


def _length(minutes):
    h, m = divmod(int(minutes), 60)
    if h and m:
        return f"{h} hour{'s' if h != 1 else ''} and {m} minute{'s' if m != 1 else ''}"
    if h:
        return f"{h} hour{'s' if h != 1 else ''}"
    return f"{m} minute{'s' if m != 1 else ''}"


# ---------------------------------------------------------------------------
# Children tab
# ---------------------------------------------------------------------------
# (id, button label, tooltip, which ages, care points, sounds as (name, delay ms), message)
CHILD_CARE = [
    ("feed", "Feed", "Give your child a meal or a bottle", "all", 6,
     [("child_feed", 0)], "{name} eats every bite. Yum!"),
    ("bath", "Bath time", "Give your child a warm bath", "all", 6,
     [("child_bath", 0)], "Splash, splash! {name} is clean and smells nice."),
    ("read", "Read a story", "Read a bedtime story together", "all", 5,
     [("page_turn", 0)], "You read a story to {name}, who asks for one more page."),
    ("play", "Play together", "Play with toys", "all", 6,
     [("toy_squeak", 0), ("child_giggle", 1200)], "You play with {name}. Lots of giggles!"),
    ("park", "Go to the playground", "Push the swings at the park", "toddler", 7,
     [("playground_swing", 0), ("child_laugh", 2500)], "You push {name} on the swing. Higher, higher!"),
    ("school", "Pack the school bag", "Get the backpack ready for school", "school", 5,
     [("backpack_zip", 0)], "You pack {name}'s lunch, homework and a note that says I love you."),
    ("homework", "Help with homework", "Sit down and help with homework", "school", 6,
     [("class_writing", 0)], "You help {name} with homework. Every answer is right!"),
    ("lullaby", "Sing a lullaby", "Rock your child to sleep with the music box", "all", 5,
     [("music_box", 0)], "The music box plays softly. {name} falls fast asleep."),
]


def child_kind(stage):
    """Which care choices fit: babies and toddlers, or school-age children and teens."""
    s = stage.lower()
    if s in ("newborn",):
        return "baby"
    if s in ("toddler", "preschooler"):
        return "toddler"
    return "school"


def care_fits(action_ages, kind):
    if action_ages == "all":
        return True
    if action_ages == "toddler":
        return kind in ("toddler", "school")
    if action_ages == "school":
        return kind == "school"
    return True


def care_for_child(kid, action_id, stage, today):
    """Do one care action for one child. Returns (ok, message, sounds)."""
    act = next((a for a in CHILD_CARE if a[0] == action_id), None)
    if act is None:
        return False, "Unknown care choice.", []
    _aid, label, _tip, ages, points, sounds, msg = act
    kind = child_kind(stage)
    if not care_fits(ages, kind):
        need = "toddlers and older" if ages == "toddler" else "school-age children and teens"
        return False, f"{label.replace('_', '')} is for {need}. {kid['name']} is a {stage.lower()}.", []
    done = kid.setdefault("care_done", {})
    if done.get("day") != today:
        done.clear()
        done["day"] = today
        done["list"] = []
    first = action_id not in done["list"]
    if first:
        done["list"].append(action_id)
        kid["care"] = max(20, min(100, int(kid.get("care", 85)) + points))
    text = msg.format(name=kid["name"])
    if not first:
        text += f" You already did this today, but {kid['name']} loves it anyway."
    text += f" Care {kid['care']} of 100."
    return True, text, sounds


def child_summary(kid, stage, today):
    done = kid.get("care_done", {})
    did = done.get("list", []) if done.get("day") == today else []
    names = [a[1].replace("_", "").lower() for a in CHILD_CARE if a[0] in did]
    today_text = ("Today you: " + ", ".join(names) + ".") if names else "No care yet today."
    return f"{kid['name']}, {stage.lower()}, care {kid.get('care', 85)} of 100. {today_text}"


def show_children_tab(d):
    """The Children tab appears when you start your family: a baby on the way, or children."""
    return bool(d.get("children")) or bool(d.get("pregnancy", {}).get("active"))


# ---------------------------------------------------------------------------
# Friends: every player, online and offline
# ---------------------------------------------------------------------------
PLAYER_FILTERS = [("all", "All players, online and offline"), ("online", "Online players only"),
                  ("offline", "Offline players only")]


def seen_text(player, now_ts, online):
    if online:
        return "online now"
    seen = player.get("last_seen")
    if not seen:
        return "offline, not seen yet"
    mins = max(0, int((now_ts - float(seen)) // 60))
    if mins < 60:
        ago = f"{mins} minute{'s' if mins != 1 else ''} ago"
    elif mins < 60 * 48:
        h = mins // 60
        ago = f"{h} hour{'s' if h != 1 else ''} ago"
    else:
        days = mins // (60 * 24)
        ago = f"{days} days ago"
    return f"offline, last seen {ago}"


def all_players_rows(players, me, friends, spouse, online_fn, now_ts, which="all"):
    """Rows for the All players list: online players first, then offline, each sorted by name.
    Returns (rows, online count, offline count)."""
    rows_on, rows_off = [], []
    for p in players:
        on = online_fn(p)
        name = p["name"]
        rel = (" (you)" if name == me else " (your spouse)" if name == spouse else " (friend)" if name in friends else "")
        text = f"{name}{rel} - {seen_text(p, now_ts, on)} - in {p.get('city', 'Open World')}."
        (rows_on if on else rows_off).append((name.lower(), text))
    n_on, n_off = len(rows_on), len(rows_off)
    rows = []
    if which in ("all", "online"):
        rows += [t for _k, t in sorted(rows_on)]
    if which in ("all", "offline"):
        rows += [t for _k, t in sorted(rows_off)]
    return rows, n_on, n_off
