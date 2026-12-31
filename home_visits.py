"""Open World 2.33.0: more rooms in every home, the front door, and friends who come to visit.

- Every home has the hallway, living room, desk corner and kitchen as before, plus bedrooms and bathrooms
  (more in bigger homes) and a few special rooms in the grandest ones. Each room has its own sound and
  things to do.
- Food delivery comes to the front door: the doorbell rings, and when you answer the door you are told
  your order was successful and you get your food. While it is on the way you hear each step.
- Invite a friend over, and hear each step until they knock. Answer the door, then hang out together.
  Now and then a friend also drops by on their own.

The rules here are plain data, so the phone game (www/visits.js, data in www/goals_data.js) matches.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. Licensed under the GNU AGPL version 3 or later.
"""
import random

# ---------------------------------------------------------------------------
# Rooms. The first four keep their old numbers, so old saves and the kitchen (room 3) still work.
# ---------------------------------------------------------------------------
BASE_ROOMS = [
    {"name": "Front Door Hallway", "kind": "hall", "sound": "room_hall"},
    {"name": "Living Room", "kind": "living", "sound": "room_living"},
    {"name": "Desk Corner", "kind": "desk", "sound": "room_desk"},
    {"name": "Full-Size Kitchen (Coffee Pot & Fridge)", "kind": "kitchen", "sound": "room_kitchen"},
]
# home id: (bedrooms, bathrooms, special rooms)
HOME_LAYOUT = {
    "apt": (1, 1, []), "house1": (2, 1, []), "house2": (3, 2, []), "loft": (1, 1, []), "cabin": (2, 1, []),
    "boat": (1, 1, []), "log": (3, 2, []), "ranch": (3, 2, []), "farm": (4, 2, ["dining"]),
    "homestead": (4, 3, ["dining"]), "villa": (4, 3, ["dining"]), "penthouse": (3, 3, ["dining", "theater"]),
    "chalet": (4, 3, ["dining"]), "beach": (4, 3, ["dining"]),
    "mansion": (6, 5, ["dining", "theater", "game"]),
}
DEFAULT_LAYOUT = (2, 1, [])        # homes you build yourself
SPECIAL_ROOMS = {
    "dining": {"name": "Dining Room", "kind": "dining", "sound": "room_kitchen_2"},
    "theater": {"name": "Home Theater", "kind": "theater", "sound": "room_living_2"},
    "game": {"name": "Game Room", "kind": "game", "sound": "mall_arcade"},
}
BEDROOM_SOUND = "room_living_3"
BATHROOM_SOUND = "room_desk_2"

# Things to do in each kind of room: (id, button words, what happens, sound, energy, health, mental)
ROOM_ACTIONS = {
    "bedroom": [
        ("nap", "Take a nap", "You lie down, pull up the blanket and nap for a while. You wake up rested.", "couch_sit", 25, 2, 5),
        ("bed", "Make the bed", "You straighten the sheets, fluff the pillows and smooth the blanket. Neat.", "hangers", -2, 0, 3),
        ("dress", "Get dressed", "You open the closet and pick out a fresh outfit.", "get_dressed", 0, 0, 3),
    ],
    "bathroom": [
        ("shower", "Take a shower", "You turn on the hot water and take a long shower. You feel clean and fresh.", "shower", 5, 3, 5),
        ("toilet", "Use the toilet", "You use the toilet, flush, and wash your hands.", "toilet_flush", 0, 1, 1),
        ("teeth", "Brush your teeth", "You brush your teeth for two whole minutes. Minty fresh.", "sink_faucet", 0, 2, 1),
    ],
    "dining": [
        ("table", "Set the table", "You set out plates, forks and glasses. The dining room looks ready for a feast.", "silverware", -1, 0, 3),
    ],
    "theater": [
        ("movie", "Watch a movie on the big screen", "The lights dim, the big screen glows and the surround sound rumbles. Great movie.", "tv_on", 3, 0, 8),
    ],
    "game": [
        ("pool", "Play a game of pool", "You rack the balls and break. Two stripes drop in. Nice shot.", "arcade_hit", -2, 0, 6),
    ],
}


def _bed_names(n):
    names = ["Master Bedroom"]
    for i in range(2, n + 1):
        names.append("Guest Bedroom" if i == n and n >= 3 else f"Bedroom {i}")
    return names[:n]


def _bath_names(n):
    if n == 1:
        return ["Bathroom"]
    names = ["Main Bathroom", "Master Bathroom"]
    for i in range(3, n + 1):
        names.append(f"Bathroom {i}")
    return names[:n]


def rooms_for(home_id):
    """Every room of a home, in walking order."""
    beds, baths, special = HOME_LAYOUT.get(home_id, DEFAULT_LAYOUT)
    rooms = [dict(r) for r in BASE_ROOMS]
    rooms += [{"name": n, "kind": "bedroom", "sound": BEDROOM_SOUND} for n in _bed_names(beds)]
    rooms += [{"name": n, "kind": "bathroom", "sound": BATHROOM_SOUND} for n in _bath_names(baths)]
    rooms += [dict(SPECIAL_ROOMS[s]) for s in special]
    return rooms


def layout_words(home_id):
    beds, baths, special = HOME_LAYOUT.get(home_id, DEFAULT_LAYOUT)
    extra = "".join(f", a {SPECIAL_ROOMS[s]['name'].lower()}" for s in special)
    return (f"{beds} bedroom{'s' if beds != 1 else ''}, {baths} bathroom{'s' if baths != 1 else ''}{extra}, "
            "a living room, a desk corner and a full-size kitchen")


def room_action(d, room, action_id):
    """Do something in a room. Returns (ok, message, sound)."""
    for aid, _label, text, sound, energy, health, mental in ROOM_ACTIONS.get(room["kind"], []):
        if aid == action_id:
            life = d.setdefault("life", {})
            for k, v in (("energy", energy), ("health", health), ("mental", mental)):
                life[k] = max(0, min(100, life.get(k, 50) + v))
            g = guest(d)
            if g:
                text += f" {g['name']} waits for you in the living room."
            return True, text, sound
    return False, "There is nothing like that to do in this room.", None


# ---------------------------------------------------------------------------
# The front door and visitors
# ---------------------------------------------------------------------------
def ensure(d):
    v = d.setdefault("visits", {})
    v.setdefault("door", [])           # who is waiting at the door, first first
    v.setdefault("guest", None)        # {"name"} while a friend is over
    v.setdefault("hosted", 0)
    v.setdefault("answered", 0)
    v.setdefault("coming", None)       # the name of a friend on the way
    return v


def guest(d):
    return ensure(d)["guest"]


def at_door(d):
    return ensure(d)["door"]


DRIVERS = ["Marcus", "Jenny", "Luis", "Keisha", "Dmitri", "Hannah", "Andre", "Mei", "Tyler", "Fatima"]


def food_steps(order, ai=False, driver=None):
    """What you are told while food is on the way, one line at a time, before the doorbell."""
    item, place = order["item"].lower(), order["place"]
    if ai:
        courier = {"drone": "drone", "heli": "helicopter"}.get(order.get("courier"), "robot car")
        return [f"Sona AI sent your order to {place}. The restaurant accepted it.",
                f"The kitchen at {place} is cooking your {item}.",
                f"Your food is packed and loaded into the delivery {courier}. It is on the way.",
                f"The {courier} is almost at your place, about one minute away."]
    driver = driver or DRIVERS[0]
    return [f"{place} accepted your order. Thank you!",
            f"The kitchen is cooking your {item}.",
            f"Your driver, {driver}, picked up your food and is on the way.",
            f"{driver} is almost there, about one minute away."]


def food_arrives(d, order, home, ai=False):
    """The food reaches you. home: True when you are at home. Returns (message, sound, eaten now)."""
    v = ensure(d)
    who = {"drone": "the delivery drone", "heli": "the AI helicopter"}.get(order.get("courier"), "the robot car") if ai else \
        f"your driver, {order.get('driver', 'the driver')},"
    if home:
        v["door"].append({"kind": "food", "order": order, "ai": ai})
        sound = "door_bell"
        if ai and order.get("courier") == "drone":
            return (f"Ding dong! The delivery drone is hovering at your front door with your {order['item'].lower()}. "
                    "Answer the door to get your food: Ctrl+R on the computer, or Answer the door on the Rooms screen."), sound, False
        return (f"Ding dong! The doorbell rings. {who[0].upper() + who[1:]} is at your front door with your "
                f"{order['item'].lower()} from {order['place']}. Answer the door to get your food: Ctrl+R on the computer, "
                "or Answer the door on the Rooms screen."), sound, False
    eat(d, order)
    v["answered"] += 1
    return (f"Your phone buzzes: {who.rstrip(',')} found you. You take the bag. Your order was successful! "
            f"Your {order['item'].lower()} from {order['place']} is here, and you eat it while it is hot."), "notification", True


def eat(d, order):
    daily = d.get("daily")
    if isinstance(daily, dict) and "hunger" in daily:
        daily["hunger"] = min(100, daily["hunger"] + order.get("hunger", 0))


def answer_door(d, home):
    """Open the front door. Returns (ok, message, sounds, what) where what is 'food', 'friend' or None."""
    v = ensure(d)
    if not v["door"]:
        return False, "Nobody is at the door right now.", [], None
    if not home:
        return False, "You are not at home. Go home to answer your front door.", [], None
    who = v["door"].pop(0)
    v["answered"] += 1
    if who["kind"] == "food":
        o = who["order"]
        eat(d, o)
        if who.get("ai"):
            hand = ("The drone lowers a warm bag into your hands on its cable, then hums away."
                    if o.get("courier") == "drone" else
                    "The AI helicopter waits on the street, and its robot arm holds out a warm bag."
                    if o.get("courier") == "heli" else
                    "The robot car beeps, its food locker pops open, and you lift out a warm bag.")
        else:
            hand = f"Order for you? asks {o.get('driver', 'the driver')}, and hands you a warm bag. You say thank you."
        msg = (f"You open the front door. {hand} Your order was successful! Your {o['item'].lower()} from {o['place']} "
               "is here. You eat it while it is hot.")
        return True, msg, ["door_open", "eat_meal"], "food"
    name = who["name"]
    if v["guest"]:
        return True, (f"You open the door. {name} came by, but sees you already have {v['guest']['name']} over. "
                      f"{name} says: I will come back another time! and waves goodbye."), ["door_open", "door_close"], None
    v["guest"] = {"name": name}
    v["hosted"] += 1
    greet = random.choice([f"{name} gives you a big hug.", f"{name} grins and says: Nice place!",
                           f"{name} holds up a bag of snacks and says: I brought chips!"])
    return True, (f"You open the front door. {name} is standing on the porch. {greet} You invite {name} in, and "
                  "you both sit down in the living room. Choose what to do together on the Rooms screen."), \
        ["door_open", "footstep", "door_close"], "friend"


def invite_steps(name):
    return [f"You text {name}: Want to come over to my place?",
            f"{name} texts back: Sure! On my way. See you soon.",
            f"{name} is driving over. About two minutes away.",
            f"A car pulls into your driveway. {name} gets out and walks up to your front door."]


def can_invite(d, name, home):
    v = ensure(d)
    if not home:
        return False, "Go home first. Friends visit you at your home."
    if name not in d.get("friends", []):
        return False, "Choose one of your friends first. Make friends on the Friends tab."
    if v["guest"]:
        return False, f"{v['guest']['name']} is already over. Say goodbye first."
    if v["coming"]:
        return False, f"{v['coming']} is already on the way."
    if any(w["kind"] == "friend" for w in v["door"]):
        return False, "Someone is already at your door. Answer it first."
    return True, ""


def friend_knocks(d, name, surprise=False):
    """A friend reaches your door. Returns (message, sound)."""
    v = ensure(d)
    v["coming"] = None
    v["door"].append({"kind": "friend", "name": name})
    if surprise:
        return (f"Knock knock! {name} dropped by to say hi and is knocking at your front door. "
                "Answer the door: Ctrl+R on the computer, or Answer the door on the Rooms screen."), "door_knock"
    return (f"Knock knock! {name} is at your front door. Answer the door: Ctrl+R on the computer, "
            "or Answer the door on the Rooms screen."), "door_knock"


SURPRISE_CHANCE = 0.06       # each minute you are at home with friends and nobody over


def maybe_surprise(d, home, rng=random):
    v = ensure(d)
    friends = d.get("friends", [])
    if not home or not friends or v["guest"] or v["coming"] or v["door"]:
        return None
    if rng.random() >= SURPRISE_CHANCE:
        return None
    return rng.choice(friends)


# Things to do while a friend is over: (id, words, what happens with {name}, sound, mental)
GUEST_ACTIVITIES = [
    ("chat", "Chat on the couch", ["{name} tells you a funny story about their day, and you both laugh until it hurts.",
                                   "You and {name} catch up about work, family and everything else.",
                                   "{name} asks how you are doing, and you have a long, good talk."], "couch_sit", 6),
    ("tv", "Watch TV together", ["You and {name} watch a game show and shout out the answers.",
                                 "You and {name} binge two episodes of a mystery show. {name} guessed the twist."], "tv_on", 5),
    ("snack", "Share a snack from the fridge", ["You open the fridge and share a snack with {name}. Yum."], "fridge_open", 4),
    ("game", "Play a board game", ["You and {name} play a board game. {name} wins, and wants a rematch.",
                                   "You and {name} play cards. You win three hands in a row."], "class_book", 6),
    ("music", "Listen to music", ["You put on some music, and {name} sings along, badly but happily."], "music_box", 5),
    ("tour", "Give a tour of your home", [], "indoor_step", 3),
]


def guest_activity(d, act_id, home, rooms):
    """Do something with the friend who is over. Returns (ok, message, sound)."""
    g = guest(d)
    if not g:
        return False, "Nobody is visiting right now. Invite a friend over first.", None
    if not home:
        return False, f"{g['name']} is waiting at your home. Go home first.", None
    for aid, _w, texts, sound, mental in GUEST_ACTIVITIES:
        if aid != act_id:
            continue
        name = g["name"]
        if aid == "tour":
            names = [r["name"].split(" (")[0].lower() for r in rooms]
            text = (f"You show {name} around: the " + ", the ".join(names[:-1]) + f" and the {names[-1]}. "
                    f"{name} says: Wow, {len(rooms)} rooms! I love it.")
        elif aid == "snack":
            inv = d.setdefault("inventory", {})
            if inv.get("groceries", 0) <= 0:
                return False, "Your fridge is empty. Order food delivery for both of you instead.", None
            inv["groceries"] -= 1
            eat(d, {"hunger": 15})
            text = random.choice(texts).format(name=name)
        else:
            text = random.choice(texts).format(name=name)
        life = d.setdefault("life", {})
        life["mental"] = max(0, min(100, life.get("mental", 50) + mental))
        return True, text, sound
    return False, "Choose something to do together.", None


def say_goodbye(d):
    v = ensure(d)
    g = v["guest"]
    if not g:
        return False, "Nobody is visiting right now."
    v["guest"] = None
    return True, (f"You walk {g['name']} to the front door. {g['name']} says: Thanks for having me! "
                  "They wave from the driveway and drive away.")


def door_status(d):
    v = ensure(d)
    parts = []
    if v["door"]:
        first = v["door"][0]
        parts.append("At your front door: " + ("a food delivery" if first["kind"] == "food" else first["name"])
                     + (f", and {len(v['door']) - 1} more" if len(v["door"]) > 1 else "") + ".")
    else:
        parts.append("Nobody is at your front door.")
    if v["coming"]:
        parts.append(f"{v['coming']} is on the way over.")
    if v["guest"]:
        parts.append(f"{v['guest']['name']} is visiting you.")
    return " ".join(parts)
