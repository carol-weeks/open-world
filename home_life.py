# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.19.0: the Closet (choose an outfit and shoes) and Put Things Away (everything you buy goes
in shopping bags until you put it where it belongs at home).

Plain functions with no GTK, so they can be tested without a window.
"""
import re

# Places in your home: (id, name, sound when you open it, sound when you close it)
PLACES = [
    ("closet", "Bedroom closet", "hangers", "cupboard"),
    ("shoes", "Shoe rack", "shopping_bag", "door_close"),
    ("dresser", "Dresser drawers", "drawer_open", "drawer_close"),
    ("jewelry", "Jewelry box", "drawer_open", "drawer_close"),
    ("fridge", "Fridge", "fridge_open", "fridge_close"),
    ("pantry", "Kitchen pantry", "cupboard", "door_close"),
    ("kitchen", "Kitchen cabinets", "cupboard", "dishes"),
    ("bathroom", "Bathroom cabinet", "cupboard", "door_close"),
    ("medicine", "Medicine cabinet", "cupboard", "door_close"),
    ("bookshelf", "Bookshelf", "page_turn", "class_book"),
    ("desk", "Desk drawers", "drawer_open", "drawer_close"),
    ("toybox", "Toy box", "toy_squeak", "door_close"),
    ("kids", "Kids' dresser", "drawer_open", "drawer_close"),
    ("music", "Music corner", "chime", "couch_sit"),
    ("living", "Living room", "door_open", "couch_sit"),
    ("laundry", "Laundry room", "door_open", "door_close"),
    ("hall", "Hall closet", "cupboard", "door_close"),
    ("garage", "Garage shelves", "door_open", "build_hammer"),
]
PLACE_NAMES = {p[0]: p[1] for p in PLACES}

# Where each store's things belong.
STORE_PLACES = {
    "furniture": "living", "clothing": "closet", "shoes": "shoes", "sports": "garage", "tech": "desk",
    "jewelry": "jewelry", "books": "bookshelf", "lingerie": "dresser", "bath": "bathroom", "toys": "toybox",
    "baby": "kids", "kids": "kids", "beauty": "bathroom", "music": "music", "games": "bookshelf", "home": "kitchen",
    "eyewear": "jewelry", "candy": "pantry", "party": "hall", "phones": "desk", "hardware": "garage",
    "pharmacy": "medicine", "garden": "garage", "appliances": "laundry", "auto": "garage", "office": "desk",
    "dollar": "hall", "farm_supply": "garage", "yeah": "hall", "kitchen": "kitchen", "pcplanet": "desk",
    "grocery": "fridge", "autoparts": "garage", "liquor": "pantry", "spa": "bathroom", "pets": "hall",
}
# Words in an item name that send it somewhere more fitting than its store's usual place
# (whole words, so "Teddy Bear" is not tea and "leggings" are not eggs).
NAME_PLACES = [
    (("shoe", "sneaker", "boot", "slipper", "sandal", "heel", "flip-flop"), "shoes"),
    (("pajama", "robe", "sock", "underwear", "bra", "sleepwear", "nightgown"), "dresser"),
    (("coat", "jacket", "dress", "suit", "jeans", "shirt", "t-shirt", "sweater", "hoodie", "uniform", "skirt",
      "outfit", "legging", "snowsuit", "blouse", "tuxedo"), "closet"),
    (("watch", "ring", "necklace", "earring", "bracelet", "sunglasses"), "jewelry"),
    (("headphone", "earbud", "laptop", "tablet", "charger"), "desk"),
    (("washer", "dryer", "vacuum", "iron"), "laundry"),
    (("dishwasher", "fryer", "cookware", "kettle", "toaster", "blender", "mixer", "kitchen scale", "coffee maker", "espresso"), "kitchen"),
    (("vitamin", "medicine", "thermometer", "bandage"), "medicine"),
    (("bed", "table", "sofa", "couch", "chair", "armchair", "recliner", "rug"), "living"),
    (("towel", "soap", "lotion", "shampoo"), "bathroom"),
    (("milk", "egg", "cheese", "meat", "steak", "bacon", "fruit", "veggie", "produce", "yogurt", "juice",
      "soda", "chicken", "butter", "grocery", "groceries"), "fridge"),
    (("coffee", "snack", "cereal", "chip", "candy", "chocolate", "gummy", "taffy", "pasta", "bread", "cookie",
      "tea", "rice", "beans", "flour"), "pantry"),
]
# Stores whose things always go to the store's own place (seeds are not fridge food).
STORE_ONLY = {"garden", "farm_supply", "toys", "books", "party", "pets", "games", "beauty"}


# Starter wardrobe (always yours) and the clothes and shoes you buy.
STARTER_OUTFITS = [
    ("Comfy T-shirt and blue jeans", "everyday"), ("Work uniform", "work"), ("Sunday best", "church"),
    ("Soft pajamas", "sleep"), ("Gym shorts and tank top", "gym"), ("Flowered summer dress", "warm days"),
    ("Suit and tie", "interviews and the office"), ("Cozy sweater and leggings", "cold days"),
    ("Raincoat over jeans", "rainy days"), ("Sparkly party outfit", "parties and concerts"),
    ("Hoodie and joggers", "relaxing"), ("Swimsuit and cover-up", "the beach and the marina"),
]
STARTER_SHOES = [
    ("Sneakers", "everyday"), ("Sandals", "warm days"), ("Black dress shoes", "work and church"),
    ("Hiking boots", "outdoors"), ("Fuzzy slippers", "home"), ("High heels", "parties"),
    ("Flip-flops", "the beach"), ("Rain boots", "rainy days"),
]


def ensure(d):
    h = d.setdefault("home_life", {})
    h.setdefault("bags", [])          # things you bought and have not put away: {"name", "store", "place"}
    h.setdefault("stored", {})        # place id -> list of names
    h.setdefault("outfit", STARTER_OUTFITS[0][0])
    h.setdefault("shoes", STARTER_SHOES[0][0])
    h.setdefault("dressed", 0)
    h.setdefault("put_away", 0)
    if not h.get("moved_in"):
        # Things bought before 2.19.0 were already put away where they belong.
        h["moved_in"] = True
        owned = d.get("city_life", {}).get("owned_items", {})
        for key, count in owned.items():
            store, _sep, name = key.partition(":")
            for _ in range(max(1, int(count))):
                h["stored"].setdefault(place_for(name, store), []).append(name)
    for p in PLACES:
        h["stored"].setdefault(p[0], [])
    return h


def place_for(name, store=""):
    if store not in STORE_ONLY:
        low = name.lower()
        for words, place in NAME_PLACES:
            if any(re.search(r"\b" + re.escape(w) + r"(e?s)?\b", low) for w in words):
                return place
    return STORE_PLACES.get(store, "hall")


def add_to_bags(d, name, store=""):
    """Every purchase goes in a shopping bag until you put it away."""
    h = ensure(d)
    h["bags"].append({"name": name, "store": store, "place": place_for(name, store)})
    del h["bags"][:-200]


def put_away(d, index, place=None):
    """Put one bag item away, where it belongs or in the place you choose. Returns (ok, message, sounds)."""
    h = ensure(d)
    if not 0 <= index < len(h["bags"]):
        return False, "Your shopping bags are empty. Everything is put away." if not h["bags"] else "Choose an item first.", []
    item = h["bags"].pop(index)
    where = place or item["place"]
    h["stored"].setdefault(where, []).append(item["name"])
    h["put_away"] += 1
    _pid, pname, open_s, close_s = next(p for p in PLACES if p[0] == where)
    right = where == item["place"]
    msg = f"You put the {item['name']} in the {pname.lower()}."
    if not right:
        msg += f" It usually goes in the {PLACE_NAMES[item['place']].lower()}, but this works too."
    left = len(h["bags"])
    msg += f" {left} {'thing' if left == 1 else 'things'} left in your bags." if left else " Your shopping bags are empty."
    return True, msg, [("shopping_bag", 0), (open_s, 500), (close_s, 1700)]


def put_all_away(d):
    h = ensure(d)
    if not h["bags"]:
        return False, "Your shopping bags are empty. Everything is put away.", []
    places = {}
    while h["bags"]:
        item = h["bags"].pop(0)
        h["stored"].setdefault(item["place"], []).append(item["name"])
        h["put_away"] += 1
        places[item["place"]] = places.get(item["place"], 0) + 1
    parts = [f"{n} in the {PLACE_NAMES[p].lower()}" for p, n in places.items()]
    seq = [("shopping_bag", 0)]
    t = 600
    for p in list(places)[:5]:
        _pid, _n, o, c = next(x for x in PLACES if x[0] == p)
        seq += [(o, t), (c, t + 1000)]
        t += 1800
    return True, "You unpack every bag and put it all away: " + "; ".join(parts) + ".", seq


def look_in(d, place):
    h = ensure(d)
    things = h["stored"].get(place, [])
    name = PLACE_NAMES.get(place, place)
    if not things:
        return f"The {name.lower()} is empty."
    counts = {}
    for t in things:
        counts[t] = counts.get(t, 0) + 1
    words = [f"{n} {t}" if n > 1 else t for t, n in counts.items()]
    return f"In the {name.lower()}: " + ", ".join(words) + "."


def take_out(d, place, name):
    """Take something back out (to use it or give it away)."""
    h = ensure(d)
    things = h["stored"].get(place, [])
    if name not in things:
        return False, f"There is no {name} in the {PLACE_NAMES.get(place, place).lower()}."
    things.remove(name)
    h["bags"].append({"name": name, "store": "", "place": place_for(name)})
    return True, f"You take the {name} out of the {PLACE_NAMES.get(place, place).lower()}. It is in your bag now."


# ----- the closet -----
def outfits(d):
    """Starter outfits plus clothes you bought and hung in the closet."""
    h = ensure(d)
    bought = [(n, "bought at the mall") for n in dict.fromkeys(h["stored"].get("closet", []) + h["stored"].get("dresser", []))]
    have = {n for n, _w in STARTER_OUTFITS}
    return list(STARTER_OUTFITS) + [b for b in bought if b[0] not in have]


def shoes(d):
    h = ensure(d)
    bought = [(n, "bought at the mall") for n in dict.fromkeys(h["stored"].get("shoes", []))]
    have = {n for n, _w in STARTER_SHOES}
    return list(STARTER_SHOES) + [b for b in bought if b[0] not in have]


def get_dressed(d, outfit_index, shoe_index):
    h = ensure(d)
    o, s = outfits(d), shoes(d)
    if not (0 <= outfit_index < len(o) and 0 <= shoe_index < len(s)):
        return False, "Choose an outfit and shoes first.", []
    h["outfit"], h["shoes"] = o[outfit_index][0], s[shoe_index][0]
    h["dressed"] += 1
    msg = (f"You open the closet, take out your {h['outfit'].lower()} and put it on, then slip on your "
           f"{h['shoes'].lower()}. You look great!")
    return True, msg, [("hangers", 0), ("get_dressed", 900), ("shopping_bag", 3800)]


def wearing(d):
    h = ensure(d)
    return f"You are wearing your {h['outfit'].lower()} with {h['shoes'].lower()}."


def install(cl):
    """Shop purchases go into your shopping bags (furniture is delivered and set up for you)."""
    if getattr(cl.apply_item, "_home_life", False):
        return
    orig = cl.apply_item

    def apply_item(d, store, item):
        ensure(d)               # move in old purchases first, so the new one is not counted twice
        notes = orig(d, store, item)
        if item.get("furniture"):
            ensure(d)["stored"].setdefault("living", []).append(item["name"])
        else:
            add_to_bags(d, item["name"], store["id"])
            notes = (notes + ", " if notes else "") + "in your shopping bag (put it away at home)"
        return notes

    apply_item._home_life = True
    cl.apply_item = apply_item


# ---------------------------------------------------------------------------
# 2.20.0: a description and an uncompressed sound for every outfit, pair of shoes and place
# ---------------------------------------------------------------------------
OUTFIT_DETAILS = {
    "Comfy T-shirt and blue jeans": ("A soft cotton T-shirt and broken-in jeans with a zip fly.", "backpack_zip"),
    "Work uniform": ("A pressed shirt with your name tag and pants with a key clip.", "keys_jingle"),
    "Sunday best": ("Your nicest church clothes, pressed and ready.", "hangers"),
    "Soft pajamas": ("Flannel pajamas, warm and cozy for bedtime.", "carpet_step"),
    "Gym shorts and tank top": ("Light, stretchy clothes for a workout.", "whoosh_2"),
    "Flowered summer dress": ("A light cotton dress covered in little flowers.", "hangers"),
    "Suit and tie": ("A dark suit, white shirt and silk tie for interviews.", "get_dressed"),
    "Cozy sweater and leggings": ("A chunky knit sweater over soft leggings.", "couch_sit"),
    "Raincoat over jeans": ("A hooded raincoat that keeps you dry.", "splash"),
    "Sparkly party outfit": ("Sequins that shimmer when you dance.", "chime"),
    "Hoodie and joggers": ("A zip-up hoodie and comfy joggers.", "backpack_zip"),
    "Swimsuit and cover-up": ("Ready for the beach, the pool or the marina.", "splash"),
}
SHOE_DETAILS = {
    "Sneakers": ("Cushioned sneakers for everyday walking.", "footstep"),
    "Sandals": ("Open sandals for warm days.", "grass_step"),
    "Black dress shoes": ("Shiny leather shoes that click on the floor.", "indoor_step"),
    "Hiking boots": ("Sturdy boots with deep treads for trails.", "grass_step_3"),
    "Fuzzy slippers": ("Soft slippers that pad quietly around the house.", "carpet_step"),
    "High heels": ("Tall heels that click with every step.", "indoor_step_2"),
    "Flip-flops": ("Rubber flip-flops for the beach.", "splash"),
    "Rain boots": ("Waterproof boots for splashing through puddles.", "splash"),
}
PLACE_DETAILS = {
    "closet": "A walk-in closet with hangers for shirts, dresses, suits and coats.",
    "shoes": "A rack by the door with a spot for every pair of shoes.",
    "dresser": "Wooden drawers for pajamas, socks and underwear.",
    "jewelry": "A velvet-lined box for rings, necklaces, watches and glasses.",
    "fridge": "The full-size fridge for milk, eggs, meat, fruit and cold drinks.",
    "pantry": "Shelves for coffee, snacks, cereal, pasta and candy.",
    "kitchen": "Cabinets for pots, pans, dishes and kitchen gadgets.",
    "bathroom": "A cabinet for soap, lotion, towels and makeup.",
    "medicine": "A small cabinet for vitamins, medicine and first aid.",
    "bookshelf": "Shelves for books, audiobooks and games.",
    "desk": "Drawers for laptops, chargers, earbuds and school supplies.",
    "toybox": "A big wooden box full of toys.",
    "kids": "A small dresser for baby and kids' clothes.",
    "music": "A corner with stands for guitars, keyboards and drums.",
    "living": "The living room, where furniture is set up for you.",
    "laundry": "The laundry room with the washer, dryer and vacuum.",
    "hall": "The hall closet for cleaning supplies, party things and everything else.",
    "garage": "Garage shelves for tools, sports gear, garden and car supplies.",
}


def outfit_detail(name):
    return OUTFIT_DETAILS.get(name, ("Something you bought at the mall.", "hangers"))


def shoe_detail(name):
    return SHOE_DETAILS.get(name, ("A pair you bought at the mall.", "footstep"))
