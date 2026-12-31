# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.25.0: electric vehicles, and a marketplace where you can sell what you own for cash.

- An Electric Vehicles dealer: buy, drive and sell 8 electric cars and trucks. Electric vehicles
  charge at a charging station instead of buying gas, for less money.
- The Marketplace: sell your vehicles, extra homes, boats, bikes, furniture, mall and shop items,
  combat gear and playroom and nursery things. Vehicles, homes and boats sell for 60 percent of
  what they cost; everything else for half. You cannot sell the vehicle you drive or the home you
  live in.

Plain functions with no GTK. The game passes in its lists (vehicles, homes, catalogs) as `g`.
"""

# ---------------------------------------------------------------------------
# Electric vehicles: (id, name, price, top km/h, accel, battery (charge units), use per km, colour, description)
# ---------------------------------------------------------------------------
EVS = [
    ("tesla3", "Tesla Model 3", 42990, 225, 16.0, 75, 2.0, (0.85, 0.85, 0.88),
     "A quiet electric sedan that is very quick off the line."),
    ("teslay", "Tesla Model Y", 44990, 217, 15.0, 80, 2.2, (0.10, 0.25, 0.60),
     "An electric family SUV with a big glass roof."),
    ("bolt", "Chevy Bolt EV", 27495, 150, 12.0, 65, 1.8, (0.95, 0.40, 0.10),
     "A small, thrifty electric hatchback for town."),
    ("leaf", "Nissan Leaf", 28140, 144, 11.0, 60, 1.8, (0.20, 0.55, 0.75),
     "A friendly electric hatchback, one of the first ones."),
    ("mache", "Ford Mustang Mach-E", 39995, 180, 14.0, 80, 2.3, (0.75, 0.05, 0.10),
     "An electric SUV with a Mustang badge."),
    ("lightning", "Ford F-150 Lightning", 54995, 180, 12.5, 110, 3.2, (0.20, 0.20, 0.22),
     "An electric pickup truck that can power your house in a blackout."),
    ("ioniq5", "Hyundai Ioniq 5", 41800, 185, 13.5, 77, 2.1, (0.60, 0.62, 0.60),
     "A boxy, roomy electric hatchback that charges very fast."),
    ("rivian", "Rivian R1T", 69900, 200, 15.5, 120, 3.0, (0.20, 0.45, 0.30),
     "An electric adventure pickup with a gear tunnel."),
]
EV_NAMES = {e[1]: e[0] for e in EVS}
CHARGE_PRICE = 0.55     # dollars per charge unit (gas is 2.10 a litre)
SELL_BIG = 0.60         # vehicles, homes and boats
SELL_SMALL = 0.50       # everything else
STARTER_VALUE = 1500    # the free starter truck


def extend_vehicles(trucks):
    """Add the electric vehicles at the end of the vehicle list (only once)."""
    have = {t[0] for t in trucks}
    for e in EVS:
        if e[1] not in have:
            trucks.append((e[1], 1, e[2], e[3], e[4], e[5], e[6], e[7], e[8]))


def sound_kind(name):
    eid = EV_NAMES.get(name)
    return f"veh_ev_{eid}" if eid else None


def is_ev_name(name):
    return name in EV_NAMES


def ensure(d):
    m = d.setdefault("market", {})
    m.setdefault("sold", 0)
    m.setdefault("earned", 0.0)
    m.setdefault("sold_given", [])      # free cars you sold, so they are not given again
    return m


# ---------------------------------------------------------------------------
# Selling
# ---------------------------------------------------------------------------
def _value(price, share):
    return round(max(0, price) * share, 2)


def _find(lst, key, value):
    return next((x for x in lst if x.get(key) == value), None)


def sellables(d, g):
    """Everything you can sell: a list of {"key", "kind", "name", "value"}."""
    out = []
    trucks = g.TRUCKS
    for i in sorted(set(d.get("owned", []))):
        if i == d.get("truck") or not 0 <= i < len(trucks):
            continue
        if d.get("ai_garage", {}).get("deals", {}).get(trucks[i][0], {}).get("deal") == "try":
            continue                    # 2.41.0: you are only trying it, so it is not yours to sell
        price = trucks[i][2] or (g.CORVETTE_VALUE if trucks[i][0] == g.CORVETTE_NAME else STARTER_VALUE)
        kind = "Electric vehicle" if is_ev_name(trucks[i][0]) else "Vehicle"
        out.append({"key": f"veh:{i}", "kind": kind, "name": trucks[i][0], "value": _value(price, SELL_BIG)})
    h = d.get("home", {})
    for hid in h.get("owned", []):
        hs = _find(g.HOMES, "id", hid)
        if hid == "apt" or hid == h.get("active") or hs is None:
            continue
        out.append({"key": f"home:{hid}", "kind": "Home", "name": f"{hs['name']} in {hs['city']}",
                    "value": _value(hs["price"], SELL_BIG)})
    for bid in d.get("marina", {}).get("boats", []):
        b = _find(g.BOATS, "id", bid)
        if b:
            out.append({"key": f"boat:{bid}", "kind": "Boat", "name": b["name"], "value": _value(b["price"], SELL_BIG)})
    for n, ob in enumerate(d.get("bikes", {}).get("owned", [])):
        b = next((x for x in g.BIKES if x[0] == ob.get("id")), None)
        if b:
            color = f"{ob.get('color')} " if ob.get("color") else ""
            out.append({"key": f"bike:{n}", "kind": "Bike", "name": color + b[1], "value": _value(b[2], SELL_SMALL)})
    for fid in h.get("furniture", []):
        it = _find(g.STORE_ITEMS, "id", fid)
        if it:
            out.append({"key": f"furn:{fid}", "kind": "Furniture", "name": it["name"], "value": _value(it["price"], SELL_SMALL)})
    for mid in d.get("inventory", {}).get("mall_items", []):
        it = _find(g.MALL_ITEMS, "id", mid)
        if it:
            out.append({"key": f"mall:{mid}", "kind": "Mall item", "name": it["name"], "value": _value(it["price"], SELL_SMALL)})
    for gid in d.get("combat", {}).get("gear", []):
        it = _find(g.COMBAT_GEAR, "id", gid)
        if it:
            out.append({"key": f"gear:{gid}", "kind": "Combat gear", "name": it["name"], "value": _value(it["price"], SELL_SMALL)})
    for key, count in sorted(d.get("city_life", {}).get("owned_items", {}).items()):
        sid, _sep, name = key.partition(":")
        store = g.find_store(sid)
        if not store or count < 1:
            continue
        it = next((x for x in store["items"] if x["name"] == name or name.endswith(" " + x["name"])), None)
        if it:
            many = f", you have {count}" if count > 1 else ""
            out.append({"key": f"shop:{key}", "kind": store["name"], "name": name + many, "value": _value(it["price"], SELL_SMALL)})
    rooms = d.get("rooms", {})
    for pid in rooms.get("playroom", {}).get("items", []):
        it = next((x for x in g.PLAYROOM_ITEMS if x[0] == pid), None)
        if it:
            out.append({"key": f"play:{pid}", "kind": "Playroom", "name": it[1], "value": _value(it[2], SELL_SMALL)})
    for nid in rooms.get("nursery", {}).get("items", []):
        it = next((x for x in g.ROOM_NURSERY_ITEMS if x[0] == nid), None)
        if it:
            out.append({"key": f"nurs:{nid}", "kind": "Nursery", "name": it[1], "value": _value(it[2], SELL_SMALL)})
    return out


def _forget_in_home(d, name):
    """Take one sold thing out of your shopping bags or the place you put it away."""
    hl = d.get("home_life")
    if not isinstance(hl, dict):
        return
    for i, b in enumerate(hl.get("bags", [])):
        if b.get("name") == name:
            del hl["bags"][i]
            return
    for names in hl.get("stored", {}).values():
        if name in names:
            names.remove(name)
            return


def sell(d, g, key):
    """Sell one thing. Returns (ok, message)."""
    item = next((x for x in sellables(d, g) if x["key"] == key), None)
    if item is None:
        return False, "Choose something to sell first."
    kind, _sep, ref = key.partition(":")
    if kind == "veh":
        i = int(ref)
        d["owned"].remove(i)
        d.get("upgrades", {}).pop(str(i), None)
        name = g.TRUCKS[i][0]
        if name in g.GIVEN_CARS:
            ensure(d)["sold_given"].append(name)
        if name == g.CORVETTE_NAME:
            d.setdefault("corvette68", {})["sold"] = True
    elif kind == "home":
        d["home"]["owned"].remove(ref)
    elif kind == "boat":
        d["marina"]["boats"].remove(ref)
    elif kind == "bike":
        del d["bikes"]["owned"][int(ref)]
    elif kind == "furn":
        d["home"]["furniture"].remove(ref)
    elif kind == "mall":
        d["inventory"]["mall_items"].remove(ref)
        _forget_in_home(d, item["name"])
    elif kind == "gear":
        c = d["combat"]
        c["gear"].remove(ref)
        if ref == "mma_belt":
            c["max_hp"] = max(100, c.get("max_hp", 100) - 25)
            c["hp"] = min(c["hp"], c["max_hp"])
    elif kind == "shop":
        owned = d["city_life"]["owned_items"]
        owned[ref] -= 1
        if owned[ref] <= 0:
            del owned[ref]
        _forget_in_home(d, ref.partition(":")[2])
    elif kind == "play":
        d["rooms"]["playroom"]["items"].remove(ref)
    elif kind == "nurs":
        d["rooms"]["nursery"]["items"].remove(ref)
    d["money"] = d.get("money", 0) + item["value"]
    m = ensure(d)
    m["sold"] += 1
    m["earned"] = round(m["earned"] + item["value"], 2)
    name = item["name"].split(", you have")[0]
    return True, f"Sold the {name} for ${item['value']:,.2f}. You have ${d['money']:,.2f} cash."


def summary(d):
    m = ensure(d)
    return f"Things sold: {m['sold']}, for ${m['earned']:,.2f} in all."
