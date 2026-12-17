"""2.29.1: jobs at the Vape Shop and the coffee shops, on the Jobs tab.

The Jobs tab gets a new group, "Vape Shop and coffee shops", with jobs at the Vape Shop and at
every coffee shop on the Coffee Shops tab. The Coffee Shop Barista job from 2.11.0 moves into
that group too. Get hired the usual way (a 4-question interview), then work your shifts on
the Work Day tab like any other job. The rules match shop_jobs.js in the Android game.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
"""

CATEGORY = ("coffee_vape", "Vape Shop and coffee shops")
VAPE_SHOP = "The Vape Shop"


def _role(rid, title, employer, pay, field, desc, tasks, sound):
    return {"id": rid, "title": title, "employer": employer, "pay": pay, "category": CATEGORY[0],
            "field": field, "sound": sound, "tasks": tasks, "remote": False,
            "desc": f"{desc} ${pay:,} per shift. No degree needed."}


ROLES = [
    _role("vape_associate", "Vape Shop Sales Associate", VAPE_SHOP, 175, "vape",
          "Help customers pick a vape and a flavor, check IDs and run the register.",
          ["You checked every customer's ID and sold a box mod and six flavor pods.",
           "You restocked the e-juice wall and helped a customer switch from cigarettes."], "register_beep"),
    _role("vape_manager", "Vape Shop Manager", VAPE_SHOP, 260, "vape",
          "Run the Vape Shop: order stock, train staff and count the register.",
          ["You ordered new flavors and trained a new sales associate.",
           "You counted the register to the penny and set up a Mango display."], "shop_bell"),
    _role("coffee_shift_lead", "Coffee Shop Shift Leader", "Maple Ridge Coffee House", 230, "food",
          "Lead the morning rush, open the shop and keep the line moving.",
          ["You opened the shop at six and kept the morning line moving.",
           "You trained a new barista on latte art."], "coffee_pour"),
    _role("coffee_roaster", "Coffee Roaster", "Copper Kettle Roastery", 190, "food",
          "Roast the beans in the big copper drum and bag them fresh.",
          ["You roasted forty pounds of beans and bagged them fresh.",
           "You found the perfect roast for the new house blend."], "coffee_brew"),
    _role("espresso_barista", "Espresso Barista", "Lighthouse Espresso Bar", 170, "food",
          "Pull espresso shots and steam milk for lattes and cappuccinos.",
          ["You pulled two hundred espresso shots and made a heart in every latte.",
           "You kept the espresso machine clean and the line happy."], "coffee_pour"),
    _role("tea_server", "Tea and Coffee Server", "Blue Heron Tea and Coffee", 160, "food",
          "Brew teas and coffees and serve them at the tables.",
          ["You brewed twelve kinds of tea and served the whole patio.",
           "You helped a guest find a caffeine-free tea they loved."], "coffee_brew"),
    _role("night_barista", "Night Shift Barista", "Night Owl Coffee", 175, "food",
          "Keep the coffee coming late at night for students and night workers.",
          ["You kept the coffee hot for a room full of students studying for exams.",
           "You served nurses coming off the night shift."], "coffee_pour"),
    _role("cafe_baker", "Bakery Cafe Baker", "Sugar Pine Bakery Cafe", 185, "food",
          "Bake muffins, scones and cinnamon rolls before the cafe opens.",
          ["You baked six dozen muffins before sunrise.",
           "Your cinnamon rolls sold out by nine."], "coffee_brew"),
]
ROLE_IDS = {r["id"] for r in ROLES}
MOVED_ROLE_IDS = {"barista"}     # the 2.11.0 Coffee Shop Barista joins the group

INTERVIEW = [
    ["How old must a customer be to buy a vape in the United States?", "21", "16", "18", "12"],
    ["A customer looks young and has no ID. What do you do?", "Politely refuse the sale",
     "Sell it anyway", "Ask a friend to vouch for them", "Guess their age"],
    ["A customer asks which flavor is best. What do you say?", "Ask what flavors they like and suggest a few",
     "Tell them all flavors are bad", "Ignore them", "Pick the most expensive one"],
    ["Where should e-juice bottles be kept?", "Closed, and away from children and pets",
     "Open on the counter", "In the sun", "In the freezer"],
    ["A customer's vape is leaking. What do you do?", "Check the pod or tank and show them how to fit it right",
     "Tell them to shake it", "Throw it away", "Say it is not your problem"],
]


def merge_into_game(game, city_life):
    """Add the Vape Shop and coffee shop jobs and their Jobs tab group (only once)."""
    have = {r["id"] for r in game.EMPLOYMENT_ROLES}
    game.EMPLOYMENT_ROLES.extend(r for r in ROLES if r["id"] not in have)
    for r in game.EMPLOYMENT_ROLES:
        if r["id"] in MOVED_ROLE_IDS:
            r["category"] = CATEGORY[0]
    if not any(c[0] == CATEGORY[0] for c in city_life.JOB_CATEGORIES):
        city_life.JOB_CATEGORIES.append(CATEGORY)
    city_life.INTERVIEW.setdefault("vape", INTERVIEW)


# ---- 2.29.4: a Work section on the Vape Shop tab itself ------------------------------------
# Josh found no way to work from the Vape Shop tab: its jobs were only on the Jobs tab. Now the
# tab lists the Vape Shop jobs with Get hired and Work a shift, step by step like a cleaning shift.

VAPE_ROLES = [r for r in ROLES if r["employer"] == VAPE_SHOP]
VAPE_ROLE_IDS = {r["id"] for r in VAPE_ROLES}


def _step(key, prompt, sound, done):
    return {"key": key, "prompt": prompt, "sound": sound, "done": done}


VAPE_STEPS = [
    _step("k", "Unlock the Vape Shop door.", "keys_jingle", "The shop is open."),
    _step("b", "Greet a customer at the door.", "shop_bell", "A customer wants a new vape."),
    _step("i", "Check the customer's ID.", "mouse_click", "They are over 21. Good."),
    _step("f", "Help them pick a vape and a flavor.", "shop_chime", "They choose a pod vape and Mango pods."),
    _step("r", "Ring up the sale at the register.", "register_beep", "Paid. You bag it for them."),
    _step("s", "Restock the e-juice wall.", "shopping_bag", "The shelves are full."),
    _step("c", "Count the register and close up.", "cash", "Done. Your shift is over."),
]


def is_vape_job(d):
    emp = d.get("employment", {})
    return bool(emp.get("hired")) and emp.get("role_id") in VAPE_ROLE_IDS


def work_summary(d):
    """The line above the Vape Shop's job list."""
    emp = d.get("employment", {})
    if is_vape_job(d):
        return (f"You work as a {emp['role_title']} at The Vape Shop. Press Work a shift. "
                f"Shifts worked: {emp.get('shifts', 0)}.")
    return ("Work at The Vape Shop: choose a job and press Get hired for a short interview. "
            "Getting hired here replaces the job you have now.")


def role_rows(d):
    emp = d.get("employment", {})
    rows = []
    for r in VAPE_ROLES:
        mine = " (your job)" if emp.get("hired") and emp.get("role_id") == r["id"] else ""
        rows.append(f"{r['title']}: ${r['pay']:,} per shift. {r['desc'].split(' $')[0]}{mine}")
    return rows
