# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.20.0: the Car Dealership (40 vehicles, each with its own real recording), bicycles and the park
bike path, the Playground, Day Care, the Playroom and Nursery at home, the School for the Blind and
the Guide Dog School. Plain functions with no GTK. All names are made up for Open World.
"""
import datetime
import random

# ---------------------------------------------------------------------------
# Car Dealership: (id, name, category, price, top km/h, accel, tank, l/100km, description)
# Every vehicle has its own recording: sounds/veh_<id>.wav (start and drive) and veh_<id>_loop.wav (engine).
# ---------------------------------------------------------------------------
DEALER_CATEGORIES = ["Cars", "Trucks and vans", "Motorcycles and scooters", "Four wheelers and off-road",
                     "Farm and yard"]
VEHICLES = [
    ("breeze", "Breeze Compact Hatchback", 0, 14500, 165, 11.5, 45, 5.5, "A peppy little hatchback that starts right up."),
    ("pip", "Pip City Car", 0, 11800, 150, 13.0, 35, 4.6, "A tiny, thrifty car for city streets."),
    ("valor", "Valor Classic Coupe", 0, 21000, 185, 9.5, 55, 8.5, "A two-door coupe with a growling exhaust."),
    ("roadster32", "1932-Style Vintage Roadster", 0, 38000, 120, 16.0, 40, 11.0, "A restored antique with an old-time horn."),
    ("viper427", "Viper 427 Muscle Roadster", 0, 89000, 260, 4.5, 70, 16.0, "A thundering V8 roadster."),
    ("monarch", "Monarch GT Grand Tourer", 0, 158000, 300, 4.0, 80, 14.0, "A British-style grand tourer that roars."),
    ("faithful", "Old Faithful Beater", 0, 2500, 140, 15.0, 45, 7.5, "It takes a few tries to start, but it runs."),
    ("thunder", "Thunderbolt Hot Rod", 0, 42000, 220, 5.5, 60, 15.0, "A loud hot rod with a rumbling muffler."),
    ("racer", "Midnight Street Racer", 0, 36000, 230, 5.8, 55, 12.0, "A tuned street car with a loud exhaust."),
    ("rally", "Gravel Rally Hatch", 0, 33000, 210, 6.0, 50, 10.0, "A rally-bred hatchback that pops and crackles."),
    ("lowrider", "Lowrider Deluxe", 0, 29000, 170, 10.0, 65, 13.0, "A cruising classic with a deep burble."),
    ("wagon", "Heritage Station Wagon", 0, 19500, 170, 11.0, 60, 8.0, "Room for the whole family and the dog."),
    ("barnfind", "Barn Find Project Car", 0, 6500, 160, 12.0, 55, 12.0, "A rough old car with a rattly exhaust."),
    ("carnival", "Carnival Diesel Minivan", 1, 31000, 175, 11.5, 80, 8.0, "A big diesel minivan with sliding doors."),
    ("courier", "Courier Compact Pickup", 1, 17000, 160, 12.5, 55, 9.0, "A small pickup for weekend projects."),
    ("deliveryvan", "Neighborhood Delivery Van", 1, 27000, 150, 14.0, 75, 10.5, "A tall van for hauling boxes."),
    ("workvan", "Daily Diesel Work Van", 1, 34000, 155, 13.5, 80, 11.0, "A sturdy diesel van for tradespeople."),
    ("boxtruck", "Box Truck 16-Foot", 1, 52000, 140, 16.0, 120, 15.0, "Moving day made easy."),
    ("utility", "Utility Service Truck", 1, 47000, 150, 15.0, 100, 14.0, "Tool boxes on both sides."),
    ("towtruck", "Heavy Tow Truck", 1, 98000, 130, 18.0, 200, 25.0, "Pulls cars out of ditches all day long."),
    ("farmtruck", "Rusty Farm Truck", 1, 4500, 130, 15.0, 70, 14.0, "Dented, faded and still going strong."),
    ("granturismo", "Granturismo Sport Bike", 2, 18500, 250, 3.5, 18, 6.0, "An Italian-style sport bike."),
    ("street75", "75cc Street Bike", 2, 2800, 85, 9.0, 8, 2.5, "A small, light motorcycle for town."),
    ("cruiser", "Cruiser Motorcycle", 2, 15000, 180, 5.0, 18, 6.5, "Low and loud for long rides."),
    ("motocross", "Motocross Dirt Bike", 2, 8900, 130, 4.0, 8, 5.0, "Built for jumps and muddy tracks."),
    ("caferacer", "Cafe Racer Motorcycle", 2, 12500, 200, 4.5, 15, 5.5, "A retro bike that screams past."),
    ("scooter", "Zippy City Scooter", 2, 3200, 80, 10.0, 7, 2.2, "Buzzes through traffic and parks anywhere."),
    ("trailboss", "Trail Boss ATV Four Wheeler", 3, 9800, 100, 7.0, 16, 7.0, "A four wheeler for trails and fields."),
    ("ranchhand", "Ranch Hand Utility ATV", 3, 11500, 90, 8.0, 18, 8.0, "Racks front and back for farm work."),
    ("youthatv", "Youth ATV Four Wheeler", 3, 3900, 50, 10.0, 8, 4.0, "A smaller four wheeler for teens, with an adult nearby."),
    ("sportquad", "Sport Quad Racer", 3, 12800, 120, 5.0, 14, 8.0, "A fast quad for the dunes."),
    ("sidebyside", "Side-by-Side UTV", 3, 19500, 110, 6.5, 30, 10.0, "Two seats side by side and a roll cage."),
    ("dunebuggy", "Desert Dune Buggy", 3, 16000, 140, 6.0, 30, 11.0, "Big tires and a loud motor for sand."),
    ("trailjeep", "Trail Runner 4x4", 3, 38000, 170, 9.0, 70, 12.0, "A tough 4x4 for mud and rocks."),
    ("crawler", "Rock Crawler", 3, 45000, 110, 12.0, 70, 14.0, "Creeps over boulders in low gear."),
    ("compacttractor", "Compact Tractor", 4, 21000, 35, 20.0, 40, 9.0, "A small tractor for big gardens."),
    ("farmtractor", "Big Farm Tractor", 4, 125000, 40, 22.0, 300, 20.0, "Plows fields all day."),
    ("ridingmower", "Riding Lawn Mower", 4, 2900, 12, 15.0, 8, 3.0, "Mows the lawn while you sit."),
    ("classictractor", "Classic Red Tractor", 4, 14000, 30, 22.0, 60, 12.0, "An old tractor that still bales hay."),
    ("lawntractor", "Deluxe Lawn Tractor", 4, 4800, 14, 14.0, 10, 3.5, "A bigger mower with a cup holder."),
]
VEHICLE_BY_ID = {v[0]: v for v in VEHICLES}


def vehicle_rgb(i):
    random.seed(i * 7919)
    return (round(random.random(), 2), round(random.random(), 2), round(random.random(), 2))


def truck_tuple(v):
    """The game's vehicle format: (name, class, price, top, accel, tank, l/100km, colour, description)."""
    idx = VEHICLES.index(v)
    return (v[1], 1, v[3], v[4], v[5], v[6], v[7], vehicle_rgb(idx), v[8])


def extend_vehicles(trucks):
    have = {t[0] for t in trucks}
    for v in VEHICLES:
        if v[1] not in have:
            trucks.append(truck_tuple(v))


def sound_id_for_name(name):
    v = next((x for x in VEHICLES if x[1] == name), None)
    return v[0] if v else None


# ---------------------------------------------------------------------------
# Bicycles and the park bike path
# ---------------------------------------------------------------------------
BIKES = [
    ("cruiser", "Beach Cruiser Bike", 320, "A comfy upright bike with a wide seat."),
    ("mountain", "Mountain Bike", 650, "Knobby tires for dirt trails."),
    ("road", "Road Bike", 900, "Light and fast on pavement."),
    ("hybrid", "Hybrid Commuter Bike", 520, "Good on roads and gravel paths."),
    ("tandem", "Tandem Bike for Two", 1100, "Ride together: a sighted pilot in front and you behind."),
    ("ebike", "Electric Bike", 1800, "A motor helps you up the hills."),
    ("kids", "Kids' Bike with Training Wheels", 140, "Bright, small and safe."),
    ("trike", "Adult Tricycle", 700, "Three wheels for balance, with a basket."),
    ("bmx", "BMX Bike", 380, "Small and tough for tricks."),
    ("folding", "Folding Bike", 600, "Folds up to ride the bus."),
]
BIKE_RENT_PRICE = 12
BIKE_PATH = [
    ("Park entrance", "You roll through the gate onto the smooth paved bike path.", "bike_ride"),
    ("Duck pond", "The path curves around the pond. Ducks quack by the water.", "farm_duck"),
    ("Playground", "Children laugh on the swings as you pass the playground.", "pg_kids"),
    ("Gravel stretch", "The tires crunch over a gravel stretch under the trees.", "bike_gravel"),
    ("Bridge over the creek", "You ride over a little wooden bridge above the creek.", "place_stream"),
    ("Picnic area", "Families eat at the picnic tables. You ring your bell to say hello.", "bike_bell"),
    ("Hill", "You pedal up a gentle hill, then coast down with the wind in your face.", "whoosh"),
    ("Back to the entrance", "You squeeze the brakes and stop at the bike rack. What a ride!", "bike_brake"),
]


def ensure_bikes(d):
    b = d.setdefault("bikes", {})
    b.setdefault("owned", [])        # list of {"id", "color"}
    b.setdefault("rented_day", "")
    b.setdefault("rides", 0)
    return b


def buy_bike(d, bike_id, color=""):
    b = ensure_bikes(d)
    bike = next(x for x in BIKES if x[0] == bike_id)
    if any(o["id"] == bike_id for o in b["owned"]):
        return False, f"You already own a {bike[1]}.", 0
    b["owned"].append({"id": bike_id, "color": color})
    return True, f"You bought a {(color + ' ') if color else ''}{bike[1]}. {bike[3]}", bike[2]


def rent_bike(d, today):
    b = ensure_bikes(d)
    if b["rented_day"] == today:
        return False, "You already rented a bike today. Ride the bike path!"
    b["rented_day"] = today
    return True, f"You rent a bike at the park kiosk for the day for ${BIKE_RENT_PRICE}. A helmet comes with it."


def has_bike(d, today):
    b = ensure_bikes(d)
    return bool(b["owned"]) or b["rented_day"] == today


def ride_path(d, today):
    if not has_bike(d, today):
        return False, "You need a bike first. Rent one at the kiosk or buy one.", []
    b = ensure_bikes(d)
    b["rides"] += 1
    if isinstance(d.get("life"), dict):
        d["life"]["health"] = max(0, min(100, d["life"].get("health", 70) + 4))
        d["life"]["mental"] = max(0, min(100, d["life"].get("mental", 70) + 4))
    seq = [(s, i * 3800) for i, (_n, _t, s) in enumerate(BIKE_PATH)]
    text = " ".join(t for _n, t, _s in BIKE_PATH)
    return True, f"You ride the park bike path, 3 kilometers around. {text} Health and mood up.", seq


# ---------------------------------------------------------------------------
# Playground (in the park)
# ---------------------------------------------------------------------------
# (id, name, description, sounds)
PLAYGROUND = [
    ("swings", "Swing set", "A row of six swings with chains that squeak a little.", [("playground_swing", 0), ("child_laugh", 2500)]),
    ("babyswings", "Baby bucket swings", "Little bucket seats for babies and toddlers.", [("playground_swing", 0), ("child_giggle", 1800)]),
    ("tireswing", "Tire swing", "A big tire that spins as it swings.", [("playground_swing", 0), ("pg_kids", 1500)]),
    ("bigslide", "Big slide", "Climb the ladder, then whoosh down the tall slide.", [("pg_climb", 0), ("pg_slide", 2200), ("child_laugh", 3000)]),
    ("tubeslide", "Twisty tube slide", "A closed tube that twists around on the way down.", [("pg_climb", 0), ("pg_slide", 2000), ("pg_slide", 2700)]),
    ("merry", "Merry-go-round", "Push it to spin around and hold on tight!", [("pg_merry", 0), ("pg_kids", 3000)]),
    ("seesaw", "Seesaw", "Up and down with a friend on the other end.", [("pg_seesaw", 0), ("child_giggle", 1500)]),
    ("monkeybars", "Monkey bars", "Swing hand over hand across the bars.", [("pg_bars", 0), ("child_laugh", 2600)]),
    ("climbing", "Climbing wall", "Grab the bumpy holds and climb to the top.", [("pg_climb", 0), ("child_giggle", 2400)]),
    ("jungle", "Jungle gym", "Ladders, bridges and tunnels to explore.", [("pg_climb", 0), ("pg_kids", 2000)]),
    ("sandbox", "Sandbox", "Dig, build sand castles and fill buckets.", [("grass_step", 0), ("grass_step_2", 600), ("child_giggle", 1500)]),
    ("springriders", "Spring riders", "Bouncy horses and ducks on big springs.", [("pg_trampoline", 0), ("child_laugh", 1500)]),
    ("trampoline", "In-ground trampoline", "Jump as high as you can.", [("pg_trampoline", 0), ("pg_kids", 2200)]),
    ("splashpad", "Splash pad", "Fountains that spray up from the ground.", [("splash", 0), ("splash", 700), ("child_laugh", 1400)]),
    ("playhouse", "Playhouse", "A little wooden house with a window and a door.", [("cupboard", 0), ("child_giggle", 1200)]),
    ("ballfield", "Ball field", "Kick or bounce a ball on the grass.", [("pg_kick", 0), ("pg_bounce", 1500)]),
    ("music", "Music panels", "Chimes, drums and bells built into the play set.", [("chime", 0), ("chime", 900), ("child_giggle", 1800)]),
    ("picnic", "Picnic tables", "Shady tables for lunch, snacks and birthday parties.", [("silverware", 0), ("eat_meal", 1300)]),
    ("benches", "Benches", "Sit, rest and listen to the children play.", [("couch_sit", 0)]),
    ("fountain", "Drinking fountain", "Cold water for thirsty players.", [("glug", 0)]),
]


def child_playground_report(kids):
    """For each child: where they are playing and the sounds to hear them (the listen option)."""
    out = []
    t = 0
    for k in kids:
        eq = random.choice([p for p in PLAYGROUND if p[0] not in ("picnic", "benches", "fountain")])
        laugh = random.choice(["child_laugh", "child_giggle", "pg_girl", "pg_boy"])
        out.append((k["name"], eq[1], [(eq[3][0][0], t), (laugh, t + 1500)]))
        t += 3500
    return out


# ---------------------------------------------------------------------------
# Day Care
# ---------------------------------------------------------------------------
DAYCARE_NAME = "Little Acorns Day Care"
DAYCARE_DAY = 45
DAYCARE_ACTIVITIES = ["circle time and songs", "finger painting", "story time", "building blocks", "a nap on their mat",
                      "snack time with apple slices", "outside time on the little slide", "music and dancing",
                      "sand and water play", "learning colors and shapes", "a puppet show", "playing dress-up"]


def daycare_drop(d, kid, today):
    kid.setdefault("daycare", {})
    if kid["daycare"].get("day") == today and kid["daycare"].get("there"):
        return False, f"{kid['name']} is already at day care."
    kid["daycare"] = {"day": today, "there": True}
    return True, f"You hug {kid['name']} goodbye at {DAYCARE_NAME}. The teachers wave hello."


def daycare_pick(d, kid, today):
    dc = kid.get("daycare", {})
    if not dc.get("there"):
        return False, f"{kid['name']} is not at day care right now."
    dc["there"] = False
    kid["care"] = max(20, min(100, int(kid.get("care", 85)) + 10))
    did = random.sample(DAYCARE_ACTIVITIES, 3)
    return True, (f"You pick up {kid['name']}. Today they had {did[0]}, {did[1]} and {did[2]}. "
                  f"{kid['name']} runs into your arms! Care {kid['care']} of 100.")


# ---------------------------------------------------------------------------
# Playroom and Nursery at home
# ---------------------------------------------------------------------------
PLAYROOM_BUILD = 2500
PLAYROOM_ITEMS = [
    ("ballpit", "Ball pit", 350, "pg_bounce"), ("kitchen", "Play kitchen", 220, "dishes"),
    ("train", "Train table", 180, "train"), ("nook", "Reading nook with pillows", 150, "page_turn"),
    ("easel", "Art easel", 90, "page_turn_2"), ("dollhouse", "Dollhouse", 160, "cupboard"),
    ("shelves", "Toy shelves", 120, "drawer_close"), ("mats", "Soft foam floor mats", 80, "carpet_step"),
    ("slide", "Indoor slide", 260, "pg_slide"), ("puppets", "Puppet theater", 110, "child_giggle"),
    ("dressup", "Dress-up corner", 95, "hangers"), ("blocks", "Building block table", 140, "build_hammer_2"),
    ("music", "Kids' music corner", 170, "chime"), ("tent", "Play tent and tunnel", 75, "pg_kids"),
    ("trampoline", "Mini trampoline", 130, "pg_trampoline"), ("chalkboard", "Chalkboard wall", 60, "class_writing"),
]
NURSERY_COLORS = ["Soft Pink", "Baby Blue", "Mint Green", "Lavender", "Butter Yellow", "Peach", "Sage Green",
                  "Cloud White", "Warm Gray", "Sky Blue", "Coral", "Seafoam"]
NURSERY_THEMES = ["Under the Sea", "Safari Animals", "Stars and Moon", "Woodland Friends", "Rainbows",
                  "Princess Castle", "Race Cars", "On the Farm", "Garden Flowers", "Outer Space", "Teddy Bears",
                  "Hot Air Balloons"]
NURSERY_ITEMS = [
    ("crib", "Crib", 350, "build_hammer"), ("changing", "Changing table", 220, "drawer_close"),
    ("glider", "Glider rocking chair", 300, "couch_sit"), ("mobile", "Musical crib mobile", 45, "music_box"),
    ("nightlight", "Night light", 20, "light_switch"), ("dresser", "Baby dresser", 260, "drawer_open"),
    ("bookshelf", "Board book shelf", 80, "page_turn"), ("toychest", "Toy chest", 120, "cupboard"),
    ("rug", "Soft round rug", 90, "carpet_step"), ("curtains", "Blackout curtains", 60, "hangers"),
    ("stickers", "Theme wall stickers", 35, "page_turn_2"), ("soundmachine", "White noise sound machine", 40, "life_ac_unit"),
    ("monitor", "Baby monitor", 75, "notification"), ("pail", "Diaper pail", 50, "trash_bin"),
    ("humidifier", "Humidifier", 45, "cook_kettle"), ("swing", "Baby swing", 160, "playground_swing"),
    ("stuffed", "Stuffed animals", 40, "toy_squeak"), ("namesign", "Name sign for the wall", 55, "build_hammer_2"),
    ("hamper", "Laundry hamper", 30, "hangers"), ("lamp", "Dimmable lamp", 50, "light_switch_2"),
]
NURSERY_CLEAN = [
    ("dust", "Dust the shelves", "You dust every shelf and the crib rails.", [("pg_broom", 0)]),
    ("vacuum", "Vacuum the floor", "You vacuum the rug and under the crib.", [("vacuum", 0)]),
    ("sheets", "Wash the crib sheets", "You strip the crib and put on fresh, clean sheets.", [("hangers", 0), ("glug", 1500)]),
    ("wipe", "Wipe the changing table", "You wipe down the changing table and restock diapers.", [("drawer_open", 0), ("drawer_close", 1600)]),
    ("toys", "Wash and sort the toys", "You wash the toys and sort them into the toy chest.", [("toy_squeak", 0), ("cupboard", 1300)]),
    ("air", "Open a window to air it out", "Fresh air fills the nursery.", [("door_open", 0), ("door_close", 2400)]),
]


def ensure_rooms(d):
    r = d.setdefault("rooms", {})
    r.setdefault("playroom", {"built": False, "items": [], "plays": 0})
    r.setdefault("nursery", {"color": "", "theme": "", "items": [], "clean": 60, "cleaned": []})
    return r


def nursery_paint(d, color):
    n = ensure_rooms(d)["nursery"]
    n["color"] = color
    n["clean"] = max(0, n["clean"] - 5)
    return f"You roll fresh {color.lower()} paint on every nursery wall, then let it dry with the window open."


def nursery_theme(d, theme):
    n = ensure_rooms(d)["nursery"]
    n["theme"] = theme
    return f"You decorate the nursery in a {theme.lower()} theme, with matching bedding and wall art."


def nursery_add(d, item_id):
    n = ensure_rooms(d)["nursery"]
    it = next(x for x in NURSERY_ITEMS if x[0] == item_id)
    if item_id in n["items"]:
        return False, f"The nursery already has the {it[1].lower()}.", 0
    n["items"].append(item_id)
    return True, f"You set up the {it[1].lower()} in the nursery.", it[2]


def nursery_clean(d, job_id, today):
    n = ensure_rooms(d)["nursery"]
    job = next(x for x in NURSERY_CLEAN if x[0] == job_id)
    if n.get("clean_day") != today:
        n["clean_day"] = today
        n["cleaned"] = []
    if job_id not in n["cleaned"]:
        n["cleaned"].append(job_id)
        n["clean"] = min(100, n["clean"] + 8)
    return job[2] + f" The nursery is {n['clean']} percent clean.", job[3]


def nursery_tour(d):
    n = ensure_rooms(d)["nursery"]
    wall = f"{n['color'].lower()} walls" if n["color"] else "plain white walls (pick a paint color)"
    theme = f"a {n['theme'].lower()} theme" if n["theme"] else "no theme yet"
    items = [x[1].lower() for x in NURSERY_ITEMS if x[0] in n["items"]]
    has = ("It has: " + ", ".join(items) + ".") if items else "It is empty. Add a crib and more."
    return f"The nursery has {wall} and {theme}. {has} It is {n['clean']} percent clean."


def playroom_build(d):
    p = ensure_rooms(d)["playroom"]
    if p["built"]:
        return False, "Your home already has a playroom."
    p["built"] = True
    return True, "Builders turn the spare room into a bright playroom with soft carpet and big windows."


def playroom_add(d, item_id):
    p = ensure_rooms(d)["playroom"]
    if not p["built"]:
        return False, "Build the playroom first.", 0
    it = next(x for x in PLAYROOM_ITEMS if x[0] == item_id)
    if item_id in p["items"]:
        return False, f"The playroom already has the {it[1].lower()}.", 0
    p["items"].append(item_id)
    return True, f"You set up the {it[1].lower()} in the playroom.", it[2]


def playroom_play(d, kids):
    p = ensure_rooms(d)["playroom"]
    if not p["built"]:
        return False, "Build the playroom first.", []
    if not p["items"]:
        return False, "The playroom is empty. Add a ball pit, a play kitchen or more first.", []
    p["plays"] += 1
    items = [x for x in PLAYROOM_ITEMS if x[0] in p["items"]]
    picks = random.sample(items, min(3, len(items)))
    for k in kids:
        k["care"] = max(20, min(100, int(k.get("care", 85)) + 8))
    who = ", ".join(k["name"] for k in kids) if kids else "You"
    seq = [(x[3], i * 2200) for i, x in enumerate(picks)] + [("child_laugh", len(picks) * 2200)]
    return True, f"{who} play in the playroom: " + ", then ".join(x[1].lower() for x in picks) + ". Everyone is happy!", seq


# ---------------------------------------------------------------------------
# School for the Blind and the Guide Dog School
# ---------------------------------------------------------------------------
BLIND_SCHOOL_NAME = "Lighthouse School for the Blind"
# (id, course, sounds, [(lesson fact, question, right answer, wrong 1, wrong 2)])
BLIND_COURSES = [
    ("braille", "Braille reading", [("page_turn", 0)], [
        ("A braille cell has six dots, in two columns of three.", "How many dots are in a braille cell?", "Six", "Four", "Ten"),
        ("Dots are numbered 1, 2, 3 down the left side and 4, 5, 6 down the right.", "Which dots are on the left side of the cell?", "Dots 1, 2 and 3", "Dots 4, 5 and 6", "Dots 1 and 6"),
        ("The letter A is dot 1 alone.", "Which dot makes the letter A?", "Dot 1", "Dot 6", "Dots 1 and 2"),
        ("Contracted braille uses short forms for common words, so books are shorter.", "Why is contracted braille used?", "It shortens common words", "It is louder", "It uses colors")]),
    ("brailler", "Braille writing with a brailler and slate", [("brailler", 0), ("brailler_bell", 3000)], [
        ("A Perkins brailler has six keys, one for each dot, plus a space bar.", "How many dot keys does a Perkins brailler have?", "Six", "Twelve", "Two"),
        ("A brailler rings a bell near the end of the line, like a typewriter.", "What warns you the line is ending?", "A bell", "A light", "A vibration"),
        ("With a slate and stylus you write right to left, so the dots come out on the back.", "Which way do you write with a slate and stylus?", "Right to left", "Left to right", "Top to bottom")]),
    ("cane", "White cane and orientation and mobility", [("footstep", 0), ("footstep_2", 450), ("footstep_3", 900)], [
        ("The white cane sweeps side to side, about as wide as your shoulders, to find steps and obstacles.", "How wide should a cane sweep be?", "About shoulder width", "As wide as the street", "It should not move"),
        ("Many states have White Cane Laws: drivers must stop for a person using a white cane or guide dog.", "What must drivers do for a person with a white cane?", "Stop and let them cross", "Honk", "Speed up"),
        ("Orientation means knowing where you are; mobility means moving safely from place to place.", "What does orientation mean?", "Knowing where you are", "Running fast", "Reading print"),
        ("At a street corner, listen to the traffic: parallel traffic starting up tells you it is your turn to cross.", "What traffic sound tells you to cross?", "Parallel traffic starting up", "A dog barking", "Silence only")]),
    ("tech", "Screen readers and assistive tech", [("typing_slow", 0), ("computer_on_3", 1500)], [
        ("A screen reader speaks or brailles what is on the screen.", "What does a screen reader do?", "Speaks or brailles the screen", "Makes text bigger only", "Turns off the screen"),
        ("VoiceOver is built into the iPhone; TalkBack is built into Android.", "Which screen reader is built into the iPhone?", "VoiceOver", "TalkBack", "Narrator"),
        ("On an iPhone with VoiceOver, swipe right to move to the next item and double tap to activate it.", "With VoiceOver, how do you activate an item?", "Double tap", "Shake the phone", "Triple swipe up"),
        ("NVDA is a free screen reader for Windows; Orca is the screen reader on Linux.", "Which screen reader is free for Windows?", "NVDA", "Orca", "VoiceOver")]),
    ("living", "Daily living skills", [("dishes", 0), ("chime", 1500)], [
        ("Fold bills a different way for each amount, so you can tell them apart by touch.", "How can you tell bills apart by touch?", "Fold each amount a different way", "Smell them", "You cannot"),
        ("Bump dots on the stove and microwave mark the buttons you use most.", "What helps you find stove buttons?", "Bump dots", "Glitter", "Paint only"),
        ("A liquid level indicator beeps when your cup is almost full.", "What beeps when your cup is almost full?", "A liquid level indicator", "A smoke alarm", "A doorbell"),
        ("Braille labels or voice labels help you find the right can or spice.", "How can you tell cans apart?", "Braille or voice labels", "Shake every can", "Guess")]),
    ("travel", "Independent travel", [("bus", 0)], [
        ("Many buses announce each stop out loud.", "How do many buses help you know your stop?", "They announce stops out loud", "They flash lights only", "They never stop"),
        ("Accessible pedestrian signals beep or speak when it is time to cross.", "What do accessible pedestrian signals do?", "Beep or speak when you can cross", "Stop all traffic forever", "Play music"),
        ("Ask for help politely, and say no thank you if you do not need it.", "If someone offers help you do not need, you can...", "Say no thank you", "Run away", "Ignore them always")]),
    ("sports", "Sports and recreation", [("pg_bounce", 0), ("chime", 900)], [
        ("Goalball is played with a ball that has bells inside, by players wearing eyeshades.", "What is inside a goalball?", "Bells", "Feathers", "Water"),
        ("Beep baseball uses a ball that beeps and bases that buzz.", "In beep baseball, what does the ball do?", "Beeps", "Glows", "Floats"),
        ("Tandem bikes let a blind rider pedal with a sighted pilot in front.", "Who rides in front on a tandem bike?", "A sighted pilot", "Nobody", "The guide dog")]),
    ("jobs", "Job readiness", [("typing_fast", 0)], [
        ("The ADA says employers must give reasonable accommodations, like a screen reader.", "What must employers give under the ADA?", "Reasonable accommodations", "Free cars", "Nothing"),
        ("State vocational rehabilitation agencies help blind people train for and find jobs.", "Who helps blind people find jobs?", "Vocational rehabilitation", "The weather service", "The zoo"),
        ("Practice your interview: talk about your skills and the tools you use.", "In an interview, talk about...", "Your skills and the tools you use", "Nothing at all", "Only the weather")]),
]
GUIDE_DOG_SCHOOL = "Open Road Guide Dog School"
GUIDE_DOGS = [
    ("Sunny", "Labrador Retriever", "yellow", "calm, cheerful and loves treats"),
    ("Duke", "German Shepherd", "black and tan", "confident, quick and very focused"),
    ("Maple", "Golden Retriever", "golden", "gentle, patient and always wagging"),
    ("Bear", "Labrador and Golden cross", "black", "steady, smart and easy going"),
    ("Willow", "Standard Poodle", "apricot", "clever, proud and good for allergies"),
    ("Scout", "Labrador Retriever", "chocolate brown", "eager, playful and fast to learn"),
]
# (id, lesson, what happens, sounds)
GUIDE_TRAINING = [
    ("meet", "Meet your dog", "Your dog sniffs your hand, then leans against your leg. A perfect match.", [("dog_bark_4", 0), ("pet_adopt", 1200)]),
    ("harness", "Harness up", "You learn to put on the harness and hold the handle in your left hand.", [("keys_jingle", 0), ("hangers", 900)]),
    ("forward", "Forward and halt", "You say Forward, and your dog walks ahead. You say Halt, and your dog stops.", [("footstep", 0), ("footstep_2", 450), ("footstep_3", 900), ("footstep_4", 1350)]),
    ("curbs", "Curb stops", "Your dog stops at every curb so you can feel the edge with your foot.", [("footstep", 0), ("footstep_2", 450), ("indoor_step", 1100)]),
    ("obstacles", "Obstacle avoidance", "Your dog guides you around a trash can, a bike and a low branch.", [("footstep_3", 0), ("trash_bin", 700), ("bike_bell", 1800)]),
    ("disobey", "Intelligent disobedience", "You say Forward, but a car is coming. Your dog refuses to move and keeps you safe.", [("car_beside", 0), ("dog_bark_2", 1100)]),
    ("crossing", "Street crossing", "You listen for parallel traffic, then cross. Your dog walks you straight across.", [("car_beside", 0), ("footstep", 1500), ("footstep_2", 1950)]),
    ("bus", "Riding the bus", "Your dog finds the bus door, then lies down quietly under your seat.", [("bus", 0)]),
    ("store", "Stores and restaurants", "Your dog stays calm at your feet in the store and at the restaurant.", [("shop_bell", 0), ("silverware", 1500)]),
    ("care", "Dog care and relieving", "You learn feeding, grooming and taking your dog out on a schedule.", [("pet_bowl", 0), ("pet_eat", 900)]),
    ("graduate", "Graduation", "You walk across the stage with your guide dog. Everyone cheers. You are a team!", [("applause", 0), ("dog_bark_4", 2500)]),
]


def ensure_blind(d):
    b = d.setdefault("blind_school", {})
    b.setdefault("done", {})          # course id -> lessons passed
    b.setdefault("certificates", [])
    g = d.setdefault("guide_dog", {})
    g.setdefault("applied", False)
    g.setdefault("dog", "")
    g.setdefault("lessons", [])
    g.setdefault("graduated", False)
    g.setdefault("walks", 0)
    return b, g


def course_lesson(d, course_id):
    b, _g = ensure_blind(d)
    course = next(c for c in BLIND_COURSES if c[0] == course_id)
    n = b["done"].get(course_id, 0)
    if n >= len(course[3]):
        return None
    return course[3][n]


def answer_lesson(d, course_id, answer):
    b, _g = ensure_blind(d)
    course = next(c for c in BLIND_COURSES if c[0] == course_id)
    lesson = course_lesson(d, course_id)
    if lesson is None:
        return False, f"You already finished {course[1]}."
    if answer != lesson[2]:
        return False, f"Not quite. The answer is: {lesson[2]}. {lesson[0]} Try the lesson again."
    b["done"][course_id] = b["done"].get(course_id, 0) + 1
    msg = f"Right! {lesson[0]}"
    if b["done"][course_id] >= len(course[3]) and course[1] not in b["certificates"]:
        b["certificates"].append(course[1])
        msg += f" You finished {course[1]} and earned a certificate!"
    return True, msg


def guide_apply(d):
    b, g = ensure_blind(d)
    if g["applied"]:
        return False, "You already applied. Choose your dog and start training."
    g["applied"] = True
    extra = "" if b["certificates"] else " Tip: the cane class at the School for the Blind helps a lot first."
    return True, (f"You apply to {GUIDE_DOG_SCHOOL}. An instructor walks with you to learn your pace and your routes. "
                  f"You are accepted!{extra}")


def guide_choose(d, i):
    _b, g = ensure_blind(d)
    if not g["applied"]:
        return False, "Apply to the Guide Dog School first."
    if g["dog"]:
        return False, f"{g['dog']} is already your guide dog."
    name, breed, color, about = GUIDE_DOGS[i]
    g["dog"] = name
    g["breed"] = f"{color} {breed}"
    return True, f"You are matched with {name}, a {color} {breed}: {about}."


def guide_next_lesson(d):
    _b, g = ensure_blind(d)
    if not g["dog"]:
        return False, "Get matched with a dog first.", []
    for lid, title, text, seq in GUIDE_TRAINING:
        if lid not in g["lessons"]:
            g["lessons"].append(lid)
            if lid == "graduate":
                g["graduated"] = True
            return True, f"{title} with {g['dog']}: {text}", seq
    return False, f"You and {g['dog']} already graduated. Go for a walk together!", []


def guide_walk(d):
    _b, g = ensure_blind(d)
    if not g["graduated"]:
        return False, "Finish guide dog training first.", []
    g["walks"] += 1
    places = ["to the corner store", "around the park and the duck pond", "to the bus stop", "downtown to the bank",
              "to church", "along the bike path, keeping to the side"]
    where = random.choice(places)
    return True, f"You and {g['dog']} walk {where}. {g['dog']} stops at every curb and guides you around everything.", [
        ("footstep", 0), ("footstep_2", 450), ("footstep_3", 900), ("footstep_4", 1350), ("dog_bark_4", 2200)]
