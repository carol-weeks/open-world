"""Open World 2.33.0: daily goals, missions, the achievement board, story lines and Sona AI food delivery.

Everything here is plain data and rules, so the phone game (www/goals.js, data from www/goals_data.js
made by tools/export_goals.py) can follow exactly the same rules.

How progress works: the game calls record(d, event) whenever you do something that counts, such as
ordering food or finishing a shift. Every event has a running total in d["goals"]["counts"]. Daily goals,
missions and story chapters remember the total when they started, so only what you do after that counts.

Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. Licensed under the GNU AGPL version 3 or later.
"""
import datetime

# ---------------------------------------------------------------------------
# Things that count. (id, what it means, words for one, words for many)
# ---------------------------------------------------------------------------
EVENTS = [
    ("food_order", "Order food delivery", "food order", "food orders"),
    ("ai_food", "Order food with Sona AI", "Sona AI order", "Sona AI orders"),
    ("ride", "Take an Uber, Lyft or cab ride", "ride", "rides"),
    ("gig", "Finish an Uber, Lyft or Uber Eats trip", "gig trip", "gig trips"),
    ("task", "Finish a work shift or a step-by-step task", "shift or task", "shifts or tasks"),
    ("trip", "Finish a drive", "drive", "drives"),
    ("buy", "Buy something at the Store or the Mall", "purchase", "purchases"),
    ("cook", "Cook a meal in your kitchen", "meal cooked", "meals cooked"),
    ("gym", "Work out at the gym", "workout", "workouts"),
    ("friend", "Make a new friend", "new friend", "new friends"),
    ("streak", "Collect your Daily Streak reward", "daily reward", "daily rewards"),
    ("visit", "Have a friend over at your home", "friend visit", "friend visits"),
    ("craft", "Pass a craft class or make a craft", "craft class or project", "craft classes or projects"),
    ("bowl", "Bowl a game at the Bowling Alley", "game of bowling", "games of bowling"),
    ("daily_goal", "Finish a daily goal", "daily goal", "daily goals"),
    ("mission", "Finish a mission", "mission", "missions"),
    ("daily_mission", "Finish a daily mission", "daily mission", "daily missions"),
    ("chapter", "Finish a story chapter", "story chapter", "story chapters"),
]
EVENT_IDS = [e[0] for e in EVENTS]
EVENT_BY_ID = {e[0]: e for e in EVENTS}
# What you can pick as the goal of a chapter in your own story.
STORY_GOAL_EVENTS = [e for e in EVENT_IDS if e not in ("daily_goal", "mission", "daily_mission", "chapter")]


def count_words(event, n):
    e = EVENT_BY_ID[event]
    return f"{n} {e[2] if n == 1 else e[3]}"


# ---------------------------------------------------------------------------
# Daily goals: three a day, the same three for everyone on the same day.
# ---------------------------------------------------------------------------
DAILY_POOL = [
    ("food_order", 1, "Order food delivery once"),
    ("ai_food", 1, "Let Sona AI pick and deliver a meal"),
    ("ride", 1, "Take one Uber, Lyft or cab ride"),
    ("gig", 2, "Finish two Uber, Lyft or Uber Eats trips"),
    ("task", 1, "Finish one work shift or task"),
    ("task", 2, "Finish two work shifts or tasks"),
    ("trip", 1, "Finish a drive"),
    ("buy", 2, "Buy two things at the Store or the Mall"),
    ("cook", 1, "Cook a meal at home"),
    ("gym", 1, "Work out at the gym"),
    ("streak", 1, "Collect today's Daily Streak reward"),
    ("visit", 1, "Have a friend over at your home"),
    ("craft", 1, "Pass a craft class or make something at the Craft Center"),
]
DAILY_REWARD = 5000
DAILY_BONUS = 10000          # for finishing all three
DAILY_COUNT = 3

# ---------------------------------------------------------------------------
# 2.38.0: Must Do Today. The same everyday things on the list every day, for everyone.
# (id, what to do, events that count: any one of them, how many)
# ---------------------------------------------------------------------------
MUST_DO = [
    ("must_reward", "Collect your Daily Streak reward", ["streak"], 1),
    ("must_eat", "Eat a meal: cook at home, order food or let Sona AI bring one", ["cook", "food_order", "ai_food"], 1),
    ("must_work", "Go to work: finish a work shift, a task or a gig trip", ["task", "gig"], 1),
    ("must_exercise", "Get some exercise: work out at the gym or bowl a game", ["gym", "bowl"], 1),
    ("must_out", "Get out of the house: drive somewhere or take a ride", ["trip", "ride"], 1),
    ("must_friend", "Spend time with someone: make a new friend or have a friend over", ["friend", "visit"], 1),
]
MUST_COUNT = len(MUST_DO)
MUST_REWARD = 3000
MUST_BONUS = 15000           # for doing everything on the list


def _seed(text):
    """A small number from a date. The phone uses the same sum, so both pick the same goals."""
    s = 0
    for ch in text:
        s = (s * 31 + ord(ch)) % 2147483647
    return s


def daily_picks(day):
    """Indexes into DAILY_POOL for this day: three goals of different kinds."""
    s = _seed(day)
    left = list(range(len(DAILY_POOL)))
    picks = []
    used = set()
    s = s or 1
    while len(picks) < DAILY_COUNT and left:
        s = (s * 48271) % 2147483647          # small enough that the phone's numbers stay exact
        idx = left.pop(s % len(left))
        if DAILY_POOL[idx][0] not in used:    # never two goals of the same kind on one day
            used.add(DAILY_POOL[idx][0])
            picks.append(idx)
    return picks


def _pick_from(day, salt, size, count, kind_of):
    """2.36.0: the same picking as daily_picks, for the daily missions and daily achievements.
    salt makes each list pick differently on the same day; kind_of(i) keeps two of a kind apart."""
    s = _seed(salt + day) or 1
    for _ in range(7):                        # stir well, so the next day is not almost the same
        s = (s * 48271 + 11) % 2147483647
    left = list(range(size))
    picks, used = [], set()
    while len(picks) < count and left:
        s = (s * 48271) % 2147483647
        idx = left.pop(s % len(left))
        if kind_of(idx) not in used:
            used.add(kind_of(idx))
            picks.append(idx)
    return picks


# ---------------------------------------------------------------------------
# 2.36.0: Daily missions. Three new missions every day, all running at once from midnight.
# ---------------------------------------------------------------------------
DAILY_MISSION_POOL = [
    {"id": "dm_morning_rush", "name": "Morning Rush", "reward": 10000,
     "about": "Work a shift and have breakfast brought to you.", "parts": [("task", 1), ("food_order", 1)]},
    {"id": "dm_road_day", "name": "Road Day", "reward": 10000,
     "about": "Drive yourself around town and take one ride.", "parts": [("trip", 2), ("ride", 1)]},
    {"id": "dm_gig_hustle", "name": "Gig Hustle", "reward": 15000,
     "about": "Drive for Uber, Lyft or Uber Eats.", "parts": [("gig", 3)]},
    {"id": "dm_healthy_day", "name": "Healthy Day", "reward": 12000,
     "about": "Work out and cook a meal at home.", "parts": [("gym", 1), ("cook", 1)]},
    {"id": "dm_shopping_spree", "name": "Shopping Spree", "reward": 10000,
     "about": "The Store and the Mall have a one-day sale.", "parts": [("buy", 3)]},
    {"id": "dm_dinner_guest", "name": "Dinner Guest", "reward": 15000,
     "about": "Have a friend over and order dinner.", "parts": [("visit", 1), ("food_order", 1)]},
    {"id": "dm_busy_bee", "name": "Busy Bee", "reward": 15000,
     "about": "Finish three work shifts or tasks.", "parts": [("task", 3)]},
    {"id": "dm_craft_day", "name": "Craft Day", "reward": 12000,
     "about": "Spend the day at the Craft Center.", "parts": [("craft", 2)]},
    {"id": "dm_foodie_day", "name": "Foodie Day", "reward": 12000,
     "about": "Order from a restaurant and let Sona AI pick a meal too.", "parts": [("food_order", 1), ("ai_food", 1)]},
    {"id": "dm_delivery_run", "name": "Delivery Run", "reward": 12000,
     "about": "Do two gig trips, then drive somewhere for yourself.", "parts": [("gig", 2), ("trip", 1)]},
    {"id": "dm_chefs_table", "name": "Chef's Table", "reward": 12000,
     "about": "Cook two meals in your kitchen.", "parts": [("cook", 2)]},
    {"id": "dm_goal_rush", "name": "Goal Rush", "reward": 15000,
     "about": "Finish two of today's daily goals.", "parts": [("daily_goal", 2)]},
    {"id": "dm_out_and_about", "name": "Out and About", "reward": 10000,
     "about": "Take two rides and buy something while you are out.", "parts": [("ride", 2), ("buy", 1)]},
]
DAILY_MISSION_COUNT = 3
DAILY_MISSION_BONUS = 25000      # for finishing all three on the same day
DAILY_MISSION_SALT = "|missions"


def daily_mission_picks(day):
    return _pick_from(day, DAILY_MISSION_SALT, len(DAILY_MISSION_POOL), DAILY_MISSION_COUNT, lambda i: i)


# ---------------------------------------------------------------------------
# 2.36.0: Daily achievements. Four new ones to earn every day.
# (id, name, what to do, kind, event, how many, reward). kind "count": that many today;
# kind "variety": that many different kinds of things today (from VARIETY_EVENTS).
# ---------------------------------------------------------------------------
DAILY_ACH_POOL = [
    ("da_clock_puncher", "Clock Puncher", "Finish 2 work shifts or tasks today.", "count", "task", 2, 3000),
    ("da_big_appetite", "Big Appetite", "Order food delivery 2 times today.", "count", "food_order", 2, 3000),
    ("da_road_runner", "Road Runner", "Finish 3 drives today.", "count", "trip", 3, 4000),
    ("da_gig_star", "Gig Star", "Finish 4 gig trips today.", "count", "gig", 4, 6000),
    ("da_gym_hero", "Gym Hero", "Work out 2 times today.", "count", "gym", 2, 4000),
    ("da_master_chef", "Master Chef", "Cook 3 meals today.", "count", "cook", 3, 5000),
    ("da_big_spender", "Big Spender", "Buy 5 things today.", "count", "buy", 5, 4000),
    ("da_busy_hands", "Busy Hands", "Pass a craft class or make a craft 2 times today.", "count", "craft", 2, 4000),
    ("da_party_host", "Party Host", "Have friends over 2 times today.", "count", "visit", 2, 5000),
    ("da_rider", "Along for the Ride", "Take 2 Uber, Lyft or cab rides today.", "count", "ride", 2, 3000),
    ("da_robot_friend", "Robot's Best Friend", "Order 2 meals with Sona AI today.", "count", "ai_food", 2, 4000),
    ("da_all_rounder", "All-Rounder", "Do 4 different kinds of things today.", "variety", "", 4, 6000),
    ("da_jack", "Jack of All Trades", "Do 6 different kinds of things today.", "variety", "", 6, 10000),
    ("da_perfect_day", "Perfect Day", "Finish all of today's daily goals.", "count", "daily_goal", 3, 8000),
    ("da_mission_day", "Mission Day", "Finish 2 daily missions today.", "count", "daily_mission", 2, 8000),
]
DAILY_ACH_COUNT = 4
DAILY_ACH_BONUS = 15000          # for earning all four on the same day
DAILY_ACH_SALT = "|badges"
VARIETY_EVENTS = ["food_order", "ai_food", "ride", "gig", "task", "trip", "buy", "cook", "gym", "friend",
                  "streak", "visit", "craft", "bowl"]


def daily_ach_picks(day):
    return _pick_from(day, DAILY_ACH_SALT, len(DAILY_ACH_POOL), DAILY_ACH_COUNT,
                      lambda i: DAILY_ACH_POOL[i][4] or DAILY_ACH_POOL[i][3])


# ---------------------------------------------------------------------------
# Missions: longer jobs with a few parts each. One at a time.
# ---------------------------------------------------------------------------
MISSIONS = [
    {"id": "hungry_city", "name": "Hungry City", "reward": 15000,
     "about": "The whole town is hungry tonight. Try every way to get food delivered.",
     "parts": [("food_order", 2), ("ai_food", 1)]},
    {"id": "road_warrior", "name": "Road Warrior", "reward": 25000,
     "about": "Your car drives itself. Put some miles on it.",
     "parts": [("trip", 3), ("gig", 2)]},
    {"id": "hard_worker", "name": "Hard Worker", "reward": 30000,
     "about": "Show your boss what you can do.",
     "parts": [("task", 3)]},
    {"id": "healthy_life", "name": "Healthy Life", "reward": 20000,
     "about": "Cook at home and get to the gym.",
     "parts": [("cook", 2), ("gym", 2)]},
    {"id": "shop_til_you_drop", "name": "Shop Till You Drop", "reward": 20000,
     "about": "The Mall and the Store are having a sale.",
     "parts": [("buy", 5)]},
    {"id": "night_on_the_town", "name": "Night on the Town", "reward": 25000,
     "about": "Get a ride across town and have dinner delivered when you get home.",
     "parts": [("ride", 2), ("food_order", 1)]},
    {"id": "gig_economy", "name": "The Gig Economy", "reward": 40000,
     "about": "Drive for Uber, Lyft and Uber Eats until you have a fat wallet.",
     "parts": [("gig", 5)]},
    {"id": "social_butterfly", "name": "Social Butterfly", "reward": 15000,
     "about": "Make friends in Open World.",
     "parts": [("friend", 2)]},
    {"id": "housewarming", "name": "Housewarming Party", "reward": 25000,
     "about": "Show off your home. Have friends over and order food for everyone.",
     "parts": [("visit", 2), ("food_order", 1)]},
    {"id": "maker", "name": "The Maker", "reward": 20000,
     "about": "Learn a craft at the Craft Center, then make something with it.",
     "parts": [("craft", 3)]},
    {"id": "goal_getter", "name": "Goal Getter", "reward": 50000,
     "about": "Finish daily goals on the Goals tab.",
     "parts": [("daily_goal", 6)]},
]
MISSION_BY_ID = {m["id"]: m for m in MISSIONS}

# ---------------------------------------------------------------------------
# The achievement board. kind "count": an event total; kind "money": cash on hand.
# ---------------------------------------------------------------------------
ACHIEVEMENTS = [
    ("first_bite", "First Bite", "Order food delivery for the first time.", "count", "food_order", 1, 1000),
    ("regular", "Regular Customer", "Order food delivery 10 times.", "count", "food_order", 10, 5000),
    ("robot_chef", "Robot Chef", "Let Sona AI order a meal for you.", "count", "ai_food", 1, 2000),
    ("ai_foodie", "AI Foodie", "Order 10 meals with Sona AI.", "count", "ai_food", 10, 10000),
    ("passenger", "Passenger Seat", "Take your first Uber, Lyft or cab ride.", "count", "ride", 1, 1000),
    ("frequent_rider", "Frequent Rider", "Take 10 rides.", "count", "ride", 10, 5000),
    ("gig_rookie", "Gig Rookie", "Finish your first gig trip.", "count", "gig", 1, 2000),
    ("five_stars", "Five Star Driver", "Finish 25 gig trips.", "count", "gig", 25, 25000),
    ("clock_in", "Clocked In", "Finish your first work shift or task.", "count", "task", 1, 2000),
    ("workhorse", "Workhorse", "Finish 25 shifts or tasks.", "count", "task", 25, 25000),
    ("on_the_road", "On the Road", "Finish your first drive.", "count", "trip", 1, 1000),
    ("road_tripper", "Road Tripper", "Finish 25 drives.", "count", "trip", 25, 20000),
    ("shopper", "Shopper", "Buy 10 things at the Store or the Mall.", "count", "buy", 10, 5000),
    ("home_cook", "Home Cook", "Cook 5 meals at home.", "count", "cook", 5, 5000),
    ("gym_rat", "Gym Rat", "Work out 10 times.", "count", "gym", 10, 10000),
    ("friendly", "Friendly", "Make 3 new friends.", "count", "friend", 3, 5000),
    ("crafty", "Crafty", "Pass 3 craft classes or make 3 crafts.", "count", "craft", 3, 5000),
    ("artisan", "Artisan", "Pass 15 craft classes or make 15 crafts.", "count", "craft", 15, 25000),
    ("bowler", "Bowler", "Bowl your first game at the Bowling Alley.", "count", "bowl", 1, 2000),
    ("kingpin", "Kingpin", "Bowl 10 games.", "count", "bowl", 10, 10000),
    ("host", "Host with the Most", "Have friends over at your home 5 times.", "count", "visit", 5, 10000),
    ("loyal", "Loyal Player", "Collect your Daily Streak reward 7 times.", "count", "streak", 7, 20000),
    ("goal_setter", "Goal Setter", "Finish your first daily goal.", "count", "daily_goal", 1, 1000),
    ("goal_crusher", "Goal Crusher", "Finish 30 daily goals.", "count", "daily_goal", 30, 30000),
    ("agent", "Field Agent", "Finish your first mission.", "count", "mission", 1, 5000),
    ("mission_master", "Mission Master", "Finish every mission.", "count", "mission", len(MISSIONS), 100000),
    ("storyteller", "Storyteller", "Finish your first story chapter.", "count", "chapter", 1, 2000),
    ("page_turner", "Page Turner", "Finish 10 story chapters.", "count", "chapter", 10, 15000),
    ("comfortable", "Comfortable", "Have $250,000 cash.", "money", "", 250000, 0),
    ("millionaire", "Millionaire", "Have $1,000,000 cash.", "money", "", 1000000, 0),
]
ACH_BY_ID = {a[0]: a for a in ACHIEVEMENTS}

# ---------------------------------------------------------------------------
# Built-in story lines. Each chapter: title, what happens, goal (event, count), and either "next"
# or "choices" [(words, chapter id)]. A chapter with neither ends the story.
# ---------------------------------------------------------------------------
STORY_CHAPTER_REWARD = 4000
OWN_CHAPTER_REWARD = 2000
STORY_END_REWARD = 20000

STORIES = [
    {"id": "new_in_town", "name": "New in Town", "about": "You just moved to town with big dreams and an empty fridge.",
     "start": "arrive", "chapters": {
         "arrive": {"title": "Moving Day",
                    "text": "The moving truck pulls away. Your new place is quiet and the fridge is empty. "
                            "Your stomach growls. Your neighbor Rosa leans over the fence and says: "
                            "Nobody cooks on moving day. Order something!",
                    "goal": ("food_order", 1), "next": "first_job"},
         "first_job": {"title": "A Job Offer",
                       "text": "Over dinner you read a flyer under the door: Help wanted, start today. "
                               "Rent is due at the end of the month. Time to earn some money.",
                       "goal": ("task", 1),
                       "choices": [("Save every penny for a house", "saver"), ("Treat yourself and explore the town", "explorer")]},
         "saver": {"title": "The Saver",
                   "text": "You pack lunches and drive for Uber in the evenings. Rosa says she has never seen "
                           "anyone work so hard. Every dollar goes in the jar.",
                   "goal": ("gig", 2), "next": "big_night"},
         "explorer": {"title": "The Explorer",
                      "text": "You decide life is short. You grab a ride across town to see what this place is all about. "
                              "The driver tells you where the best food is.",
                      "goal": ("ride", 1), "next": "big_night"},
         "big_night": {"title": "The Big Night",
                       "text": "Rosa invites the whole street to a party and asks you to bring dinner. You have no time "
                               "to cook, so you ask Sona AI to pick something everyone will love.",
                       "goal": ("ai_food", 1), "next": "home"},
         "home": {"title": "Home at Last",
                  "text": "The party is a hit. Neighbors become friends. As the night ends Rosa raises her glass: "
                          "Welcome home. Invite a friend over to your place to finish the story.",
                  "goal": ("visit", 1)},
     }},
    {"id": "food_empire", "name": "Food Empire", "about": "From delivery driver to the most famous foodie in town.",
     "start": "hungry", "chapters": {
         "hungry": {"title": "Hungry and Broke",
                    "text": "You have a car, a phone and an idea. People want food, fast. You sign up for Uber Eats.",
                    "goal": ("gig", 1), "next": "taste_test"},
         "taste_test": {"title": "The Taste Test",
                        "text": "To know good food you need to taste it. Order from two different places and take notes.",
                        "goal": ("food_order", 2), "next": "the_robot"},
         "the_robot": {"title": "The Robot",
                       "text": "A sleek delivery robot rolls past you. The future is here. Try Sona AI food delivery and "
                               "see how a computer picks a meal.",
                       "goal": ("ai_food", 1),
                       "choices": [("Learn to cook it yourself", "chef"), ("Keep driving and build a fortune", "driver")]},
         "chef": {"title": "The Chef",
                  "text": "You decide the best food is made at home. Cook two meals in your kitchen and perfect your recipe.",
                  "goal": ("cook", 2), "next": "famous"},
         "driver": {"title": "The Driver",
                    "text": "You learn every shortcut in town. Finish three more gig trips and your rating climbs.",
                    "goal": ("gig", 3), "next": "famous"},
         "famous": {"title": "Famous",
                    "text": "The local paper calls you the Food King of Open World. Restaurants want your opinion. "
                            "Finish one more work shift to wrap up a great career.",
                    "goal": ("task", 1)},
     }},
    {"id": "fresh_start", "name": "Fresh Start", "about": "A new year, a healthier you.",
     "start": "resolve", "chapters": {
         "resolve": {"title": "The Resolution",
                     "text": "You write it on a sticky note: Get healthy. Start at the gym.",
                     "goal": ("gym", 1), "next": "kitchen"},
         "kitchen": {"title": "Kitchen Time",
                     "text": "Your trainer says abs are made in the kitchen. Cook a meal at home.",
                     "goal": ("cook", 1), "next": "habit"},
         "habit": {"title": "Making It a Habit",
                   "text": "Good days add up. Come back and collect your Daily Streak reward.",
                   "goal": ("streak", 1), "next": "strong"},
         "strong": {"title": "Stronger Every Day",
                    "text": "You feel great. Two more workouts and you will hardly recognize yourself.",
                    "goal": ("gym", 2)},
     }},
]
STORY_BY_ID = {s["id"]: s for s in STORIES}


# ---------------------------------------------------------------------------
# Save data
# ---------------------------------------------------------------------------
def today():
    return datetime.date.today().isoformat()


def ensure(d):
    g = d.setdefault("goals", {})
    c = g.setdefault("counts", {})
    for e in EVENT_IDS:
        c.setdefault(e, 0)
    g.setdefault("unlocked", {})               # achievement id -> date
    g.setdefault("daily", {})                  # {"day", "base", "done": [bool]*3, "bonus"}
    g.setdefault("mission", None)              # {"id", "base"}
    g.setdefault("missions_done", [])
    g.setdefault("story", None)                # {"kind": "built"|"own", "id", "chapter", "base", "path"}
    g.setdefault("stories_done", [])
    g.setdefault("my_stories", [])             # [{"id", "name", "chapters": [{"title", "text", "goal": [ev, n]}]}]
    g.setdefault("ai", {"auto": False, "orders": 0, "last": ""})
    g["ai"].setdefault("auto", False)
    g["ai"].setdefault("orders", 0)
    g["ai"].setdefault("last", "")
    g.setdefault("earned", 0)
    g.setdefault("dmissions", {})             # 2.36.0: {"day", "picks", "base", "done", "bonus"}
    g.setdefault("dach", {})                  # 2.36.0: {"day", "picks", "base", "done", "bonus"}
    st = g.setdefault("dstats", {})            # 2.36.0: totals and the daily goal streak
    for k, v in (("goal_days", 0), ("goal_streak", 0), ("best_goal_streak", 0), ("last_goal_day", ""),
                 ("missions", 0), ("mission_days", 0), ("badges", 0), ("badge_days", 0)):
        st.setdefault(k, v)
    g.setdefault("musts", {})                 # 2.38.0: {"day", "base", "done": [bool]*MUST_COUNT, "bonus"}
    for k, v in (("must_days", 0), ("must_streak", 0), ("best_must_streak", 0), ("last_must_day", "")):
        st.setdefault(k, v)
    st.setdefault("history", [])               # [[day, goals done, missions done, badges]] for the last 7 days
    return g


def _pay(d, g, amount):
    if amount:
        d["money"] = d.get("money", 0) + amount
        g["earned"] = g.get("earned", 0) + amount


def _daily(d, g, day=None):
    day = day or today()
    dl = g["daily"]
    if dl.get("day") != day:
        dl.clear()
        dl.update({"day": day, "picks": daily_picks(day), "base": dict(g["counts"]),
                   "done": [False] * DAILY_COUNT, "bonus": False})
    return dl


def daily_rows(d, day=None):
    """[(text, done)] for today's goals."""
    g = ensure(d)
    dl = _daily(d, g, day)
    rows = []
    for i, idx in enumerate(dl["picks"]):
        ev, n, text = DAILY_POOL[idx]
        have = min(n, g["counts"][ev] - dl["base"].get(ev, 0))
        rows.append((f"{text}: {'done' if dl['done'][i] else f'{have} of {n}'}. Reward ${DAILY_REWARD:,}.", dl["done"][i]))
    return rows


def _day_list(g, key, day, picks, count):
    """Today's daily missions or achievements; a new day starts fresh from the totals so far."""
    dl = g[key]
    if dl.get("day") != day:
        dl.clear()
        dl.update({"day": day, "picks": picks(day), "base": dict(g["counts"]), "done": [False] * count, "bonus": False})
    return dl


def _dmissions(g, day=None):
    return _day_list(g, "dmissions", day or today(), daily_mission_picks, DAILY_MISSION_COUNT)


def _dach(g, day=None):
    return _day_list(g, "dach", day or today(), daily_ach_picks, DAILY_ACH_COUNT)


def _note_history(g, day):
    """Keep a line for today in the 7-day history."""
    dl, dm, da = g["daily"], g["dmissions"], g["dach"]
    row = [day, sum(dl.get("done", [])) if dl.get("day") == day else 0,
           sum(dm.get("done", [])) if dm.get("day") == day else 0,
           sum(da.get("done", [])) if da.get("day") == day else 0]
    hist = g["dstats"]["history"]
    if hist and hist[-1][0] == day:
        hist[-1] = row
    else:
        hist.append(row)
    del hist[:-7]


def roll_day(d, day=None):
    """Start today's goals, missions and achievements if a new day began. Call before counting anything."""
    g = ensure(d)
    day = day or today()
    _daily(d, g, day)
    _dmissions(g, day)
    _dach(g, day)
    _musts(g, day)
    return g


def _today_count(g, base, ev):
    return g["counts"].get(ev, 0) - base.get(ev, 0)


def goal_streak(d, day=None):
    """Days in a row you finished all of the daily goals (today, or up to yesterday)."""
    st = ensure(d)["dstats"]
    day = day or today()
    yday = (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()
    return st["goal_streak"] if st["last_goal_day"] in (day, yday) else 0


def _time_left(now=None):
    now = now or datetime.datetime.now()
    mins = max(1, int((datetime.datetime.combine(now.date() + datetime.timedelta(days=1), datetime.time()) - now).total_seconds() // 60))
    h, m = divmod(mins, 60)
    return (f"{h} hour{'s' if h != 1 else ''} and " if h else "") + f"{m} minute{'s' if m != 1 else ''}"


def daily_goals_info(d, day=None, now=None):
    g = roll_day(d, day)
    dl, st = g["daily"], g["dstats"]
    n = goal_streak(d, day)
    return (f"Today's goals: {sum(dl['done'])} of {DAILY_COUNT} done. Each pays ${DAILY_REWARD:,}, and all {DAILY_COUNT} "
            f"pay a ${DAILY_BONUS:,} bonus. New goals in {_time_left(now)}. "
            f"Goal streak: {n} day{'s' if n != 1 else ''} in a row with every goal done (best {st['best_goal_streak']}). "
            f"Days with every goal done: {st['goal_days']}.")


def history_rows(d, day=None):
    g = roll_day(d, day)
    _note_history(g, day or today())
    rows = []
    for dday, goals, missions, badges in reversed(g["dstats"]["history"]):
        try:
            name = datetime.date.fromisoformat(dday).strftime("%A, %B %d").replace(" 0", " ")
        except ValueError:
            name = dday
        rows.append(f"{name}: {goals} of {DAILY_COUNT} goals, {missions} of {DAILY_MISSION_COUNT} daily missions, "
                    f"{badges} of {DAILY_ACH_COUNT} daily achievements.")
    return rows


def daily_mission_rows(d, day=None):
    g = roll_day(d, day)
    dm = g["dmissions"]
    rows = []
    for i, idx in enumerate(dm["picks"]):
        m = DAILY_MISSION_POOL[idx]
        if dm["done"][i]:
            state = "done"
        else:
            state = "; ".join(f"{count_words(ev, n)} ({min(n, _today_count(g, dm['base'], ev))} done)" for ev, n in m["parts"])
        rows.append(f"{m['name']}: {m['about']} {state[0].upper() + state[1:]}. Reward ${m['reward']:,}.")
    return rows


def daily_missions_info(d, day=None, now=None):
    g = roll_day(d, day)
    dm, st = g["dmissions"], g["dstats"]
    return (f"Today's missions: {sum(dm['done'])} of {DAILY_MISSION_COUNT} done. They all run at once, nothing to start: "
            f"just play. Finish all {DAILY_MISSION_COUNT} today for a ${DAILY_MISSION_BONUS:,} bonus. "
            f"New missions in {_time_left(now)}. Daily missions finished so far: {st['missions']}.")


def _ach_have(g, base, a):
    if a[3] == "variety":
        return sum(1 for e in VARIETY_EVENTS if _today_count(g, base, e) > 0)
    return _today_count(g, base, a[4])


def daily_ach_rows(d, day=None):
    g = roll_day(d, day)
    da = g["dach"]
    rows = []
    for i, idx in enumerate(da["picks"]):
        a = DAILY_ACH_POOL[idx]
        if da["done"][i]:
            rows.append(f"Earned: {a[1]}. {a[2]}")
        else:
            rows.append(f"Not yet: {a[1]}. {a[2]} {min(a[5], _ach_have(g, da['base'], a))} of {a[5]}. Reward ${a[6]:,}.")
    return rows


def daily_ach_info(d, day=None, now=None):
    g = roll_day(d, day)
    da, st = g["dach"], g["dstats"]
    return (f"Today's achievements: {sum(da['done'])} of {DAILY_ACH_COUNT} earned. Earn all {DAILY_ACH_COUNT} today for a "
            f"${DAILY_ACH_BONUS:,} bonus. New achievements in {_time_left(now)}. "
            f"Daily achievements earned so far: {st['badges']}, on {st['badge_days']} perfect days. "
            f"The lifetime achievement board is on the Goals, Missions and Story tab.")


def _record_daily(d, g, day):
    """Finish daily missions and daily achievements. Returns (message, sound) pairs; may count more events."""
    out = []
    st = g["dstats"]
    dm = g["dmissions"]
    for i, idx in enumerate(dm["picks"]):
        m = DAILY_MISSION_POOL[idx]
        if not dm["done"][i] and all(_today_count(g, dm["base"], ev) >= n for ev, n in m["parts"]):
            dm["done"][i] = True
            st["missions"] += 1
            _pay(d, g, m["reward"])
            out.append((f"Daily mission complete: {m['name']}! You earn ${m['reward']:,}.", "fanfare"))
            out += record(d, "daily_mission", 1, day)
    if all(dm["done"]) and not dm["bonus"]:
        dm["bonus"] = True
        st["mission_days"] += 1
        _pay(d, g, DAILY_MISSION_BONUS)
        out.append((f"Every daily mission is done! Bonus ${DAILY_MISSION_BONUS:,}. New missions at midnight.", "fanfare"))
    da = g["dach"]
    for i, idx in enumerate(da["picks"]):
        a = DAILY_ACH_POOL[idx]
        if not da["done"][i] and _ach_have(g, da["base"], a) >= a[5]:
            da["done"][i] = True
            st["badges"] += 1
            _pay(d, g, a[6])
            out.append((f"Daily achievement earned: {a[1]}! {a[2]} Reward ${a[6]:,}.", "arcade_win"))
    if all(da["done"]) and not da["bonus"]:
        da["bonus"] = True
        st["badge_days"] += 1
        _pay(d, g, DAILY_ACH_BONUS)
        out.append((f"You earned every daily achievement today! Bonus ${DAILY_ACH_BONUS:,}.", "fanfare"))
    _note_history(g, day)
    return out


def _mission_progress(g, m, base):
    return [(ev, n, min(n, g["counts"][ev] - base.get(ev, 0))) for ev, n in m["parts"]]


def mission_rows(d):
    g = ensure(d)
    rows = []
    for m in MISSIONS:
        state = "finished" if m["id"] in g["missions_done"] else (
            "in progress" if (g["mission"] or {}).get("id") == m["id"] else "not started")
        parts = ", ".join(count_words(ev, n) for ev, n in m["parts"])
        rows.append(f"{m['name']} ({state}): {m['about']} Do: {parts}. Reward ${m['reward']:,}.")
    return rows


def start_mission(d, idx):
    g = ensure(d)
    if not 0 <= idx < len(MISSIONS):
        return False, "Choose a mission first."
    m = MISSIONS[idx]
    cur = g["mission"]
    if cur and cur["id"] == m["id"]:
        return False, f"You are already on {m['name']}. " + mission_status(d)
    again = m["id"] in g["missions_done"]
    g["mission"] = {"id": m["id"], "base": dict(g["counts"])}
    msg = f"Mission started: {m['name']}. {m['about']} " + mission_status(d)
    if cur:
        msg = f"You leave {MISSION_BY_ID[cur['id']]['name']} for later. " + msg
    if again:
        msg += " You already finished this one, so it pays half this time."
    return True, msg


def mission_status(d):
    g = ensure(d)
    cur = g["mission"]
    if not cur:
        return "No mission running. Choose one and press Start mission."
    m = MISSION_BY_ID[cur["id"]]
    left = [f"{count_words(ev, n)} ({have} done)" for ev, n, have in _mission_progress(g, m, cur["base"])]
    return f"{m['name']}: " + "; ".join(left) + "."


# ---- stories ---------------------------------------------------------------
def _own_story(g, sid):
    return next((s for s in g["my_stories"] if s["id"] == sid), None)


def _chapter(g, st):
    """The chapter dict the story state points at, or None."""
    if st is None:
        return None
    if st["kind"] == "built":
        return STORY_BY_ID[st["id"]]["chapters"].get(st["chapter"])
    s = _own_story(g, st["id"])
    if s is None or not 0 <= st["chapter"] < len(s["chapters"]):
        return None
    ch = s["chapters"][st["chapter"]]
    return {"title": ch["title"], "text": ch["text"], "goal": tuple(ch["goal"])}


def story_name(g, st):
    if st["kind"] == "built":
        return STORY_BY_ID[st["id"]]["name"]
    s = _own_story(g, st["id"])
    return s["name"] if s else "your story"


def story_list(d):
    """All stories you can follow: built-in first, then your own. [(kind, id, text)]"""
    g = ensure(d)
    rows = []
    for s in STORIES:
        done = " Finished." if s["id"] in g["stories_done"] else ""
        rows.append(("built", s["id"], f"{s['name']}: {s['about']} {len(s['chapters'])} chapters.{done}"))
    for s in g["my_stories"]:
        n = len(s["chapters"])
        rows.append(("own", s["id"], f"Your story, {s['name']}: {n} chapter{'s' if n != 1 else ''}."))
    return rows


def _chapter_intro(g, st):
    ch = _chapter(g, st)
    ev, n = ch["goal"]
    return f"{ch['title']}. {ch['text']} Goal: {count_words(ev, n)}."


def start_story(d, kind, sid):
    g = ensure(d)
    if kind == "built":
        s = STORY_BY_ID.get(sid)
        if s is None:
            return False, "Choose a story first."
        st = {"kind": "built", "id": sid, "chapter": s["start"], "base": dict(g["counts"]), "path": [], "choose": False}
    else:
        s = _own_story(g, sid)
        if s is None:
            return False, "Choose a story first."
        if not s["chapters"]:
            return False, f"{s['name']} has no chapters yet. Add a chapter first."
        st = {"kind": "own", "id": sid, "chapter": 0, "base": dict(g["counts"]), "path": [], "choose": False}
    g["story"] = st
    return True, f"Story started: {s['name']}. Chapter 1, " + _chapter_intro(g, st)


def story_status(d):
    g = ensure(d)
    st = g["story"]
    if not st:
        return "You are not following a story. Choose one below, or write your own."
    ch = _chapter(g, st)
    if ch is None:
        return "Your story is missing. Choose another one."
    num = len(st["path"]) + 1
    if st.get("choose"):
        opts = " or ".join(f"{i + 1}, {c[0]}" for i, c in enumerate(ch["choices"]))
        return f"{story_name(g, st)}, chapter {num} done. Make a choice: {opts}."
    ev, n = ch["goal"]
    have = min(n, g["counts"][ev] - st["base"].get(ev, 0))
    return f"{story_name(g, st)}, chapter {num}: {ch['title']}. {ch['text']} Goal: {count_words(ev, n)}, {have} done."


def story_choices(d):
    """The choice words when the story waits for you to choose, else []."""
    g = ensure(d)
    st = g["story"]
    if not st or not st.get("choose"):
        return []
    return [c[0] for c in _chapter(g, st)["choices"]]


def _next_chapter(g, st):
    """Move st on after a finished chapter. Returns the next chapter, 'choose', or None when it ends."""
    if st["kind"] == "built":
        ch = STORY_BY_ID[st["id"]]["chapters"][st["chapter"]]
        if ch.get("choices"):
            st["choose"] = True
            return "choose"
        if ch.get("next"):
            st["path"].append(st["chapter"])
            st["chapter"] = ch["next"]
            st["base"] = dict(g["counts"])
            return st["chapter"]
        return None
    s = _own_story(g, st["id"])
    if st["chapter"] + 1 < len(s["chapters"]):
        st["path"].append(st["chapter"])
        st["chapter"] += 1
        st["base"] = dict(g["counts"])
        return st["chapter"]
    return None


def choose(d, idx):
    g = ensure(d)
    st = g["story"]
    if not st or not st.get("choose"):
        return False, "There is nothing to choose right now."
    ch = _chapter(g, st)
    if not 0 <= idx < len(ch["choices"]):
        return False, "Choose one of the choices."
    words, nxt = ch["choices"][idx]
    st["path"].append(st["chapter"])
    st["chapter"] = nxt
    st["choose"] = False
    st["base"] = dict(g["counts"])
    return True, f"You chose: {words}. Chapter {len(st['path']) + 1}, " + _chapter_intro(g, st)


def stop_story(d):
    g = ensure(d)
    if not g["story"]:
        return False, "You are not following a story."
    name = story_name(g, g["story"])
    g["story"] = None
    return True, f"You put {name} down. Start it again any time."


# ---- your own stories ------------------------------------------------------
def new_story(d, name):
    g = ensure(d)
    name = (name or "").strip()[:60]
    if not name:
        return False, "Give your story a name.", None
    if any(s["name"].lower() == name.lower() for s in g["my_stories"]):
        return False, f"You already have a story called {name}.", None
    n = 1
    while _own_story(g, f"own{n}"):
        n += 1
    s = {"id": f"own{n}", "name": name, "chapters": []}
    g["my_stories"].append(s)
    return True, f"New story: {name}. Now add its first chapter.", s


def add_chapter(d, sid, title, text, event, count):
    g = ensure(d)
    s = _own_story(g, sid)
    if s is None:
        return False, "Choose one of your own stories first."
    title, text = (title or "").strip()[:80], (text or "").strip()[:1000]
    if not title or not text:
        return False, "A chapter needs a title and what happens in it."
    if event not in STORY_GOAL_EVENTS:
        return False, "Choose a goal for the chapter."
    count = max(1, min(20, int(count)))
    s["chapters"].append({"title": title, "text": text, "goal": [event, count]})
    return True, f"Chapter {len(s['chapters'])} of {s['name']} added: {title}. Goal: {count_words(event, count)}."


def remove_last_chapter(d, sid):
    g = ensure(d)
    s = _own_story(g, sid)
    if s is None or not s["chapters"]:
        return False, "That story has no chapters."
    st = g["story"]
    if st and st["kind"] == "own" and st["id"] == sid and st["chapter"] >= len(s["chapters"]) - 1:
        return False, "You are on that chapter right now. Stop the story first."
    ch = s["chapters"].pop()
    return True, f"Removed the last chapter of {s['name']}: {ch['title']}."


def delete_story(d, sid):
    g = ensure(d)
    s = _own_story(g, sid)
    if s is None:
        return False, "Choose one of your own stories first."
    if g["story"] and g["story"]["kind"] == "own" and g["story"]["id"] == sid:
        g["story"] = None
    g["my_stories"].remove(s)
    return True, f"Deleted your story {s['name']}."


def own_story_text(d, sid):
    """Read a whole story you wrote."""
    g = ensure(d)
    s = _own_story(g, sid)
    if s is None:
        return ""
    if not s["chapters"]:
        return f"{s['name']} has no chapters yet."
    parts = [f"{s['name']}."]
    for i, ch in enumerate(s["chapters"]):
        parts.append(f"Chapter {i + 1}, {ch['title']}. {ch['text']} Goal: {count_words(ch['goal'][0], ch['goal'][1])}.")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# 2.38.0: Must Do Today
# ---------------------------------------------------------------------------
def _musts(g, day=None):
    day = day or today()
    ml = g["musts"]
    if ml.get("day") != day or len(ml.get("done", [])) != MUST_COUNT:
        ml.clear()
        ml.update({"day": day, "base": dict(g["counts"]), "done": [False] * MUST_COUNT, "bonus": False})
    return ml


def _must_have(g, base, events):
    return sum(_today_count(g, base, e) for e in events)


def must_rows(d, day=None):
    """One line for each thing you must do today, with done or not yet."""
    g = roll_day(d, day)
    ml = g["musts"]
    rows = []
    for i, (_id, text, events, need) in enumerate(MUST_DO):
        state = "done" if ml["done"][i] else "not done yet"
        rows.append(f"{text}: {state}. Reward ${MUST_REWARD:,}.")
    return rows


def must_streak(d, day=None):
    """Days in a row you did everything on the Must Do list (today, or up to yesterday)."""
    st = ensure(d)["dstats"]
    day = day or today()
    yday = (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()
    return st["must_streak"] if st["last_must_day"] in (day, yday) else 0


def must_info(d, day=None, now=None):
    g = roll_day(d, day)
    ml, st = g["musts"], g["dstats"]
    n = must_streak(d, day)
    left = MUST_COUNT - sum(ml["done"])
    head = (f"Must Do Today: {sum(ml['done'])} of {MUST_COUNT} done"
            + (f", {left} still to do. " if left else ". Everything is done for today, well done! "))
    return (head + f"These are the same everyday things each day. Each one pays ${MUST_REWARD:,}, and doing all "
            f"{MUST_COUNT} pays a ${MUST_BONUS:,} bonus. The list starts again in {_time_left(now)}. "
            f"Must Do streak: {n} day{'s' if n != 1 else ''} in a row with everything done (best {st['best_must_streak']}). "
            f"Days with everything done: {st['must_days']}.")


def must_left_words(d, day=None):
    """Short words for what is still to do today, for the Hear button."""
    g = roll_day(d, day)
    ml = g["musts"]
    left = [MUST_DO[i][1].split(":")[0] for i in range(MUST_COUNT) if not ml["done"][i]]
    if not left:
        return "Everything on today's Must Do list is done."
    return f"Still to do today: {'; '.join(left)}."


def _record_musts(d, g, day):
    out = []
    ml = _musts(g, day)
    for i, (_id, text, events, need) in enumerate(MUST_DO):
        if not ml["done"][i] and _must_have(g, ml["base"], events) >= need:
            ml["done"][i] = True
            _pay(d, g, MUST_REWARD)
            out.append((f"Must Do done: {text.split(':')[0]}. You earn ${MUST_REWARD:,}.", "chime"))
    if all(ml["done"]) and not ml["bonus"]:
        ml["bonus"] = True
        _pay(d, g, MUST_BONUS)
        out.append((f"Everything on today's Must Do list is done! Bonus ${MUST_BONUS:,}. The list starts again tomorrow.",
                    "fanfare"))
        st = g["dstats"]
        yday = (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()
        st["must_streak"] = st["must_streak"] + 1 if st["last_must_day"] == yday else 1
        st["last_must_day"] = day
        st["must_days"] += 1
        st["best_must_streak"] = max(st["best_must_streak"], st["must_streak"])
    return out


# ---------------------------------------------------------------------------
# Recording progress
# ---------------------------------------------------------------------------
def record(d, event, n=1, day=None):
    """Count something you did. Returns a list of (message, sound) for what you finished or unlocked."""
    g = ensure(d)
    if event not in g["counts"]:
        return []
    day = day or today()
    roll_day(d, day)          # 2.36.0: a new day starts BEFORE this counts, so the first thing you do counts today
    g["counts"][event] += n
    out = []
    # daily goals
    dl = _daily(d, g, day)
    for i, idx in enumerate(dl["picks"]):
        ev, need, text = DAILY_POOL[idx]
        if not dl["done"][i] and g["counts"][ev] - dl["base"].get(ev, 0) >= need:
            dl["done"][i] = True
            _pay(d, g, DAILY_REWARD)
            out.append((f"Daily goal done: {text}. You earn ${DAILY_REWARD:,}.", "chime"))
            out += record(d, "daily_goal", 1, day)
    if all(dl["done"]) and not dl["bonus"]:
        dl["bonus"] = True
        _pay(d, g, DAILY_BONUS)
        out.append((f"All of today's goals are done! Bonus ${DAILY_BONUS:,}. Come back tomorrow for new ones.", "fanfare"))
        st = g["dstats"]
        yday = (datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat()
        st["goal_streak"] = st["goal_streak"] + 1 if st["last_goal_day"] == yday else 1
        st["last_goal_day"] = day
        st["goal_days"] += 1
        st["best_goal_streak"] = max(st["best_goal_streak"], st["goal_streak"])
    # 2.38.0: Must Do Today
    out += _record_musts(d, g, day)
    # 2.36.0: daily missions and daily achievements
    out += _record_daily(d, g, day)
    # the mission
    cur = g["mission"]
    if cur:
        m = MISSION_BY_ID[cur["id"]]
        if all(have >= need for _ev, need, have in _mission_progress(g, m, cur["base"])):
            again = m["id"] in g["missions_done"]
            pay = m["reward"] // 2 if again else m["reward"]
            g["mission"] = None
            if not again:
                g["missions_done"].append(m["id"])
            _pay(d, g, pay)
            out.append((f"Mission complete: {m['name']}! You earn ${pay:,}.", "fanfare"))
            out += record(d, "mission", 1, day)
    # the story
    st = g["story"]
    if st and not st.get("choose"):
        ch = _chapter(g, st)
        if ch is not None:
            ev, need = ch["goal"]
            if g["counts"][ev] - st["base"].get(ev, 0) >= need:
                reward = STORY_CHAPTER_REWARD if st["kind"] == "built" else OWN_CHAPTER_REWARD
                _pay(d, g, reward)
                name = story_name(g, st)
                nxt = _next_chapter(g, st)
                msg = f"Chapter done: {ch['title']}. You earn ${reward:,}. "
                if nxt == "choose":
                    msg += "Now you choose what happens next, on the Goals tab: " + " or ".join(
                        c[0] for c in ch["choices"]) + "."
                elif nxt is None:
                    g["story"] = None
                    if st["kind"] == "built" and st["id"] not in g["stories_done"]:
                        g["stories_done"].append(st["id"])
                        _pay(d, g, STORY_END_REWARD)
                        msg += f"The end of {name}! Story bonus ${STORY_END_REWARD:,}."
                    else:
                        msg += f"The end of {name}!"
                else:
                    msg += f"Next chapter: " + _chapter_intro(g, st)
                out.append((msg, "page_turn"))
                out += record(d, "chapter", 1, day)
    out += check_achievements(d)
    return out


def check_achievements(d):
    g = ensure(d)
    out = []
    for aid, name, about, kind, ev, need, reward in ACHIEVEMENTS:
        if aid in g["unlocked"]:
            continue
        have = g["counts"].get(ev, 0) if kind == "count" else d.get("money", 0)
        if have >= need:
            g["unlocked"][aid] = today()
            _pay(d, g, reward)
            out.append((f"Achievement unlocked: {name}! {about}" + (f" Reward ${reward:,}." if reward else ""), "arcade_win"))
    return out


def achievement_rows(d):
    g = ensure(d)
    rows = []
    for aid, name, about, kind, ev, need, reward in ACHIEVEMENTS:
        if aid in g["unlocked"]:
            rows.append(f"Unlocked: {name}. {about}")
        else:
            have = g["counts"].get(ev, 0) if kind == "count" else int(d.get("money", 0))
            prog = f"${have:,} of ${need:,}" if kind == "money" else f"{have} of {need}"
            rows.append(f"Locked: {name}. {about} {prog}." + (f" Reward ${reward:,}." if reward else ""))
    return rows


def summary(d):
    g = ensure(d)
    dl = _daily(d, g)
    done = sum(dl["done"])
    roll_day(d)
    return (f"Achievements: {len(g['unlocked'])} of {len(ACHIEVEMENTS)} unlocked. Today's goals: {done} of {DAILY_COUNT} done. "
            f"Daily missions: {sum(g['dmissions']['done'])} of {DAILY_MISSION_COUNT} done. "
            f"Daily achievements: {sum(g['dach']['done'])} of {DAILY_ACH_COUNT} earned. "
            f"Missions finished: {len(g['missions_done'])} of {len(MISSIONS)}. Earned from goals: ${g['earned']:,}.")


# ---------------------------------------------------------------------------
# Sona AI food delivery: tell it what you feel like, it picks a meal and sends a robot or drone.
# ---------------------------------------------------------------------------
AI_FEE = 2.99                # no driver to tip
AI_COURIERS = [
    {"id": "robot", "name": "Self-driving robot car", "fee": 0.0, "minutes_off": 5, "sound": "veh_ev_bolt",
     "arrive": "The robot car rolls up to your door and pops open its warm food locker."},
    {"id": "drone", "name": "Delivery drone", "fee": 2.00, "minutes_off": 15, "sound": "ai_drone",
     "arrive": "The drone hums down over your yard and lowers your food on a cable."},
    {"id": "heli", "name": "AI helicopter", "fee": 6.00, "minutes_off": 20, "sound": "heli_land",      # 2.41.0
     "arrive": "The AI helicopter lands on your street and holds out your food in its robot arm."},
]
COURIER_BY_ID = {c["id"]: c for c in AI_COURIERS}
BUDGETS = [("any", "Any price", 0), ("15", "Under $15", 15), ("25", "Under $25", 25), ("40", "Under $40", 40)]

# Words you might say, and the menu words or restaurant kinds they point to.
AI_WORDS = {
    "spicy": ["curry", "tso", "buffalo", "spicy", "tikka", "nachos", "tacos"],
    "hot": ["curry", "spicy", "buffalo", "soup"],
    "cheap": [], "fast": [], "quick": [], "healthy": ["salad", "quinoa", "smoothie", "wrap", "healthy", "edamame"],
    "light": ["salad", "soup", "smoothie", "miso", "wrap"],
    "sweet": ["donuts", "cake", "cinnamon", "cookies", "muffin", "shake", "desserts", "pancake"],
    "dessert": ["donuts", "cake", "cinnamon", "cookies", "desserts"],
    "breakfast": ["pancake", "breakfast", "biscuits", "muffin", "coffee"],
    "morning": ["pancake", "breakfast", "biscuits", "muffin", "coffee"],
    "meat": ["burger", "bacon", "beef", "chicken", "meatball", "lamb", "wings"],
    "chicken": ["chicken", "wings", "tenders"], "beef": ["beef", "burger", "meatball"],
    "vegetarian": ["vegetable", "cheese pizza", "garden salad", "samosas", "quinoa", "edamame", "miso"],
    "veggie": ["vegetable", "cheese pizza", "garden salad", "samosas", "quinoa", "edamame"],
    "seafood": ["sushi", "salmon", "tuna", "california"], "fish": ["salmon", "tuna", "sushi"],
    "comfort": ["mac and cheese", "pizza", "fried chicken", "spaghetti", "alfredo", "biscuits"],
    "cheesy": ["cheese", "alfredo", "parmesan", "nachos", "pizza"],
    "share": ["bucket", "pizza", "dozen", "wings", "large"], "party": ["bucket", "pizza", "dozen", "wings", "large"],
    "snack": ["egg rolls", "garlic knots", "chips", "samosas", "fries", "cookies"],
}


def _clean(text):
    return "".join(ch if ch.isalnum() or ch == " " else " " for ch in (text or "").lower()).split()


def ai_pick(places, craving, budget, hunger, hour):
    """Pick (place, item index, reason) from the food places.

    places: the restaurant list (rides_food.FOOD_PLACES). craving: what you typed. budget: dollars, 0 for any.
    hunger: 0 (starving) to 100 (full). hour: 0 to 23. The same craving always gives the same pick."""
    words = _clean(craving)
    # each word you said, with the menu words it stands for
    wants = [(w, [w] + AI_WORDS.get(w, [])) for w in words]
    cheap = any(w in ("cheap", "budget", "broke") for w in words)
    fast = any(w in ("fast", "quick", "hurry", "now") for w in words)
    best = None
    for p in places:
        for i, (name, price, fill) in enumerate(p["items"]):
            if budget and price > budget:
                continue
            hay = f"{name} {p['kind']} {p['name']}".lower()
            score = 0.0
            matched = [w for w, menu in wants if any(len(m) > 2 and m in hay for m in menu)]
            score += 10 * len(set(matched))
            # how hungry you are: a starving player gets a big meal, a full one gets a snack
            need = max(0, 100 - hunger)
            score -= abs(fill - min(60, need * 0.6)) / 6
            if hour < 11 and p["id"] == "breakfast":
                score += 4
            if hour >= 11 and p["id"] == "breakfast" and not matched:
                score -= 2
            if cheap:
                score -= price / 2
            if fast:
                score -= p["minutes"] / 5
            if best is None or score > best[0]:
                best = (score, p, i, matched)
    if best is None:
        return None, -1, "Nothing on any menu fits that budget."
    _s, p, i, matched = best
    name, price, fill = p["items"][i]
    why = []
    if matched:
        why.append("it matches " + ", ".join(sorted(set(matched))[:3]))
    if hunger < 30:
        why.append("you are very hungry, so it is a filling meal")
    elif hunger > 70:
        why.append("you are not very hungry, so it is a lighter bite")
    if hour < 11 and p["id"] == "breakfast":
        why.append("it is morning")
    if cheap:
        why.append("it is easy on your wallet")
    if fast:
        why.append(f"it comes fast, about {p['minutes']} minutes")
    if budget:
        why.append(f"it is under ${budget}")
    reason = ("I picked it because " + ", and ".join(why) + ".") if why else "It is a good fit for right now."
    return p, i, reason


def ai_total(price, courier_id):
    c = COURIER_BY_ID[courier_id]
    return round(price + AI_FEE + c["fee"], 2)


def ai_order(d, place, idx, courier_id):
    """Pay for a Sona AI order. Returns (ok, message, order)."""
    c = COURIER_BY_ID.get(courier_id)
    if place is None or c is None or not 0 <= idx < len(place["items"]):
        return False, "Sona AI could not find a meal for that. Try other words.", None
    name, price, fill = place["items"][idx]
    total = ai_total(price, courier_id)
    if d.get("money", 0) < total:
        return False, f"Sona AI found {name.lower()} from {place['name']}, but it costs ${total:,.2f} and you do not have enough cash.", None
    d["money"] -= total
    g = ensure(d)
    g["ai"]["orders"] += 1
    g["ai"]["last"] = f"{name} from {place['name']}"
    rf = d.setdefault("rides_food", {})
    rf["orders"] = rf.get("orders", 0) + 1
    minutes = max(5, place["minutes"] - c["minutes_off"])
    order = {"place": place["name"], "item": name, "hunger": fill, "total": total, "courier": c["id"]}
    return True, (f"Sona AI ordered {name.lower()} from {place['name']} for ${total:,.2f}, with no tip needed. "
                  f"A {c['name'].lower()} brings it in about {minutes} minutes."), order


def ai_arrive_text(order):
    c = COURIER_BY_ID.get(order.get("courier"), AI_COURIERS[0])
    return f"{c['arrive']} Your {order['item'].lower()} from {order['place']} is here. You eat it while it is hot."


AUTO_HUNGER = 25             # Sona AI orders by itself when you get this hungry (0 is starving)


def ai_should_auto(d, hunger, busy):
    g = ensure(d)
    return bool(g["ai"]["auto"]) and not busy and hunger <= AUTO_HUNGER


def ai_toggle_auto(d):
    g = ensure(d)
    g["ai"]["auto"] = not g["ai"]["auto"]
    if g["ai"]["auto"]:
        return f"Sona AI will now order a meal by itself when you get very hungry, using your cash."
    return "Sona AI will not order by itself any more."
