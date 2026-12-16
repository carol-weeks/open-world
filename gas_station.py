# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.26.0: the Gas Station. Fill up or charge, buy beer, chips, candy, cigarettes and a lighter,
and play scratch-off lotto tickets.

Plain functions with no GTK, so the tests and the Android version share the same rules.
"""
import random

# id, name, price, what it does, sound
ITEMS = [
    {"id": "beer6", "name": "Six-pack of beer", "price": 9.99, "drinks": 6, "sound": "gas_beer",
     "about": "Six cold cans. Have one with B, when you are stopped or at home."},
    {"id": "beer1", "name": "Tall can of beer", "price": 2.49, "drinks": 1, "sound": "gas_beer_2",
     "about": "One tall, cold can."},
    {"id": "chips", "name": "Bag of potato chips", "price": 2.49, "hunger": 8, "sound": "gas_chips",
     "about": "Salty and crunchy. You eat them right away."},
    {"id": "candy", "name": "Chocolate candy bar", "price": 1.79, "hunger": 5, "energy": 3, "sound": "gas_candy",
     "about": "A quick sugar boost. You eat it right away."},
    {"id": "cigs", "name": "Pack of cigarettes", "price": 8.99, "smokes": 20, "sound": "gas_cigs",
     "about": "Twenty cigarettes. Have a smoke with K."},
    {"id": "lighter", "name": "Lighter", "price": 1.99, "lighters": 1, "sound": "gas_lighter",
     "about": "A pocket lighter that flicks right up."},
]
ITEM_BY_ID = {i["id"]: i for i in ITEMS}

# Scratch-off lotto tickets: (prize, chance). They pay back half to three quarters of the price, like real ones.
TICKETS = [
    {"id": "lucky7", "name": "Lucky 7s", "price": 2,
     "prizes": [(2, 0.12), (4, 0.05), (10, 0.02), (50, 0.003), (500, 0.0002), (5000, 0.00002)]},
    {"id": "cashblast", "name": "Cash Blast", "price": 5,
     "prizes": [(5, 0.12), (10, 0.05), (25, 0.02), (100, 0.005), (1000, 0.0004), (50000, 0.00002)]},
    {"id": "millionaire", "name": "Millionaire Maker", "price": 10,
     "prizes": [(10, 0.12), (20, 0.05), (50, 0.02), (200, 0.005), (5000, 0.0002), (1000000, 0.000002)]},
]
TICKET_BY_ID = {t["id"]: t for t in TICKETS}


def ensure(d):
    g = d.setdefault("gas_station", {})
    g.setdefault("tickets", 0)
    g.setdefault("won", 0)
    g.setdefault("best", 0)
    d.setdefault("inventory", {}).setdefault("lighters", 0)
    return g


def buy(d, item_id):
    """Buy one thing. Returns (ok, message, sound)."""
    it = ITEM_BY_ID.get(item_id)
    if it is None:
        return False, "Choose something first.", None
    if d.get("money", 0) < it["price"]:
        return False, f"The {it['name'].lower()} costs ${it['price']:.2f}. You do not have enough cash.", None
    d["money"] -= it["price"]
    ensure(d)
    inv = d["inventory"]
    msg = f"You buy a {it['name'].lower()} for ${it['price']:.2f}."
    if it.get("drinks"):
        inv["drinks"] = inv.get("drinks", 0) + it["drinks"]
        msg += f" You have {inv['drinks']} cold drinks."
    if it.get("smokes"):
        inv["smokes"] = inv.get("smokes", 0) + it["smokes"]
        msg += f" You have {inv['smokes']} cigarettes."
    if it.get("lighters"):
        inv["lighters"] += it["lighters"]
        msg += f" You have {inv['lighters']} lighters."
    if it.get("hunger"):
        daily = d.get("daily")
        if isinstance(daily, dict) and "hunger" in daily:
            daily["hunger"] = min(100, daily["hunger"] + it["hunger"])
        life = d.get("life")
        if it.get("energy") and isinstance(life, dict) and "energy" in life:
            life["energy"] = min(100, life["energy"] + it["energy"])
        msg += " You eat it right there in the car. Yum."
    return True, msg, it["sound"]


def scratch(d, ticket_id, rng=None):
    """Buy and scratch a ticket. Returns (ok, message, prize)."""
    t = TICKET_BY_ID.get(ticket_id)
    if t is None:
        return False, "Choose a lotto ticket first.", 0
    if d.get("money", 0) < t["price"]:
        return False, f"A {t['name']} ticket costs ${t['price']}. You do not have enough cash.", 0
    rng = rng or random
    d["money"] -= t["price"]
    g = ensure(d)
    g["tickets"] += 1
    roll, prize = rng.random(), 0
    for amount, chance in reversed(t["prizes"]):      # biggest prize first
        if roll < chance:
            prize = amount
            break
        roll -= chance
    if prize:
        d["money"] += prize
        g["won"] += prize
        g["best"] = max(g["best"], prize)
        if prize >= 1000:
            msg = f"You scratch the {t['name']} ticket... BIG WINNER! ${prize:,}! The whole store cheers."
        else:
            msg = f"You scratch the {t['name']} ticket... Winner! ${prize:,}."
    else:
        msg = f"You scratch the {t['name']} ticket... Not a winner this time."
    return True, msg, prize


def summary(d):
    g = ensure(d)
    inv = d.get("inventory", {})
    return (f"Lotto tickets scratched: {g['tickets']}. Won ${g['won']:,} in all, best win ${g['best']:,}. "
            f"You have {inv.get('drinks', 0)} cold drinks, {inv.get('smokes', 0)} cigarettes and "
            f"{inv.get('lighters', 0)} lighters.")
