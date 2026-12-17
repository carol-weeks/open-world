"""2.29.0: Aqua Sona and Sona Cleaning Services, cleaning jobs on their own tab (Ctrl+U).

Aqua Sona cleans pools and hot tubs. Sona Cleaning Services cleans homes and offices.
Get hired on the tab (a short interview first), then work a cleaning shift one step at a time:
the company's work van picks you up, so you do not drive. The jobs are on the Jobs tab too.
The rules match cleaning.js in the Android game.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later.
"""

TAB_TITLE = "Aqua Sona and Sona Cleaning Services"
AQUA = "Aqua Sona"
SONA_CLEAN = "Sona Cleaning Services"
CATEGORY = ("cleaning", "Cleaning: Aqua Sona and Sona Cleaning Services")


def _role(rid, title, employer, pay, desc, tasks, sound):
    return {"id": rid, "title": title, "employer": employer, "pay": pay, "category": "cleaning",
            "field": "cleaning", "sound": sound, "tasks": tasks, "remote": False,
            "desc": f"{desc} ${pay:,} per shift. No degree needed. The company van takes you to each job."}


ROLES = [
    _role("aqua_pool_tech", "Pool Cleaning Technician", AQUA, 210,
          "Skim, scrub and vacuum backyard pools and balance the water.",
          ["You cleaned four backyard pools and every one sparkled.",
           "You fished a lost toy out of the deep end and balanced the water."], "splash"),
    _role("aqua_spa_tech", "Hot Tub and Spa Cleaner", AQUA, 190,
          "Drain, scrub and refill hot tubs and spas.",
          ["You drained and scrubbed three hot tubs and refilled them.",
           "You changed a spa filter and the water came out crystal clear."], "sink_faucet"),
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


AQUA_STEPS = [
    step("v", "Climb into the Aqua Sona work van.", "veh_workvan", "The van pulls up at the first pool."),
    step("s", "Skim the leaves off the water.", "splash", "The water is clear of leaves."),
    step("b", "Brush the walls and the tile line.", "pg_broom", "The tile shines."),
    step("u", "Vacuum the bottom of the pool.", "vacuum", "The pool floor is clean."),
    step("t", "Test the water and add chlorine.", "sink_faucet", "The water is safe and balanced."),
    step("d", "Pack up and close the gate.", "door_close", "Done. The van heads back."),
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


def shift_steps(role):
    return AQUA_STEPS if role and role["employer"] == AQUA else SONA_STEPS


def summary(d):
    emp = d.get("employment", {})
    if is_cleaning_job(d):
        return (f"You work as a {emp['role_title']} at {emp['employer']}. Press Work a cleaning shift. "
                "The work van picks you up, so you do not need to drive. "
                f"Shifts worked: {emp.get('shifts', 0)}.")
    head = "Aqua Sona cleans pools and hot tubs. Sona Cleaning Services cleans homes and offices. "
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
