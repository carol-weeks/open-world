# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.27.0: the Vape Shop. Buy a vape, pods or e-juice in many flavors.

Once you buy a vape it replaces smoking: K (and the Home button) takes a vape hit instead of
lighting a cigarette. You can switch back to cigarettes on the Vape Shop tab, and back again.

Plain functions with no GTK, so the tests and the Android version share the same rules.
"""

DEVICES = [
    {"id": "disposable", "name": "Disposable vape", "price": 19.99, "puffs": 60, "refill": None,
     "about": "Ready to go, 60 puffs. When it runs out, buy a new one."},
    {"id": "pod", "name": "Pod vape", "price": 29.99, "puffs": 20, "refill": "pods",
     "about": "Small and rechargeable. Comes with one pod of 20 puffs. Takes flavor pods."},
    {"id": "box", "name": "Box mod vape", "price": 64.99, "puffs": 30, "refill": "juice",
     "about": "Big clouds. Comes with a little e-juice, 30 puffs. Takes bottles of e-juice."},
]
DEVICE_BY_ID = {v["id"]: v for v in DEVICES}

REFILLS = [
    {"id": "pods", "name": "Flavor pods, four pack", "price": 15.99, "puffs": 80, "fits": "pod",
     "about": "Four pods for the pod vape, 80 puffs."},
    {"id": "juice", "name": "Bottle of e-juice", "price": 19.99, "puffs": 150, "fits": "box",
     "about": "A big bottle for the box mod, 150 puffs."},
]
REFILL_BY_ID = {r["id"]: r for r in REFILLS}

FLAVORS = ["Cool Mint", "Mango", "Blue Razz", "Strawberry", "Watermelon", "Vanilla Custard",
           "Cotton Candy", "Classic Tobacco"]


def ensure(d):
    v = d.setdefault("vape_shop", {})
    v.setdefault("device", None)        # None, or an id from DEVICES
    v.setdefault("puffs", 0)
    v.setdefault("flavor", FLAVORS[0])
    v.setdefault("use_vape", False)     # True: K and Have a Smoke take a vape hit instead
    v.setdefault("hits", 0)
    return v


def vaping(d):
    """True when the vape has replaced smoking."""
    v = ensure(d)
    return bool(v["device"] and v["use_vape"])


def device_name(d):
    v = ensure(d)
    if not v["device"]:
        return "no vape"
    return f"{v['flavor'].lower()} {DEVICE_BY_ID[v['device']]['name'].lower()}"


def buy_device(d, device_id):
    """Buy a vape. It replaces smoking right away. Returns (ok, message)."""
    it = DEVICE_BY_ID.get(device_id)
    if it is None:
        return False, "Choose a vape first."
    if d.get("money", 0) < it["price"]:
        return False, f"The {it['name'].lower()} costs ${it['price']:.2f}. You do not have enough cash."
    v = ensure(d)
    d["money"] -= it["price"]
    old = v["device"]
    v["device"] = device_id
    v["puffs"] = it["puffs"]          # a new vape starts with only what comes in the box
    v["use_vape"] = True
    msg = f"You buy a {it['name'].lower()} in {v['flavor']} for ${it['price']:.2f}. {it['puffs']} puffs."
    if old and old != device_id:
        msg += f" It replaces your {DEVICE_BY_ID[old]['name'].lower()}."
    msg += " Your vape now replaces smoking: press K, or Have a Vape on the Home tab."
    return True, msg


def buy_refill(d, refill_id):
    """Buy pods or e-juice for the vape you have. Returns (ok, message)."""
    r = REFILL_BY_ID.get(refill_id)
    if r is None:
        return False, "Choose a refill first."
    v = ensure(d)
    need = DEVICE_BY_ID[r["fits"]]["name"].lower()
    if v["device"] != r["fits"]:
        return False, f"The {r['name'].lower()} only fit a {need}. Buy a {need} first."
    if d.get("money", 0) < r["price"]:
        return False, f"The {r['name'].lower()} cost ${r['price']:.2f}. You do not have enough cash."
    d["money"] -= r["price"]
    v["puffs"] += r["puffs"]
    return True, f"You buy {r['name'].lower()} in {v['flavor']} for ${r['price']:.2f}. {v['puffs']} puffs left."


def set_flavor(d, flavor):
    v = ensure(d)
    if flavor not in FLAVORS:
        return False, "Choose a flavor first."
    v["flavor"] = flavor
    return True, f"Flavor set to {flavor}. Your next vape or refill comes in {flavor}."


def toggle(d):
    """Switch between the vape and cigarettes. Returns (ok, message)."""
    v = ensure(d)
    if not v["device"]:
        return False, "You do not have a vape yet. Buy one first."
    v["use_vape"] = not v["use_vape"]
    if v["use_vape"]:
        return True, f"You put the cigarettes away. K now takes a hit from your {device_name(d)}."
    return True, "You put the vape in your pocket. K lights a cigarette again."


def hit(d):
    """Take one vape hit. Returns (ok, message)."""
    v = ensure(d)
    if not v["device"]:
        return False, "You do not have a vape. Buy one at the Vape Shop."
    dev = DEVICE_BY_ID[v["device"]]
    if v["puffs"] <= 0:
        if dev["refill"] is None:
            return False, "Your disposable vape is used up. Buy a new one at the Vape Shop."
        return False, f"Your {dev['name'].lower()} is empty. Buy {REFILL_BY_ID[dev['refill']]['name'].lower()} at the Vape Shop."
    v["puffs"] -= 1
    v["hits"] += 1
    cloud = "a huge cloud" if v["device"] == "box" else "a sweet cloud"
    return True, (f"You press the button, take a long pull of {v['flavor']} from your {dev['name'].lower()} "
                  f"and blow out {cloud}. {v['puffs']} puffs left.")


def summary(d):
    v = ensure(d)
    if not v["device"]:
        return f"You do not have a vape yet. Flavor picked: {v['flavor']}."
    using = "It replaces smoking now." if v["use_vape"] else "It is in your pocket; K smokes cigarettes."
    return (f"You have a {device_name(d)} with {v['puffs']} puffs left. {using} "
            f"Vape hits taken: {v['hits']}.")
