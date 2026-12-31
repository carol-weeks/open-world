#!/usr/bin/env python3
"""2.41.0: AI helicopters, and vehicles that Sona AI delivers.
AI helicopters fly themselves: buy one, then fly to any city, or fly with cargo for pay.
Sona AI vehicle delivery: buy a vehicle, or try it for three days, and choose how you get it: it drives itself to
you, a cargo helicopter brings it, or you pick it up. A bought vehicle can be returned within seven days for all
of its price; one you try can be returned, or bought for the rest of its price.
The phone and Windows game has the same rules (www/ai_garage.js). Plain rules, no window code.
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import time

TAB_TITLE = "AI Work"
DAY = 86400
RETURN_DAYS = 7             # a bought vehicle can go back this long
TRY_DAYS = 3                # how long you can try one
TRY_SHARE = 0.02            # trying costs this share of the price; it counts toward buying it
SELL_SHARE = 0.60           # what a helicopter sells for, like vehicles on the Marketplace
CHARGE_PRICE = 4            # dollars for each percent of helicopter battery

# range: km on a full battery. cargo: pay per km with a delivery on board.
HELIS = [
    {"id": "hopper", "name": "Hopper the Mini Helicopter", "price": 85000, "range": 25, "speed": 180, "cargo": 90,
     "desc": "A small two-seater that lands almost anywhere."},
    {"id": "skye", "name": "Skye the Family Helicopter", "price": 240000, "range": 40, "speed": 240, "cargo": 140,
     "desc": "Five soft seats, big windows and a very calm pilot."},
    {"id": "atlas", "name": "Atlas the Cargo Helicopter", "price": 420000, "range": 50, "speed": 220, "cargo": 260,
     "desc": "Two big rotors that lift heavy loads. It earns the most."},
    {"id": "nova", "name": "Nova the Luxury Helicopter", "price": 900000, "range": 70, "speed": 310, "cargo": 180,
     "desc": "Leather seats, quiet blades and the longest range."},
]
DEALS = [("buy", "Buy it"), ("try", "Try it for three days")]
# seconds: how long it takes. fee: what it costs.
WAYS = [
    {"id": "drive", "name": "It drives itself to me", "fee": 0, "seconds": 60},
    {"id": "heli", "name": "A cargo helicopter brings it", "fee": 750, "seconds": 25},
    {"id": "pickup", "name": "I pick it up myself", "fee": 0, "seconds": 15},
]


def money(v):
    v = round(float(v), 2)
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def _whole(v):
    """Round halves up, as the phone version does."""
    return int(v + 0.5)


def _tenth(v):
    return _whole(v * 10) / 10


def _find(lst, key):
    return next((x for x in lst if x["id"] == key), None)


def heli(hid):
    return _find(HELIS, hid)


def short(h):
    return h["name"].split(" ")[0]


def state(data):
    st = data.setdefault("ai_garage", {})
    for k, v in (("helis", {}), ("orders", {}), ("deals", {}), ("flights", 0), ("air_km", 0), ("returned", 0)):
        st.setdefault(k, v)
    return st


def _pay(data, price, what):
    if data.get("money", 0) < price:
        return f"{what} costs {money(price)}, and you have {money(data.get('money', 0))} in cash."
    data["money"] = round(data["money"] - price, 2)
    return None


def _give(data, amount):
    data["money"] = round(data.get("money", 0) + amount, 2)


# ---- AI helicopters ------------------------------------------------------------------------------------
def buy_heli(data, hid):
    h, mine = heli(hid), state(data)["helis"]
    if not h:
        return False, "Choose a helicopter first."
    if hid in mine:
        return False, f"{h['name']} is already yours."
    problem = _pay(data, h["price"], h["name"])
    if problem:
        return False, problem
    mine[hid] = {"charge": 100}
    return True, f"You bought {h['name']} for {money(h['price'])}. {short(h)} flies itself: choose a city and get in."


def sell_heli(data, hid):
    h, mine = heli(hid), state(data)["helis"]
    if not h or hid not in mine:
        return False, "You do not own that helicopter."
    del mine[hid]
    value = round(h["price"] * SELL_SHARE, 2)
    _give(data, value)
    return True, f"You sold {h['name']} for {money(value)}."


def charge_heli(data, hid):
    h, rec = heli(hid), state(data)["helis"].get(hid)
    if not h or not rec:
        return False, "You do not own that helicopter."
    need = 100 - rec["charge"]
    if need < 1:
        return False, f"{short(h)} is already fully charged."
    cost = round(need * CHARGE_PRICE, 2)
    problem = _pay(data, cost, f"Charging {short(h)}")
    if problem:
        return False, problem
    rec["charge"] = 100
    return True, f"{short(h)} is fully charged, for {money(cost)}."


def flight_needs(h, km):
    return _tenth(max(2.0, km * 100 / h["range"]))


def fly_heli(data, hid, dest, km, cargo=False):
    """Fly to another city. The game checks that you are free to go, and moves you out of your home."""
    h, st = heli(hid), state(data)
    rec, here = st["helis"].get(hid), data.get("city")
    if not h or not rec:
        return False, "Buy this helicopter first, then it can fly you."
    if dest == here:
        return False, f"You are already in {here}."
    need = flight_needs(h, km)
    if need > 100:
        return False, f"{dest} is too far for {short(h)}. Choose a helicopter with a longer range."
    if rec["charge"] < need:
        return False, f"{short(h)} needs {need:g} percent battery to reach {dest}, and has {rec['charge']:g}. Charge it first."
    rec["charge"] = _tenth(rec["charge"] - need)
    st["flights"] += 1
    st["air_km"] = _tenth(st["air_km"] + km)
    data["city"] = dest
    minutes = max(1, _whole(km * 60 / h["speed"]))
    msg = f"{short(h)} flew you {km:g} km from {here} to {dest} in {minutes} minute{'' if minutes == 1 else 's'}."
    if cargo:
        pay = _whole(km * h["cargo"])
        _give(data, pay)
        if isinstance(data.get("stats"), dict):
            data["stats"]["earned"] = round(data["stats"].get("earned", 0) + pay, 2)
        msg += f" The cargo is delivered, and you earned {money(pay)}."
    return True, msg + f" Battery {rec['charge']:g} percent."


def heli_line(data, h):
    rec = state(data)["helis"].get(h["id"])
    if not rec:
        return f"{h['name']}, {money(h['price'])}. {h['desc']} {h['speed']} km per hour, {h['range']} km on a full battery."
    return f"{h['name']}. Yours. Battery {rec['charge']:g} percent, good for {_whole(rec['charge'] * h['range'] / 100)} km."


# ---- vehicles delivered by Sona AI -------------------------------------------------------------------------
# cars: [(name, price)] that Sona AI can bring. trucks: the names of all vehicles; a vehicle's number is its place there.
def owns(data, trucks, name):
    return name in trucks and trucks.index(name) in data.get("owned", [])


def try_price(price):
    return max(50, _whole(price * TRY_SHARE))


def on_trial(data, name):
    return state(data)["deals"].get(name, {}).get("deal") == "try"


def order(data, cars, trucks, name, deal, way, now=None):
    now = now or time.time()
    st, price, w = state(data), dict(cars).get(name), _find(WAYS, way)
    if price is None or not w or deal not in ("buy", "try"):
        return False, "Choose a vehicle first."
    if owns(data, trucks, name):
        return False, f"You already have the {name}."
    if name in st["orders"]:
        return False, f"The {name} is already ordered."
    cost = price if deal == "buy" else try_price(price)
    problem = _pay(data, cost + w["fee"], f"The {name}" + (" for three days" if deal == "try" else "")
                   + (" with helicopter delivery" if w["fee"] else ""))
    if problem:
        return False, problem
    st["orders"][name] = {"deal": deal, "paid": cost, "fee": w["fee"], "way": way, "due": now + w["seconds"], "told": False}
    did = f"You bought the {name} for {money(cost)}." if deal == "buy" else \
        f"You can try the {name} for three days, for {money(cost)}."
    how = {"drive": "It drives itself to you and is there in about a minute.",
           "heli": f"A cargo helicopter brings it in a moment, for {money(w['fee'])}.",
           "pickup": "Sona AI gets it ready. Then press Pick up my vehicle."}[way]
    return True, f"{did} {how}"


def cancel(data, name):
    o = state(data)["orders"].pop(name, None)
    if o is None:
        return False, "There is no order to cancel."
    back = o["paid"] + o["fee"]
    _give(data, back)
    return True, f"Sona AI canceled the {name} and gave you back {money(back)}."


def _hand_over(data, trucks, name, now):
    st = state(data)
    o = st["orders"].pop(name)
    if not owns(data, trucks, name):
        data.setdefault("owned", []).append(trucks.index(name))
    days = TRY_DAYS if o["deal"] == "try" else RETURN_DAYS
    st["deals"][name] = {"deal": o["deal"], "paid": o["paid"], "until": now + days * DAY}
    return (f"You can try it for {days} days, then return it or buy it." if o["deal"] == "try" else
            f"You can return it within {days} days.")


def pick_up(data, trucks, now=None):
    """Pick up every vehicle that is ready."""
    now = now or time.time()
    st = state(data)
    waiting = [n for n, o in st["orders"].items() if o["way"] == "pickup"]
    ready = [n for n in waiting if st["orders"][n]["due"] <= now]
    if not waiting:
        return False, "No vehicle is waiting for you to pick it up."
    if not ready:
        return False, "Your vehicle is not ready yet. Sona AI tells you when it is."
    words = [_hand_over(data, trucks, n, now) for n in ready]
    return True, f"You picked up the {' and the '.join(ready)}. {words[0]} Drive it now, or choose it in the Garage."


def _take_back(data, trucks, name):
    """Remove a vehicle. If you drive it now, you change to another one. False when you have no other."""
    i, owned = trucks.index(name), data.get("owned", [])
    if data.get("truck") == i:
        other = next((x for x in owned if x != i), None)
        if other is None:
            return False
        data["truck"] = other
    if i in owned:
        owned.remove(i)
    for k in ("upgrades", "vehicle_colors"):
        if isinstance(data.get(k), dict):
            data[k].pop(str(i), None)
    state(data)["deals"].pop(name, None)
    state(data)["returned"] += 1
    return True


def give_back(data, trucks, name, now=None):
    """Return a vehicle, or cancel one that is still on its way."""
    now = now or time.time()
    st = state(data)
    if name in st["orders"]:
        return cancel(data, name)
    deal = st["deals"].get(name)
    if not deal or not owns(data, trucks, name):
        return False, "Sona AI only takes back vehicles that it brought you."
    if deal["until"] < now:
        return False, f"The {RETURN_DAYS} days to return the {name} are over. You can sell it on the Marketplace."
    if not _take_back(data, trucks, name):
        return False, "This is your only vehicle. Get another one first."
    if deal["deal"] == "try":
        return True, f"The {name} drives itself back to the dealer. Thank you for trying it."
    _give(data, deal["paid"])
    return True, f"The {name} drives itself back to the dealer, and you got all {money(deal['paid'])} back."


def keep(data, cars, trucks, name, now=None):
    """Buy a vehicle that you are trying."""
    now = now or time.time()
    deal, price = state(data)["deals"].get(name), dict(cars).get(name)
    if not deal or deal["deal"] != "try" or price is None or not owns(data, trucks, name):
        return False, "Choose a vehicle that you are trying."
    rest = max(0, price - deal["paid"])
    problem = _pay(data, rest, f"Buying the {name}")
    if problem:
        return False, problem
    deal.update({"deal": "buy", "paid": price, "until": now + RETURN_DAYS * DAY})
    return True, f"The {name} is yours. You paid the other {money(rest)}. You can return it within {RETURN_DAYS} days."


def _forget_sold(data, trucks):
    """A vehicle sold on the Marketplace can not be returned any more."""
    deals = state(data)["deals"]
    for name in [n for n in deals if not owns(data, trucks, n)]:
        del deals[name]


def update(data, trucks, now=None, busy=False):
    """Vehicles arrive, and trials end. busy: you are driving, so nothing changes hands. Returns [(sentence, what)],
    where what is arrived, heli, ready or gone."""
    now = now or time.time()
    st, out = state(data), []
    _forget_sold(data, trucks)
    for name, o in list(st["orders"].items()):
        if o["due"] > now or name not in trucks:
            continue
        if o["way"] == "pickup":
            if not o["told"]:
                o["told"] = True
                out.append((f"The {name} is ready. Press Pick up my vehicle on the {TAB_TITLE} tab.", "ready"))
            continue
        words = _hand_over(data, trucks, name, now)
        out.append(((f"A cargo helicopter lowers your {name} to the ground. {words}", "heli") if o["way"] == "heli" else
                    (f"Your {name} drove itself to you and is parked outside. {words}", "arrived")))
    for name, deal in list(st["deals"].items()):
        if deal["deal"] == "try" and deal["until"] <= now and not busy and _take_back(data, trucks, name):
            out.append((f"Your three days with the {name} are over, so it drove itself back to the dealer.", "gone"))
        elif deal["deal"] == "buy" and deal["until"] <= now:
            del st["deals"][name]                       # yours for good
    return out


def next_due(data):
    """When the next ordered vehicle arrives, or None."""
    return min((o["due"] for o in state(data)["orders"].values() if not o["told"]), default=None)


def _left(until, now):
    h = max(1, int((until - now) // 3600))
    return f"{h // 24} days" if h >= 48 else f"{h} hour{'' if h == 1 else 's'}"


def car_line(name, price):
    return f"{name}, {money(price)}, or try it for {money(try_price(price))}."


def my_rows(data, trucks, now=None):
    """[(name, words)] of the vehicles that are on their way, or can still be returned."""
    now, st = now or time.time(), state(data)
    _forget_sold(data, trucks)
    rows = []
    for name, o in st["orders"].items():
        rows.append((name, f"{name}. " + ("On its way." if o["way"] != "pickup" else
                                          "Ready to pick up." if o["due"] <= now else "Being made ready for you.")))
    for name, d in st["deals"].items():
        if owns(data, trucks, name) and d["until"] > now:
            rows.append((name, f"{name}. " + (f"You are trying it, {_left(d['until'], now)} left. Return it or buy it."
                                              if d["deal"] == "try" else f"Bought. You can return it for {_left(d['until'], now)}.")))
    return rows


VEHICLE_INFO = "Sona AI brings vehicles to buy or to try, and takes them back."


def summary(data):
    st = state(data)
    return (f"AI helicopters fly themselves to any city, also with cargo for pay. "
            f"Cash {money(data.get('money', 0))}. Your helicopters: {len(st['helis'])}. Flights: {st['flights']}, "
            f"{st['air_km']:g} km.")
