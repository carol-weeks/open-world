"""2.29.0: Aqua Sona and Sona Cleaning Services, jobs on their own tab (Ctrl+U).

2.29.3: Aqua Sona is a water filtration company. Its jobs can be done from home (on the Home Office
tab, Ctrl+O: repair customers' systems remotely and set up new ones) or in person (the work van takes
you to the customer, or drive to work from the Work Day tab). Sona Cleaning Services cleans homes and
offices. Get hired on the tab (a short interview first). The jobs are on the Jobs tab too.
The rules match cleaning.js in the Android game.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
"""

TAB_TITLE = "Aqua Sona and Sona Cleaning Services"
AQUA = "Aqua Sona"
SONA_CLEAN = "Sona Cleaning Services"
CATEGORY = ("cleaning", "Aqua Sona water filtration and Sona Cleaning Services")


def _role(rid, title, employer, pay, desc, tasks, sound):
    return {"id": rid, "title": title, "employer": employer, "pay": pay, "category": "cleaning",
            "field": "cleaning", "sound": sound, "tasks": tasks, "remote": False,
            "desc": f"{desc} ${pay:,} per shift. No degree needed. The company van takes you to each job."}


def _aqua(rid, title, pay, desc, tasks, sound):
    """2.29.3: Aqua Sona water filtration jobs: from home or in person."""
    return {"id": rid, "title": title, "employer": AQUA, "pay": pay, "category": "cleaning",
            "field": "water", "sound": sound, "tasks": tasks, "remote": True,
            "desc": (f"{desc} ${pay:,} per shift. No degree needed. Work from home on the Home Office tab, "
                     "or in person: the work van takes you to the customer.")}


ROLES = [
    _aqua("aqua_remote_tech", "Remote Water System Technician", 230,
          "Connect to customers' smart water filtration systems, find what is wrong and fix it remotely.",
          ["You fixed a stuck valve remotely and the family had clean water again by lunch.",
           "You updated twenty filtration systems and caught a failing pump before it broke."], "typing_fast"),
    _aqua("aqua_installer", "Water Filtration Installer", 240,
          "Install new whole-house and under-sink filtration systems, and set them up remotely for customers.",
          ["You installed a whole-house filter and tested the water: crystal clear.",
           "You set up a new reverse osmosis system and showed the family how it works."], "sink_faucet"),
    _aqua("aqua_service_tech", "Water Filtration Service Technician", 215,
          "Repair filtration systems, change filters and membranes, and test the water.",
          ["You changed six filter cartridges and every water test came back clean.",
           "You found a leak under a sink and fixed it in ten minutes."], "ratchet"),
    _role("sona_house_cleaner", "House Cleaner", SONA_CLEAN, 170,
          "Clean kitchens, bathrooms and living rooms in people's homes.",
          ["You cleaned two homes from top to bottom.",
           "You made a kitchen shine, and the family left you a thank-you note."], "vacuum"),
    _role("sona_office_cleaner", "Office Cleaner", SONA_CLEAN, 180,
          "Empty the trash, vacuum and clean the restrooms in offices after hours.",
          ["You cleaned a whole office floor after everyone went home.",
           "You vacuumed twenty offices and restocked the restrooms."], "vacuum"),
    _role("sona_crew_lead", "Cleaning Crew Leader", SONA_CLEAN, 260,
          "Lead a cleaning crew, check their work and talk with customers.",
          ["You led a crew of four through a big move-out clean.",
           "You checked every room and the customer booked you again."], "pg_broom"),
]
ROLE_IDS = {r["id"] for r in ROLES}
OLD_AQUA_IDS = {"aqua_pool_tech": "aqua_service_tech", "aqua_spa_tech": "aqua_service_tech"}   # 2.29.0 pool jobs

WATER_INTERVIEW = [
    ["What does a water filtration system do?", "Removes dirt, chemicals and germs from the water",
     "Makes the water hotter", "Adds sugar to the water", "Turns water into ice"],
    ["Before you change a filter, what do you do first?", "Turn off the water supply",
     "Turn on every faucet", "Shake the pipes", "Nothing"],
    ["A customer's water tastes bad after a year. What is the likely fix?", "Change the filter cartridges",
     "Buy a new house", "Add more pipes", "Ignore it"],
    ["How can you fix a smart filtration system without driving there?",
     "Connect to it remotely, check its sensors and reset or update it", "Shout at it", "Mail a letter",
     "You never can"],
    ["What does a water test check?", "That the water is clean and safe to drink", "How cold it is",
     "How loud it is", "Its color only"],
    ["A customer is worried about a new install. What do you do?",
     "Explain each step and show them how the system works", "Hurry and leave", "Tell them not to worry",
     "Give them the manual and hang up"],
]

INTERVIEW = [
    ["You find a customer's ring on the floor. What do you do?", "Put it somewhere safe and tell the customer",
     "Keep it", "Throw it away", "Leave it on the floor"],
    ["Why should you never mix bleach and ammonia?", "Together they make a poison gas",
     "They smell too nice", "They stop working", "It wastes soap"],
    ["A floor is wet after mopping. What do you do?", "Put out a wet floor sign",
     "Nothing", "Turn off the lights", "Leave quickly"],
    ["How do you clean a room?", "Top to bottom, so dust falls on parts you have not cleaned yet",
     "Floor first, then the shelves", "Only the middle", "Whatever is easiest"],
    ["Why do pool cleaners test the water?", "So the chlorine is right and the water is safe to swim in",
     "To see how cold it is", "It is just for fun", "To count the leaves"],
    ["A customer is not happy with a room. What do you say?", "Thank them, ask what was missed and fix it",
     "Tell them it is fine", "Argue", "Leave"],
]


def step(key, prompt, sound, done):
    return {"key": key, "prompt": prompt, "sound": sound, "done": done}


AQUA_STEPS = [     # 2.29.3: in person, at the customer's home
    step("v", "Climb into the Aqua Sona work van.", "veh_workvan", "The van pulls up at the customer's house."),
    step("o", "Turn off the water supply.", "ratchet", "The water is off."),
    step("i", "Install the new filtration system under the sink.", "ratchet", "The new system is in place."),
    step("f", "Put in fresh filter cartridges.", "mouse_double", "The filters click into place."),
    step("w", "Turn the water back on and flush the system.", "sink_faucet", "Clean water runs through."),
    step("t", "Test the water and show the customer.", "splash", "The test is perfect. Done. The van heads back."),
]
AQUA_WFH_STEPS = [  # 2.29.3: from the home office
    step("l", "Log in to the Aqua Sona service portal.", "typing_slow", "You are logged in."),
    step("c", "Answer a customer's video call.", "phone_ring", "Their water is running slowly."),
    step("r", "Connect to their system remotely and read its sensors.", "mouse_click", "A clogged filter and a stuck valve."),
    step("f", "Reset the valve and update the system remotely.", "typing_fast", "Fixed. The water flows again."),
    step("n", "Guide another customer through setting up a new system.", "computer_on", "Their new system is online."),
    step("s", "Write your service reports and sign off.", "mouse_double", "Reports sent. Your shift is done."),
]
SONA_STEPS = [
    step("v", "Climb into the Sona Cleaning Services van.", "veh_workvan", "The van parks outside the first job."),
    step("k", "Knock and let yourself in.", "door_open", "The customer says hello."),
    step("t", "Empty the trash cans.", "trash_bin", "The trash is out."),
    step("w", "Wash the dishes and wipe the counters.", "dishes", "The kitchen sparkles."),
    step("b", "Scrub the bathroom sink and tub.", "sink_faucet", "The bathroom is spotless."),
    step("s", "Sweep the hard floors.", "pg_broom", "The floors are swept."),
    step("u", "Vacuum the carpets.", "vacuum", "Done. The place looks brand new."),
]


def find(role_id):
    return next((r for r in ROLES if r["id"] == role_id), None)


def is_cleaning_job(d):
    emp = d.get("employment", {})
    return bool(emp.get("hired")) and emp.get("role_id") in ROLE_IDS


def wfh_steps(role):
    """2.29.3: Aqua Sona's own work-from-home steps, or None for the usual ones."""
    return AQUA_WFH_STEPS if role and role.get("employer") == AQUA else None


def shift_steps(role):
    return AQUA_STEPS if role and role["employer"] == AQUA else SONA_STEPS


def migrate(d):
    """2.29.3: the 2.29.0 pool and spa jobs became water filtration jobs."""
    emp = d.get("employment", {})
    new = OLD_AQUA_IDS.get(emp.get("role_id"))
    if new:
        r = find(new)
        emp.update({"role_id": r["id"], "role_title": r["title"], "employer": r["employer"], "pay": r["pay"]})


def summary(d):
    emp = d.get("employment", {})
    if is_cleaning_job(d) and emp.get("employer") == AQUA:
        return (f"You work as a {emp['role_title']} at Aqua Sona, a water filtration company. "
                "Work from home on the Home Office tab (Ctrl+O) or with Work from home below, repairing "
                "systems and setting up new ones remotely. Or work in person: press Work in person and the "
                f"van takes you to the customer. Shifts worked: {emp.get('shifts', 0)}.")
    if is_cleaning_job(d):
        return (f"You work as a {emp['role_title']} at {emp['employer']}. Press Work in person. "
                "The work van picks you up, so you do not need to drive. "
                f"Shifts worked: {emp.get('shifts', 0)}.")
    head = ("Aqua Sona is a water filtration company: repair and install systems, from home or in person. "
            "Sona Cleaning Services cleans homes and offices. ")
    if emp.get("hired"):
        return head + (f"You work as a {emp.get('role_title')} now. Getting a cleaning job here "
                       "replaces that job.")
    return head + "Choose a job and press Get hired. There is a short interview first."


def merge_into_game(game, city_life):
    """Add the cleaning jobs, their Jobs tab category and their interview questions (only once)."""
    have = {r["id"] for r in game.EMPLOYMENT_ROLES}
    game.EMPLOYMENT_ROLES.extend(r for r in ROLES if r["id"] not in have)
    if not any(c[0] == CATEGORY[0] for c in city_life.JOB_CATEGORIES):
        city_life.JOB_CATEGORIES.append(CATEGORY)
    city_life.INTERVIEW.setdefault("cleaning", INTERVIEW)
    city_life.INTERVIEW.setdefault("water", WATER_INTERVIEW)
    for r in ROLES:
        if r["employer"] == AQUA:
            r["wfh_steps"] = AQUA_WFH_STEPS
    for i, c in enumerate(city_life.JOB_CATEGORIES):
        if c[0] == CATEGORY[0]:
            city_life.JOB_CATEGORIES[i] = CATEGORY
