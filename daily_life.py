"""Open World 2.17.0, the Daily Life update.

Driving to work in your own vehicle (walk out, get in, start, drive, turn off, get out, walk in),
the Mechanic tab, the Gym, the Kitchen (breakfast, lunch and dinner cooked with key presses, and a
daily menu), the Home Office with Work From Home and online job applications, IT jobs and an
Information Technology degree, a game clock (real time or a custom time), the YEAH! Store and more
stock in every shop, and the end of truck deliveries and CDL trucking.

No GTK here, so everything can be tested without a window. The phone and Windows game gets the
same data from tools/export_life.py.

Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
"""
import datetime
import time

VERSION = "2.20.0"

# ---------------------------------------------------------------------------
# No more deliveries or CDL trucking
# ---------------------------------------------------------------------------
REMOVED_ROLE_IDS = {"courier", "freight"}       # Local Parcel Courier, Commercial Route Driver
COMMERCIAL_TRUCKS = {1, 2, 3}                    # Road Hauler, Highway King, Titan XL: big rigs need a CDL
REMOVED_LESSONS = {"written", "cdl"}             # CDL Written Test, CDL Road Test

# Everyday vehicles for sale. Same shape as TRUCKS in open_world.py:
# name, class, price, top km/h, acceleration, tank litres, litres per km, colour, description
NEW_VEHICLES = [
    ("Family Sedan", 1, 9000, 160, 12.0, 55, 6.5, (0.75, 0.75, 0.80),
     "A comfortable four-door sedan for the drive to work."),
    ("Hybrid Hatchback", 1, 11000, 150, 11.0, 45, 4.2, (0.20, 0.65, 0.55),
     "A small hybrid that sips fuel."),
    ("Family Minivan", 1, 15000, 150, 10.0, 75, 8.0, (0.55, 0.15, 0.20),
     "Sliding doors and room for the whole family."),
    ("Midsize SUV", 1, 19000, 165, 12.0, 70, 8.8, (0.10, 0.10, 0.12),
     "A roomy SUV for any weather."),
]
NEW_VEHICLE_SOUNDS = ["sedan", "sedan", "diesel", "ford"]


def extend_vehicles(trucks):
    """Add the everyday vehicles to the game's vehicle list (only once)."""
    have = {t[0] for t in trucks}
    for v in NEW_VEHICLES:
        if v[0] not in have:
            trucks.append(v)


def sound_kind_for(idx, base_count=7):
    """Engine sound for vehicle number idx: the first 7 are the old list."""
    old = {4: "chevy", 5: "ford", 6: "corvette"}
    if idx < base_count:
        return old.get(idx, "truck")
    k = idx - base_count
    return NEW_VEHICLE_SOUNDS[k] if 0 <= k < len(NEW_VEHICLE_SOUNDS) else "car"


def for_sale(idx, owned):
    """Big rigs are no longer sold, but a player who already owns one keeps it."""
    return idx not in COMMERCIAL_TRUCKS or idx in owned


# ---------------------------------------------------------------------------
# New save data
# ---------------------------------------------------------------------------
def new_daily():
    return {
        "commute": {"stage": "inside", "place": "home", "at_work_day": "", "engine": False},
        "clock": {"mode": "real", "offset": 0},
        "hunger": 70, "fitness": 20, "gym_member_until": "", "gym_visits": 0, "workouts": 0,
        "menu": {"breakfast": "scrambled_eggs", "lunch": "grilled_cheese", "dinner": "spaghetti"},
        "meals_cooked": 0, "last_meal": "",
        "home_office": False, "computer_on": False, "wfh_shifts": 0, "applications": [],
        "tool_set": False, "cars": {}, "last_hunger_ts": 0.0,
    }


def ensure(d):
    """Add the 2.17.0 data to an older save."""
    base = new_daily()
    daily = d.setdefault("daily", {})
    for k, v in base.items():
        if k not in daily:
            daily[k] = v
    for k, v in base["commute"].items():
        daily["commute"].setdefault(k, v)
    for k, v in base["menu"].items():
        daily["menu"].setdefault(k, v)
    if not daily.get("last_hunger_ts"):
        daily["last_hunger_ts"] = time.time()
    return daily


# ---------------------------------------------------------------------------
# Game clock: real time or a time you choose
# ---------------------------------------------------------------------------
def game_now(d, real_now=None):
    real = time.time() if real_now is None else real_now
    c = d.get("daily", {}).get("clock", {})
    off = c.get("offset", 0) if c.get("mode") == "custom" else 0
    return datetime.datetime.fromtimestamp(real + off)


def set_custom_time(d, hour, minute, real_now=None):
    """Make the game clock read hour:minute right now, then keep running from there."""
    real = time.time() if real_now is None else real_now
    if not (0 <= int(hour) <= 23 and 0 <= int(minute) <= 59):
        return False, "Choose an hour from 0 to 23 and minutes from 0 to 59."
    now = datetime.datetime.fromtimestamp(real)
    want = now.replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
    c = ensure(d)["clock"]
    c["mode"] = "custom"
    c["offset"] = (want - now).total_seconds()
    return True, f"Game clock set. {clock_text(d, real)}"


def set_real_time(d, real_now=None):
    c = ensure(d)["clock"]
    c["mode"] = "real"
    c["offset"] = 0
    return True, f"Game clock follows real time. {clock_text(d, real_now)}"


def time_words(dt):
    h = dt.hour % 12 or 12
    part = ("at night" if dt.hour < 5 else "in the morning" if dt.hour < 12 else
            "in the afternoon" if dt.hour < 17 else "in the evening" if dt.hour < 21 else "at night")
    return f"{h}:{dt.minute:02d} {part}"


def clock_text(d, real_now=None):
    dt = game_now(d, real_now)
    mode = "custom time" if d.get("daily", {}).get("clock", {}).get("mode") == "custom" else "real time"
    return f"It is {time_words(dt)}, {dt.strftime('%A')}, {mode}."


def meal_for_time(dt):
    if 4 <= dt.hour < 11:
        return "breakfast"
    if 11 <= dt.hour < 16:
        return "lunch"
    if 16 <= dt.hour < 22:
        return "dinner"
    return "snack"


# ---------------------------------------------------------------------------
# Hunger
# ---------------------------------------------------------------------------
HUNGER_DROP_SECONDS = 360     # one point every 6 real minutes


def hunger_tick(d, now=None):
    daily = ensure(d)
    now = time.time() if now is None else now
    last = daily.get("last_hunger_ts") or now
    pts = int((now - last) // HUNGER_DROP_SECONDS)
    if pts > 0:
        daily["hunger"] = max(0, daily["hunger"] - pts)
        daily["last_hunger_ts"] = last + pts * HUNGER_DROP_SECONDS
    return daily["hunger"]


def hunger_words(h):
    if h >= 80:
        return "full"
    if h >= 55:
        return "satisfied"
    if h >= 30:
        return "getting hungry"
    if h >= 10:
        return "hungry"
    return "starving"


# ---------------------------------------------------------------------------
# Step tasks: press the right key for each step (cooking, mechanic work, workouts, office work)
# ---------------------------------------------------------------------------
def step(key, prompt, sound, done):
    return {"key": key, "prompt": prompt, "sound": sound, "done": done}


KEY_NAMES = {"space": "Space", "enter": "Enter"}


def key_name(k):
    return KEY_NAMES.get(k, k.upper())


def new_task(kind, item_id, title, steps):
    return {"kind": kind, "id": item_id, "title": title, "steps": steps, "pos": 0, "misses": 0}


def task_prompt(task):
    s = task["steps"][task["pos"]]
    return f"Step {task['pos'] + 1} of {len(task['steps'])}: {s['prompt']} Press {key_name(s['key'])}."


def task_press(task, key):
    """Press a key during a task. Returns (status, step) where status is 'ok', 'done' or 'wrong'."""
    s = task["steps"][task["pos"]]
    key = (key or "").lower()
    if key != s["key"]:
        task["misses"] += 1
        return "wrong", s
    task["pos"] += 1
    return ("done" if task["pos"] >= len(task["steps"]) else "ok"), s


# ---------------------------------------------------------------------------
# Drive tab: your commute
# ---------------------------------------------------------------------------
# stage: inside (in a building), at_vehicle (standing by it), seated (engine off), running (engine on)
DESTINATIONS = [
    ("work", "Work"), ("home", "Home"), ("gym", "Iron Valley Gym"), ("mall", "Open World Mall"),
    ("grocery", "Fresh Market Grocery"), ("mechanic", "Mechanic shop"), ("church", "Church"),
    ("park", "City Park"),
]
PLACE_NAMES = dict(DESTINATIONS)
COMMUTE_KM = {"work": 4.0, "home": 4.0, "gym": 2.5, "mall": 3.5, "grocery": 2.0, "mechanic": 2.5,
              "church": 2.0, "park": 3.0}
ONSITE_BONUS = 0.10           # 10 percent more for a shift worked in person after driving in


def place_name(place, employer=""):
    if place == "work" and employer:
        return employer
    return PLACE_NAMES.get(place, place)


def commute_status(d, vehicle, employer=""):
    c = ensure(d)["commute"]
    where = place_name(c["place"], employer)
    st = c["stage"]
    if st == "inside":
        nxt = "Next: walk out to your vehicle."
        return f"You are inside at {where}. Your {vehicle} is parked outside. {nxt}"
    if st == "at_vehicle":
        return f"You are standing beside your {vehicle} at {where}. Next: get in, or walk inside."
    if st == "seated":
        return f"You are sitting in your {vehicle} at {where} with the engine off. Next: start the engine, or get out."
    return f"Your {vehicle} is running at {where}. Next: choose where to drive, or turn off the engine."


def commute_action(d, action, vehicle="vehicle", employer="", today=None):
    """One step of the commute. Returns (ok, message, sounds). Sounds are (name, delay ms) pairs."""
    c = ensure(d)["commute"]
    st = c["stage"]
    here = place_name(c["place"], employer)
    if action == "walk_out":
        if st in ("seated", "running"):
            return False, "You are in your vehicle. Get out first, or drive somewhere.", []
        if st != "inside":
            return False, "You are already outside beside your vehicle. Get in, or walk inside.", []
        c["stage"] = "at_vehicle"
        return True, (f"You walk outside to your {vehicle} and take out your keys."), [
            ("door_open", 0), ("door_close", 700), ("footstep", 1200), ("footstep_2", 1650),
            ("footstep_3", 2100), ("footstep_4", 2550), ("keys_jingle", 3000)]
    if action == "get_in":
        if st != "at_vehicle":
            return False, ("Walk out to your vehicle first." if st == "inside" else "You are already in your vehicle."), []
        c["stage"] = "seated"
        return True, (f"You unlock your {vehicle}, open the door, sit down, close the door and buckle your seat belt."), [
            ("door_unlock", 0), ("car_door_out", 500), ("seat_belt", 2200)]
    if action == "start":
        if st != "seated":
            return False, ("Get in your vehicle first." if st in ("inside", "at_vehicle") else "The engine is already running."), []
        c["stage"] = "running"
        c["engine"] = True
        return True, f"You turn the key. The engine of your {vehicle} starts.", [("engine_start", 0)]
    if action == "turn_off":
        if st != "running":
            return False, "The engine is not running.", []
        c["stage"] = "seated"
        c["engine"] = False
        return True, f"You put it in park and turn off the engine at {here}.", [("engine_off", 0), ("keys_jingle", 1600)]
    if action == "get_out":
        if st == "running":
            return False, "Turn off the engine before you get out.", []
        if st != "seated":
            return False, "You are not in your vehicle.", []
        c["stage"] = "at_vehicle"
        return True, f"You unbuckle, get out of your {vehicle}, close the door and lock it.", [
            ("seat_belt", 0), ("car_door_in", 400), ("door_lock", 2600)]
    if action == "walk_in":
        if st != "at_vehicle":
            return False, ("You are already inside." if st == "inside" else "Get out of your vehicle first."), []
        c["stage"] = "inside"
        msg = f"You walk from the parking lot into {here}."
        if c["place"] == "work":
            c["at_work_day"] = today or datetime.date.today().isoformat()
            msg += " You clock in on time. Work your shift on the Jobs tab for a 10 percent in-person bonus."
        return True, msg, [("footstep", 0), ("footstep_2", 450), ("footstep_3", 900), ("footstep_4", 1350),
                           ("footstep_5", 1800), ("door_open", 2300), ("door_close", 3100)]
    return False, "Unknown step.", []


def can_drive(d):
    c = ensure(d)["commute"]
    if c["stage"] != "running":
        steps = {"inside": "walk out to your vehicle, get in and start the engine",
                 "at_vehicle": "get in and start the engine", "seated": "start the engine"}[c["stage"]]
        return False, f"Before you drive, {steps}."
    return True, ""


def commute_job(d, dest, from_city, employer=""):
    """A drive for the Trip engine: no cargo and no pay."""
    km = COMMUTE_KM.get(dest, 3.0)
    return {"commute": True, "dest": dest, "to": place_name(dest, employer), "km": km,
            "cargo": f"Drive to {place_name(dest, employer)}", "class": 1, "pay": 0, "weight": 0.1,
            "fragile": False, "hazard": False, "deadline": int(km * 1000 / (40 / 3.6) + 60), "city": from_city}


def arrive(d, dest):
    c = ensure(d)["commute"]
    c["place"] = dest
    c["stage"] = "running"


def onsite_today(d, today=None):
    c = ensure(d)["commute"]
    return c.get("at_work_day") == (today or datetime.date.today().isoformat()) and c["place"] == "work" \
        and c["stage"] == "inside"


# ---------------------------------------------------------------------------
# Vehicle wear and the Mechanic tab
# ---------------------------------------------------------------------------
PARTS = [("oil", "Engine oil"), ("tires", "Tires"), ("brakes", "Brake pads"), ("battery", "Battery"),
         ("filter", "Air filter"), ("clean", "Clean and shiny")]
WEAR_PER_KM = {"oil": 1.2, "tires": 0.5, "brakes": 0.7, "filter": 0.6, "clean": 2.0}
TOOL_SET_PRICE = 150


def car_state(d, idx):
    cars = ensure(d)["cars"]
    st = cars.setdefault(str(idx), {})
    for k, _n in PARTS:
        st.setdefault(k, 100)
    return st


def wear(d, idx, km, starts=1):
    st = car_state(d, idx)
    for k, per in WEAR_PER_KM.items():
        st[k] = max(0, round(st[k] - per * km, 1))
    st["battery"] = max(0, round(st["battery"] - 0.5 * starts, 1))
    return st


def condition_words(v):
    if v >= 80:
        return "good"
    if v >= 50:
        return "fair"
    if v >= 25:
        return "worn"
    return "needs work now"


def condition_text(d, idx, name, damage):
    st = car_state(d, idx)
    parts = ", ".join(f"{n} {st[k]:.0f} percent, {condition_words(st[k])}" for k, n in PARTS)
    return f"{name}: body damage {damage:.0f} percent. {parts}."


def warnings(d, idx):
    st = car_state(d, idx)
    return [n for k, n in PARTS if k != "clean" and st[k] < 25]


MECHANIC_JOBS = [
    {"id": "oil", "name": "Oil change", "part": "oil", "diy": 45, "shop": 95, "steps": [
        step("j", "Jack up the car and set the jack stands.", "ratchet_big", "The car is up on stands."),
        step("w", "Loosen the drain plug with your wrench.", "ratchet", "The drain plug is loose."),
        step("d", "Drain the old oil into the pan.", "glug", "The old oil drains out."),
        step("f", "Spin off the old filter and put on the new one.", "ratchet", "New oil filter on."),
        step("o", "Pour in five quarts of new oil.", "glug", "Fresh oil is in."),
        step("l", "Lower the car and check the dipstick.", "air_compressor", "The oil level is full.")]},
    {"id": "tires", "name": "New tires and rotation", "part": "tires", "diy": 420, "shop": 620, "steps": [
        step("j", "Lift the car on the jack.", "ratchet_big", "The car is lifted."),
        step("i", "Take off the lug nuts with the impact wrench.", "impact_wrench", "The lug nuts are off."),
        step("t", "Put on the new tire.", "cab_close", "The new tire is on the hub."),
        step("a", "Fill the tire with air.", "air_compressor", "The tire is at the right pressure."),
        step("i", "Tighten the lug nuts with the impact wrench.", "impact_wrench_2", "All lug nuts are tight."),
        step("l", "Lower the car.", "ratchet_big", "The car is back on the ground.")]},
    {"id": "brakes", "name": "Brake pads", "part": "brakes", "diy": 80, "shop": 240, "steps": [
        step("j", "Jack up the car.", "ratchet_big", "The car is up."),
        step("i", "Take off the wheel with the impact wrench.", "impact_wrench", "The wheel is off."),
        step("c", "Remove the brake caliper bolts.", "ratchet", "The caliper is off."),
        step("p", "Slide in the new brake pads.", "gear", "New pads are in."),
        step("c", "Bolt the caliper back on.", "ratchet", "The caliper is tight."),
        step("i", "Put the wheel back on.", "impact_wrench_2", "The wheel is on and tight.")]},
    {"id": "battery", "name": "New battery", "part": "battery", "diy": 130, "shop": 190, "steps": [
        step("h", "Open the hood.", "cab_open", "The hood is open."),
        step("n", "Unbolt the negative cable first.", "ratchet", "The negative cable is off."),
        step("b", "Lift out the old battery and set in the new one.", "heavy_hit", "The new battery is in."),
        step("n", "Bolt the cables back on.", "ratchet", "The cables are tight."),
        step("h", "Close the hood.", "hood_close", "The hood is closed.")]},
    {"id": "filter", "name": "Air filter", "part": "filter", "diy": 20, "shop": 55, "steps": [
        step("h", "Open the hood.", "cab_open", "The hood is open."),
        step("u", "Unclip the air box and take out the dirty filter.", "gear", "The old filter is out."),
        step("f", "Drop in the clean filter and clip the box shut.", "gear", "The new filter is in."),
        step("h", "Close the hood.", "hood_close", "The hood is closed.")]},
    {"id": "wash", "name": "Wash and wax", "part": "clean", "diy": 8, "shop": 30, "steps": [
        step("r", "Rinse the car with the hose.", "sink_faucet", "The car is rinsed."),
        step("s", "Scrub it with soapy water.", "splash", "Soap all over."),
        step("r", "Rinse off the soap.", "sink_faucet", "The soap is gone."),
        step("w", "Wipe on the wax and buff it.", "block", "Your car shines.")]},
    {"id": "body", "name": "Fix body damage", "part": "damage", "diy": 0, "shop": 0, "steps": [
        step("h", "Hammer out the dents.", "build_hammer", "The dents are out."),
        step("s", "Sand the panel smooth.", "build_saw", "The panel is smooth."),
        step("p", "Spray the new paint with the air compressor.", "air_compressor", "Fresh paint is on."),
        step("b", "Buff the paint until it shines.", "block", "It looks like new.")]},
]
BODY_DIY_PER_PERCENT = 25
BODY_SHOP_PER_PERCENT = 45


def find_mech_job(jid):
    return next((j for j in MECHANIC_JOBS if j["id"] == jid), None)


def mech_cost(job, diy, damage=0):
    if job["id"] == "body":
        return round(damage * (BODY_DIY_PER_PERCENT if diy else BODY_SHOP_PER_PERCENT), 2)
    return job["diy"] if diy else job["shop"]


def mech_finish(d, idx, job):
    if job["part"] == "damage":
        return
    car_state(d, idx)[job["part"]] = 100


# ---------------------------------------------------------------------------
# The Gym
# ---------------------------------------------------------------------------
GYM_NAME = "Iron Valley Gym"
GYM_DAY_PASS = 12
GYM_MONTH = 45
GYM_EQUIPMENT = [
    {"id": "treadmill", "name": "Treadmill", "sound": "gym_treadmill", "fitness": 4, "energy": 10, "health": 3,
     "rounds": ["You warm up at a brisk walk, 3 miles an hour.", "You speed up to a jog, 5 miles an hour.",
                "You run at 6 miles an hour. Your feet pound the belt.", "You push the incline up for a hill.",
                "You slow to a cool-down walk."]},
    {"id": "bike", "name": "Exercise bike", "sound": "gym_bike", "fitness": 4, "energy": 9, "health": 3,
     "rounds": ["You start pedaling at an easy pace.", "You turn up the resistance.", "You stand up and pedal hard.",
                "You sprint for thirty seconds.", "You pedal slowly to cool down."]},
    {"id": "rower", "name": "Rowing machine", "sound": "gym_rower", "fitness": 5, "energy": 11, "health": 3,
     "rounds": ["You strap in your feet and take easy strokes. The water tank swishes.", "You find a steady rhythm.",
                "You pull harder. The water churns.", "You row a fast 500 meters.", "You glide through slow strokes."]},
    {"id": "weights", "name": "Dumbbells and weight bench", "sound": "gym_weights", "fitness": 5, "energy": 10, "health": 2,
     "rounds": ["You pick up a pair of 25 pound dumbbells.", "You do 12 bicep curls.", "You lie on the bench and press 10 reps.",
                "You do shoulder presses.", "You set the dumbbells back on the rack."]},
    {"id": "bag", "name": "Punching bag", "sound": "punch", "fitness": 4, "energy": 10, "health": 2,
     "rounds": ["You wrap your hands and put on gloves.", "You throw jabs.", "You throw combinations, left and right.",
                "You finish with hard hooks.", "You shake out your arms."]},
    {"id": "stretch", "name": "Stretching and yoga mat", "sound": "gym_breath", "fitness": 2, "energy": -4, "health": 3,
     "rounds": ["You roll out a mat and breathe slowly.", "You stretch your legs.", "You hold a plank.",
                "You stretch your back and shoulders.", "You lie still and breathe."]},
]


def find_equipment(eid):
    return next((e for e in GYM_EQUIPMENT if e["id"] == eid), None)


def gym_member(d, today=None):
    until = ensure(d).get("gym_member_until", "")
    return bool(until) and until >= (today or datetime.date.today().isoformat())


def gym_join(d, monthly, today=None):
    """Pay for a day pass or a month. Returns the price."""
    daily = ensure(d)
    day = datetime.date.fromisoformat(today) if today else datetime.date.today()
    if monthly:
        start = max(day, datetime.date.fromisoformat(daily["gym_member_until"]) + datetime.timedelta(days=1)) \
            if daily.get("gym_member_until") else day
        daily["gym_member_until"] = (start + datetime.timedelta(days=29)).isoformat()
        return GYM_MONTH
    daily["gym_member_until"] = max(daily.get("gym_member_until", ""), day.isoformat())
    return GYM_DAY_PASS


def workout_task(eq):
    steps = [step("space", text + " Keep going.", eq["sound"], text) for text in eq["rounds"]]
    return new_task("gym", eq["id"], eq["name"], steps)


def finish_workout(d, eq, life=None):
    daily = ensure(d)
    daily["fitness"] = min(100, daily["fitness"] + eq["fitness"])
    daily["workouts"] += 1
    daily["hunger"] = max(0, daily["hunger"] - 6)
    if life is not None:
        life["energy"] = max(0, min(100, life["energy"] - eq["energy"]))
        life["health"] = max(0, min(100, life["health"] + eq["health"]))
        life["mental"] = max(0, min(100, life["mental"] + 3))
    return (f"Workout done on the {eq['name'].lower()}. Fitness {daily['fitness']} of 100. "
            f"You feel {'stronger' if eq['fitness'] >= 4 else 'loose and calm'}.")


# ---------------------------------------------------------------------------
# The Kitchen: cook breakfast, lunch and dinner with key presses
# ---------------------------------------------------------------------------
def recipe(rid, name, meal, cost, hunger, energy, health, steps):
    return {"id": rid, "name": name, "meal": meal, "cost": cost, "hunger": hunger, "energy": energy,
            "health": health, "steps": steps}


RECIPES = [
    recipe("scrambled_eggs", "Scrambled eggs and toast", "breakfast", 4, 35, 12, 2, [
        step("f", "Open the fridge and take out eggs and butter.", "fridge_open", "You have eggs and butter."),
        step("s", "Light the stove.", "cook_stove", "The burner is lit."),
        step("c", "Crack the eggs into the pan.", "cook_egg", "The eggs sizzle in the butter."),
        step("t", "Put bread in the toaster.", "toaster", "The toast pops up."),
        step("p", "Put it on a plate and sit down to eat.", "cook_plate", "Breakfast is served.")]),
    recipe("pancakes", "Pancakes with syrup", "breakfast", 5, 40, 14, 0, [
        step("m", "Mix the batter with the hand mixer.", "cook_mixer", "The batter is smooth."),
        step("s", "Light the stove.", "cook_stove", "The griddle heats up."),
        step("p", "Pour the batter in the pan.", "cook_fry", "The pancakes bubble."),
        step("f", "Flip the pancakes.", "cook_fry_2", "Golden brown on both sides."),
        step("e", "Stack them on a plate with syrup.", "cook_plate", "Breakfast is served.")]),
    recipe("oatmeal", "Oatmeal with berries and coffee", "breakfast", 3, 30, 10, 4, [
        step("k", "Fill the kettle and switch it on.", "cook_kettle", "The water is hot."),
        step("o", "Pour hot water over the oats.", "coffee_pour", "The oats soak it up."),
        step("b", "Wash the berries in the sink.", "sink_faucet", "Fresh berries on top."),
        step("c", "Pour a cup of coffee.", "coffee_pour", "Coffee is ready."),
        step("e", "Sit down to eat.", "cook_plate", "Breakfast is served.")]),
    recipe("grilled_cheese", "Grilled cheese and tomato soup", "lunch", 5, 40, 12, 1, [
        step("b", "Butter the bread and add cheese.", "cook_bread", "Two sandwiches ready to grill."),
        step("s", "Light the stove.", "cook_stove", "The pan is hot."),
        step("g", "Grill the sandwiches.", "cook_fry_2", "Crispy and melty."),
        step("m", "Warm the soup in the microwave.", "microwave", "The soup is hot."),
        step("e", "Put it on the table and eat.", "cook_plate", "Lunch is served.")]),
    recipe("turkey_sandwich", "Turkey sandwich and salad", "lunch", 6, 35, 11, 4, [
        step("f", "Take the turkey and lettuce from the fridge.", "fridge_open", "You have everything."),
        step("c", "Chop the lettuce and tomato.", "cook_chop", "The salad is chopped."),
        step("b", "Slice the bread.", "cook_bread", "Fresh slices."),
        step("a", "Assemble the sandwich.", "cook_plate", "It looks good."),
        step("e", "Sit down and eat.", "silverware", "Lunch is served.")]),
    recipe("chicken_salad", "Chicken salad bowl", "lunch", 7, 32, 12, 6, [
        step("c", "Chop the vegetables.", "cook_chop_2", "A pile of fresh vegetables."),
        step("s", "Light the stove.", "cook_stove", "The pan is hot."),
        step("g", "Sear the chicken.", "cook_saute", "The chicken is cooked through."),
        step("t", "Toss it all together.", "cook_plate", "Your bowl is ready."),
        step("e", "Eat.", "silverware", "Lunch is served.")]),
    recipe("spaghetti", "Spaghetti with meat sauce", "dinner", 8, 50, 16, 3, [
        step("w", "Fill a pot with water at the sink.", "sink_faucet", "The pot is full."),
        step("s", "Light the stove and bring it to a boil.", "cook_boil", "The water is boiling."),
        step("p", "Add the pasta.", "cook_boil", "The pasta cooks."),
        step("m", "Brown the meat and add the sauce.", "cook_fry", "The sauce smells great."),
        step("d", "Drain the pasta and serve dinner.", "cook_plate", "Dinner is served.")]),
    recipe("baked_chicken", "Baked chicken with vegetables", "dinner", 10, 50, 15, 6, [
        step("c", "Chop the potatoes and carrots.", "cook_chop", "The vegetables are cut."),
        step("o", "Turn on the oven.", "cook_oven", "The oven heats up."),
        step("b", "Put the pan of chicken in to bake.", "cook_oven", "It bakes."),
        step("t", "Set the kitchen timer.", "cook_timer", "Ding! It is done."),
        step("e", "Serve dinner.", "cook_plate", "Dinner is served.")]),
    recipe("tacos", "Beef tacos", "dinner", 9, 45, 14, 3, [
        step("s", "Light the stove.", "cook_stove", "The skillet is hot."),
        step("m", "Brown the beef with taco spices.", "cook_saute", "The beef is cooked."),
        step("c", "Chop lettuce, tomato and onion.", "cook_chop_2", "The toppings are ready."),
        step("w", "Warm the tortillas.", "cook_fry_2", "Soft warm tortillas."),
        step("e", "Build your tacos and eat.", "cook_plate", "Dinner is served.")]),
    recipe("stir_fry", "Vegetable stir fry with rice", "dinner", 7, 45, 14, 7, [
        step("w", "Rinse the rice and start it cooking.", "sink_faucet", "The rice is on."),
        step("c", "Chop the peppers, broccoli and onion.", "cook_chop", "The vegetables are cut."),
        step("s", "Light the stove.", "cook_stove", "The wok is hot."),
        step("f", "Stir fry the vegetables.", "cook_saute", "Bright and crisp."),
        step("e", "Serve it over rice.", "cook_plate", "Dinner is served.")]),
    recipe("popcorn", "Microwave popcorn", "snack", 2, 12, 4, 0, [
        step("m", "Put the bag in the microwave.", "microwave", "It is popping."),
        step("p", "Pour it into a bowl.", "popcorn", "Snack time.")]),
    recipe("fruit_bowl", "Fruit bowl", "snack", 3, 15, 6, 4, [
        step("w", "Wash the fruit.", "sink_faucet", "Clean fruit."),
        step("c", "Cut it up.", "cook_chop_2", "A bowl of fruit.")]),
]
MEALS = ["breakfast", "lunch", "dinner", "snack"]


def find_recipe(rid):
    return next((r for r in RECIPES if r["id"] == rid), None)


def recipes_for(meal):
    return [r for r in RECIPES if r["meal"] == meal]


def cook_task(r):
    return new_task("cook", r["id"], r["name"], r["steps"])


def set_menu(d, meal, rid):
    r = find_recipe(rid)
    if not r or r["meal"] != meal:
        return False, "That dish is not for that meal."
    ensure(d)["menu"][meal] = rid
    return True, f"{meal.capitalize()} on today's menu: {r['name']}."


def menu_text(d):
    m = ensure(d)["menu"]
    return "; ".join(f"{meal.capitalize()}: {find_recipe(m[meal])['name']}"
                     for meal in ("breakfast", "lunch", "dinner") if find_recipe(m.get(meal, ""))) + "."


def next_menu_recipe(d, real_now=None):
    meal = meal_for_time(game_now(d, real_now))
    if meal == "snack":
        return find_recipe("popcorn")
    return find_recipe(ensure(d)["menu"][meal])


def finish_meal(d, r, life=None, real_now=None):
    daily = ensure(d)
    daily["hunger"] = min(100, daily["hunger"] + r["hunger"])
    daily["meals_cooked"] += 1
    daily["last_meal"] = f"{r['name']} at {time_words(game_now(d, real_now))}"
    if life is not None:
        life["energy"] = max(0, min(100, life["energy"] + r["energy"]))
        life["health"] = max(0, min(100, life["health"] + r["health"]))
    return f"You ate {r['name'].lower()}. You feel {hunger_words(daily['hunger'])}."


# ---------------------------------------------------------------------------
# Home office, Work From Home and applying for jobs online
# ---------------------------------------------------------------------------
HOME_OFFICE_PRICE = 1500
HOME_OFFICE_ITEMS = "a desk, an office chair, a computer with two monitors, a headset, a webcam and a printer"
REMOTE_CATEGORIES = {"office", "it"}
REMOTE_ROLE_IDS = {"accountant", "marketing", "software_dev", "accessibility_eng"}


def remote_ok(role):
    if not role:
        return False
    if "remote" in role:
        return bool(role["remote"])
    return role.get("category") in REMOTE_CATEGORIES or role.get("id") in REMOTE_ROLE_IDS or bool(role.get("remote"))


WFH_STEPS = [
    step("l", "Log in to your work computer.", "typing_slow", "You are logged in."),
    step("e", "Read your work email.", "mouse_click", "Inbox cleared."),
    step("m", "Join the morning video meeting.", "phone_ring", "The team says good morning."),
    step("t", "Type up today's work.", "typing_fast", "The work is done."),
    step("p", "Print the report.", "office_printer", "The report prints."),
    step("s", "Save and send everything.", "mouse_double", "Sent. Your shift is done."),
]
IT_WFH_STEPS = [
    step("l", "Log in to the help desk system.", "typing_slow", "You are logged in."),
    step("t", "Open the first support ticket.", "mouse_click", "A user cannot print."),
    step("r", "Connect to their computer remotely and fix the printer driver.", "typing_fast", "Fixed."),
    step("p", "Reset a password for another user.", "typing_slow", "Password reset."),
    step("n", "Check the network and update the server.", "computer_on", "Everything is up to date."),
    step("s", "Close your tickets and sign off.", "mouse_double", "All tickets closed."),
]


def wfh_task(role):
    it = bool(role) and role.get("category") == "it"
    own = role.get("wfh_steps") if role else None      # 2.29.3: Aqua Sona has its own steps
    return new_task("wfh", role["id"] if role else "", "Work from home shift", own or (IT_WFH_STEPS if it else WFH_STEPS))


APPLY_STEPS = [
    step("o", "Open the job listing.", "mouse_click", "You read the job listing."),
    step("r", "Upload your resume.", "mouse_double", "Resume attached."),
    step("t", "Type your cover letter.", "typing_fast", "Cover letter written."),
    step("s", "Submit the application.", "mouse_click", "Application sent."),
]


def apply_task(role):
    return new_task("apply", role["id"], f"Apply online: {role['title']}", APPLY_STEPS)


def record_application(d, role, when=None):
    apps = ensure(d)["applications"]
    apps.insert(0, f"{role['title']} at {role['employer']}, {when or datetime.date.today().isoformat()}")
    del apps[20:]


# ---------------------------------------------------------------------------
# IT jobs and the Information Technology degree
# ---------------------------------------------------------------------------
IT_DEGREE = "Associate of Applied Science in Information Technology"
IT_MAJOR = {"id": "it", "name": "Information Technology", "degree": IT_DEGREE, "professor": "Professor Okafor",
            "courses": [
                {"name": "IT 101: Computer Hardware and Help Desk", "lessons": [
                    ["The CPU is the processor that runs programs. RAM is short-term memory that is cleared when the computer turns off.",
                     "What is cleared when a computer turns off?", "RAM", "The hard drive", "The keyboard"],
                    ["At a help desk, start with the simple questions: is it plugged in, is it turned on, have you restarted it?",
                     "What should a help desk check first?", "The simple things, like power and a restart",
                     "Replace the computer", "Call the president"],
                    ["A ticket system keeps track of every problem, who reported it, and what was done to fix it.",
                     "What does a ticket system keep track of?", "Problems and how they were fixed", "Paychecks", "Parking spaces"]]},
                {"name": "IT 140: Networking Basics", "lessons": [
                    ["An IP address is a number that identifies a device on a network, like a street address for a house.",
                     "What is an IP address like?", "A street address for a device", "A password", "A screen size"],
                    ["A router connects networks together and sends data to the right place. Wi-Fi is a wireless connection to it.",
                     "What does a router do?", "Connects networks and sends data to the right place", "Prints pages", "Cools the computer"],
                    ["If a whole office loses the internet, check the router and the internet connection before each computer.",
                     "A whole office lost the internet. What do you check first?", "The router and the internet connection",
                     "Each mouse", "The coffee maker"]]},
                {"name": "IT 210: Security and Accessibility", "lessons": [
                    ["A strong password is long and unique. Two-factor sign-in adds a code from your phone.",
                     "What makes a password strong?", "It is long and unique", "It is your birthday", "It is password123"],
                    ["Phishing is a fake message that tries to trick you into giving away a password. Never click links in surprise emails.",
                     "What is phishing?", "A fake message that tries to steal your password", "A fishing trip", "A backup"],
                    ["Screen readers like NVDA and Orca read the screen aloud. Every button needs a clear name so they can read it.",
                     "Why does every button need a clear name?", "So screen readers can read it", "To look pretty", "To save power"]]},
            ]}


def _it_role(rid, title, employer, pay, desc, tasks, degree=None, remote=True, sound="typing_fast"):
    r = {"id": rid, "title": title, "employer": employer, "pay": pay, "category": "it", "field": "it",
         "sound": sound, "tasks": tasks, "remote": remote}
    r["desc"] = (f"{desc} {'$' + format(pay, ',')} per shift. "
                 + (f"Requires {degree}." if degree else "No degree needed.")
                 + (" Can work from home." if remote else " On site only."))
    if degree:
        r["degree"] = degree
    return r


IT_ROLES = [
    _it_role("it_help_desk", "IT Help Desk Technician", "Open World Tech Support", 260,
             "Answer calls and tickets and help people fix their computers.",
             ["You helped a teacher get her projector working again.", "You reset eight passwords and fixed a frozen laptop."]),
    _it_role("it_desktop_support", "Desktop Support Specialist", "Granite City Tech Hub", 300,
             "Set up new computers, printers and accounts for the office.",
             ["You set up three new laptops for new employees.", "You replaced a broken monitor and fixed the office printer."]),
    _it_role("computer_repair", "Computer Repair Technician", "Byte Fix Computer Repair", 240,
             "Repair laptops and desktops at the shop counter.",
             ["You replaced a cracked laptop screen.", "You removed a virus and backed up a customer's photos."],
             remote=False, sound="ratchet"),
    _it_role("network_admin", "Network Administrator", "Municipal Bank", 640,
             "Keep the bank's network, Wi-Fi and servers running.",
             ["You upgraded the branch Wi-Fi with no downtime.", "You fixed a router problem that slowed the whole floor."],
             degree=IT_DEGREE),
    _it_role("systems_admin", "Systems Administrator", "Maple Ridge General Hospital", 700,
             "Look after the hospital's servers, backups and accounts.",
             ["You tested last night's backups and patched the servers.", "You set up accounts for twelve new nurses."],
             degree=IT_DEGREE),
    _it_role("cyber_analyst", "Cybersecurity Analyst", "Granite City Tech Hub", 780,
             "Watch for attacks, stop phishing and keep data safe.",
             ["You caught a phishing email before anyone clicked it.", "You turned on two-factor sign-in for the whole company."],
             degree=IT_DEGREE),
]
IT_INTERVIEW = [
    ["A user says their computer is slow. What do you try first?", "Restart it and check what is running",
     "Buy a new computer", "Ignore it", "Unplug the monitor"],
    ["Someone emails asking for your password. What do you do?", "Never share it and report the email",
     "Send it right away", "Post it on the wall", "Change it to 1234"],
    ["What is a ticket at a help desk?", "A record of a problem and how it was fixed", "A movie ticket", "A parking fine",
     "A bus pass"],
    ["Why should you write down every fix?", "So the next person can solve it faster", "It wastes time", "Nobody reads it",
     "To fill paper"],
    ["What makes a password strong?", "Long and unique", "Your pet's name", "Short and simple", "The word password"],
]


# ---------------------------------------------------------------------------
# More shops: the YEAH! Store, Kitchen Corner, PC Planet, and more stock everywhere
# ---------------------------------------------------------------------------
def _i(name, price, desc, **fx):
    it = {"name": name, "price": price, "desc": desc}
    it.update(fx)
    return it


NEW_MALL_STORES = [
    {"id": "yeah", "name": "YEAH! Store", "kind": "Everything store", "sound": "store_scan", "scene": "store_supermarket",
     "items": [
         _i("YEAH! Wireless Earbuds", 59, "Clear sound and a charging case.", mental=3),
         _i("YEAH! 55 Inch Smart TV", 380, "Movies and shows at home.", furniture=True, mental=6),
         _i("YEAH! Air Fryer", 79, "Crispy food with less oil.", mental=2),
         _i("YEAH! Coffee Maker", 45, "Twelve cups at a time.", energy=4),
         _i("YEAH! Blender", 39, "Smoothies and soups.", health=2),
         _i("YEAH! Cookware Set, 10 Pieces", 99, "Pots and pans for the Kitchen tab.", mental=2),
         _i("YEAH! Mechanic Tool Set", 150, "Wrenches, sockets, a jack and stands. Lets you work on your own car.",
            tool_set=True),
         _i("YEAH! Yoga Mat", 20, "Stretch at home.", health=2),
         _i("YEAH! Adjustable Dumbbells", 120, "A home gym in one pair.", health=3),
         _i("YEAH! Office Chair", 140, "Good for long work-from-home days.", furniture=True, mental=2),
         _i("YEAH! Laptop", 650, "Fast laptop for school and work.", mental=4),
         _i("YEAH! Printer", 89, "Print, scan and copy.", furniture=True),
         _i("YEAH! Board Game Night Pack", 35, "Three family board games.", mental=5, care=6),
         _i("YEAH! Snack Variety Box", 18, "Chips, crackers and cookies.", energy=3),
         _i("YEAH! Bath Towel Set", 40, "Soft and fluffy.", mental=1),
         _i("YEAH! Phone Charger, Fast", 25, "Charges your phone fast."),
         _i("YEAH! Gift Card", 50, "A gift for a friend.", gift=True),
         _i("YEAH! Robot Vacuum", 220, "Cleans the floors while you work.", furniture=True, mental=3),
     ]},
    {"id": "kitchen", "name": "Kitchen Corner", "kind": "Cookware", "sound": "dishes", "items": [
        _i("Chef's Knife", 60, "A sharp, balanced knife.", mental=1),
        _i("Cast Iron Skillet", 45, "Lasts a lifetime.", mental=1),
        _i("Stand Mixer", 280, "Breads, cakes and cookies.", mental=3),
        _i("Rice Cooker", 55, "Perfect rice every time."),
        _i("Spice Rack, 20 Spices", 40, "Flavor for every meal.", mental=2),
        _i("Dinnerware Set for Eight", 120, "Plates, bowls and mugs.", furniture=True),
        _i("Cookbook: Easy Family Dinners", 25, "Fifty simple recipes.", mental=2),
        _i("Slow Cooker", 50, "Dinner ready when you get home."),
    ]},
    {"id": "pcplanet", "name": "PC Planet", "kind": "Computers", "sound": "mouse_click", "items": [
        _i("Desktop Computer Tower", 900, "Fast enough for any job.", mental=3),
        _i("27 Inch Monitor", 220, "A big clear screen."),
        _i("Mechanical Keyboard", 90, "Satisfying clicky keys.", mental=2),
        _i("Wireless Mouse", 30, "Smooth and quiet."),
        _i("USB Headset with Microphone", 60, "For video meetings."),
        _i("Webcam, HD", 70, "Look sharp in meetings."),
        _i("Wi-Fi Router", 130, "Faster internet at home."),
        _i("Screen Reader Friendly Braille Display", 1500, "Read the screen in braille.", mental=6),
    ]},
]
NEW_TOWN_SHOPS = [
    {"id": "autoparts", "name": "Maple Ridge Auto Parts", "kind": "Auto parts", "sound": "ratchet", "items": [
        _i("Mechanic Tool Set", 150, "Wrenches, sockets, a jack and stands. Lets you work on your own car.", tool_set=True),
        _i("Motor Oil, Five Quarts", 32, "For your next oil change."),
        _i("Oil Filter", 9, "Fits most cars."),
        _i("Wiper Blades", 25, "See clearly in the rain."),
        _i("Car Wash Kit", 22, "Soap, sponge and wax."),
        _i("Jump Starter Pack", 90, "Start a dead battery."),
        _i("Floor Mats", 40, "Keep the car clean."),
    ]},
    {"id": "grocery", "name": "Fresh Market Grocery", "kind": "Groceries", "sound": "store_scan", "scene": "store_supermarket",
     "items": [
         _i("Weekly Groceries", 85, "Food for the Kitchen tab for a week.", energy=5),
         _i("Fresh Fruit and Vegetables", 25, "Healthy and fresh.", health=3),
         _i("Eggs, Bread and Milk", 12, "The basics.", energy=2),
         _i("Chicken and Ground Beef", 28, "For dinners this week."),
         _i("Pasta, Rice and Sauce", 14, "Easy dinners."),
         _i("Coffee Beans", 13, "Fresh roasted.", energy=3),
         _i("Birthday Cake", 30, "For a celebration.", mental=4),
     ]},
]

MORE_STOCK = {
    "furniture": [_i("Standing Desk", 480, "Sit or stand while you work from home.", furniture=True, health=2),
                  _i("Bunk Bed Mattress Pair", 300, "Comfy for the kids.", furniture=True, care=4),
                  _i("Dresser with Mirror", 420, "Room for all your clothes.", furniture=True)],
    "clothing": [_i("Gym Shorts and Tank", 35, "For the gym.", health=1), _i("Work Uniform Set", 70, "Ready for your shift."),
                 _i("Pajama Set", 30, "Cozy nights.", mental=2)],
    "shoes": [_i("Gym Training Shoes", 95, "Grip for lifting and running.", health=2), _i("Slippers", 20, "Warm feet at home.", mental=1)],
    "sports": [_i("Jump Rope", 12, "Quick cardio at home.", health=2), _i("Resistance Bands", 25, "Work out anywhere.", health=2),
               _i("Home Treadmill", 900, "Run at home.", furniture=True, health=4)],
    "tech": [_i("Smart Speaker", 50, "Ask for the time and the weather.", mental=2), _i("Tablet", 330, "Read and watch anywhere.", mental=3),
             _i("Noise-Canceling Headphones", 200, "Quiet when you need it.", mental=3)],
    "jewelry": [_i("Engagement Ring", 1800, "For the big question.", mental=8, gift=True), _i("Charm Bracelet", 90, "A charm for every memory.", gift=True)],
    "books": [_i("IT Certification Study Guide", 45, "Get ready for IT jobs.", mental=2), _i("Cookbook for Beginners", 22, "Learn to cook.", mental=2)],
    "toys": [_i("Remote Control Car", 45, "Zoom around the house.", care=6), _i("Building Bricks Set", 60, "Hours of building fun.", care=6)],
    "baby": [_i("Baby Monitor", 80, "Hear the baby from any room.", care=6, baby=True), _i("Diaper Bag", 45, "Everything you need on the go.", care=3)],
    "kids": [_i("School Backpack", 35, "Ready for school.", care=4), _i("Kids' Rain Boots", 25, "Splash in puddles.", care=4)],
    "beauty": [_i("Hair Dryer", 45, "Quick and quiet.", mental=1), _i("Spa Gift Basket", 60, "Lotions and bath salts.", mental=3, gift=True)],
    "music": [_i("Keyboard Piano", 300, "Learn to play.", mental=5), _i("Acoustic Guitar", 220, "Strum along.", mental=5)],
    "games": [_i("Accessible Audio Game Collection", 30, "Games played by sound.", mental=4), _i("Game Controller", 60, "Extra controller.", mental=2)],
    "home": [_i("Smart Thermostat", 130, "Comfortable and saves money.", mental=1), _i("Shower Curtain and Mat", 30, "Fresh bathroom.")],
    "eyewear": [_i("Blue Light Glasses", 40, "Easier on the eyes at the computer.", health=1)],
    "candy": [_i("Chocolate Gift Box", 25, "A sweet gift.", gift=True, mental=2)],
    "party": [_i("Balloon Bundle", 20, "Twelve balloons.", mental=2, care=3)],
    "phones": [_i("Phone Case", 25, "Keeps your phone safe."), _i("Wireless Charger", 35, "Set it down to charge.")],
    "lingerie": [_i("Robe", 50, "Soft and warm.", mental=2)],
    "bath": [_i("Bath Bombs, Six Pack", 18, "Fizzy and relaxing.", mental=2)],
    "hardware": [_i("Cordless Drill", 99, "Hang shelves and fix things."), _i("Mechanic Tool Set", 150, "Lets you work on your own car.", tool_set=True)],
    "pharmacy": [_i("Protein Bars, Box of 12", 20, "Quick fuel after the gym.", energy=4), _i("Sports Drink Six Pack", 9, "Stay hydrated.", drinks=6)],
    "garden": [_i("Garden Hose and Nozzle", 35, "Water plants and wash the car."), _i("Patio Grill", 300, "Cook out in the yard.", furniture=True, mental=4)],
    "appliances": [_i("Dishwasher", 600, "No more hand washing.", furniture=True, mental=3), _i("Air Fryer Oven", 160, "Crispy dinners fast.", mental=2)],
    "auto": [_i("Car Battery", 130, "For the Mechanic tab."), _i("Brake Pads, Set", 80, "For the Mechanic tab.")],
    "office": [_i("Printer Paper, Case", 40, "Ten reams."), _i("Desk Lamp", 30, "Bright and adjustable.")],
    "dollar": [_i("Kitchen Sponges", 1, "Five pack."), _i("Greeting Card", 1, "For any day.", gift=True)],
    "farm_supply": [_i("Work Gloves", 15, "Tough leather gloves."), _i("Feed Scoop", 8, "For animal feed.")],
}

MORE_STOCK["eyewear"] += [_i("Prescription Glasses", 180, "See clearly every day.", health=2),
                          _i("Sports Sunglasses", 70, "Wraparound and light.", mental=1),
                          _i("Reading Glasses, Three Pack", 25, "For small print."),
                          _i("Contact Lenses, Three Month Supply", 90, "Clear vision without frames.", health=1)]
MORE_STOCK["party"] += [_i("Birthday Banner", 12, "Happy Birthday in big letters.", mental=1),
                        _i("Party Plates and Cups for 20", 18, "Paper plates, cups and napkins."),
                        _i("Pinata", 25, "Full of candy.", care=6)]
MORE_STOCK["phones"] += [_i("Screen Protector", 15, "Keeps the screen safe."), _i("Car Phone Mount", 22, "Hands-free directions."),
                         _i("Portable Battery Pack", 40, "Charge on the go.")]
MORE_STOCK["auto"] += [_i("Air Freshener", 4, "New car smell."), _i("Tire Pressure Gauge", 10, "Check your tires.")]
MORE_STOCK["office"] += [_i("Sticky Notes", 6, "Bright and handy."), _i("File Cabinet", 120, "Keep papers in order.", furniture=True)]
MORE_STOCK["dollar"] += [_i("Snack Pack", 1, "Crackers and cheese.", energy=1), _i("Party Balloons", 1, "Six balloons.", care=1),
                         _i("Notebook", 1, "Lined paper.")]
MORE_STOCK["kitchen"] = [_i("Blender, Professional", 130, "Smoothies in seconds.", health=2),
                         _i("Measuring Cups and Spoons", 15, "Exact every time.")]
MORE_STOCK["pcplanet"] = [_i("Laptop Stand", 35, "Better posture at work.", health=1),
                          _i("USB Flash Drive, 128 GB", 18, "Carry your files.")]
MORE_STOCK["autoparts"] = [_i("Car Battery", 130, "Fits most cars."), _i("Brake Pads, Set", 80, "Front pads."),
                           _i("Engine Air Filter", 18, "Breathe easy.")]
MORE_STOCK["grocery"] = [_i("Breakfast Cereal", 5, "Crunchy and sweet.", energy=1), _i("Frozen Pizza", 7, "Dinner in 15 minutes.", energy=2),
                         _i("Fresh Flowers", 12, "A bouquet for the table.", mental=3)]

MORE_STOCK["kids"] += [_i("Kids' Winter Hat and Mittens", 20, "Warm for snow days.", care=3)]
MORE_STOCK["music"] += [_i("Drum Practice Pad", 30, "Quiet drum practice.", mental=3)]
MORE_STOCK["games"] += [_i("Audio Racing Game", 40, "Race by sound, with every turn spoken.", mental=3)]
MORE_STOCK["candy"] += [_i("Peppermint Bark Tin", 10, "A holiday treat.", mental=1)]
MORE_STOCK["phones"] += [_i("Phone Wallet Case", 30, "Holds your cards."), _i("Bluetooth Speaker", 45, "Music anywhere.", mental=2)]
MORE_STOCK["garden"] += [_i("Tomato Plants, Four Pack", 12, "Grow your own.", mental=2)]
MORE_STOCK["appliances"] += [_i("Countertop Ice Maker", 110, "Ice in minutes.", mental=1)]
MORE_STOCK["farm_supply"] += [_i("Chicken Feed, 50 Pounds", 22, "For your hens.")]

STORE_SCENES = {"yeah": "store_supermarket", "grocery": "store_supermarket", "kitchen": "mall_arcade",
                "pcplanet": "mall_arcade"}


def merge_into_game(game, city_life):
    """Add 2.17.0 jobs, majors, vehicles and shops to the game's own lists (only once)."""
    game.EMPLOYMENT_ROLES[:] = [r for r in game.EMPLOYMENT_ROLES if r["id"] not in REMOVED_ROLE_IDS]
    have = {r["id"] for r in game.EMPLOYMENT_ROLES}
    game.EMPLOYMENT_ROLES.extend(r for r in IT_ROLES if r["id"] not in have)
    if not any(m["id"] == "it" for m in game.COLLEGE_MAJORS):
        game.COLLEGE_MAJORS.append(IT_MAJOR)
    game.SCHOOL_LESSONS[:] = [s for s in game.SCHOOL_LESSONS if s["id"] not in REMOVED_LESSONS]
    extend_vehicles(game.TRUCKS)
    cl = city_life
    cats = cl.JOB_CATEGORIES
    for i, (cid, label) in enumerate(cats):
        if cid == "trades":
            cats[i] = ("trades", "Farm and trades")
    if not any(c[0] == "it" for c in cats):
        cats.insert(1, ("it", "IT and computers"))
    cl.INTERVIEW.setdefault("it", IT_INTERVIEW)
    have = {s["id"] for s in cl.MALL_STORES}
    cl.MALL_STORES.extend(s for s in NEW_MALL_STORES if s["id"] not in have)
    have = {s["id"] for s in cl.TOWN_SHOPS}
    cl.TOWN_SHOPS.extend(s for s in NEW_TOWN_SHOPS if s["id"] not in have)
    for s in cl.MALL_STORES + cl.TOWN_SHOPS:
        names = {i["name"] for i in s["items"]}
        s["items"].extend(i for i in MORE_STOCK.get(s["id"], []) if i["name"] not in names)
    for role in IT_ROLES:
        cl.WORKPLACE_CITIES.setdefault(role["employer"], "Granite City")
    if not getattr(cl.apply_item, "_daily_life", False):
        orig = cl.apply_item

        def apply_item(d, store, item):
            notes = orig(d, store, item)
            if item.get("tool_set"):
                ensure(d)["tool_set"] = True
                notes = (notes + ", " if notes else "") + "now you can work on your own car on the Mechanic tab"
            return notes

        apply_item._daily_life = True
        cl.apply_item = apply_item


# ---------------------------------------------------------------------------
# 2.17.2: a real background sound for every tab, and a sound for each section
# ---------------------------------------------------------------------------
TAB_SCENES = {
    "drive": ["page_drive", 0.24], "notifications": ["page_notifications", 0.3], "streak": ["page_streak", 0.5],
    "pregnancy": ["page_pregnancy", 0.28], "journal": ["page_journal", 0.3], "lifepulse": ["page_journal", 0.3],
    "family": ["page_family", 0.3], "church": ["page_church", 0.3], "town": ["page_town", 0.26],
    "stats": ["page_stats", 0.3], "settings": ["page_settings", 0.3], "help": ["page_help", 0.3],
    "library": ["page_library", 0.28], "mechanic": ["page_mechanic", 0.26], "gym": ["gym_ambience", 0.26],
    "kitchen": ["room_kitchen", 0.26], "office": ["page_office", 0.28],
    "workday": ["page_jobs", 0.26], "children": ["life_playground", 0.22],
    "dealership": ["page_garage", 0.24], "playground": ["pg_park", 0.26], "daycare": ["daycare_room", 0.24],
    "blindschool": ["page_college", 0.2],
    "delivery": ["page_delivery", 0.24],
    "market": ["page_market", 0.24],          # 2.25.0: Electric Vehicles and Marketplace
    "gas": ["page_gas", 0.24],                # 2.26.0: the Gas Station
    "coffee": ["mall_cafe", 0.26], "fleamarket": ["page_town", 0.24],   # 2.28.0
    "aigarage": ["page_garage", 0.2],         # 2.41.0: AI Helicopters and Vehicle Delivery
    "bots": ["page_garage", 0.2],             # 2.41.0: Worker Bots and Cleaner Bots
    "cleaning": ["page_office", 0.24],        # 2.29.0: Aqua Sona and Sona Cleaning Services
    "server": ["page_office", 0.22],
    "goals": ["page_library", 0.2],
    "bowling": ["page_bowling", 0.26],          # 2.37.0: the Bowling Alley, a real strike recording mixed in
    "dailygoals": ["page_streak", 0.2], "dailymissions": ["page_map", 0.2], "dailyach": ["page_stats", 0.2],   # 2.36.0
    "mustdo": ["page_streak", 0.2],   # 2.38.0
    "rooms": ["room_hall", 0.3],
    "crafts": ["page_college", 0.2],          # 2.34.0: the Craft Center, a busy classroom              # 2.33.0: Rooms, Front Door and Visitors           # 2.33.0: Goals, Missions and Story, a quiet place to read          # 2.30.0: the Server tab, a quiet computer room
    "vape": ["page_vape", 0.24],              # 2.27.0: the Vape Shop      # 2.24.0: Food Delivery, Uber and Lyft (its own sound since 2.24.1)
}
JOB_CATEGORY_SOUNDS = {"all": "menu_click", "it": "typing_fast", "school": "class_bell", "hospital": "ecg_beep",
                       "doctor": "ecg_beep", "mall": "shop_chime", "food": "silverware", "travel": "pass_whoosh",
                       "fun": "popcorn", "office": "mouse_click", "trades": "build_hammer", "care": "dog_bark",
                       "marina": "ship_horn", "cleaning": "vacuum", "coffee_vape": "coffee_pour"}
DESTINATION_SOUNDS = {"work": "typing_slow", "home": "door_unlock", "gym": "gym_weights", "mall": "shop_chime",
                      "grocery": "store_scan", "mechanic": "ratchet", "church": "church_bell", "park": "grass_step"}
MEAL_SOUNDS = {"breakfast": "coffee_pour", "lunch": "fridge_open", "dinner": "cook_stove", "snack": "popcorn"}
