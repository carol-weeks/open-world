#!/usr/bin/env python3
"""2.40.0: visitors at your door. While you are at home, now and then someone knocks or rings the doorbell:
neighbors and people from town who offer food, jobs and services. Answer to hear them, then take the offer
or say no thanks. Nobody waits forever: a visitor goes away after a few minutes.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import random
import time

WAIT_SECONDS = 180          # a visitor waits this long at the door
GAP_SECONDS = 360           # at least this long between visitors
CHANCE = 0.35               # chance, once a minute at home, that someone comes

# kind: food, job, service. price: you pay; pay: you are paid. Effects: hunger, energy, mental (0 to 100 stats),
# groceries (meals in the fridge). house_only: not for apartments. pets: only when you have a pet.
VISITORS = [
    {"id": "pizza", "kind": "food", "who": "Tony from Maple Ridge Pizza", "sound": "door_bell",
     "line": "Hi there! Somebody cancelled a large pepperoni pizza, and it's still hot. Want it for twelve dollars?",
     "offer": "a hot large pepperoni pizza", "price": 12, "hunger": 35, "energy": 5,
     "yes": "Tony hands you the warm box. You eat a few slices right away. Delicious!"},
    {"id": "tacos", "kind": "food", "who": "Rosa from the taco truck", "sound": "door_knock",
     "line": "Hola! My taco truck is parked right outside. Three fresh tacos for nine dollars?",
     "offer": "three fresh tacos", "price": 9, "hunger": 25,
     "yes": "Rosa brings three tacos with lime and salsa. You eat them on the spot."},
    {"id": "cookies", "kind": "food", "who": "Mrs. Patel from down the hall", "sound": "door_knock",
     "line": "Hello, dear! I baked far too many chocolate chip cookies. Would you like some? They're free.",
     "offer": "a plate of free cookies", "price": 0, "hunger": 10, "mental": 6,
     "yes": "Mrs. Patel smiles and hands you a warm plate of cookies. What a kind neighbor!"},
    {"id": "groceries", "kind": "food", "who": "Sam from FreshCart grocery delivery", "sound": "door_bell",
     "line": "Good day! I have a box of groceries left over from my route, five meals' worth. Forty dollars?",
     "offer": "a box of groceries, five meals", "price": 40, "groceries": 5,
     "yes": "Sam carries the box in, and you put five meals' worth of groceries in your fridge."},
    {"id": "latte", "kind": "food", "who": "Ben, the barista from the corner cafe", "sound": "door_bell",
     "line": "Morning! I'm delivering lattes around the building. A fresh hot latte for five dollars?",
     "offer": "a fresh hot latte", "price": 5, "energy": 15,
     "yes": "Ben hands you a hot latte. The first sip wakes you right up."},
    {"id": "soup", "kind": "food", "who": "Grace from the church kitchen", "sound": "door_knock",
     "line": "Hi! Our church kitchen made extra chicken soup today. Would you like a bowl? No charge.",
     "offer": "a free bowl of chicken soup", "price": 0, "hunger": 20, "mental": 4,
     "yes": "Grace gives you a warm bowl of chicken soup. It tastes like home."},
    {"id": "movers", "kind": "job", "who": "Jordan from Sona Staffing", "sound": "door_knock",
     "line": "Hi! We're short one helper on a moving job down the street. One hour of carrying boxes pays one hundred eighty dollars. Interested?",
     "offer": "an hour's moving job for $180", "pay": 180, "energy": -12,
     "yes": "You carry boxes and a sofa for an hour with Jordan's crew. Hard work, but you earn $180."},
    {"id": "babysit", "kind": "job", "who": "Your neighbor Kim", "sound": "door_knock",
     "line": "Hi! I have a doctor's appointment. Could you watch my two kids for an hour? I'll pay you sixty dollars.",
     "offer": "an hour of babysitting for $60", "pay": 60, "energy": -5, "mental": 3,
     "yes": "You play games with Kim's kids and read them a story. Kim comes back and pays you $60."},
    {"id": "flyers", "kind": "job", "who": "Dana from Main Street Print Shop", "sound": "door_bell",
     "line": "Hello! I need someone to hand out flyers around the neighborhood this afternoon. Forty-five dollars?",
     "offer": "handing out flyers for $45", "pay": 45, "energy": -6,
     "yes": "You walk the neighborhood and hand out every flyer. Dana pays you $45."},
    {"id": "recruiter", "kind": "job", "who": "Alex, a recruiter from Open World Jobs", "sound": "door_bell",
     "line": "Hello! I'm hiring right now, no interview needed. I'd like to offer you a job. Want to hear it?",
     "offer": "a job, no interview needed", "hire": True,
     "yes": ""},
    {"id": "cleaner", "kind": "service", "who": "Maria from Sona Cleaning Services", "sound": "door_bell",
     "line": "Hi! I'm cleaning homes in your area today. A full clean of your home for sixty dollars?",
     "offer": "a full home cleaning for $60", "price": 60, "mental": 8,
     "yes": "Maria cleans every room until it sparkles. Your home smells fresh."},
    {"id": "handyman", "kind": "service", "who": "Frank the handyman", "sound": "door_knock",
     "line": "Afternoon! I fix squeaky doors, leaky taps and loose shelves. I'll go through your whole home for forty-five dollars.",
     "offer": "home repairs for $45", "price": 45, "mental": 4,
     "yes": "Frank tightens, oils and fixes things all around your home. No more squeaks!"},
    {"id": "lawn", "kind": "service", "who": "Leo from Green Thumb Lawn Care", "sound": "door_knock", "house_only": True,
     "line": "Hi! Your lawn could use a trim. I'll mow it and tidy the garden for thirty-five dollars.",
     "offer": "mowing and tidying your garden for $35", "price": 35, "mental": 4,
     "yes": "You hear the mower outside. Leo leaves your lawn neat and tidy."},
    {"id": "dogwalker", "kind": "service", "who": "Ivy the dog walker", "sound": "door_knock", "pets": True,
     "line": "Hi! I'm walking dogs in the neighborhood. A long walk for your pet for twenty dollars?",
     "offer": "a long walk for your pet for $20", "price": 20, "mental": 3, "pet_care": True,
     "yes": "Ivy takes your pet for a long walk. Your pet comes back happy and tired."},
    {"id": "massage", "kind": "service", "who": "Nina, a mobile massage therapist", "sound": "door_bell",
     "line": "Hello! I'm offering home massages today. A relaxing half hour for fifty dollars?",
     "offer": "a half-hour massage for $50", "price": 50, "energy": 10, "mental": 10,
     "yes": "Nina sets up her table, and you relax for half an hour. You feel wonderful."},
    {"id": "windows", "kind": "service", "who": "Omar from Crystal Clear Windows", "sound": "door_knock",
     "line": "Hi! I'm washing windows in your building today. All your windows for thirty dollars?",
     "offer": "washing all your windows for $30", "price": 30, "mental": 3,
     "yes": "Omar washes every window. The sunlight pours in."},
]
KIND_WORDS = {"food": "food", "job": "work", "service": "a service"}


def _clamp(v):
    return max(0, min(100, v))


def find(vid):
    return next((v for v in VISITORS if v["id"] == vid), None)


def state(data):
    return data.setdefault("home", {}).setdefault("visitors", {"current": None, "arrived": 0.0, "last": 0.0,
                                                                "answered": False, "seen": 0, "taken": 0})


def current(data, now=None):
    """The visitor at your door now (a VISITORS entry), or None. Someone who waited too long has gone."""
    now = now or time.time()
    st = state(data)
    if st.get("current") and now - st.get("arrived", 0) > WAIT_SECONDS:
        st["current"] = None
    return find(st["current"]) if st.get("current") else None


def choices(data, is_house, has_pets):
    return [v for v in VISITORS
            if (is_house or not v.get("house_only")) and (has_pets or not v.get("pets"))
            and not (v.get("hire") and data.get("employment", {}).get("hired"))]


def maybe_arrive(data, at_home, is_house=False, has_pets=False, now=None, rng=random):
    """Called once a minute. Returns the visitor who just came to the door, or None."""
    now = now or time.time()
    st = state(data)
    if not at_home or current(data, now) or now - st.get("last", 0) < GAP_SECONDS:
        return None
    if data.get("settings", {}).get("door_visitors") is False or rng.random() >= CHANCE:
        return None
    pool = choices(data, is_house, has_pets)
    if not pool:
        return None
    v = rng.choice(pool)
    st.update({"current": v["id"], "arrived": now, "last": now, "answered": False})
    st["seen"] = st.get("seen", 0) + 1
    return v


def come_now(data, vid, now=None):
    """Bring a particular visitor to the door (for tests)."""
    now = now or time.time()
    state(data).update({"current": vid, "arrived": now, "last": now, "answered": False})
    return find(vid)


def arrival_words(v):
    how = "rings the doorbell" if v["sound"] == "door_bell" else "knocks on your door"
    return f"Someone {how}! It's {v['who']}, offering {KIND_WORDS[v['kind']]}. Answer the door on the Home tab."


def answer(data, now=None):
    """Open the door: the visitor says what they offer."""
    v = current(data, now)
    if not v:
        return None, "Nobody is at the door."
    state(data)["answered"] = True
    return v, f"You open the door. {v['who']} says: \"{v['line']}\""


def accept(data, hire=None, now=None):
    """Take the offer. hire(data) is called for a job offer and returns (ok, message).
    Returns (ok, message)."""
    v = current(data, now)
    if not v:
        return False, "Nobody is at the door anymore."
    st = state(data)
    if v.get("hire"):
        if data.get("employment", {}).get("hired"):
            st["current"] = None
            return False, f"{v['who']} sees you already have a job. \"Good for you! Have a nice day.\""
        ok, msg = hire(data) if hire else (False, "There is no job to offer right now.")
        if ok:
            st["current"] = None
            st["taken"] = st.get("taken", 0) + 1
        return ok, msg
    price = v.get("price", 0)
    if price and data.get("money", 0) < price:
        return False, f"That costs ${price}, and you have ${data.get('money', 0):,.0f} in cash. {v['who']} says: \"Maybe next time!\""
    if price:
        data["money"] = round(data["money"] - price, 2)
    if v.get("pay"):
        data["money"] = round(data.get("money", 0) + v["pay"], 2)
    life = data.setdefault("life", {})
    for k in ("energy", "mental"):
        if v.get(k):
            life[k] = _clamp(life.get(k, 75) + v[k])
    if v.get("hunger"):
        daily = data.setdefault("daily", {})
        daily["hunger"] = _clamp(daily.get("hunger", 70) + v["hunger"])
    if v.get("groceries"):
        inv = data.setdefault("inventory", {})
        inv["groceries"] = inv.get("groceries", 0) + v["groceries"]
    if v.get("pet_care"):
        for p in data.get("pets", []):
            if isinstance(p, dict):
                p["health"] = min(100, p.get("health", 80) + 10)
    st["current"] = None
    st["taken"] = st.get("taken", 0) + 1
    cost = f" You paid ${price}." if price else (" It was free." if not v.get("pay") else "")
    return True, v["yes"] + cost


def decline(data, now=None):
    v = current(data, now)
    if not v:
        return "Nobody is at the door."
    state(data)["current"] = None
    return f"You say no thanks. {v['who']} says: \"No problem. Have a nice day!\" and leaves."
