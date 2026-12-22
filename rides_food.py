# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.24.0: Food Delivery, Uber and Lyft, free cars and a free driver's license for everyone.

- Order food from delivery restaurants. It comes to your door and fills you up.
- Call an Uber or Lyft ride to work, home, the gym and other places.
- An optional job: drive for Uber or Lyft, or deliver food for Uber Eats. Every trip drives itself.
- Every player owns a Chevy Camaro, a Cadillac DeVille, a Dodge Viper, a 1967 Chevy Impala and a
  Chevy Nova, parked at home, and has a Driver's License and a CDL (the Driving School is gone).

Plain functions with no GTK, so the tests and the Android version can share the same rules.
The restaurant names are made up for Open World.
"""
import random

# ---------------------------------------------------------------------------
# Free cars: (name, class, price, top km/h, accel, tank litres, litres per 100 km, colour, description)
# ---------------------------------------------------------------------------
FREE_CARS = [
    ("Cadillac DeVille", 1, 48000, 190, 10.0, 90, 13.0, (0.10, 0.10, 0.12),
     "A long, smooth Cadillac with leather seats and a soft V8 ride."),
    ("Dodge Viper", 1, 95000, 290, 4.0, 70, 16.0, (0.80, 0.05, 0.05),
     "A loud V10 Dodge sports car with a long hood and two racing stripes."),
    ("1967 Chevy Impala", 1, 42000, 190, 9.5, 95, 14.0, (0.05, 0.05, 0.05),
     "A black 1967 Chevy Impala four-door hardtop with a big-block V8 rumble."),
    ("Chevy Nova", 1, 30000, 200, 8.5, 70, 13.0, (0.95, 0.55, 0.10),
     "A classic Chevy Nova coupe with a small-block V8."),
]
# 2.24.1: every one of these cars has its own real engine recording, uncompressed WAV:
# sounds/veh_<id>.wav (start and drive) and veh_<id>_loop.wav (a 2 second seamless engine loop).
FREE_CAR_SOUNDS = {"Cadillac DeVille": "veh_cadillac", "Dodge Viper": "veh_viper",
                   "1967 Chevy Impala": "veh_impala67", "Chevy Nova": "veh_nova", "Chevy Camaro": "veh_camaro",
                   "1968 Chevy Corvette Stingray": "veh_corvette68"}
CORVETTE_EV_SOUND = "veh_corvette68_ev"

# 2.33.1: a black Pontiac Trans Am for everyone (Josh asked). It comes after the electric vehicles, at the
# very end of the vehicle list, so every old save keeps its vehicle numbers.
TRANS_AM = ("1977 Pontiac Trans Am", 1, 52000, 200, 8.0, 80, 16.0, (0.03, 0.03, 0.03),
            "A black 1977 Pontiac Firebird Trans Am with gold pinstripes, a gold firebird on the hood, "
            "T-top roof panels and a big 6.6 litre V8.")
LATE_FREE_CARS = [TRANS_AM]
FREE_CAR_SOUNDS[TRANS_AM[0]] = "veh_transam"
GIVEN_CARS = ["Chevy Camaro"] + [c[0] for c in FREE_CARS] + [c[0] for c in LATE_FREE_CARS]

# 2.24.1: a navy blue 1968 Corvette for everyone who buys a home.
# 2.25.0: it comes with its 427 V8 (Josh changed his mind), and you can convert it to electric and back.
CORVETTE_68 = ("1968 Chevy Corvette Stingray", 1, 0, 215, 7.0, 76, 15.0, (0.05, 0.10, 0.36),
               "A navy blue 1968 Chevy Corvette Stingray with a 427 big-block V8. It came with your home. "
               "You can convert it to electric in the Garage.")
CORVETTE_NAME = CORVETTE_68[0]
CORVETTE_VALUE = 65000          # what it is worth when you sell it
CORVETTE_EV = {"top": 240, "accel": 9.5, "lpk": 2.4}     # stats once it is electric
TO_ELECTRIC_STEPS = [
    ("Unbolt the exhaust headers, the transmission and the motor mounts.", "impact_wrench"),
    ("Drain the oil, the coolant and the gas, and pull the fuel tank.", "glug"),
    ("Hang the 427 V8 on the hoist and lift it out of the Corvette.", "hood_close"),
    ("Bolt the electric motor to the transmission adapter and lower it in.", "impact_wrench"),
    ("Set the battery boxes in the engine bay and where the gas tank was.", "ratchet"),
    ("Wire the batteries, the motor controller and the charging port.", "ratchet"),
    ("Connect the throttle, the gauges and the cooling pump.", "ratchet"),
    ("Switch it on for the first time: a soft electric whine!", CORVETTE_EV_SOUND),
]
TO_V8_STEPS = [
    ("Unplug and lift out the batteries and the motor controller.", "ratchet"),
    ("Unbolt the electric motor and lift it out.", "impact_wrench"),
    ("Put the fuel tank back and lower the 427 V8 into the Corvette.", "hood_close"),
    ("Connect the transmission, the exhaust headers, the fuel line and the wiring.", "ratchet"),
    ("Fill the oil, the coolant and the gas.", "glug"),
    ("Turn the key: the big-block rumbles again!", "veh_corvette68"),
]


def extend_vehicles(trucks):
    """Add the free cars at the end of the vehicle list (only once), so old saves keep their numbers."""
    have = {t[0] for t in trucks}
    for car in FREE_CARS + [CORVETTE_68]:
        if car[0] not in have:
            trucks.append(car)


def extend_late(trucks):
    """2.33.1: cars added after the electric vehicles, at the very end, only once."""
    have = {t[0] for t in trucks}
    for car in LATE_FREE_CARS:
        if car[0] not in have:
            trucks.append(car)


def owns_home(d):
    """True for a bought or built home. Renting the Starter Apartment does not count."""
    h = d.get("home", {})
    return any(x != "apt" for x in h.get("owned", []))


def _corvette(d):
    c = d.setdefault("corvette68", {})
    c["built"] = True                   # 2.25.0: it always comes with its engine
    c.setdefault("electric", False)
    c.setdefault("job", None)           # "to_ev" or "to_v8" while a conversion is under way
    c.setdefault("steps", 0)
    return c


def give_home_corvette(d, trucks):
    """Anyone who owns a home gets the 1968 Corvette, first in the garage. Returns True if given now."""
    idx = next((i for i, t in enumerate(trucks) if t[0] == CORVETTE_NAME), None)
    if idx is None or not owns_home(d):
        return False
    if "corvette68" in d and not d["corvette68"].get("job") and not d["corvette68"].get("electric"):
        d["corvette68"]["steps"] = 0         # an old engine build in progress is simply finished
    c = _corvette(d)
    owned = d.setdefault("owned", [0])
    if idx in owned or c.get("sold"):
        return False
    owned.insert(0, idx)
    return True


def corvette_index(trucks):
    return next((i for i, t in enumerate(trucks) if t[0] == CORVETTE_NAME), None)


def engine_built(d):
    return True


def is_electric(d):
    return bool(d.get("corvette68", {}).get("electric"))


def corvette_sound(d):
    return CORVETTE_EV_SOUND if is_electric(d) else "veh_corvette68"


def can_drive_vehicle(d, idx, trucks):
    """The Corvette cannot be driven while a conversion is half done."""
    if 0 <= idx < len(trucks) and trucks[idx][0] == CORVETTE_NAME and d.get("corvette68", {}).get("job"):
        c = d["corvette68"]
        steps = TO_ELECTRIC_STEPS if c["job"] == "to_ev" else TO_V8_STEPS
        return False, (f"Your 1968 Corvette is half way through its conversion: {c['steps']} of {len(steps)} "
                       "steps done. Finish it in the Garage first.")
    return True, ""


def convert_step(d, in_use=False):
    """Do the next step of converting the Corvette to electric, or back to the V8.
    Returns (ok, message, sound name)."""
    c = _corvette(d)
    if not c["job"]:
        if in_use:
            return False, "Drive a different vehicle while you work on the Corvette. Choose one in the Garage.", None
        c["job"], c["steps"] = ("to_v8" if c["electric"] else "to_ev"), 0
    steps = TO_ELECTRIC_STEPS if c["job"] == "to_ev" else TO_V8_STEPS
    n = c["steps"]
    text, sound = steps[n]
    c["steps"] = n + 1
    if c["steps"] >= len(steps):
        c["electric"] = c["job"] == "to_ev"
        c["job"], c["steps"] = None, 0
        done = ("Your 1968 Corvette is electric now: quick, quiet, and cheap to charge."
                if c["electric"] else "Your 1968 Corvette has its 427 V8 again.")
        return True, f"Step {n + 1} of {len(steps)}: {text} {done}", sound
    return True, f"Step {n + 1} of {len(steps)}: {text} Next: {steps[c['steps']][0]}", sound


def engine_status(d):
    c = _corvette(d)
    if c["job"]:
        steps = TO_ELECTRIC_STEPS if c["job"] == "to_ev" else TO_V8_STEPS
        what = "to electric" if c["job"] == "to_ev" else "back to the V8"
        return (f"Your 1968 Corvette is being converted {what}: {c['steps']} of {len(steps)} steps done. "
                f"Next: {steps[c['steps']][0]}")
    if c["electric"]:
        return "Your 1968 Corvette is electric. You can put the 427 V8 back in."
    return "Your 1968 Corvette has its 427 big-block V8. You can convert it to electric."



def sound_kind(name):
    return FREE_CAR_SOUNDS.get(name)


def give_everyone(d, trucks):
    """Every player, new or old, owns the free cars and has a Driver's License and a CDL.
    Returns the names of the cars that were added now (empty if they were already there)."""
    owned = d.setdefault("owned", [0])
    added = []
    sold = d.get("market", {}).get("sold_given", [])     # 2.25.0: cars you sold stay sold
    for name in GIVEN_CARS:
        if name in sold:
            continue
        idx = next((i for i, t in enumerate(trucks) if t[0] == name), None)
        if idx is not None and idx not in owned:
            owned.append(idx)
            added.append(name)
    d.setdefault("licenses", {})["drivers"] = True
    sc = d.setdefault("school", {})
    sc["cdl"] = True
    sc["written"] = True
    return added


# ---------------------------------------------------------------------------
# Food delivery places: id, name, kind, minutes to deliver, and menu items (name, price, hunger)
# ---------------------------------------------------------------------------
FOOD_PLACES = [
    {"id": "pizza", "name": "Tony's Pizza Kitchen", "kind": "Pizza", "minutes": 30, "items": [
        ("Large pepperoni pizza", 16.99, 45), ("Medium cheese pizza", 12.49, 35),
        ("Garlic knots, six", 5.99, 12), ("Buffalo wings, ten", 11.99, 25)]},
    {"id": "chinese", "name": "Golden Dragon Chinese", "kind": "Chinese", "minutes": 35, "items": [
        ("General Tso's chicken with rice", 13.49, 40), ("Beef and broccoli", 13.99, 38),
        ("Vegetable lo mein", 10.99, 32), ("Egg rolls, two", 4.49, 10)]},
    {"id": "tacos", "name": "Taco Fiesta", "kind": "Mexican", "minutes": 25, "items": [
        ("Three street tacos", 9.99, 30), ("Chicken burrito bowl", 11.49, 38),
        ("Beef nachos supreme", 10.49, 33), ("Chips and guacamole", 5.49, 12)]},
    {"id": "burgers", "name": "Burger Barn", "kind": "Burgers", "minutes": 20, "items": [
        ("Double bacon cheeseburger meal", 13.99, 45), ("Classic cheeseburger", 8.49, 28),
        ("Crispy chicken sandwich", 9.49, 30), ("Large fries and a shake", 7.99, 18)]},
    {"id": "sushi", "name": "Sakura Sushi", "kind": "Japanese", "minutes": 40, "items": [
        ("California roll and spicy tuna roll", 15.99, 32), ("Chicken teriyaki bento box", 14.49, 40),
        ("Miso soup and edamame", 6.99, 12), ("Salmon nigiri, six", 12.99, 22)]},
    {"id": "chicken", "name": "Southern Fried Chicken Shack", "kind": "Fried chicken", "minutes": 25, "items": [
        ("Eight-piece bucket with sides", 24.99, 60), ("Three tenders with fries", 9.99, 30),
        ("Spicy chicken sandwich", 8.99, 28), ("Mac and cheese with biscuit", 5.49, 15)]},
    {"id": "italian", "name": "Mama Rosa's Italian", "kind": "Italian", "minutes": 40, "items": [
        ("Spaghetti and meatballs", 15.49, 42), ("Chicken parmesan", 17.99, 45),
        ("Fettuccine alfredo", 14.49, 40), ("Garden salad and breadsticks", 8.99, 15)]},
    {"id": "curry", "name": "Spice Route Curry House", "kind": "Indian", "minutes": 40, "items": [
        ("Chicken tikka masala with rice", 15.99, 42), ("Lamb curry with naan", 17.49, 44),
        ("Vegetable samosas, three", 6.49, 14), ("Butter chicken with garlic naan", 16.49, 42)]},
    {"id": "deli", "name": "Sub Station Deli", "kind": "Subs and sandwiches", "minutes": 20, "items": [
        ("Foot-long Italian sub", 11.99, 38), ("Turkey club on wheat", 9.49, 30),
        ("Meatball sub", 10.49, 34), ("Soup of the day and chips", 6.99, 15)]},
    {"id": "breakfast", "name": "Sunrise Pancake House", "kind": "Breakfast", "minutes": 25, "items": [
        ("Pancake stack with bacon", 11.49, 35), ("Breakfast burrito", 8.99, 30),
        ("Biscuits and gravy", 7.99, 28), ("Coffee and a blueberry muffin", 5.49, 10)]},
    {"id": "bakery", "name": "Sweet Treats Bakery", "kind": "Desserts", "minutes": 20, "items": [
        ("A dozen glazed donuts", 12.99, 20), ("Chocolate cake slice", 6.49, 10),
        ("Cinnamon rolls, four", 9.99, 18), ("Cookies and milk", 5.99, 8)]},
    {"id": "healthy", "name": "Green Leaf Salad Co.", "kind": "Healthy", "minutes": 20, "items": [
        ("Grilled chicken Caesar salad", 12.49, 30), ("Quinoa power bowl", 13.49, 32),
        ("Fruit smoothie", 6.99, 10), ("Turkey and avocado wrap", 10.99, 28)]},
]
PLACE_BY_ID = {p["id"]: p for p in FOOD_PLACES}
DELIVERY_FEE = 3.99
SERVICE_FEE = 0.10      # 10 percent of the food
TIP = 0.15              # 15 percent tip for the driver


def food_total(item_price):
    """(food, delivery fee, service fee, tip, total) for one item."""
    service = round(item_price * SERVICE_FEE, 2)
    tip = round(item_price * TIP, 2)
    total = round(item_price + DELIVERY_FEE + service + tip, 2)
    return item_price, DELIVERY_FEE, service, tip, total


def ensure(d):
    rf = d.setdefault("rides_food", {})
    rf.setdefault("orders", 0)
    rf.setdefault("rides", 0)
    rf.setdefault("gigs", {})
    rf.setdefault("earned", 0.0)
    rf.setdefault("stars", [])
    return rf


def order_food(d, place_id, item_idx):
    """Pay for a delivery. Returns (ok, message, order). The food arrives later: call deliver()."""
    p = PLACE_BY_ID.get(place_id)
    if p is None or not 0 <= item_idx < len(p["items"]):
        return False, "Choose a restaurant and something to eat first.", None
    name, price, hunger = p["items"][item_idx]
    food, fee, service, tip, total = food_total(price)
    if d.get("money", 0) < total:
        return False, f"You need ${total:,.2f} for {name.lower()} with delivery, fees and tip.", None
    d["money"] -= total
    ensure(d)["orders"] += 1
    order = {"place": p["name"], "item": name, "hunger": hunger, "total": total}
    return True, (f"Ordered {name.lower()} from {p['name']}: food ${food:,.2f}, delivery ${fee:,.2f}, "
                  f"service ${service:,.2f}, tip ${tip:,.2f}. Total ${total:,.2f}. "
                  f"About {p['minutes']} minutes. Your driver is on the way."), order


def deliver(d, order):
    """The food arrives: you eat it and feel fuller."""
    daily = d.get("daily")
    if isinstance(daily, dict) and "hunger" in daily:
        daily["hunger"] = min(100, daily["hunger"] + order["hunger"])
    return f"Ding dong! Your {order['item'].lower()} from {order['place']} is here. You eat it while it is hot."


# ---------------------------------------------------------------------------
# Uber and Lyft rides
# ---------------------------------------------------------------------------
RIDE_OPTIONS = [
    {"id": "uberx", "service": "Uber", "name": "UberX", "base": 2.50, "per_km": 1.40,
     "about": "An everyday car for up to 4 people."},
    {"id": "uber_comfort", "service": "Uber", "name": "Uber Comfort", "base": 3.50, "per_km": 1.90,
     "about": "A newer car with more legroom and a top-rated driver."},
    {"id": "uber_black", "service": "Uber", "name": "Uber Black", "base": 8.00, "per_km": 3.20,
     "about": "A black luxury car with a professional driver."},
    {"id": "lyft", "service": "Lyft", "name": "Lyft Standard", "base": 2.25, "per_km": 1.35,
     "about": "An everyday car for up to 4 people."},
    {"id": "lyft_xl", "service": "Lyft", "name": "Lyft XL", "base": 4.00, "per_km": 2.20,
     "about": "A minivan or SUV for up to 6 people."},
    {"id": "lyft_lux", "service": "Lyft", "name": "Lyft Lux", "base": 7.50, "per_km": 3.00,
     "about": "A high-end car with a top driver."},
    # 2.26.0: a taxi, also on the Home Office tab as Take a cab to work.
    {"id": "cab", "service": "Cab", "name": "Yellow Cab", "base": 3.50, "per_km": 2.10,
     "about": "A taxi with a meter. It honks when it gets to your door."},
]
RIDE_BY_ID = {r["id"]: r for r in RIDE_OPTIONS}
MIN_FARE = 7.00


def ride_price(ride_id, km):
    r = RIDE_BY_ID[ride_id]
    return round(max(MIN_FARE, r["base"] + r["per_km"] * km), 2)


def take_ride(d, ride_id, dest, km, dest_name):
    """Pay for a ride. Returns (ok, message). The arrival is done by the caller after a few seconds."""
    r = RIDE_BY_ID.get(ride_id)
    if r is None:
        return False, "Choose Uber or Lyft first."
    price = ride_price(ride_id, km)
    if d.get("money", 0) < price:
        return False, f"A {r['name']} ride to {dest_name} costs ${price:,.2f}. You do not have enough money."
    d["money"] -= price
    ensure(d)["rides"] += 1
    return True, (f"You book a {r['name']} ride to {dest_name}, {km:.1f} km, for ${price:,.2f}. "
                  f"Your driver pulls up. You get in the back and buckle up. The car drives you there.")


def ride_arrive(d, dest, dest_name):
    """You get out at the door and walk inside. Your own car stays parked where you left it."""
    c = d.get("daily", {}).get("commute")
    if isinstance(c, dict):
        c["place"] = dest
        c["stage"] = "inside"
        if dest == "work":       # you walked in on time, like after driving: the in-person bonus counts
            c["at_work_day"] = __import__("datetime").date.today().isoformat()
    return f"You arrive at {dest_name}, thank your driver, get out and walk inside. Rate them 5 stars!"


# ---------------------------------------------------------------------------
# The optional job: drive for Uber or Lyft, or deliver food for Uber Eats
# ---------------------------------------------------------------------------
GIGS = [
    {"id": "uber", "name": "Drive for Uber", "kind": "ride", "per_km": 1.10, "base": 3.00},
    {"id": "lyft", "name": "Drive for Lyft", "kind": "ride", "per_km": 1.05, "base": 3.25},
    {"id": "ubereats", "name": "Deliver food for Uber Eats", "kind": "food", "per_km": 0.90, "base": 3.50},
]
GIG_BY_ID = {g["id"]: g for g in GIGS}
RIDERS = ["Maria", "James", "Aisha", "Tom", "Priya", "Carlos", "Linda", "Kenji", "Grace", "Omar", "Ruth",
          "Daniel", "Sofia", "Marcus", "Hannah", "Luis", "Beth", "Ahmed", "Nora", "Frank"]
DROP_OFFS = ["the airport", "the Open World Mall", "City Park", "the train station", "Fresh Market Grocery",
             "the hospital", "a downtown hotel", "the football stadium", "a friend's house", "the movie theater",
             "the college campus", "the bus station", "a wedding at the church", "a job interview downtown"]


def make_gig(gig_id, rng=None):
    """A job for the Trip engine. The vehicle drives itself; you are paid when you arrive."""
    rng = rng or random
    g = GIG_BY_ID[gig_id]
    km = round(rng.uniform(2.0, 6.0), 1)
    who = rng.choice(RIDERS)
    fare = round(g["base"] + g["per_km"] * km, 2)
    tip = round(rng.choice([0, 1, 2, 3, 5]) + fare * rng.choice([0, 0.1, 0.15, 0.2]), 2)
    if g["kind"] == "food":
        place = rng.choice(FOOD_PLACES)
        item = rng.choice(place["items"])[0]
        to = f"{who}'s house"
        cargo = f"{item} from {place['name']} for {who}"
    else:
        to = rng.choice(DROP_OFFS)
        cargo = f"{who}, going to {to}"
    return {"gig": gig_id, "to": to, "km": km, "cargo": cargo, "class": 1, "pay": fare, "tip": tip,
            "rider": who, "weight": 0.1, "fragile": False, "hazard": False,
            "deadline": int(km * 1000 / (40 / 3.6) + 120)}


def gig_intro(job):
    g = GIG_BY_ID[job["gig"]]
    if g["kind"] == "food":
        return (f"New Uber Eats order: pick up {job['cargo']}. It is {job['km']:.1f} km to {job['to']}. "
                f"Pays ${job['pay']:,.2f}.")
    return (f"New {g['name'][10:]} ride request: {job['rider']} is going to {job['to']}, {job['km']:.1f} km. "
            f"Fare ${job['pay']:,.2f}. {job['rider']} gets in and buckles up.")


def finish_gig(d, job, fines=0):
    """Pay for a finished trip. Returns the message."""
    rf = ensure(d)
    g = GIG_BY_ID[job["gig"]]
    earned = round(job["pay"] + job.get("tip", 0), 2)
    d["money"] = d.get("money", 0) + earned
    rf["gigs"][job["gig"]] = rf["gigs"].get(job["gig"], 0) + 1
    rf["earned"] = round(rf["earned"] + earned, 2)
    stars = 5 if not fines else 4
    rf["stars"] = (rf["stars"] + [stars])[-50:]
    if g["kind"] == "food":
        what = f"You hand {job['rider']} the food at the door."
    else:
        what = f"{job['rider']} gets out at {job['to']}."
    tip = f" plus a ${job['tip']:,.2f} tip" if job.get("tip") else ""
    return (f"{what} You earned ${job['pay']:,.2f}{tip}, ${earned:,.2f} in all. "
            f"{job['rider']} gave you {stars} stars. Your rating is {rating(d):.2f}.")


def rating(d):
    s = ensure(d)["stars"]
    return sum(s) / len(s) if s else 5.0


def gig_summary(d):
    rf = ensure(d)
    parts = [f"{g['name']}: {rf['gigs'].get(g['id'], 0)} trips" for g in GIGS]
    return (f"{'. '.join(parts)}. Earned ${rf['earned']:,.2f} in all. Rating {rating(d):.2f} stars. "
            f"Food orders {rf['orders']}, rides taken {rf['rides']}.")
