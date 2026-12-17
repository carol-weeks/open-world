# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.28.0: home cooking on the Kitchen tab, Coffee Shops, and Flea Markets and Antique Stores.

- Cook for Yourself and Your Family (on the Kitchen tab, 2.28.2): you, your spouse or your
  children get hungry and ask for something. Buy the groceries, cook it with one key press for
  each step, and bring it to the table with H. Careful cooking earns stars and makes everyone
  happier. Buy appliances (new dishes) and comforts (happier meals) for your kitchen.
- Coffee Shops tab: six coffee shops in town, each with its own menu and a punch card
  (every tenth drink at a shop is free).
- Flea Markets and Antique Stores tab: two flea markets and three antique stores, each with
  several vendors or dealers. Every product has its own name, found nowhere else in the game.
  You can make an offer (haggle) once on each product. Antiques are one of a kind: once bought,
  they are sold.

Plain functions with no GTK, so the tests and the phone version share the same rules.
"""

import random

import city_life
import daily_life

# ---------------------------------------------------------------------------
# Cook for Yourself and Your Family: the home cooking game on the Kitchen tab
# ---------------------------------------------------------------------------
# 2.28.2: Carol asked that this feel like working in your own kitchen at home, cooking for
# yourself and your family if you have one. No customers, no cafe, no tips: someone at home is
# hungry, you buy the groceries, cook it step by step and bring it to the table.
HOME_COOK_NAME = "Cook for Yourself and Your Family"
LEVEL_EVERY = 10            # one home cook level for every 10 dishes


def _s(key, prompt, sound, done):
    return daily_life.step(key, prompt, sound, done)


def _dish(did, name, cost, hunger, energy, mental, needs, steps, grown_up=False):
    return {"id": did, "name": name, "cost": cost, "hunger": hunger, "energy": energy, "mental": mental,
            "needs": needs, "grown_up": grown_up, "steps": steps}


HOME_DISHES = [
    _dish("drip", "Cup of coffee", 0.75, 0, 8, 1, None, [
        _s("b", "Brew a fresh pot of coffee.", "coffee_brew", "The pot is full."),
        _s("p", "Pour a cup.", "coffee_pour", "A hot cup of coffee.")], grown_up=True),
    _dish("tea", "Cup of tea", 0.50, 0, 3, 3, None, [
        _s("k", "Switch on the kettle.", "cook_kettle", "The water is boiling."),
        _s("t", "Take a tea bag from the cupboard.", "cupboard", "A tea bag in the mug."),
        _s("p", "Pour the hot water.", "coffee_pour", "The tea is steeping.")]),
    _dish("toast", "Butter toast", 1.00, 10, 3, 1, None, [
        _s("b", "Slice the bread.", "cook_bread", "Two thick slices."),
        _s("t", "Put it in the toaster.", "toaster", "The toast pops up."),
        _s("s", "Spread the butter.", "silverware", "Golden and buttery.")]),
    _dish("muffin", "Warm blueberry muffin", 1.25, 8, 2, 3, None, [
        _s("o", "Warm a muffin in the oven.", "cook_oven", "Warm and soft."),
        _s("p", "Put it on a plate.", "cook_plate", "A muffin on a plate.")]),
    _dish("latte", "Homemade latte", 1.50, 0, 9, 3, "espresso", [
        _s("e", "Pull a shot of espresso.", "coffee_brew", "A rich shot of espresso."),
        _s("m", "Steam the milk.", "cook_kettle", "The milk is hot and foamy."),
        _s("p", "Pour the milk over the espresso.", "coffee_pour", "A smooth latte.")], grown_up=True),
    _dish("cocoa", "Hot cocoa", 1.00, 2, 2, 5, "cocoa", [
        _s("f", "Take the milk from the fridge.", "fridge_open", "Cold milk."),
        _s("m", "Warm it in the microwave.", "microwave", "The milk is warm."),
        _s("s", "Stir in the cocoa.", "silverware", "Chocolatey and sweet.")]),
    _dish("egg_sandwich", "Egg and ham breakfast sandwich", 2.50, 20, 6, 2, "griddle", [
        _s("c", "Crack an egg on the griddle.", "cook_egg", "The egg sizzles."),
        _s("f", "Fry a slice of ham.", "cook_fry", "The ham is browned."),
        _s("b", "Toast the bun.", "cook_bread", "A toasted bun."),
        _s("w", "Put it together.", "cook_plate", "A warm sandwich.")]),
    _dish("smoothie", "Berry smoothie", 2.25, 8, 5, 3, "blender", [
        _s("f", "Take berries and yogurt from the fridge.", "fridge_open", "Berries and yogurt."),
        _s("b", "Blend it.", "cook_mixer", "Thick and smooth."),
        _s("p", "Pour it into a tall glass.", "coffee_pour", "A pink smoothie.")]),
    _dish("roll", "Cinnamon rolls", 1.50, 10, 3, 5, "bakery_oven", [
        _s("d", "Roll out the dough.", "cook_bread", "A swirl of cinnamon dough."),
        _s("o", "Bake them.", "cook_oven", "The whole house smells wonderful."),
        _s("i", "Drizzle the icing.", "silverware", "Sticky and sweet.")]),
    _dish("soup", "Bowl of vegetable soup", 2.00, 22, 5, 3, "soup_kettle", [
        _s("c", "Chop the vegetables.", "cook_chop", "A pile of vegetables."),
        _s("s", "Simmer them on the stove.", "cook_boil", "The soup bubbles."),
        _s("l", "Ladle it into a bowl.", "cook_plate", "A hot bowl of soup.")]),
]
HOME_DISH_BY_ID = {m["id"]: m for m in HOME_DISHES}

# Appliances add dishes. Comforts make meals at home happier (joy: extra happiness and child care).
HOME_KITCHEN_ITEMS = [
    {"id": "espresso", "name": "Espresso machine", "price": 120, "joy": 0, "about": "Make homemade lattes."},
    {"id": "cocoa", "name": "Cocoa maker", "price": 60, "joy": 0, "about": "Make hot cocoa."},
    {"id": "griddle", "name": "Griddle", "price": 150, "joy": 0, "about": "Make egg and ham breakfast sandwiches."},
    {"id": "blender", "name": "Blender", "price": 90, "joy": 0, "about": "Make berry smoothies."},
    {"id": "bakery_oven", "name": "Baking set and second oven rack", "price": 200, "joy": 0, "about": "Bake cinnamon rolls."},
    {"id": "soup_kettle", "name": "Soup pot", "price": 110, "joy": 0, "about": "Make vegetable soup."},
    {"id": "spice_rack", "name": "Spice rack", "price": 25, "joy": 1, "about": "Food tastes better. Meals make everyone a little happier."},
    {"id": "radio", "name": "Kitchen radio", "price": 40, "joy": 1, "about": "Music while you cook. Meals make everyone a little happier."},
    {"id": "herbs", "name": "Window herb garden", "price": 35, "joy": 1, "about": "Fresh basil and mint. Meals make everyone a little happier."},
    {"id": "table", "name": "Family dining table", "price": 180, "joy": 2, "about": "Room for everyone to eat together. Meals make everyone happier."},
]
HOME_ITEM_BY_ID = {u["id"]: u for u in HOME_KITCHEN_ITEMS}
OLD_CAFE_REFUNDS = {"tip_jar": 15, "chalkboard": 40, "lights": 80, "chairs": 140}   # 2.28.0 cafe decorations


def ensure_home_cook(d):
    h = d.setdefault("home_cook", {})
    old = d.pop("cafe", None)
    if old:    # 2.28.0 saves had a cafe counter: keep the appliances, refund the cafe decorations
        h.setdefault("dishes", int(old.get("served", 0)))
        h.setdefault("stars", int(old.get("stars", 0)))
        h.setdefault("items", [u for u in old.get("upgrades", []) if u in HOME_ITEM_BY_ID])
        refund = sum(OLD_CAFE_REFUNDS.get(u, 0) for u in old.get("upgrades", []))
        if refund:
            d["money"] = round(d.get("money", 0) + refund, 2)
    h.setdefault("dishes", 0)
    h.setdefault("stars", 0)
    h.setdefault("items", [])
    h.setdefault("family_meals", 0)
    h.setdefault("request", None)        # {"who": "you" | "spouse" | child name, "name": str, "items": [dish ids]}
    return h


def cook_level(d):
    return ensure_home_cook(d)["dishes"] // LEVEL_EVERY + 1


def joy(d):
    return sum(HOME_ITEM_BY_ID[u]["joy"] for u in ensure_home_cook(d)["items"] if u in HOME_ITEM_BY_ID)


def household(d):
    """Who is at home and might be hungry: you, your spouse, and children one year and older."""
    people = [{"who": "you", "name": "You", "child": False, "grown_up": True}]
    if d.get("spouse"):
        people.append({"who": "spouse", "name": d["spouse"], "child": False, "grown_up": True})
    for k in d.get("children", []):
        years = int(k.get("days", 0)) // 30
        if years >= 1 and k.get("name"):
            people.append({"who": "child", "name": k["name"], "child": True, "grown_up": years >= 13})
    return people


def home_dishes(d, grown_up=True):
    have = set(ensure_home_cook(d)["items"])
    return [m for m in HOME_DISHES if (m["needs"] is None or m["needs"] in have) and (grown_up or not m["grown_up"])]


def request_cost(req):
    return round(sum(HOME_DISH_BY_ID[i]["cost"] for i in req["items"]), 2)


def request_words(req):
    names = [HOME_DISH_BY_ID[i]["name"].lower() for i in req["items"]]
    what = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    groceries = f"Groceries: ${request_cost(req):.2f}."
    if req["who"] == "you":
        return f"You are hungry and feel like making yourself {what}. {groceries}"
    return f"{req['name']} comes into the kitchen and asks if you could make {what}. {groceries}"


def next_request(d, rng=None):
    """Someone at home is hungry. Returns (ok, message)."""
    h = ensure_home_cook(d)
    if h["request"]:
        return False, "You are already making something. " + request_words(h["request"])
    rng = rng or random
    person = rng.choice(household(d))
    menu = home_dishes(d, person["grown_up"])
    count = 1 if cook_level(d) == 1 else rng.choice([1, 1, 2, 2, 3])
    h["request"] = {"who": person["who"], "name": person["name"],
                    "items": [rng.choice(menu)["id"] for _ in range(count)]}
    return True, request_words(h["request"])


def request_task(d):
    """The key-press task for the waiting request, or None."""
    h = ensure_home_cook(d)
    req = h["request"]
    if not req:
        return None
    steps = []
    for iid in req["items"]:
        m = HOME_DISH_BY_ID[iid]
        for s in m["steps"]:
            steps.append(_s(s["key"], f"{m['name']}: {s['prompt']}", s["sound"], s["done"]))
    last = ("Sit down at the table and enjoy it." if req["who"] == "you"
            else f"Bring it to the table for {req['name']}.")
    steps.append(_s("h", last, "cook_plate", "It is on the table."))
    who = "yourself" if req["who"] == "you" else req["name"]
    return daily_life.new_task("homecook", "request", f"cooking for {who}", steps)


def finish_request(d, misses):
    """The food is on the table. Returns the words to say."""
    h = ensure_home_cook(d)
    req = h["request"]
    if not req:
        return "Nobody is waiting for food."
    dishes = [HOME_DISH_BY_ID[i] for i in req["items"]]
    stars = 3 if misses == 0 else 2 if misses <= 2 else 1
    extra = joy(d) + (2 if stars == 3 else 0)
    life = d["life"]
    dl = daily_life.ensure(d)
    level_before = cook_level(d)
    if req["who"] == "you":
        dl["hunger"] = min(100, dl["hunger"] + sum(m["hunger"] for m in dishes))
        life["energy"] = max(0, min(100, life["energy"] + sum(m["energy"] for m in dishes)))
        life["mental"] = max(0, min(100, life["mental"] + sum(m["mental"] for m in dishes) + extra))
        taste = {3: "It is delicious.", 2: "It is pretty good.", 1: "It is a little messy, but it fills you up."}[stars]
        msg = f"You sit down and eat. {taste} You feel {daily_life.hunger_words(dl['hunger'])}."
    else:
        h["family_meals"] += 1
        life["mental"] = max(0, min(100, life["mental"] + 3 + extra))
        react = {3: "loves it and gives you a big thank you", 2: "likes it and says thank you",
                 1: "eats it anyway and smiles at you"}[stars]
        msg = f"{req['name']} {react}."
        if req["who"] == "child":
            kid = next((k for k in d.get("children", []) if k.get("name") == req["name"]), None)
            if kid is not None:
                kid["care"] = max(20, min(100, int(kid.get("care", 85)) + 3 + extra))
                msg += f" Care {kid['care']} of 100."
        msg += " Cooking for your family makes you happy too."
    h["dishes"] += len(dishes)
    h["stars"] += stars
    h["request"] = None
    msg = f"{stars} {'star' if stars == 1 else 'stars'}. " + msg
    if cook_level(d) > level_before:
        msg += f" You are now a level {cook_level(d)} home cook! People ask for more at once."
    return msg


def buy_kitchen_item(d, uid):
    """Buy an appliance or a comfort for your kitchen with cash. Returns (ok, message)."""
    u = HOME_ITEM_BY_ID.get(uid)
    h = ensure_home_cook(d)
    if u is None:
        return False, "Choose something to buy first."
    if uid in h["items"]:
        return False, f"Your kitchen already has the {u['name'].lower()}."
    if d.get("money", 0) < u["price"]:
        return False, f"The {u['name'].lower()} costs ${u['price']:.2f}. You have ${d.get('money', 0):.2f} cash."
    d["money"] = round(d["money"] - u["price"], 2)
    h["items"].append(uid)
    return True, f"You bought the {u['name'].lower()} for ${u['price']:.2f}. {u['about']}"


def home_cook_summary(d):
    h = ensure_home_cook(d)
    people = household(d)
    fam = ("It is just you at home right now." if len(people) == 1 else
           "At home: you, " + ", ".join(p["name"] for p in people[1:]) + ".")
    menu = ", ".join(m["name"].lower() for m in home_dishes(d))
    wait = (" Waiting: " + request_words(h["request"])) if h["request"] else " Nobody is hungry yet. Check who is hungry."
    return (f"{fam} Home cook level {cook_level(d)}. You have made {h['dishes']} dishes and earned {h['stars']} stars"
            f"{', with ' + str(h['family_meals']) + ' meals for your family' if h['family_meals'] else ''}. "
            f"You can make: {menu}.{wait}")


# ---------------------------------------------------------------------------
# Coffee Shops tab
# ---------------------------------------------------------------------------
PUNCH_FREE = 10     # the tenth drink at a shop is free


def _drink(name, price, desc, energy=0, mental=0, hunger=0):
    return {"name": name, "price": price, "desc": desc, "energy": energy, "mental": mental, "hunger": hunger}


COFFEE_SHOPS = [
    {"id": "maple_ridge", "name": "Maple Ridge Coffee House", "about": "The friendly corner shop where baristas work. Warm and busy.",
     "items": [
         _drink("Maple Ridge House Roast", 2.95, "Their everyday medium roast.", energy=6),
         _drink("Maple Brown Sugar Latte", 5.25, "Espresso, steamed milk and maple syrup.", energy=7, mental=3),
         _drink("Ridge Runner Cold Brew", 4.50, "Steeped for 18 hours, smooth and strong.", energy=9),
         _drink("Pumpkin Spice Cortado", 4.75, "A small, strong drink with a little spice.", energy=7, mental=2),
         _drink("Maple Oat Scone", 3.50, "Crumbly with a maple glaze.", hunger=10, mental=2),
         _drink("Sausage and Cheddar Biscuit", 4.95, "A hot breakfast biscuit.", hunger=18, energy=3),
         _drink("Honey Lavender Steamer", 4.25, "Warm milk with honey, no coffee.", mental=5),
         _drink("Ridge Trail Mix Cookie", 2.75, "Oats, raisins and chocolate chips.", hunger=6, mental=2)]},
    {"id": "copper_kettle", "name": "Copper Kettle Roastery", "about": "They roast their own beans in a big copper drum by the window.",
     "items": [
         _drink("Copper Kettle Single Origin Pour-Over", 4.95, "Made one cup at a time.", energy=7, mental=2),
         _drink("Copper Drum Dark Roast", 3.25, "Bold and smoky.", energy=8),
         _drink("Roaster's Flat White", 4.85, "Velvety milk over a double shot.", energy=8),
         _drink("Toasted Hazelnut Mocha", 5.45, "Chocolate, hazelnut and espresso.", energy=7, mental=4),
         _drink("Copper Kettle Espresso Tonic", 4.65, "Espresso over sparkling tonic and ice.", energy=8, mental=1),
         _drink("Roastery Almond Croissant", 4.25, "Flaky, with almond cream.", hunger=12, mental=2),
         _drink("Bean Roaster's Banana Bread", 3.75, "A thick, warm slice.", hunger=12),
         _drink("Chocolate Covered Espresso Beans", 2.95, "A little bag to crunch.", energy=5, mental=2)]},
    {"id": "lighthouse", "name": "Lighthouse Espresso Bar", "about": "A tiny stand-up espresso bar near the marina. Quick and bright.",
     "items": [
         _drink("Lighthouse Double Espresso", 3.25, "Two strong shots.", energy=10),
         _drink("Harbor Fog Latte", 5.15, "Earl Grey tea, vanilla and steamed milk.", energy=4, mental=4),
         _drink("Sea Salt Caramel Macchiato", 5.35, "Sweet and a little salty.", energy=7, mental=3),
         _drink("Foghorn Red Eye", 4.25, "Drip coffee with a shot of espresso in it.", energy=12),
         _drink("Lighthouse Iced Coconut Latte", 5.25, "Cool and tropical.", energy=6, mental=3),
         _drink("Dockside Egg Bites", 5.45, "Two fluffy egg and cheese bites.", hunger=14, energy=3),
         _drink("Lemon Poppy Seed Loaf Slice", 3.25, "Bright and sweet.", hunger=8, mental=2),
         _drink("Sailor's Cinnamon Twist", 3.50, "A twisted pastry with sugar.", hunger=9, mental=2)]},
    {"id": "blue_heron", "name": "Blue Heron Tea and Coffee", "about": "Quiet, with soft chairs, many teas, and books to borrow.",
     "items": [
         _drink("Blue Heron Jasmine Green Tea", 3.25, "A pot of flowery green tea.", energy=3, mental=5),
         _drink("Heron's Nest Chai Latte", 4.75, "Spiced black tea with milk.", energy=5, mental=4),
         _drink("Honeybush Vanilla Herbal Tea", 3.00, "No caffeine, calm and sweet.", mental=6),
         _drink("Blue Heron Matcha Latte", 5.25, "Whisked green tea with milk.", energy=6, mental=3),
         _drink("Cardamom Cafe au Lait", 4.25, "Coffee and warm milk with a hint of cardamom.", energy=6, mental=2),
         _drink("Heron Pond Cucumber Sandwich", 4.50, "Little tea sandwiches.", hunger=10, mental=2),
         _drink("Raspberry Almond Thumbprint Cookie", 2.50, "Buttery with jam.", hunger=5, mental=2),
         _drink("Blue Heron Tomato Basil Soup Cup", 5.25, "A warm cup of soup.", hunger=16, energy=2)]},
    {"id": "night_owl", "name": "Night Owl Coffee", "about": "Open late, with jazz playing and students studying.",
     "items": [
         _drink("Night Owl Midnight Blend", 3.25, "Extra dark roast for late nights.", energy=10),
         _drink("Owl's Eye Cold Foam Brew", 4.95, "Cold brew with sweet cream foam on top.", energy=9, mental=2),
         _drink("Moonlight Lavender Latte", 5.15, "Floral and soft.", energy=5, mental=4),
         _drink("Night Owl Dirty Chai", 5.25, "Chai with a shot of espresso.", energy=9, mental=2),
         _drink("Starry Night Hot Chocolate", 4.25, "With whipped cream and stars of sugar.", mental=6),
         _drink("Night Owl Grilled Panini", 7.25, "Turkey, cheese and pesto, pressed hot.", hunger=22, energy=3),
         _drink("Study Break Brownie", 3.25, "Fudgy and thick.", hunger=7, mental=4),
         _drink("Owl Bite Energy Balls", 3.75, "Oats, peanut butter and honey.", hunger=8, energy=4)]},
    {"id": "sugar_pine", "name": "Sugar Pine Bakery Cafe", "about": "A bakery cafe that smells of fresh bread all day.",
     "items": [
         _drink("Sugar Pine Breakfast Blend", 2.75, "A light, easy coffee.", energy=6),
         _drink("Sugar Pine Vanilla Bean Latte", 5.15, "Real vanilla bean.", energy=7, mental=3),
         _drink("Brown Butter Pecan Cappuccino", 5.25, "Nutty and foamy.", energy=7, mental=3),
         _drink("Fresh Squeezed Pine Orchard Juice", 3.95, "Orange and apple, no coffee.", energy=3, mental=3),
         _drink("Sugar Pine Sourdough Toast", 3.75, "With butter and strawberry jam.", hunger=12),
         _drink("Pine Cone Morning Bun", 3.95, "Orange zest and sugar.", hunger=10, mental=3),
         _drink("Spinach and Feta Hand Pie", 5.75, "Warm and filling.", hunger=18, energy=2),
         _drink("Sugar Pine Lemon Bar", 3.25, "Tart and sweet.", hunger=6, mental=3)]},
]
COFFEE_SHOP_BY_ID = {s["id"]: s for s in COFFEE_SHOPS}


def ensure_shops(d):
    s = d.setdefault("coffee_shops", {})
    s.setdefault("punch", {})        # shop id -> drinks bought since the last free one
    s.setdefault("visits", 0)
    s.setdefault("favorite", "")
    return s


def coffee_price(d, shop, item):
    """What this item costs now: free when the punch card is full."""
    return 0.0 if ensure_shops(d)["punch"].get(shop["id"], 0) >= PUNCH_FREE - 1 else item["price"]


def punch_words(d, shop):
    n = ensure_shops(d)["punch"].get(shop["id"], 0)
    if n >= PUNCH_FREE - 1:
        return "Your punch card is full: the next thing here is free."
    return f"Punch card: {n} of {PUNCH_FREE - 1}. The tenth is free."


def enjoy(d, shop, item, paid):
    """Have the drink or snack you just paid for. Returns words about it."""
    s = ensure_shops(d)
    free = paid <= 0
    s["punch"][shop["id"]] = 0 if free else s["punch"].get(shop["id"], 0) + 1
    s["visits"] += 1
    s["favorite"] = item["name"]
    life = d["life"]
    for stat in ("energy", "mental"):
        if item.get(stat):
            life[stat] = max(0, min(100, life[stat] + item[stat]))
    if item.get("hunger"):
        dl = daily_life.ensure(d)
        dl["hunger"] = max(0, min(100, dl["hunger"] + item["hunger"]))
    feel = []
    if item.get("energy"):
        feel.append("more awake")
    if item.get("mental"):
        feel.append("happier")
    if item.get("hunger"):
        feel.append("less hungry")
    start = f"Free with your punch card: {item['name']}." if free else f"You enjoy the {item['name']}."
    return start + (" You feel " + " and ".join(feel) + "." if feel else "")


# ---------------------------------------------------------------------------
# Flea Markets and Antique Stores tab
# ---------------------------------------------------------------------------
def _goods(text):
    """'Name|price|description|flags' lines. Flags: f furniture, g gift, m<n> mental, h<n> health."""
    out = []
    for line in text.strip().splitlines():
        name, price, desc, *flags = [p.strip() for p in line.split("|")]
        it = {"name": name, "price": float(price), "desc": desc}
        for f in (flags[0].split() if flags else []):
            if f == "f":
                it["furniture"] = True
            elif f == "g":
                it["gift"] = True
            elif f[0] in "mh":
                it[{"m": "mental", "h": "health"}[f[0]]] = int(f[1:])
        out.append(it)
    return out


def _vendor(vid, name, about, haggle, goods):
    return {"id": vid, "name": name, "about": about, "haggle": haggle, "items": _goods(goods)}


MARKETS = [
    {"id": "riverside", "name": "Riverside Sunday Flea Market", "kind": "flea", "scene": "page_town",
     "about": "Rows of tables under tents by the river. Vendors call out and music plays.",
     "vendors": [
         _vendor("rosies_records", "Rosie's Record Crate", "Boxes of old records and players.", 15, """
Scratchy 1962 Doo-Wop Love Songs Record|6|Plays fine with a little crackle.|m2
Box of Forty Country Seven-Inch Singles|18|A mixed box of old country hits.|m3
Rosie's Rebuilt Suitcase Record Player|45|A portable player in a red case.|f m4
Gospel Choir Live Concert LP, 1971|8|Recorded live in a big church.|m3
Hand-Lettered Jazz Record Crate|12|A wooden crate for your records.|f
Cassette Tape Mixtape Bundle of Ten|7|Home-made mixtapes, labels written by hand.|m2
Riverside Brass Band Marching Album|5|Loud and cheerful.|m2
Needle and Stylus Cleaning Kit, Used|4|Keeps records sounding clear.
"""),
         _vendor("tinkers_table", "Tinker Tom's Tool Table", "Rusty and trusty tools, sold by weight.", 20, """
Wooden-Handled Claw Hammer, Well Loved|5|Still drives nails straight.
Coffee Can of Mixed Nuts and Bolts|3|A whole can of odds and ends.
Hand Crank Egg Beater Drill|14|Drills holes the old way.
Tinker Tom's Toolbox with Lift-Out Tray|16|Green metal, a little dented.
Two-Man Crosscut Saw|28|Six feet long, a real workout.|h2
Bundle of Wooden Clamps|9|Five clamps, tied with twine.
Brass Plumb Bob on a String|6|Hangs perfectly straight.
Machinist's Steel Ruler, Pitted|4|Still measures true.
"""),
         _vendor("aunt_junes_quilts", "Aunt June's Quilts and Linens", "Folded quilts, aprons and table cloths.", 10, """
Hand-Stitched Log Cabin Quilt|65|Warm, in reds and browns.|f m5
Feed Sack Print Apron|8|Made from an old flour sack.|g
Crocheted Granny Square Throw|30|Bright squares in every color.|f m4
Embroidered Pillowcase Pair with Bluebirds|12|Soft cotton with stitched birds.|f g
Aunt June's Chenille Bedspread|38|Fluffy rows you can feel.|f m3
Stack of Six Cloth Napkins|6|Mixed patterns, all washed.
Patchwork Pot Holder Set|5|Thick and safe for hot pans.|g
Lace Table Runner|11|Long and delicate.|f
"""),
         _vendor("comic_corner", "Comic Corner Cart", "Comics, trading cards and old toys in plastic bins.", 15, """
Bin of Fifty Mixed Comic Books|20|Superheroes, westerns and funny animals.|m4
Rookie Baseball Card in a Plastic Sleeve|9|A player from 1987.|g
Wind-Up Tin Robot That Still Walks|16|Clanks across the table.|g m3
Bag of Glass Marbles with a Shooter|5|Cool and round in your hand.|g m2
Board Game with All the Pieces Counted|10|The vendor counted every piece.|m3
Yo-Yo Collection on a Card|7|Five yo-yos, one glows.|g m2
Plastic Dinosaur Bucket|6|A bucket of twenty dinosaurs.|g m2
Retro Handheld Electronic Football Game|12|Beeps and buzzes, needs batteries.|g m3
"""),
         _vendor("garden_gate", "Garden Gate Plants and Pots", "Seedlings, herbs and clay pots on a wagon.", 5, """
Potted Rosemary Bush|7|Smells wonderful when you brush it.|f m2
Tray of Six Tomato Seedlings|9|Ready to plant.|h2
Hand-Thrown Clay Flower Pot|11|Thick, with a drain hole.|f
Hanging Fern in a Wire Basket|15|Green and full.|f m3
Mason Jar Herb Garden Kit|10|Basil, mint and parsley.|g h1
Wrought Iron Plant Stand|19|Holds three pots.|f
Bag of Spring Flower Bulbs|8|Tulips and daffodils.|g m2
Wind Chime Made from Old Spoons|13|Rings softly in the breeze.|f m3
"""),
         _vendor("bargain_barrel", "Bargain Barrel Odds and Ends", "Everything in the barrel is a few dollars. Prices are firm.", 0, """
Wooden Spoon Bundle, Five Spoons|3|Smooth from years of stirring.
Mystery Box Wrapped in Brown Paper|5|Nobody knows what is inside.|m3
Hand Bell from a School Classroom|8|Rings loud and clear.|g
Pocket Harmonica in a Tin|6|Plays a little out of tune.|m2
Box of Old Postcards from the Seaside|4|Written on, with stamps.|m2
Ceramic Owl Cookie Jar|9|Its head is the lid.|f
Wooden Checkers Set in a Bag|5|Red and black, a few chipped.|m2
Folding Wooden Yardstick|3|Unfolds to three feet.
"""),
     ]},
    {"id": "railyard", "name": "Old Rail Yard Swap Meet", "kind": "flea", "scene": "page_town",
     "about": "A big Saturday swap meet in an old train yard. Trains rumble past now and then.",
     "vendors": [
         _vendor("track_side_tech", "Trackside Tech Swap", "Old radios, phones and game systems.", 15, """
Shortwave Radio with a Telescoping Antenna|25|Hears stations from far away.|m3
Rotary Dial Telephone in Mint Green|18|Clicks as you dial.|f
Box of Twenty Old Video Game Cartridges|30|Some work if you blow in them.|m4
Walkie-Talkie Pair with Belt Clips|14|Talk across the yard.|g
Clock Radio with Flip Numbers|16|The numbers flip each minute.|f
Bag of Assorted Cables and Chargers|4|You might find the one you need.
Pocket Transistor Radio with Ear Plug|9|Fits in a shirt pocket.|g m2
Trackside Rebuilt Boombox|35|Loud speakers and a tape deck.|m4
"""),
         _vendor("dusty_boots", "Dusty Boots Western Wear", "Cowboy boots, belts and hats by the rail car.", 20, """
Broken-In Leather Cowboy Boots|40|Soft and comfortable already.
Hand-Tooled Belt with Oval Buckle|22|Pattern of leaves and vines.|g
Felt Cattleman Hat|28|Brown with a band of braid.
Pearl Snap Western Shirt|12|Blue plaid.
Leather Saddle Bag|35|For a horse or a bike.
Bolo Tie with Turquoise Stone|15|A cool stone you can feel.|g
Pair of Spurs That Jingle|18|For show; they ring when you walk.|m2
Bandana Bundle of Six|6|Every color.|g
"""),
         _vendor("kitchen_caboose", "The Kitchen Caboose", "Old pots, pans and dishes in a red caboose.", 10, """
Seasoned Cast Iron Skillet, Ten Inch|24|Black and smooth from years of cooking.
Pyrex Mixing Bowl Set of Three|20|Nest inside each other.
Hand-Crank Coffee Grinder|18|Grinds beans with a turn of a crank.|g
Enamel Camp Coffee Pot|14|White with blue speckles.
Wooden Rolling Pin with Red Handles|7|Smooth and heavy.|g
Butter Churn Jar with Paddle|22|Make real butter.|f
Cookie Cutter Tin of Thirty Shapes|9|Stars, hearts and animals.|g m2
Milk Glass Cake Stand|16|White glass with a ruffled edge.|f
"""),
         _vendor("paper_trail", "Paper Trail Books and Maps", "Used books, maps and magazines in milk crates.", 15, """
Stack of Ten Paperback Mysteries|8|Who did it? Find out ten times.|m3
Road Atlas from 1985|5|Before the new highways.|m1
Hardback Bird Guide with Color Plates|12|Every bird in North America.|m2
Large Print Crossword Book, Mostly Unused|3|Only two puzzles done.|m2
Old Farmers' Almanac Collection|10|Weather guesses and pie recipes.|m2
Paper Trail Bedtime Picture Book Bundle|14|Eight bedtime books.|g m3
Box of Sewing Patterns|6|Dresses, aprons and shirts.
Tactile Globe with Raised Mountains|26|Feel the mountains and oceans.|f m3
"""),
         _vendor("wheel_and_spoke", "Wheel and Spoke Sports Swap", "Used sporting goods and bikes.", 20, """
Wooden Tennis Racket in a Press|10|From the days of wooden rackets.|h1
Leather Baseball Glove, Broken In|15|Fits like a hand.|h2
Bowling Ball with Your Name Engraved, Not Yours|9|Engraved Earl. Still rolls fine.|h1
Pair of Roller Skates with Red Wheels|20|Laced up high.|h3
Fishing Tackle Box Full of Lures|22|Two trays of hooks and lures.|m3
Beep Baseball, Used|18|A ball that beeps for blind players.|h3 m3
Set of Horseshoes and Stakes|16|For the backyard.|h2
Croquet Set in a Wooden Cart|30|Six mallets and colored balls.|h2 m2
"""),
         _vendor("mama_lous_jewelry", "Mama Lou's Jewelry Tray", "Costume jewelry on velvet trays.", 10, """
Charm Bracelet with Twelve Charms|18|A horse, a house, a heart and more.|g m2
Clip-On Pearl Earrings|7|Big and round.|g
Mama Lou's Color-Changing Mood Ring|5|Changes color with your mood.|g m2
Rhinestone Brooch Shaped Like a Butterfly|12|Sparkly wings.|g
Beaded Friendship Bracelets, Five Pack|4|Bright beads.|g m2
Man's Wind-Up Wristwatch|25|Ticks loud enough to hear.|g
Locket with Room for Two Pictures|15|Gold color, opens with a click.|g m3
Turquoise and Silver Ring|20|A big blue stone.|g
"""),
     ]},
    {"id": "grandfather_oak", "name": "Grandfather Oak Antiques", "kind": "antique", "scene": "page_stats",
     "about": "An old house full of ticking clocks. Each room is a different dealer.",
     "vendors": [
         _vendor("clockmaker", "The Clockmaker's Room", "Clocks that tick, chime and cuckoo.", 5, """
Walnut Mantel Clock with Westminster Chime, 1910|320|Chimes every quarter hour.|f m4
Black Forest Cuckoo Clock, 1935|450|A carved bird calls out the hour.|f m5
Brass Ship's Bell Clock, 1920|380|Rings like a ship's bell.|f m3
Railroad Conductor's Pocket Watch, 1902|260|Heavy silver case.|g m3
Banjo Wall Clock, 1890|540|Shaped like a banjo.|f
Talking Alarm Clock, 1985|45|An early clock that says the time aloud.|m3
Porcelain Shelf Clock with Painted Roses, 1880|410|Delicate and hand painted.|f
Oak Schoolhouse Wall Clock, 1915|290|Hung in a one-room school.|f
"""),
         _vendor("parlor", "The Front Parlor", "Fancy furniture from old parlors.", 10, """
Victorian Fainting Couch in Green Velvet, 1885|780|Long and elegant.|f m4
Carved Mahogany Pump Organ, 1898|950|Pump the pedals to play.|f m5
Tufted Leather Wingback Chair, 1920|620|Deep and soft.|f m3
Marble-Top Parlor Table, 1870|540|Cool white marble.|f
Stained Glass Tiffany-Style Lamp, 1925|480|Glows in amber and green.|f m3
Pair of Brass Candlesticks, 1860|160|Heavy and tall.|f g
Hand-Carved Rocking Chair with Spindles, 1900|340|Rocks smoothly.|f m3
Walnut Curio Cabinet with Glass Doors, 1905|690|For showing treasures.|f
"""),
         _vendor("attic_trunks", "Attic Trunks and Treasures", "Trunks, letters and things from old attics.", 10, """
Steamer Trunk with Travel Stickers, 1912|260|Stickers from ships and hotels.|f
Bundle of Love Letters Tied with Ribbon, 1944|85|Written during the war.|m2
Feather Quill Pen and Inkwell Set, 1850|140|Glass inkwell.|g
Wedding Veil in a Hat Box, 1930|120|Delicate lace.|g
Family Photo Album with Leather Cover, 1900|95|Faces from long ago.|m2
Child's Wooden Sled with Runners, 1920|130|Red paint, iron runners.|f m3
Porcelain Doll with Glass Eyes, 1895|210|In a lace dress.|g
Military Brass Bugle, 1918|175|Still sounds a call.|m3
"""),
         _vendor("kitchen_hutch", "The Kitchen Hutch", "Dishes and kitchen tools from long ago.", 5, """
Blue Willow China Set for Eight, 1920|360|Plates, cups and saucers.|f
Hand-Cranked Ice Cream Maker, 1910|150|Wooden bucket and crank.|m3
Depression Glass Pink Pitcher, 1935|85|Pressed with a pattern you can feel.|f
Copper Apple Butter Kettle, 1880|290|Huge and shiny.|f
Wooden Dough Bowl Carved from One Log, 1860|230|Long and smooth.|f
Cast Iron Waffle Iron for the Wood Stove, 1900|120|Makes heart-shaped waffles.|g
Tin Bread Box with Painted Wheat, 1925|70|Keeps bread fresh.|f
Silver Plated Tea Service, 1915|420|Teapot, sugar and cream.|f g
"""),
     ]},
    {"id": "lantern_lane", "name": "Lantern Lane Antique Mall", "kind": "antique", "scene": "page_stats",
     "about": "A long hall of dealer booths, lit by old lanterns.",
     "vendors": [
         _vendor("booth_signs", "Booth 4: Signs and Gas Station Finds", "Old signs, oil cans and pumps.", 10, """
Porcelain Gas Station Sign with a Red Horse, 1950|520|Heavy and glossy.|f m3
Visible Glass Gas Pump Globe, 1940|380|A milky glass globe.|f
Embossed Tin Soda Pop Sign, 1955|210|Raised letters you can feel.|f
Oil Can Collection of Six, 1930 to 1960|140|Different brands and colors.|f
Neon Diner Open Sign, 1960|330|Buzzes and glows red.|f m3
Route Sixty-Six Shield Road Sign, 1950|260|Real highway sign.|f m2
Tin Toy Tow Truck, 1958|95|Pressed tin with a crank hook.|g m2
Gas Station Attendant's Cap, 1948|60|With a cloth badge.|g
"""),
         _vendor("booth_music", "Booth 11: Music Room Antiques", "Instruments and music machines.", 5, """
Hand-Cranked Phonograph with a Brass Horn, 1910|680|Plays wax records.|f m5
Upright Player Piano with Twenty Rolls, 1915|1450|Plays by itself when you pump the pedals.|f m6
Mandolin with Mother-of-Pearl Inlay, 1920|340|Bright, ringing strings.|m4
Brass Cornet in a Velvet Case, 1905|260|Polished and playable.|m3
Wooden Music Box Playing a Waltz, 1890|220|Wind it and it plays.|g m4
Accordion with Red Bellows, 1935|390|Squeezes out polkas.|m4
Tube Radio in a Cathedral Cabinet, 1932|310|Warms up with a hum.|f m3
Sheet Music Collection of Two Hundred Songs, 1900 to 1940|75|Old songs.|m2
"""),
         _vendor("booth_lighting", "Booth 17: Lamps and Lanterns", "Lamps, lanterns and lights from every age.", 10, """
Railroad Brakeman's Lantern, 1905|150|Red glass globe.|f
Hurricane Oil Lamp with Etched Glass, 1880|130|Tall glass chimney.|f
Brass Miner's Carbide Lamp, 1915|110|Worn on a miner's hat.|g
Art Deco Torchiere Floor Lamp, 1930|360|Tall and sleek.|f
Milk Glass Hobnail Lamp, 1950|95|Covered in little bumps you can feel.|f
Ship's Mast Lantern in Copper, 1900|240|Green-tinted copper.|f
Lava Lamp in Orange, 1968|65|Bubbles slowly.|f m3
Chandelier with Crystal Drops, 1920|720|Drops chime softly when touched.|f m3
"""),
         _vendor("booth_toys", "Booth 22: Yesterday's Toys", "Toys your grandparents played with.", 10, """
Rocking Horse with a Real Horsehair Mane, 1900|480|Carved and painted.|f m4
Cast Iron Mechanical Bank, 1890|360|A dog jumps when you drop a coin.|g m3
Wooden Noah's Toy Boat with Paired Animals, 1910|290|Twenty little animals.|g m3
Tin Wind-Up Carousel That Plays Music, 1930|230|Horses spin around.|g m4
Electric Toy Train Set with Figure Eight Track, 1950|420|Whistle and all.|m5
Teddy Bear with Shoe-Button Eyes, 1910|340|Worn and loved.|g m4
Marble Collection in a Leather Pouch, 1920|85|Clay and glass marbles.|g m2
Wooden Spinning Top with String, 1900|35|Spins for a long time.|g m2
"""),
     ]},
    {"id": "ironwood_barn", "name": "Ironwood Barn Antiques", "kind": "antique", "scene": "page_stats",
     "about": "A big red barn in the country with farm antiques in every stall.",
     "vendors": [
         _vendor("hayloft", "The Hayloft Dealer", "Farm tools and barn things.", 15, """
Horse-Drawn Plow, 1890|420|Wood and iron.|f
Cast Iron Dinner Bell on a Post, 1900|260|Calls everyone in from the fields.|f m3
Wooden Butter Churn with Dasher, 1870|240|Taller than your knees.|f
Hand Pump from an Old Well, 1910|190|Cast iron, still moves.|f
Galvanized Milk Can, 1930|60|Holds ten gallons.|f
Leather Horse Harness with Brass Bells, 1900|210|Jingles like a sleigh.|m3
Wooden Hay Rake, 1895|85|Long wooden teeth.|f
Weather Vane with a Rooster, 1920|310|Copper, turned green.|f m2
"""),
         _vendor("stall_quilts", "Stall 3: Country Quilts and Samplers", "Old quilts and needlework.", 10, """
Double Wedding Ring Quilt, 1935|420|Rings of tiny patches.|f m4
Cross-Stitch Alphabet Sampler, 1840|380|Stitched by a girl of twelve.|f
Crazy Quilt with Velvet Patches, 1890|510|Every patch a different shape.|f m3
Hooked Rug with a Sleeping Cat, 1920|190|Thick and soft.|f m3
Handwoven Coverlet in Indigo, 1850|460|Blue and white wool.|f
Feather Pillow in Ticking Stripes, 1930|55|Stuffed with goose down.|f
Sewing Box on Legs, 1900|170|Full of old spools.|f
Spinning Wheel, 1860|540|Turns with a foot pedal.|f m3
"""),
         _vendor("stall_country_store", "Stall 7: General Store Shelf", "Things from an old general store.", 10, """
Brass Cash Register That Rings, 1905|880|Rings a bell when the drawer opens.|f m4
Coffee Bean Grinder for a Store Counter, 1890|460|Two big iron wheels.|f
Glass Candy Jar with Lid, 1910|85|Big enough for a pound of candy.|f
Wooden Seed Store Cabinet with Drawers, 1900|620|Thirty little drawers.|f
Hanging Store Scale with Brass Face, 1915|210|Weighs up to sixty pounds.|f
Tin Spice Canisters, Set of Eight, 1920|120|Cinnamon, clove and more.|f
Pickle Barrel, 1900|140|Oak staves and iron hoops.|f
Wooden Crate from a Soda Bottler, 1940|50|Holds twenty-four bottles.|f
"""),
         _vendor("stall_rustic", "Stall 12: Rustic Furniture", "Heavy wooden furniture made by hand.", 15, """
Harvest Dining Table, Eight Feet Long, 1880|980|Seats a big family.|f m3
Pie Safe with Punched Tin Doors, 1870|560|Tin doors with star patterns.|f
Ladder-Back Chairs with Rush Seats, Set of Four, 1900|480|Woven seats.|f
Blanket Chest with Old Blue Paint, 1850|420|Painted by hand.|f
Hoosier Kitchen Cabinet, 1925|720|Built-in flour sifter.|f
Church Pew from a Country Chapel, 1890|360|Long enough for five.|f m2
Wooden Cradle That Rocks, 1880|310|Rocks a baby to sleep.|f m3
Barn Door Coat Rack with Iron Hooks, 1910|140|Made from barn wood.|f
"""),
     ]},
]
MARKET_BY_ID = {m["id"]: m for m in MARKETS}


def ensure_markets(d):
    m = d.setdefault("markets", {})
    m.setdefault("sold", [])         # keys of antiques that are sold
    m.setdefault("deals", {})        # key -> agreed price, or 0 when the seller said no
    m.setdefault("bought", 0)
    m.setdefault("saved", 0.0)
    return m


def item_key(market, vendor, item):
    return f"{market['id']}:{vendor['id']}:{item['name']}"


def is_sold(d, market, vendor, item):
    return market["kind"] == "antique" and item_key(market, vendor, item) in ensure_markets(d)["sold"]


def market_price(d, market, vendor, item):
    deal = ensure_markets(d)["deals"].get(item_key(market, vendor, item))
    return deal if deal else item["price"]


def item_words(d, market, vendor, item):
    if is_sold(d, market, vendor, item):
        return f"{item['name']}: sold. {item['desc']}"
    price = market_price(d, market, vendor, item)
    deal = " (your deal)" if price != item["price"] else ""
    one = " One of a kind." if market["kind"] == "antique" else ""
    return f"{item['name']}: ${price:,.2f}{deal}. {item['desc']}{one}"


def haggle(d, market, vendor, item):
    """Make an offer, once for each product. Returns (ok, message)."""
    if is_sold(d, market, vendor, item):
        return False, f"The {item['name']} is already sold."
    m = ensure_markets(d)
    key = item_key(market, vendor, item)
    if key in m["deals"]:
        return False, ("You already made an offer on this. " +
                       (f"Your deal is ${m['deals'][key]:,.2f}." if m["deals"][key] else "The seller said no."))
    if vendor["haggle"] <= 0:
        m["deals"][key] = 0
        return False, f"The seller at {vendor['name']} shakes their head. Prices are firm here."
    price = round(item["price"] * (100 - vendor["haggle"]) / 100, 2)
    m["deals"][key] = price
    return True, (f"You offer less. The seller at {vendor['name']} thinks it over and agrees: "
                  f"${price:,.2f} instead of ${item['price']:,.2f}.")


def bought(d, market, vendor, item, paid):
    """Take home what you just paid for. Returns words about it."""
    m = ensure_markets(d)
    if market["kind"] == "antique":
        m["sold"].append(item_key(market, vendor, item))
    m["bought"] += 1
    m["saved"] = round(m["saved"] + max(0.0, item["price"] - paid), 2)
    notes = city_life.apply_item(d, {"id": f"{market['id']}_{vendor['id']}"}, item)
    return f"You bought the {item['name']} for ${paid:,.2f}." + (f" {notes[0].upper() + notes[1:]}." if notes else "")


def market_summary(d, market):
    m = ensure_markets(d)
    kind = "flea market" if market["kind"] == "flea" else "antique store"
    left = sum(1 for v in market["vendors"] for it in v["items"] if not is_sold(d, market, v, it))
    extra = " Every antique is one of a kind." if market["kind"] == "antique" else ""
    return (f"{market['name']}, a {kind} with {len(market['vendors'])} sellers and {left} things for sale. "
            f"{market['about']}{extra} You can make an offer once on each thing. "
            f"You have bought {m['bought']} things at markets and saved ${m['saved']:,.2f} by haggling.")


TAB_SCENES = {"coffee": ["mall_cafe", 0.26], "fleamarket": ["page_town", 0.24]}
