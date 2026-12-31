#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
"""Open World - an accessible open-world driving and life game for GTK3.

Pick up cargo jobs, drive your truck between towns, watch your speed,
fuel and the traffic, and deliver on time to earn money for bigger trucks.

Built for blind and sighted players:
  * every control works from the keyboard
  * a live engine sound rises and falls with your speed
  * parking-sensor beeps warn you about traffic ahead, panned left/right
    for cars beside you
  * road signs, fuel stations, cameras and the depot are spoken aloud
    (espeak-ng) and sent to screen readers such as Orca
  * large text and high contrast options

Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. Licensed under the GNU AGPL version 3 or later.
"""

import array
import datetime
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import wave
import weakref

import gi
try:
    import numpy as np  # makes the live engine mixer fast enough for full-quality 44100 Hz sound
except ImportError:  # pragma: no cover - the game still runs without it
    np = None

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import app_voices  # noqa: E402
import life_world  # noqa: E402
import city_life  # noqa: E402
import fun_world  # noqa: E402
import daily_life  # noqa: E402
import music_world  # noqa: E402
import family_work  # noqa: E402
import home_life  # noqa: E402
import home_buying  # noqa: E402
import elevators  # noqa: E402
import door_visitors  # noqa: E402
import self_voice  # noqa: E402
import bots  # noqa: E402
import ai_garage  # noqa: E402
import ai_missions  # noqa: E402
import mall_world
import christmas
import holidays  # noqa: E402
import world_more  # noqa: E402
import greetings  # noqa: E402
import rides_food  # noqa: E402
import market  # noqa: E402
import gas_station  # noqa: E402
import vape_shop  # noqa: E402
import goals_story  # noqa: E402
import home_visits  # noqa: E402
import crafts  # noqa: E402
import bowling  # noqa: E402  2.37.0: the Bowling Alley
import cafe_market  # noqa: E402
import cleaning_jobs  # noqa: E402
import shop_jobs  # noqa: E402
import ow_apps  # noqa: E402
import ow_net  # noqa: E402
import ow_server  # noqa: E402
import types  # noqa: E402

try:
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst  # noqa: E402
    Gst.init(None)
except (ValueError, ImportError):
    Gst = None

APP_NAME = "Open World"
DATA_DIR = os.path.join(GLib.get_user_data_dir(), "open-world")
SAVE_FILE = os.path.join(DATA_DIR, "save.json")
PLAYERS_FILE = os.path.join(DATA_DIR, "players.json")

# --------------------------------------------------------------------------
# Game data
# --------------------------------------------------------------------------
CITIES = {
    "Maple Ridge": (0, 0), "Ironport": (9, 2), "Cedar Falls": (4, 8),
    "Sunvale": (13, 9), "Harbor Point": (-6, 6), "Redstone": (7, -6),
    "Lakeshore": (-4, -7), "Pine Junction": (15, -3), "Granite City": (-10, -1),
    "Westbrook": (2, 14), "Ocean Bay": (-12, 9), "Snowpeak": (10, -11),
    "Willow Farm": (-8, -12), "Desert Springs": (18, 4),
}

# name, class needed, pay per km, weight (0-1), fragile, hazardous
CARGO = [
    ("Groceries", 1, 260, 0.30, False, False),
    ("Furniture", 1, 280, 0.35, True, False),
    ("Mail and parcels", 1, 250, 0.20, False, False),
    ("Fresh fruit", 1, 300, 0.30, True, False),
    ("Lumber", 2, 330, 0.55, False, False),
    ("Fuel tanker", 2, 420, 0.60, False, True),
    ("Glass panels", 2, 400, 0.45, True, False),
    ("New cars", 3, 470, 0.65, True, False),
    ("Steel beams", 3, 450, 0.80, False, False),
    ("Chemicals", 3, 540, 0.60, False, True),
    ("Wind turbine blade", 4, 650, 0.85, True, False),
    ("Mining excavator", 4, 700, 1.00, False, False),
]

# name, class, price, top speed km/h, acceleration km/h per second, tank litres,
# litres per km, paint colour, description
TRUCKS = [
    ("Rookie 200", 1, 0, 95, 7.0, 120, 7.5, (0.85, 0.15, 0.15),
     "A small red starter truck. Slow but reliable."),
    ("Road Hauler", 2, 14000, 105, 8.5, 160, 7.0, (0.10, 0.35, 0.85),
     "A blue mid-size truck that can pull lumber, glass and fuel tankers."),
    ("Highway King", 3, 38000, 115, 10.0, 200, 6.5, (0.95, 0.70, 0.05),
     "A big yellow rig for cars, steel and chemicals."),
    ("Titan XL", 4, 85000, 125, 11.5, 260, 6.0, (0.15, 0.60, 0.25),
     "A huge green heavy-haul tractor for oversized loads."),
    ("Chevy Camaro", 1, 12000, 145, 13.0, 75, 9.0, (0.85, 0.15, 0.15),
     "A classic Chevy V8 muscle car for fast Class 1 courier runs."),
    ("Ford F-150", 1, 16000, 135, 11.5, 95, 8.5, (0.15, 0.40, 0.85),
     "A rugged Ford pickup built for quick Class 1 deliveries."),
    ("Corvette Stingray", 1, 32000, 175, 16.0, 70, 10.0, (0.95, 0.80, 0.05),
     "An iconic American V8 sports car for blistering Class 1 express runs."),
]


def vehicle_sound_kind(idx):
    """Return 'truck', 'chevy', 'ford', 'corvette' or 'car' for vehicle index idx,
    or 'veh_<id>' for the 40 Car Dealership vehicles, which each have their own engine."""
    if 0 <= idx < len(TRUCKS):
        free = rides_food.sound_kind(TRUCKS[idx][0]) or market.sound_kind(TRUCKS[idx][0])
        if free:
            return free
        vid = world_more.sound_id_for_name(TRUCKS[idx][0])
        if vid:
            return "veh_" + vid
    return daily_life.sound_kind_for(idx)

SCHOOL_LESSONS = [
    {"id": "l1", "title": "Lesson 1: Speed, Gears, and Air Brakes", "kind": "drive", "km": 1.6, "reward": 250,
     "desc": "Empty practice road. The school truck drives itself: listen to it shift through the gears, "
             "keep to the 70 km/h highway zone, and hiss its air brakes near the yard."},
    {"id": "l2", "title": "Lesson 2: Lane Changes and Passing Traffic", "kind": "drive", "km": 2.4, "reward": 350,
     "desc": "Multi-lane traffic practice. The truck drives itself. Listen for parking-sensor beeps and real "
             "passing cars beside you, and honk with H to clear slow cars."},
    {"id": "l3", "title": "Lesson 3: Fuel Stops, Cameras, and Roadworks", "kind": "drive", "km": 3.0, "reward": 450,
     "desc": "Listen for a speed camera and a closed left-lane roadworks zone. The truck drives itself "
             "and pulls in at the fuel station on the way."},
    {"id": "drivers", "title": "Driver's License Written Test (6 questions, 4 right to pass)", "kind": "license",
     "license": "drivers", "reward": 100,
     "desc": "No driving needed: answer 6 multiple-choice questions about road rules. Get 4 right to earn your Driver's License."},
    {"id": "written", "title": "CDL Written Test (6 questions, 4 right to pass)", "kind": "license", "license": "cdl", "reward": 500,
     "desc": "No road test needed: answer 6 multiple-choice commercial driving questions. Get 4 right to earn your CDL."},
    {"id": "cdl", "title": "CDL Road Test", "kind": "drive", "km": 4.2, "reward": 1500,
     "desc": "Full graded check-ride with speed zones, traffic, roadworks, speed cameras, and a fuel stop. "
             "Finish with zero crashes and zero speeding fines to earn your CDL Certificate and $1,500 bonus."},
]

CDL_QUESTIONS = [
    ("Which lane and speed do you need to refuel at a highway fuel station?",
     ["Right lane at 40 km/h or less", "Left lane at 80 km/h", "Middle lane at full speed"], 0,
     "Fuel stations are on the right, so a vehicle pulls in from the right lane at 40 km/h or less."),
    ("What does a low knock or passing-car sound on the left or right speaker mean?",
     ["A vehicle is beside you in that lane", "Your fuel tank is full", "You reached the depot"], 0,
     "A sound on the left or right means a vehicle is beside you, so that lane is blocked."),
    ("When roadworks appear ahead, which lane is closed and what is the top safe limit?",
     ["Left lane closed, limit 60 km/h", "Right lane closed, limit 90 km/h", "All lanes open, no speed limit"], 0,
     "Roadworks close the left lane and drop the speed limit to 60 km/h."),
    ("What happens if a truck uses its air brakes hard at high speed while carrying fragile cargo?",
     ["Hard braking can damage fragile cargo", "It repairs the truck", "It doubles your pay"], 0,
     "Hard air braking above 60 km/h shakes fragile cargo, so slow down gently well before you need to stop."),
    ("When you hear faster and higher parking-sensor beeps while driving, what does that mean?",
     ["You are getting closer to a vehicle ahead in your lane", "A speed camera took your picture", "Your turn signal is on"], 0,
     "Parking-sensor beeps speed up and rise in pitch as you close in on traffic ahead."),
    ("When you pass a speed camera above the posted limit, what happens?",
     ["You get a speeding fine deducted from your pay", "Nothing happens", "You gain extra time"], 0,
     "Speed cameras fine you if you pass faster than the current limit."),
]

UPGRADES = {
    "engine": ("Engine tune", "Faster acceleration and plus 5 km/h top speed per level.", 3000),
    "tank": ("Bigger fuel tank", "Plus 40 litres of fuel per level.", 2000),
    "eco": ("Eco kit", "Uses 8 percent less fuel per level.", 2500),
}
MAX_UPGRADE = 3
FUEL_PRICE = 2.10       # dollars per litre
REPAIR_PRICE = 45       # dollars per percent of damage
LANES = 3               # lanes in your direction, 0 = left, 2 = right
SIDE_NAMES = {0: "left lane", 1: "middle lane", 2: "right lane"}

HOMES = [
    {"id": "apt", "name": "Starter Apartment", "city": "Maple Ridge", "price": 0,
     "desc": "Your starter apartment in Maple Ridge with a full-size kitchen, Coffee Pot, and Fridge. Unlock to step out and lock before leaving."},
    {"id": "house1", "name": "Lakeside Cottage", "city": "Lakeshore", "price": 6500,
     "desc": "House 1: Cozy 2-bedroom lakeside house with full-size kitchen, Coffee Pot, Fridge, front porch, and driveway."},
    {"id": "house2", "name": "Sunvale Estate", "city": "Sunvale", "price": 18000,
     "desc": "House 2: Spacious modern house with full-size kitchen, Coffee Pot, Fridge, large living room, and big garage."},
    {"id": "loft", "name": "Ironport Loft", "city": "Ironport", "price": 9500,
     "desc": "A brick loft above the busy streets of Ironport with a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "cabin", "name": "Cedar Falls Cabin", "city": "Cedar Falls", "price": 12000,
     "desc": "A wooden cabin beside the running water at Cedar Falls with a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "boat", "name": "Harbor Point Houseboat", "city": "Harbor Point", "price": 24000,
     "desc": "A houseboat in the harbor with gulls, ship horns, and a full-size galley kitchen, Coffee Pot, and Fridge."},
    {"id": "log", "name": "Pine Junction Log Home", "city": "Pine Junction", "price": 28000,
     "desc": "A log home deep in the pine forest with a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "ranch", "name": "Redstone Ranch", "city": "Redstone", "price": 32000,
     "desc": "A desert ranch with red rock views and a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "farm", "name": "Westbrook Farmhouse", "city": "Westbrook", "price": 45000,
     "desc": "A farmhouse with roosters and sheep outside and a full-size country kitchen, Coffee Pot, and Fridge."},
    {"id": "homestead", "name": "Willow Farm Homestead", "city": "Willow Farm", "price": 60000,
     "desc": "A big country homestead with fields all around and a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "villa", "name": "Desert Springs Villa", "city": "Desert Springs", "price": 140000,
     "desc": "A quiet villa in the warm desert with a full-size chef kitchen, Coffee Pot, and Fridge."},
    {"id": "penthouse", "name": "Granite City Penthouse", "city": "Granite City", "price": 185000,
     "desc": "The top floor of a tower above city traffic with a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "chalet", "name": "Snowpeak Chalet", "city": "Snowpeak", "price": 275000,
     "desc": "A ski chalet high in the windy mountains with a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "beach", "name": "Ocean Bay Beach House", "city": "Ocean Bay", "price": 320000,
     "desc": "A beach house with waves at your door and a full-size kitchen, Coffee Pot, and Fridge."},
    {"id": "mansion", "name": "Ocean Bay Mansion", "city": "Ocean Bay", "price": 1500000,
     "desc": "The grandest home in Open World with a private beach and a full-size gourmet kitchen, Coffee Pot, and Fridge."},
]

# Which recording is heard outdoors in each place.
PLACE_SOUNDS = {
    "Maple Ridge": "place_forest",
    "Ironport": "place_city",
    "Cedar Falls": "place_stream",
    "Sunvale": "place_city",
    "Harbor Point": "place_harbor",
    "Redstone": "place_desert",
    "Lakeshore": "place_lake",
    "Pine Junction": "place_forest",
    "Granite City": "place_city",
    "Westbrook": "place_farm",
    "Ocean Bay": "place_beach",
    "Snowpeak": "place_mountain",
    "Willow Farm": "place_farm",
    "Desert Springs": "place_desert",
}

ROOM_SOUNDS = ["room_hall", "room_living", "room_desk", "room_kitchen"]
HOME_ROOMS = [
    "Front Door Hallway",
    "Living Room",
    "Desk Corner",
    "Full-Size Kitchen (Coffee Pot & Fridge)",
]

MALL_AREAS = [
    "Main Atrium",
    "Fresh Mart Grocery Store",
    "Clothing & Tech Shops",
    "Food Court",
]

MALL_ITEMS = [
    {"id": "coffee_beans", "name": "Bag of Ground Coffee (10 pots)", "price": 14, "kind": "coffee", "qty": 10,
     "desc": "Fresh roast coffee for your home full-size kitchen Coffee Pot."},
    {"id": "milk_eggs", "name": "Milk, Eggs & Bacon Pack (6 meals)", "price": 22, "kind": "grocery", "qty": 6,
     "desc": "Fresh breakfast groceries to stock your full-size Fridge."},
    {"id": "fresh_produce", "name": "Fresh Fruit & Veggies Basket (6 meals)", "price": 18, "kind": "grocery", "qty": 6,
     "desc": "Crisp apples, greens, and fresh produce for your Fridge."},
    {"id": "steak_dinner", "name": "Prime Steak & Pasta Box (4 meals)", "price": 34, "kind": "grocery", "qty": 4,
     "desc": "Hearty dinner ingredients ready to store in your full-size Fridge."},
    {"id": "fridge_restock", "name": "Full Weekly Grocery & Coffee Restock (12 meals, 6 drinks, 10 coffee)",
     "price": 55, "kind": "grocery_bundle", "groceries": 12, "drinks": 6, "coffee": 10,
     "desc": "Everything needed to stock your full-size kitchen Coffee Pot and Fridge."},
    {"id": "sneakers", "name": "Running Sneakers", "price": 120, "kind": "mall_gear",
     "desc": "Comfortable walking sneakers from the Mall athletic shop."},
    {"id": "jacket", "name": "Leather Driving Jacket", "price": 240, "kind": "mall_gear",
     "desc": "Classic black leather jacket from the Mall boutique."},
    {"id": "watch", "name": "Talking Chrono Watch", "price": 350, "kind": "mall_gear",
     "desc": "Accessible talking wristwatch from the Mall jewelry counter."},
    {"id": "headphones", "name": "3D Spatial Headphones", "price": 290, "kind": "mall_gear",
     "desc": "Studio-grade spatial headphones from the Mall tech shop."},
    {"id": "espresso_kit", "name": "Gourmet Espresso Roaster Kit", "price": 180, "kind": "mall_gear",
     "desc": "Upgrades your home Coffee Pot for rich espresso and latte brews."},
    {"id": "gift_basket", "name": "Mall Gift Basket", "price": 85, "kind": "mall_gift", "qty": 1,
     "desc": "A luxury gift basket you can keep or share with friends."},
    {"id": "food_court_meal", "name": "Mall Food Court Meal", "price": 16, "kind": "mall_meal",
     "desc": "Hot meal at the Mall Food Court that refreshes you right away."},
]

PLANE_DEF = {"name": "SkyRunner Prop Plane", "fuel_price_per_pct": 2.0}

FIGHTERS = [
    {"id": "sparring_partner", "name": "Gym Sparring Partner", "hp": 60, "atk": 8, "reward": 120, "xp": 35, "legal": True,
     "desc": "Safe sanctioned gym sparring bout. Great for building stamina and combo timing."},
    {"id": "street_brawler", "name": "Alley Street Brawler", "hp": 85, "atk": 12, "reward": 280, "xp": 55, "legal": False,
     "desc": "Tough street fighter behind the depot. High payout, slight police attention."},
    {"id": "dock_enforcer", "name": "Harbor Dock Enforcer", "hp": 115, "atk": 15, "reward": 450, "xp": 80, "legal": False,
     "desc": "Heavy hitter at Harbor Point docks who throws telegraphing haymakers."},
    {"id": "kickboxer", "name": "Pro Kickboxer", "hp": 140, "atk": 18, "reward": 750, "xp": 110, "legal": True,
     "desc": "Sanctioned pro kickboxing challenger in the downtown gym ring."},
    {"id": "underground_king", "name": "Underground Ring King", "hp": 175, "atk": 22, "reward": 1200, "xp": 150, "legal": False,
     "desc": "Feared underground brawler with crushing power strikes."},
    {"id": "world_champ", "name": "Open World Heavyweight Champion", "hp": 220, "atk": 26, "reward": 2500, "xp": 220, "legal": True,
     "desc": "Title bout in the main arena for the Open World Heavyweight Belt."},
]

COMBAT_GEAR = [
    {"id": "boxing_gloves", "name": "Pro Leather Boxing Gloves", "price": 250,
     "desc": "Adds +4 punch and dodge counter damage."},
    {"id": "shin_guards", "name": "Carbon Shin & Forearm Guards", "price": 500,
     "desc": "Adds +5 kick damage and cuts blocked damage by 85 percent."},
    {"id": "mma_belt", "name": "Championship Sparring Belt", "price": 1200,
     "desc": "Adds +8 to all strikes and raises max HP by +25."},
    {"id": "brass_knuckles", "name": "Brass Knuckles", "price": 350,
     "desc": "Adds +6 punch damage, and every punch rings with metal."},
]

STORE_ITEMS = [
    {"id": "couch", "name": "Leather Couch", "price": 450, "kind": "furniture",
     "desc": "A comfortable leather couch for your apartment or house."},
    {"id": "tv", "name": "4K Smart TV", "price": 600, "kind": "furniture",
     "desc": "A 4K television for your living room to watch news and weather."},
    {"id": "computer", "name": "Home Computer", "price": 850, "kind": "furniture",
     "desc": "A desktop computer for your desk to check routes and play online."},
    {"id": "smokes", "name": "Pack of Cigarettes (10)", "price": 15, "kind": "smoke", "qty": 10,
     "desc": "Ten cigarettes with a classic Zippo lighter."},
    {"id": "drinks", "name": "Six-Pack Cold Drinks (6)", "price": 18, "kind": "drink", "qty": 6,
     "desc": "Six cold drinks to enjoy at home or while parked outside."},
    {"id": "marriage_license", "name": "Marriage License", "price": 75, "kind": "license",
     "desc": "Official marriage license required to marry a friend playing Open World."},
    {"id": "phone_flip", "name": "Budget Flip Phone", "price": 95, "kind": "phone", "tier": 1,
     "desc": "Starter phone for voice calls, SMS texts, and roadside 911."},
    {"id": "phone_smart", "name": "City Smartphone", "price": 380, "kind": "phone", "tier": 2,
     "desc": "Smartphone with calls, texts, mobile banking app, and job alerts."},
    {"id": "phone_pro", "name": "Flagship Pro Phone", "price": 890, "kind": "phone", "tier": 3,
     "desc": "Top flagship phone with instant mobile bank transfers and priority calls."},
]

EMPLOYMENT_ROLES = [
    {"id": "courier", "title": "Local Parcel Courier", "employer": "Maple Ridge Express", "pay": 180,
     "desc": "Deliver parcels around town for $180 per shift."},
    {"id": "clerk", "title": "Depot & Store Clerk", "employer": "Sunvale Depot & Mart", "pay": 220,
     "desc": "Manage store stock and dispatch logs for $220 per shift."},
    {"id": "freight", "title": "Commercial Route Driver", "employer": "Sonagroop Logistics", "pay": 320,
     "desc": "Haul freight between cities for $320 per shift with direct deposit."},
    {"id": "elem_teacher", "title": "Elementary School Teacher", "employer": "Maple Ridge Elementary School", "pay": 620,
     "degree": "Bachelor of Arts in Education", "sound": "class_bell",
     "desc": "Teach reading, math, and inclusive lesson plans to young students for $620 per shift. Requires Bachelor of Arts in Education.",
     "tasks": [
         "You taught a phonics and reading lesson and checked in with every student.",
         "You led hands-on math activities and reviewed student progress.",
         "You ran a story circle and updated your class lesson plans for tomorrow.",
     ]},
    {"id": "special_ed_teacher", "title": "Special Education Teacher", "employer": "Sunvale Inclusive Academy", "pay": 720,
     "degree": "Bachelor of Arts in Education", "sound": "class_book",
     "desc": "Guide IEP plans, braille literacy, and Universal Design classrooms for $720 per shift. Requires Bachelor of Arts in Education.",
     "tasks": [
         "You coached students in braille reading and adapted today's worksheet.",
         "You updated an IEP plan with parents and ran small-group learning stations.",
         "You set up tactile math tools and celebrated a student reaching their learning goal.",
     ]},
    {"id": "accountant", "title": "Staff Accountant", "employer": "Lakeshore Accounting Partners", "pay": 680,
     "degree": "Bachelor of Business Administration", "sound": "page_turn",
     "desc": "Prepare balance sheets, budgets, and client payrolls for $680 per shift. Requires Bachelor of Business Administration.",
     "tasks": [
         "You balanced the monthly ledger and finalized a client's balance sheet.",
         "You audited quarterly expenses and prepared a clean income statement.",
         "You built a small-business budget and calculated loan interest savings.",
     ]},
    {"id": "marketing_manager", "title": "Marketing Manager", "employer": "Cedar Falls Brand Group", "pay": 780,
     "degree": "Bachelor of Business Administration", "sound": "computer_on",
     "desc": "Lead product launches, target-market campaigns, and brand strategy for $780 per shift. Requires Bachelor of Business Administration.",
     "tasks": [
         "You launched a local ad campaign and grew customer reach across town.",
         "You reviewed product pricing and presented a fresh brand strategy.",
         "You analyzed target-market feedback and planned next month's promotion.",
     ]},
    {"id": "registered_nurse", "title": "Registered Nurse", "employer": "Maple Ridge General Hospital", "pay": 760,
     "degree": "Bachelor of Science in Nursing", "sound": "vitamins",
     "desc": "Check vital signs, give safe medication, and care for hospital patients for $760 per shift. Requires Bachelor of Science in Nursing.",
     "tasks": [
         "You checked patient vital signs, verified medication doses, and updated charts.",
         "You comforted patients on the recovery ward and coordinated care with doctors.",
         "You completed safety rounds, monitored blood pressure, and prepared discharge notes.",
     ]},
    {"id": "er_nurse", "title": "Emergency Room Nurse", "employer": "Ironport Trauma Center", "pay": 880,
     "degree": "Bachelor of Science in Nursing", "sound": "baby_heartbeat",
     "desc": "Handle urgent triage, critical patient care, and rapid response for $880 per shift. Requires Bachelor of Science in Nursing.",
     "tasks": [
         "You triaged incoming patients swiftly and kept the trauma bay ready.",
         "You stabilized an emergency patient and assisted the ER physician.",
         "You led rapid vital-sign checks and helped a family through an urgent visit.",
     ]},
    {"id": "software_dev", "title": "Software Developer", "employer": "Ironport Tech Labs", "pay": 820,
     "degree": "Bachelor of Science in Computer Science", "sound": "computer_on",
     "desc": "Write programs, debug systems, and ship reliable software for $820 per shift. Requires Bachelor of Science in Computer Science.",
     "tasks": [
         "You wrote clean new code, ran the test suite, and fixed a tricky bug.",
         "You debugged a slow service and shipped a smooth software update.",
         "You reviewed pull requests and designed a new feature with your team.",
     ]},
    {"id": "a11y_engineer", "title": "Accessibility Engineer", "employer": "Open World Digital Lab", "pay": 900,
     "degree": "Bachelor of Science in Computer Science", "sound": "computer_on",
     "desc": "Build screen-reader, braille, and keyboard-first apps for $900 per shift. Requires Bachelor of Science in Computer Science.",
     "tasks": [
         "You added clear alt text and verified full keyboard navigation on a web app.",
         "You tested an app with screen readers and fixed focus traps for blind users.",
         "You audited contrast, ARIA labels, and braille output for a new release.",
     ]},
    {"id": "police_detective", "title": "Police Detective", "employer": "Maple Ridge Police Department", "pay": 740,
     "degree": "Bachelor of Science in Criminal Justice", "sound": "page_turn",
     "desc": "Investigate cases, protect constitutional rights, and keep towns safe for $740 per shift. Requires Bachelor of Science in Criminal Justice.",
     "tasks": [
         "You interviewed witnesses, followed Fourth Amendment rules, and logged key evidence.",
         "You tracked down leads on a theft case and briefed the shift sergeant.",
         "You advised a suspect of their Miranda rights and closed an active investigation.",
     ]},
    {"id": "court_paralegal", "title": "Courtroom Legal Specialist", "employer": "Sunvale District Courthouse", "pay": 800,
     "degree": "Bachelor of Science in Criminal Justice", "sound": "gavel",
     "desc": "Prepare trial briefs, jury filings, and criminal defense research for $800 per shift. Requires Bachelor of Science in Criminal Justice.",
     "tasks": [
         "You prepared trial briefs and organized witness exhibits for the courtroom.",
         "You researched constitutional precedent and assisted attorneys before jury selection.",
         "You filed court motions on time and summarized today's verdict for the docket.",
     ]},
]

PHONE_CONTACTS = [
    {"id": "landlord", "name": "Landlord Miller", "number": "555-0114",
     "call": "Landlord Miller answers: 'Rent is $350 a month. Keep your front door locked when you head out!'",
     "sms": "Landlord Miller: Thanks for keeping your lease current on your Maple Ridge apartment."},
    {"id": "boss", "name": "Boss at Dispatch", "number": "555-0148",
     "call": "Your boss picks up: 'Steady work keeps the paycheck coming. Check the Job Board for fresh runs!'",
     "sms": "Dispatch: Shifts are open anytime today. Stay safe out there."},
    {"id": "bank", "name": "Municipal Bank Desk", "number": "555-0190",
     "call": "Bank teller answers: 'Remember, rent an apartment and hold a job before opening a bank account.'",
     "sms": "Municipal Bank: Statement alert. Direct deposit is active for verified workers."},
    {"id": "ray", "name": "Uncle Ray", "number": "555-0122",
     "call": "Uncle Ray chuckles: 'Always buckle up, pass on the left, and stay out of handcuffs!'",
     "sms": "Uncle Ray: Proud of you holding down a job and your own place."},
    {"id": "lawyer", "name": "Public Defender", "number": "555-0177",
     "call": "Attorney answers: 'If police arrest you, ask to be escorted to Courthouse and contest or plead down.'",
     "sms": "Law Office: Keep your driving record clean to beat charges at trial."},
    {"id": "911", "name": "911 Roadside & Emergency", "number": "911",
     "call": "Dispatcher: 'Emergency line connected. Drive safely and obey speed limits and red lights.'",
     "sms": "911 Alert: Drive safe, lock your doors, and obey local speed zones."},
]

DEFAULT_PLAYERS = [
    # 2.21.2: the built-in player once called Carol is Amy (Josh asked); old saves are moved over.
    {"name": "Amy", "city": "Cedar Falls", "vehicle": "Road Hauler", "status": "Hauling timber online"},
    {"name": "Chase", "city": "Ironport", "vehicle": "Corvette Stingray", "status": "Cruising the highway"},
    {"name": "Ray", "city": "Maple Ridge", "vehicle": "Highway King", "status": "At the truck yard"},
    {"name": "Maya", "city": "Sunvale", "vehicle": "Ford F-150", "status": "Shopping at the store"},
    {"name": "Alex", "city": "Lakeshore", "vehicle": "Chevy Camaro", "status": "Taking a break at home"},
    {"name": "Sam", "city": "Westbrook", "vehicle": "Titan XL", "status": "In Driving School"},
    # 2.20.0: Josh, one of Open World's makers, is listed as an offline player.
    {"name": "Josh", "city": "Maple Ridge", "vehicle": "Family Sedan", "status": "Offline for now",
     "joined": "2026-12-10", "last_seen": 1797278400},
]

STREET_VEHICLES = [
    {"id": "sedan", "name": "Parked City Sedan", "sound": "car", "top": 130, "accel": 10.5,
     "tank": 65, "lpk": 8.0, "colour": (0.25, 0.45, 0.70), "value": 9000, "alarm_risk": 0.25,
     "desc": "A silver sedan parked along the curb. Easy door lock to pry."},
    {"id": "ford_street", "name": "Parked Ford Pickup", "sound": "ford", "top": 135, "accel": 11.5,
     "tank": 90, "lpk": 8.5, "colour": (0.15, 0.40, 0.85), "value": 16000, "alarm_risk": 0.35,
     "desc": "A parked Ford F-150 pickup with heavy ignition wiring."},
    {"id": "chevy_street", "name": "Street Chevy Camaro", "sound": "chevy", "top": 148, "accel": 13.5,
     "tank": 75, "lpk": 9.0, "colour": (0.85, 0.15, 0.15), "value": 18000, "alarm_risk": 0.45,
     "desc": "A parked red Chevy V8 muscle car. Sensitive car alarm."},
    {"id": "cargo_van", "name": "Unattended Cargo Van", "sound": "truck", "top": 110, "accel": 8.5,
     "tank": 130, "lpk": 7.5, "colour": (0.85, 0.85, 0.85), "value": 20000, "alarm_risk": 0.35,
     "desc": "A commercial van parked near the loading dock."},
    {"id": "corvette_street", "name": "Parked Corvette Stingray", "sound": "corvette", "top": 175, "accel": 16.0,
     "tank": 70, "lpk": 10.0, "colour": (0.95, 0.80, 0.05), "value": 32000, "alarm_risk": 0.55,
     "desc": "An exotic parked Corvette. High security alarm and heavy police heat."},
]

HELP_TEXT = """Driving and Open World keys (click the road or press F6 to put the focus on it):
Your vehicle drives itself from where you are to where you are going. There is no manual driving.
H: horn.
O: get in or out of the cab when stopped (Arrow keys walk around outside).
G: break into a parked street car outside.  T: hotwire and steal the broken-in car.
K: have a smoke, or a vape hit once you buy a vape (when stopped or at home).  B: have a cold drink (when stopped or at home).
1: speed.  2: fuel.  3: distance to where you are going.  4: traffic around you.
5: time left.  6: the next road sign or stop.  7: damage and money.
C: check wanted level and handcuffs.  8: list every key.
M: sound on or off.  E: engine sound on or off.
V: spoken game messages on or off.  S: save the game.  F: what town you are driving to.
P or Escape: pause.   F1: this help.   F6: put the focus back on the road.
Alt+D/J/G/P/L/O/E/A/C/F/N/K/Y/W/V/R/Q/Z/I/U/B/M/S/T/H: Drive, Jobs, Garage, Plane, Food Delivery Uber and Lyft, Home, Store, Mall, Combat, Friends, Notifications, Daily Streak, Pregnancy, Build Your Own Home or Farm, Pets Shelter & Vet, Classes, Daily Journal and Life, Town Plaza, Jail, Courthouse, Bank & Phone, Map, Stats, Settings, Help.
Alt+1: Restaurants, Bars and Clubs.  Alt+2 or Alt+P: Airport, Plane, Train and Bus.  Alt+3: Music and Movies.

Alt+4: Library.  Alt+5: Marina and Yacht Club.  Alt+6: Arcade.  Alt+7: Family.  Alt+8: Church.
Alt+9: Mechanic.  Alt+0: Gym.  Alt+X: Kitchen.  Ctrl+O: Home Office and Work From Home.  Ctrl+E: Electric Vehicles and Marketplace.  Ctrl+G: Gas Station.  Ctrl+V: Vape Shop.  Ctrl+U: Aqua Sona and Sona Cleaning Services.
On the Drive tab: W walk out or in, I get in, N engine on or off, O get out, D drive there, A quick drive (your car always drives itself),
K drive to work and H drive home, each with every step done for you.
F2 or Ctrl+T: say the time on the game clock.  Ctrl+F: search for players on the Friends tab.
Ctrl+W: Work Day tab.  Ctrl+K: Children tab.  Ctrl+J: Coffee Shops.  Ctrl+B: Flea Markets and Antique Stores.  Ctrl+M: music off or on.  Ctrl+L: Closet.  Ctrl+P: Put Things Away.
Ctrl+H: Server, play together with people on other computers.
Ctrl+Shift+H: AI Helicopters, on the AI Work tab: buy helicopters that fly themselves, and buy, try, pick up or return vehicles that Sona AI delivers.
Ctrl+Y: AI Work: Worker Bots, Cleaner Bots, AI Helicopters, Vehicle Delivery, and Missions and Achievements, each on a tab of its own.
Ctrl+R: Rooms, Front Door and Visitors. When the doorbell rings or someone knocks, Ctrl+R answers the door.
Ctrl+I: Craft Center, take classes to learn crafts, make things and sell them at the craft fair.
Ctrl+D: Goals, Missions and Story: daily goals, missions, the achievement board, and stories to follow or write yourself.
Ctrl+Shift+G: Daily Goals: today's three goals, your goal streak and the last 7 days.
Ctrl+Shift+M: Daily Missions: three new missions every day, all running at once.
Ctrl+Shift+A: Daily Achievements: four new achievements to earn every day.
Ctrl+Shift+D: Must Do Today: the everyday things you must do each day, the same list every day, with a reward for each and a streak.
Ctrl+Shift+B: Bowling Alley: bowl ten frames alone or against a friend, play pinball and laser tag, sing karaoke and visit the snack bar. On that tab: 1 to 6 aim, S, M or H rolls soft, medium or hard, N starts a game, R tells the score. Arrows flip the pinball flippers or fire in laser tag.

New in 2.28.1: no more freezing. After almost every action the game used to rebuild every list in the window, over 1,100 lines, and tell the screen reader about each one. That could freeze the game, most often in the Mall. Now only the lines that change are updated, so the game stays quick, and lists keep your place after you buy something.

Developers: Carol and Josh (jhdrummer3). Copyright (C) 2026 Carol and Josh (jhdrummer3).

New in 2.42.0: AI Work (Ctrl+Y), one tab for everything the bots and Sona AI do. It has five tabs inside: Worker Bots, Cleaner Bots, AI Helicopters (Ctrl+Shift+H), Vehicle Delivery, and Missions and Achievements. Under Missions and Achievements, send a worker bot to do your daily missions, your daily achievements, or the mission you started. It does one thing every five minutes, also while the game is closed (up to 12 things), and you get the rewards. While it does this it earns no shift pay. Only you can make friends and collect your Daily Streak. An energy meter is now at the top of the screen, and the game reads it whenever you are too tired.

Self-voicing and touchscreen, new in 2.41.0. The whole game can speak for itself, with no screen reader: every button, list, check box, number, tab and message. F7 turns self-voicing on or off, F3 reads the words on the screen, F4 repeats the last message, and Control stops the voice. On the Settings tab (Alt+T) you find these switches: Self-voicing; Screen reader speech, which gives the game's messages to your screen reader; Speak game messages when self-voicing is off; Robots talk with their own voices; and Touch reading. With a touchscreen, tap with three fingers to turn touch reading on or off. When it is on, slide one finger to hear what is under it and double tap to press it. Swipe right or left for the next or previous thing, up or down to change a value or scroll, swipe with two fingers for the next or previous tab, and tap with two fingers to stop the voice. When it is off, a tap presses a button right away and you scroll with a finger.

Every robot has a voice of its own: the six worker bots, the three cleaner bots, the AI helicopters, the vehicles that drive to you, and the robot car, the drone and the helicopter that bring your food.

AI helicopters and vehicle delivery, new in 2.41.0, on the AI Work tab (Ctrl+Shift+H). Buy one of four AI helicopters: Hopper, Skye, Atlas or Nova. They fly themselves to any city, and you can take cargo along for pay. Charge them when the battery is low. Sona AI also delivers 48 vehicles. Buy one, or try it for three days for 2 percent of its price. Choose how you get it: it drives itself to you, a cargo helicopter brings it, or you pick it up. You can return a bought vehicle within seven days and get all of its price back, or return the one you try, or buy it for the rest of the price. Sona AI can also send your food by helicopter.

New in 2.41.0: worker bots and cleaner bots, on the AI Work tab (Ctrl+Y). Worker bots earn money for you: Dash delivers, Penny runs a shop, Sprout farms, Lifty loads trucks, Byte does office work and Rivet builds. Hire one for a day or buy it to keep. A shift takes 15 minutes, and bots work while the game is closed too. After 8 shifts the battery is empty and the bot waits: collect the pay and it goes out again. Cleaner bots look after your apartment or houses: Dusty does the floors, Suds the kitchen and bathroom, and Polly cleans every room in all of your homes. Homes now slowly get dusty, and the Home tab (Alt+O) says how clean yours is. Choose which home each cleaner bot looks after, or have it clean right now.

New in 2.40.0: elevators and visitors at your door. The Starter Apartment, the Ironport Loft and the Granite City Penthouse are in buildings with an elevator: when you go home you ride it up to your floor, and you hear the doors, the ride and the ding. On the Home tab (Alt+O), step outside your front door and ride the elevator to the other floors, such as the lobby, the laundry room, the rooftop garden or the penthouse's fitness center and sky lounge. The Ocean Bay Mansion has a private elevator from the garage to the rooftop terrace. And while you are home, now and then someone knocks or rings the doorbell: neighbors and people from town who offer food (pizza, tacos, groceries, a latte, free cookies or soup), work (a moving job, babysitting, handing out flyers, or a recruiter with a job, no interview needed) and services (cleaning, repairs, lawn care, a dog walker, a massage, window washing). On the Home tab, Answer the door to hear them, then Take the offer or Say no thanks. Visitors go away after three minutes. Turn them off in Settings with Visitors at your door.

New in 2.39.0: buy your first apartment. On the Home tab (Alt+O) you can still rent the Starter Apartment in Maple Ridge for $350 a month, or now buy it outright for $25,000, with no more rent after that. The apartment and every house can also be bought with a payment plan: pay 10 percent down and move in at once, then 24 monthly payments with a 6 percent finance charge. Payments come out by themselves when they are due, from checking or else cash, and you can pay early or pay off the rest at any time on the Home tab, or with Make a Home Payment on the Bank and Phone tab.

New in 2.38.0: a new tab, Must Do Today (Ctrl+Shift+D). It lists the everyday things you must do each day, the same six every day: collect your Daily Streak reward, eat a meal, go to work, get some exercise, get out of the house and spend time with someone. Each one pays $3,000, doing all six pays a $15,000 bonus, and your Must Do streak counts the days in a row you did everything. The Hear what is left button says what you still have to do today. Also new: every developer of the game gets $800,000,000, once, also when they already had a game going.

New in 2.37.0: the Bowling Alley tab (Ctrl+Shift+B). Bowl ten frames with real ten-pin scoring, by yourself or against a friend or one of the regulars. Choose where to aim with 1 to 6 (4 is the pocket, the best spot for strikes) and roll soft, medium or hard with S, M or H. After your first ball the game tells you which pins are still standing and where to aim for the spare. You hear the ball roll down the lane and the pins crash, from a real bowling alley recording, and the crowd cheers your strikes and spares. Buy your own shoes and ball at the pro shop. Also at the alley: a pinball machine, a laser tag arena where you listen for the other team and fire that way, karaoke night, and a snack bar with popcorn, nachos, pizza and slushies.

New in 2.36.0: three new tabs. Daily Goals (Ctrl+Shift+G) shows today's three goals, your goal streak (days in a row with every goal done) and the last 7 days. Daily Missions (Ctrl+Shift+M) gives you three new missions every day; they all run at once, so just play, and finishing all three pays a $25,000 bonus. Daily Achievements (Ctrl+Shift+A) gives you four new achievements to earn every day, such as Gym Hero or Jack of All Trades; earning all four pays a $15,000 bonus. Everything starts over at midnight. Also fixed: the first thing you did after midnight did not count for that day's goals.

New in 2.35.1: missions fixed. Road Warrior now counts the Quick drive, not only the full drive. Social Butterfly now counts every new friend: friends who accept your request and friends you add, not only requests you accept. On the phone, a cooking class or dish now counts once for Healthy Life instead of twice.

New in 2.35.0: cooking classes on the Kitchen tab (Alt+X). Learn five cuisines from real chefs: Baking with Chef Marie, Italian Cooking with Chef Marco, Grilling and Barbecue with Pitmaster Earl, Mexican Cooking with Chef Lupe and Asian Cooking with Chef Lin. Each has three classes, Beginner, Intermediate and Advanced, cooked along one step at a time with real kitchen sounds. Every class you pass adds a dish you can cook any time: buy the ingredients, cook it step by step, eat a plate, and the leftovers go in your fridge.

New in 2.34.1: crocheting is now its own craft at the Craft Center, with Aunt Lucy: coasters, a crocheted teddy bear and a granny-square blanket. Knitting with Grandma Rose now ends with a cozy sweater. Four more crafts are new too: embroidery and cross-stitch, macrame, scrapbooking and card making, and origami. That makes fifteen crafts.

New in 2.34.0: the Craft Center (Ctrl+I). Learn fifteen crafts: knitting, crocheting, woodworking, pottery, painting, jewelry making, sewing, candle making, leatherworking, soap making, quilting, embroidery and cross-stitch, macrame, scrapbooking and card making, and origami. Each craft has a teacher and three classes, Beginner, Intermediate and Advanced, done one step at a time with real sounds. Every class you pass lets you make a new project: buy the materials, make it step by step, and it goes on your craft shelf. Sell everything on your shelf at the craft fair.

New in 2.33.1: a black 1977 Pontiac Firebird Trans Am for everyone, with gold pinstripes, a gold firebird on the hood, T-tops and a 6.6 litre V8, and its own real engine sound. Find it in your Garage.

New in 2.33.0: a new tab, Goals, Missions and Story (Ctrl+D). Daily goals: three new goals every day, $5,000 each and a $10,000 bonus for all three. Missions: longer jobs with a few parts, such as Hungry City or The Gig Economy, with big rewards. The achievement board: 25 achievements to unlock, each with a reward. Story lines: follow a built-in story (New in Town, Food Empire, Fresh Start), where each chapter asks you to do something in the game and some chapters let you choose what happens next, or write your own story chapter by chapter and then play it. Also new on the Food Delivery tab: Sona AI food delivery. Type what you feel like eating, such as "something spicy and cheap", pick a budget, and Sona AI picks the meal and sends a self-driving robot car or a delivery drone. Turn on "Sona AI orders when I am very hungry" and it feeds you by itself.

Also new in 2.33.0: food comes to your front door. While your order is on the way you hear each step: the restaurant accepts it, the kitchen cooks it, the driver picks it up, and the driver is almost there. Then the doorbell rings. Answer the door (Ctrl+R) and you are told your order was successful, and you get your food. If you are away from home, the driver finds you. Every home now has bedrooms and bathrooms, more in bigger homes, and the grandest homes have a dining room, a home theater or a game room. The new tab Rooms, Front Door and Visitors (Ctrl+R) lists every room: walk into one, then take a nap, take a shower, brush your teeth and more. Invite a friend over and hear each step until they knock; answer the door, then chat, watch TV, share a snack, play a board game, listen to music or give a tour of your home. Now and then a friend drops by on their own.

New in 2.32.1: the central server is its own program, Open World Central Server. Whoever has it can host the central server; ask them for its address.

New in 2.32.0: you choose how to play with others. At the top of the Server tab (Ctrl+H), "How do you want to play?" has four choices: Play on my own, Host a server on my computer, Connect to the central Open World server, or Join a friend's server. Use Tab to reach them and the arrow keys to choose. The game remembers your choice and plays that way every time it starts. If the central or friend's server cannot be reached, the game tries again every minute. The central server's address goes in "Central server address".

New in 2.31.0: your server hosts your other apps and games too. On the Server tab, the list "Apps and games to host" shows every app on this computer that has a web version, such as Sona Cafe, Sona Finance and the Time For Gold Bible. Check the ones you want (Space checks or unchecks). While your server runs, they are on its web page, and anyone who opens the server's address in a web browser can use them. Each app keeps its own saved progress. Add a folder hosts any other web app. Always Talking With Sona can be shared too, on port 8471.

New in 2.30.0: play together on a server. On the new Server tab (Ctrl+H), press Start hosting to run an Open World server on your computer, and the game tells you the address. Others type that address in "Server address to join" and press Join. Everyone on the server sees who is online on the Friends tab, hears when someone comes online, can text each other on the Bank and Phone tab, and friend requests go to the real person, who answers them. The server also has a web page for blind and sighted people, with who is online and how to join. It can run on its own, with no game window: open-world-server.

New in 2.29.5: no more crashes in the mall. Every sound effect used to stay in memory after it finished, keeping two open files. After about 500 sounds, such as a walk past the shop bells, the game ran out of open files and crashed. Finished sounds are now freed.

New in 2.29.4: the Vape Shop tab has its own work section, Work at the Vape Shop. Get hired as a Vape Shop Sales Associate or Vape Shop Manager after a short interview, then press Work a shift: unlock the door, check IDs, help customers pick a vape and a flavor, ring up the sale, restock and count the register, one key press at a time with real sounds.
New in 2.29.3: Aqua Sona is now a water filtration company, with three jobs: Remote Water System Technician, Water Filtration Installer and Water Filtration Service Technician. Work from home on the Home Office tab (Ctrl+O), or press Work from home on the Aqua Sona tab: answer customers' video calls, repair their systems remotely and help them set up new ones. Or work in person: press Work in person and the van takes you to the customer to install a system, change the filters and test the water, or drive to work from the Work Day tab for the in-person bonus. If you had a pool or spa job, you are now a Water Filtration Service Technician.
New in 2.29.2: no more freezes when you walk through the stores and shops. Every shop you walked into started a new sound, each with its own connection to the computer's sound system, and hundreds piled up when you went through many shops quickly. Now at most 12 sounds play at once, the same sound is not started twice in a row, and changing departments no longer rings the shop bell twice.
New in 2.29.1: jobs at the Vape Shop and the coffee shops. On the Jobs tab (Alt+J), choose Show jobs at Vape Shop and coffee shops: Vape Shop Sales Associate and Vape Shop Manager at The Vape Shop, and a job at every coffee shop: Coffee Shop Shift Leader and Coffee Shop Barista at Maple Ridge Coffee House, Coffee Roaster at Copper Kettle Roastery, Espresso Barista at Lighthouse Espresso Bar, Tea and Coffee Server at Blue Heron Tea and Coffee, Night Shift Barista at Night Owl Coffee and Bakery Cafe Baker at Sugar Pine Bakery Cafe. No degree needed. Pass the interview, then work shifts on the Work Day tab.
New in 2.29.0: a new tab next to the Home Office, Aqua Sona and Sona Cleaning Services (Ctrl+U). Aqua Sona cleans pools and hot tubs, and Sona Cleaning Services cleans homes and offices. Choose one of five cleaning jobs and press Get hired for a short interview. Then press Work a cleaning shift: the work van picks you up, and you skim, scrub, sweep and vacuum one key press at a time, with real sounds. The cleaning jobs are on the Jobs tab and in the Home Office job search too.
New in 2.28.2: Cook for Yourself and Your Family on the Kitchen tab (Alt+X). Inside at home, press Who is hungry: you, your spouse or one of your children asks for something. Press Make it to buy the groceries, cook it with a key press for each step, and press H to bring it to the table. Careful cooking earns stars, fills you up, and makes your family happier. Buy appliances that let you make lattes, cocoa, breakfast sandwiches, smoothies, cinnamon rolls and soup, and comforts like a family dining table that make every meal happier. Babies under one do not ask, and children under 13 never get coffee. This replaces the cafe counter from 2.28.0; if you bought cafe decorations, your money was given back.

New in 2.28.0: New Coffee Shops tab (Ctrl+J): six coffee shops, each with its own menu, and a punch card at each (the tenth is free). New Flea Markets and Antique Stores tab (Ctrl+B): two flea markets and three antique stores with 26 sellers and 192 things found nowhere else in the game. Make an offer once on each thing. Antiques are one of a kind.

New in 2.27.1: Open World now plays sounds at studio quality: 24-bit, 48,000 Hz, uncompressed. The vape hit and the Vape Shop background were made again at that quality, straight from the original recordings, and the Vape Shop now has a real coffee shop recording behind it.

New in 2.27.0: a Vape Shop tab (Ctrl+V). Buy a disposable vape, a pod vape or a box mod, flavor pods and e-juice in 8 flavors. Once you buy a vape it replaces smoking: K, and Have a Vape on the Home tab, take a vape hit with its own sound instead of lighting a cigarette. Switch back to cigarettes on the Vape Shop tab whenever you like.

New in 2.26.0: a Gas Station tab (Ctrl+G). Fill up or charge your car, buy a six-pack or a tall can of beer, potato chips, a candy bar, cigarettes and a lighter, and play scratch-off lotto tickets: Lucky 7s for $2, Cash Blast for $5 and Millionaire Maker for $10, with a top prize of $1,000,000. All with real, uncompressed sounds. On the Home Office tab, Take a cab to work: a Yellow Cab honks at your door and drives you to work, and you walk in for the in-person bonus. The Yellow Cab is also on the Food Delivery, Uber and Lyft tab.

New in 2.25.1: the Fighting and Combat tab sounds real and clear. Every punch, kick, block, knockout, the bell, the crowd and the arena background were made again from real recordings, uncompressed, so nothing sounds muffled, and the crowd reacts to a Combo Finisher. New Brass Knuckles in the combat gear: plus 6 on every punch, and every punch rings with metal.

New in 2.25.0: new Electric Vehicles and Marketplace tab (Ctrl+E). Buy, drive and sell 8 electric vehicles: Tesla Model 3 and Model Y, Chevy Bolt EV, Nissan Leaf, Ford Mustang Mach-E, Ford F-150 Lightning, Hyundai Ioniq 5 and Rivian R1T, each with its own electric sound. Electric vehicles charge at a charging station for less than gas. In the Marketplace, sell what you own for extra cash: vehicles, extra homes, boats, bikes, furniture, mall and shop items, combat gear, and playroom and nursery things. Vehicles, homes and boats sell for 60 percent of their price, everything else for half. The 1968 Corvette that comes with a home now has its 427 V8, and you can convert it to electric in the Garage, step by step, and back again.

New in 2.24.1: the Chevy Camaro, Cadillac DeVille, Dodge Viper, 1967 Chevy Impala and Chevy Nova each have their own real engine recording, and the Food Delivery, Uber and Lyft tab has its own background sound, all uncompressed. Applying for jobs on the Home Office computer works again: after Apply online, the keyboard goes to the step line, so "Press O" and every other step key really work, and the same fix helps every step-by-step task (the mechanic, the kitchen and more). Buy a home and a navy blue 1968 Chevy Corvette Stingray comes with it, first in your Garage, with no engine: build its 427 V8 yourself, step by step, with the Build the Corvette engine button on the Garage tab, then drive it.

New in 2.24.0: everyone has a Driver's License and a CDL, so the Driving School tab is gone. New Food Delivery, Uber and Lyft tab (Alt+L): order food from 12 delivery restaurants, book an Uber or Lyft ride, or take the optional job driving for Uber or Lyft or delivering for Uber Eats. Every trip drives itself; choose Take a trip to hear the whole drive, or Quick trip. Everyone also gets a Chevy Camaro, a Cadillac DeVille, a Dodge Viper, a 1967 Chevy Impala and a Chevy Nova in the garage, parked at home.

New in 2.23.0: no more manual driving. Every drive drives itself from where you are to where you are going: trips to work, home and other places, driving school lessons and the CDL road test. Your vehicle keeps to the right lane and the speed limit, stops at red lights, slows down for traffic, pulls in for fuel when the tank is low, and stops when you arrive. On the Drive tab press Drive there (D) to hear the whole drive, or Quick drive (A) to get there in a few seconds. The number keys still tell you speed, fuel, distance and more, and P still pauses.

New in 2.22.0: every one of the 160 mall stores sells its own 40 products, each store with its own specialty (6,400 different products). New Touch and Tone Blind Living Store: 200 products only for blind and low vision people, from games and toys to talking gadgets, travel, braille, crafts and guide dog gear, in the Blind and low vision products department. New mall sounds from real recordings; on the Mall tab press Walk around the mall (Alt+O) to hear the escalator, the fountain, the coffee shop, registers and shoppers. Christmas at the mall, November 20 to January 6 (change it in Settings): decorations, Christmas carols in the background, Visit Santa, the bell ringer and gift wrapping. Choose the holiday in the Holiday at the mall box on the Mall tab or in Settings: Automatic by the calendar, New Year's, Valentine's Day, St. Patrick's Day, Easter, Fourth of July, Halloween, Thanksgiving, Christmas, or none. Each has its own decorations, sounds, music and activity. Which song is playing (Alt+P) says the song. All the music, including the background songs on every tab, and all the sounds are uncompressed WAV.

New in 2.21.2: the built-in player Carol is now called Amy. If Carol was your friend or spouse, Amy is now.

New in 2.21.0: a funny greeting when you walk into each tab, like the Store, your Home or the Bank. Each tab has three that take turns. It waits a moment so your screen reader says the tab first, stays quiet when you move through tabs quickly, and does not repeat in the same tab for two minutes. Turn greetings off in Settings.

New in 2.20.0: 160 more stores in the Mall, each with 40 products, 8 more Main Street shops, and 40 products in every older shop too. Choose a Department, then a shop. Clothes, shoes, home goods, tech and toys come in colors: choose one in the Color box before you buy. The Bright Path Blind and Low Vision Shop has 160 products in 8 categories, from braille and talking tech to games and kitchen tools. The Velvet Rose Adult Boutique (18 and over, it asks first) has 40 items for couples.
Car Dealership tab: 40 vehicles, from city cars and muscle cars to vans, motorcycles, four wheelers, off-road vehicles, tractors and mowers. Every vehicle has its own real recording: press Hear it start. Choose one of 20 colors, buy it, then press Drive it now; it keeps its own engine sound on the road.
Playground and Park tab: swings, slides, a merry-go-round, a seesaw, monkey bars, a sandbox, a splash pad, picnic tables and more. Listen to my children tells you where each child is playing, with their laughs. Rent or buy a bicycle and ride the park bike path.
Day Care tab: drop your children off before work and pick them up after. Home tab: a Nursery (paint, decorate, add furniture and clean) and a Playroom (build it and fill it with toys).
School for the Blind and Guide Dogs tab: classes in braille, the brailler, the white cane, screen readers, daily living, travel, sports and jobs; and the Guide Dog School, where you are matched with a dog and train together until you graduate.
Pregnancy: choose one baby, twins, triplets or quadruplets. The Closet: every outfit and pair of shoes has a description and its own sound. Josh is listed as an offline player.

New in 2.19.0: the Home tab has three tabs of its own: My Home, Closet and Put Things Away. Closet (Ctrl+L): choose an outfit and shoes, then press Get dressed. Clothes and shoes you buy show up there once they are put away. Put Things Away (Ctrl+P): everything you buy goes in your shopping bags. Put each thing where it belongs (the fridge, the pantry, the closet, the shoe rack, the bathroom cabinet, the bookshelf, the toy box and more), choose your own place, or put everything away at once. Look inside any place to hear what is there.

New in 2.18.0: music in every tab, and Ctrl+M turns it off or on (Settings has a music volume too). Concerts play their own style: country music at the country concert, jazz at the jazz club, rock, pop, gospel, classical, hip hop and Latin. Hear a 15 second preview before you buy a ticket. Music is compressed; every sound effect stays uncompressed. Each tab now plays its own sound when you open it, and so does every choice in every list of categories.
Work Day tab (Ctrl+W): Drive to work and Drive home do the whole trip for you, from the front door to walking inside. Start shift clocks you in at the time clock; End shift clocks you out and pays you.
Children tab (Ctrl+K): it opens when you start your family. Choose a child, then feed, bathe, read a story, play, go to the playground, pack the school bag, help with homework or sing a lullaby.
Friends tab: a new list shows every player, online and offline, with when they were last seen. Choose to show all players, only online or only offline.
Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0 License.

New in 2.17.3: the Plane tab is now part of the Airport tab (Alt+2, and Alt+P still works). Buy a ticket for a plane, train or bus at the top, or fly your own SkyRunner Prop Plane from the hangar at the bottom.

New in 2.17.2: every tab has its own real background sound (a quiet street on Drive, a fireplace on Daily Streak, a maternity hallway on Pregnancy, a church square, a town square with a fountain, a garage on Mechanic, and quiet rooms for Stats, Settings, Help and the Library), and choosing a section inside a tab plays a fitting sound.

New in 2.17.1: Drive to work (K) and Drive home (H) on the Drive tab do every step for you, with sounds. Engines play in full with nothing filtered out. New real engine recordings for the sedan and the diesel minivan, and more real animal recordings.

New in 2.17.0, Daily Life:
No more truck deliveries or CDL trucking. The delivery job board, the CDL tests, air cargo runs and the big rigs are gone. If you already own a big rig, you keep it.
Drive (Alt+D): walk out to your vehicle, get in, start the engine, choose where to drive (work, home, the gym, the mall, the grocery store, the mechanic, church or the park), then press Drive there to hear the whole drive, or Quick drive to get there in a few seconds. Your car always drives itself. When you arrive, turn off the engine, get out, and walk inside. Walk into work before your shift for a 10 percent in-person bonus. Every step has real sounds: footsteps, keys, car doors, the seat belt, the engine starting and turning off.
Mechanic (Alt+9): see the oil, tires, brakes, battery, air filter and body of every vehicle you own. Pay the shop, or do the work yourself with a Mechanic Tool Set (YEAH! Store, Auto Parts or Hardware): each job is a set of steps, and you press the key for each step, like J to jack up the car and I for the impact wrench. Real impact wrench, ratchet, air compressor and hood sounds.
Gym (Alt+0): Iron Valley Gym. Buy a day pass or a month. Treadmill, exercise bike, rowing machine, dumbbells and bench, punching bag, and stretching. Press Space to keep going through each part of your workout. Shower in the locker room after. Your fitness goes up.
Kitchen (Alt+X): cook breakfast, lunch, dinner or a snack yourself. Each recipe is a set of steps and you press the key for each one, like C to crack eggs or F to flip pancakes, with real frying, chopping, mixer, stove, kettle and oven sounds. Plan today's menu, then press Cook the next meal on my menu and the clock picks breakfast, lunch or dinner. Eating fills your hunger.
Home Office (Ctrl+O): set up a home office, turn on the computer, work your shift from home if your job allows it (IT and office jobs), and apply for new jobs online, with real keyboard, mouse and printer sounds.
IT jobs: IT Help Desk Technician, Desktop Support Specialist and Computer Repair Technician need no degree. Network Administrator, Systems Administrator and Cybersecurity Analyst need the new Information Technology degree on the Classes tab.
Game clock (Settings): follow real time, or set your own time. Press F2 to hear it.
Mall and Store: the YEAH! Store, Kitchen Corner and PC Planet at the mall, Auto Parts and Fresh Market Grocery on Main Street, more products in every shop, and real store sounds.
Friends: when a player comes online you hear a sound and get a notification. Search reads out the names it finds. Press Ctrl+F to jump to the search box.
Sighted players: turn on Show captions in Settings to see a list of recent messages, and the top bar always shows the time, money, hunger and where you are.

New in 2.15.0, clear sound: every sound in Open World was made again from its original recording at full quality (44100 Hz, uncompressed, with nothing filtered out), so nothing sounds muffled. Natural sounds like thunder, rain, punches, engines and the plane now use real recordings.

New in 2.14.0:
Library (Alt+4): listen to free audiobooks read by people, from LibriVox. Choose a book from the bookshelf of 33 classics, or type any title or author and press Enter to search thousands more. Open a book, choose a chapter and press Enter. Buttons: Play or pause, Resume my bookmark, Back or Forward 30 seconds, Previous or Next chapter, Where am I, and Stop. The book keeps playing while you play the rest of the game, the next chapter starts by itself, and every player keeps their own bookmarks. Needs an internet connection.
Marina and Yacht Club (Alt+5): buy kayaks, paddleboards, jet skis, fishing boats, pontoons, sailboats, speedboats, cabin cruisers, yachts, fishing trawlers, tugboats, ferries, cargo ships and superyachts. Take your boat out for a work trip to earn money, or for fun: a sunset cruise, a picnic on Gull Island, a swim, fishing, or dolphin watching. Motorboats need a Boating License and yachts and ships need a Ship Captain's License; both are written tests here. Large boats and ships dock at the yacht club. The marina has jobs too.
Arcade (Alt+6): buy tokens and play Sound Whack, Tone Memory, Stop the Climb and Skee-Ball, all by sound, with the screen showing what you hear. Use the buttons or the keys 1, 2, 3 and Space. Win tickets and trade them at the prize counter.
Food Delivery, Uber and Lyft (Alt+L): order food from 12 delivery restaurants and it comes to your door; book an Uber or Lyft ride to work, home and other places; or take the optional job and drive for Uber or Lyft or deliver for Uber Eats. Every trip drives itself. The Driving School is gone: everyone has a Driver's License and a CDL.
Mall (Alt+A): a liquor store and a day spa, and every store now has many more products on its shelves.

New in 2.13.0, Livestock Market:
On the Store tab (Alt+E), the Willow Farm Livestock Market sells chickens, ducks, angora rabbits, goats, sheep, pigs, honeybee hives, dairy cows, alpacas and horses. Select an animal and press Hear this animal to hear it. If you have no farm yet, your first animal can come with a ready Starter Farm at Willow Farm for $2,500. Collect and sell what your animals make on the Build tab (Alt+W). Every farm animal now has its own clear, full-quality recording.

New in 2.12.0, City Life:
Mall (Alt+A): 20 stores, including furniture, clothing, shoes, sports, technology, jewelry, books, lingerie and sleepwear, bath and body, toys, baby clothes, kids' clothing, beauty, musical instruments, video games, home goods, eyewear, candy, party supplies and a phone store. Store (Alt+E): Main Street shops for hardware, the pharmacy, a garden center, appliances, auto parts, office supplies, a dollar store and farm supply.
Pay with cash or your bank card. On Bank and Phone (Alt+B), choose a finger as your fingerprint PIN and press Get my bank card. Each time you pay by card, the reader asks which finger you scan. Three wrong fingers lock the card until you unlock it at the bank. You can also deposit, withdraw, or move to and from savings any amount you type.
Jobs (Alt+J): choose Show jobs at to see jobs at schools, the hospital, doctor's and dentist's offices, mall stores, restaurants, bars and clubs, the airport, train and bus, the movie theater and concerts, the bank and offices, and more. Every job has an interview: 4 multiple-choice questions about that job. Get 3 or more right and you are hired. Degree jobs still need the degree first.
Classes (Alt+R): seven new majors, Medicine, Dental Hygiene, Hospitality and Restaurant Management, Fashion and Retail Merchandising, Aviation, Film and Media Arts, and Sports Science, each with jobs for that degree. Every degree in the college now has at least two jobs.
Restaurants, Bars and Clubs (Alt+1): 11 restaurants from Indian and Persian to Cajun, Japanese, Ethiopian, Korean barbecue and vegan, plus two bars, a jazz lounge and two dance clubs, each with its own menu. Bars always have drinks without alcohol, and a taxi home.
Airport, Train and Bus (Alt+2): buy a ticket and travel to another city. Planes and trains stop at some cities; buses stop everywhere.
Music and Movies (Alt+3): concerts in eight styles, and eight movies at Starlight Cinema with snacks, audio description and captions.
Map (Alt+M): a list of places to live, work, shop, eat, travel and have fun, nearest first. Rent an apartment in any town and move in, or jump to the tab for any place.
Daily Journal (Alt+Q): answer 8 multiple-choice questions about your day, your job, what you learned, who you saw, and more. Your answers are saved with the day.
Texting: on Bank and Phone (Alt+B), text other players. Town regulars text back right away; other players get your text the next time they play, and you get a notification when someone texts you.

New in 2.11.0, Life Update:
More college majors on the Classes tab (Alt+R): Agriculture, Culinary Arts, Music, Veterinary Technology, Psychology and Civil Engineering, each with three courses. Every degree unlocks two jobs for that degree on the Jobs tab (Alt+J): Farm Manager and Agricultural Extension Agent; Restaurant Chef and Pastry Chef; Music Teacher and Recording Studio Engineer; Veterinary Technician and Animal Shelter Manager; School Counselor and Mental Health Counselor; Civil Engineer and Traffic Safety Engineer. New starter jobs need no degree and are not trucking: Grocery Cashier, Coffee Shop Barista, Farm Hand, Hospital Patient Transporter, School Cafeteria Cook, Animal Shelter Assistant, Library Assistant and Lifeguard.
Daily Journal and Life (Alt+Q): your day is written down for you, with the time, along with money earned and spent today. Write your own notes and read earlier days. From LifePulse Atlas: energy, health, mental health, credit score, monthly bills, a joint household account when married, caring for your children as they grow, a quote of the day, and the end of day check-in (mood, goodnight text, tomorrow's focus).
Family and Joint Banking (Alt+7): see your spouse, children, and household balance; care for your children or transfer joint funds to checking.
Church (Alt+8): visit a church in your town to worship the Lord and pray. Hear the church bells and take a quiet moment.
Town Plaza (Alt+Z): Maple Ridge General Hospital (checkups, emergency room, flu shots, dentist, eye exams, a counselor and children's checkups), four schools for your children by age, and an adult education center.
Friends (Alt+F): a search box to find a player by name or city, and a list of players online now.
Build (Alt+W): the Farm Animal Market sells chickens, ducks, angora rabbits, goats, sheep, pigs, honeybee hives, dairy cows, alpacas and horses for your finished farm.

New in 2.10.0, College Degree Careers:
Graduate from Open World College on the Classes tab (Alt+R) to unlock specialized career jobs on the Jobs tab (Alt+J) for your degree. Education unlocks Elementary School Teacher and Special Education Teacher; Business unlocks Staff Accountant and Marketing Manager; Nursing unlocks Registered Nurse and Emergency Room Nurse; Computer Science unlocks Software Developer and Accessibility Engineer; Criminal Justice unlocks Police Detective and Courtroom Legal Specialist. Every degree also makes every job shift pay 20 percent more.

New in 2.9.0, Classes (Alt+R):
Archery range: take five archery classes with a coach, from 10 meters up to 70 meters, or shoot a $15 practice end. Each end is 6 arrows. Before every arrow the coach tells you the wind. Press Shoot aiming left, Shoot at center, or Shoot aiming right. You hear the bow, the arrow fly to the left or right, and it hit the target, and your score is spoken: 10 for a bullseye, down to 0 for a miss. Pass a class to unlock the next one.
College: choose a major (Business, Nursing, Computer Science, Education, or Criminal Justice). Each has 3 courses. Pay $1,500 tuition, attend 3 lectures, then take a 3-question final exam; get 2 right to pass. Review notes any time. Pass all 3 courses to graduate. Every degree makes each job shift pay 20 percent more.

New in 2.8.0:
Notifications (Alt+N): friend requests, new players, your daily streak, pregnancy updates, building, and pets.
Friends (Alt+F): send a friend request, accept or decline requests, and see a list of everyone who has joined Open World.
Daily Streak (Alt+K): every day you join on your account you get $40,000. Play every day to grow your streak.
Pregnancy (Alt+Y): once married, choose the traditional 9 months (40 weeks) or quick 9 days, where each day is one month and each trimester lasts 3 days. Track the weeks, baby size, symptoms, daily cravings, doctor appointments with the baby's heartbeat, kicks, baby name talks with your spouse, and the nursery, then have the baby.
Build Your Own Home or Farm (Alt+W): buy land, build in six stages with real hammer and saw sounds, then move in. On a farm, plant and harvest crops and keep chickens, goats, and cows.
Pets, Shelter & Vet (Alt+V): adopt a dog, cat, or rabbit from the animal shelter, shop at the pet store, book the groomer, and see the vet. Every time you care for your pet you earn $800.
Everyday life: on the Home tab, the Daily Routine buttons let you wake up, use the bathroom, shower, brush your teeth, get dressed, take vitamins, make toast, microwave a meal, wash the dishes, get the mail, take out the trash, and go to bed, each with real sounds. When you are not driving you will hear the neighborhood now and then: church bells, kids at the playground, dogs, traffic, and more, depending on the time of day. Turn this off in Settings.

Biometric Fingerprint Door Locks & Constant Soundscapes:
Every home front door uses a Biometric Fingerprint Smart Lock: scan your fingerprint on the Home tab (Alt+O) to unlock or lock before driving, or verify with Check Fingerprint Lock. Realistic building interiors, rooms, weather, and town natural scapes loop seamlessly behind every screen and route.

Fighting & Combat (Alt+C):
Train in the gym, buy boxing gloves/guards, and challenge sparring partners, street brawlers, or the Heavyweight Champion. Listen for the opponent's next telegraphed attack: throw Jabs or Heavy Kicks to build Combo 2+ for a Combo Finisher, Block to recover stamina and cut damage, or Dodge to evade heavy haymakers and counter! Brew coffee or eat from your Full-Size Kitchen Fridge between bouts to restore HP and stamina.

How driving works:
Your vehicle drives itself. It keeps to the right lane and the speed limit,
stops at red lights, slows down for traffic ahead, pulls in at a fuel station
when the tank is low, and stops when you arrive. Just listen to the road.
Beeps mean a vehicle is ahead in your lane. Faster, higher beeps mean it is closer.
A low knock on the left or right means a car is beside you there.
Sounds: the engine hum gets higher as you go faster, and clunks when it changes gear.
Clicking means your indicator is on. A hiss is the air brake. A ding means a road sign
is coming up. A camera flash with a high beep means a speeding fine. Three beeps mean
low fuel. A rumble means you tried to move into a closed lane or off the road.
A glugging sound is fuel going in."""


def money(v):
    return f"${v:,.0f}"


def city_distance(a, b):
    (x1, y1), (x2, y2) = CITIES[a], CITIES[b]
    return round(max(2.5, math.hypot(x1 - x2, y1 - y2) * 0.55), 1)


# --------------------------------------------------------------------------
# Speech, sound and accessibility helpers
# --------------------------------------------------------------------------
class Speaker:
    """Speaks with the voice chosen in app_voices. Urgent messages interrupt; others wait their turn."""

    def __init__(self):
        self.exe = shutil.which("espeak-ng") or shutil.which("espeak")
        self.proc = None
        self.rate = 175
        self.queue = []

    def busy(self):
        return self.proc is not None and self.proc.poll() is None

    def say(self, text, urgent=True):
        if not self.exe:
            return
        if not urgent and self.busy():
            self.queue = [q for q in self.queue if q != text][-2:] + [text]
            return
        self.queue.clear()
        self._run(text)

    def _run(self, text):
        self.stop(clear=False)
        try:
            self.proc = app_voices.start(text, self.rate)
        except OSError:
            self.proc = None

    def pump(self):
        if self.queue and not self.busy():
            self._run(self.queue.pop(0))

    def stop(self, clear=True):
        if clear:
            self.queue.clear()
        if self.busy():
            self.proc.terminate()
        self.proc = None


HERE = os.path.dirname(os.path.realpath(__file__))
SOUNDS_DIR = next((p for p in (
    os.environ.get("OPEN_WORLD_SOUNDS", ""),
    os.path.join(HERE, "..", "share", "open-world", "sounds"),
    os.path.join(HERE, "sounds"),
) if p and os.path.isdir(p)), None)


def _load_wav(path):
    """Load a mono or stereo PCM WAV as (rate, channels, array('h'), raw_bytes).

    2.27.1: 24-bit and 32-bit WAVs at any sample rate load too, at full quality. The array is
    always 16-bit (for the engine mixer and older code); raw_bytes keeps the full quality:
    S16LE for 16-bit files, S32LE for 24 and 32-bit files (see _raw_format)."""
    with wave.open(path, "rb") as w:
        ch, width = w.getnchannels(), w.getsampwidth()
        if ch not in (1, 2) or width not in (2, 3, 4):
            return None
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    if width == 2:
        arr = array.array("h")
        arr.frombytes(raw)
        return rate, ch, arr, raw
    if np is None:
        return None
    if width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.uint32)
        s32 = ((b[:, 0] << 8) | (b[:, 1] << 16) | (b[:, 2] << 24)).view(np.int32)
    else:
        s32 = np.frombuffer(raw, dtype="<i4")
    arr = array.array("h")
    arr.frombytes((s32 >> 16).astype("<i2").tobytes())
    return rate, ch, arr, s32.astype("<i4").tobytes()


def _raw_format(sample):
    """GStreamer format of a loaded sample's raw bytes: S32LE for 24/32-bit files, else S16LE."""
    _sr, _ch, arr, raw = sample
    return "S32LE" if len(arr) and len(raw) == 4 * len(arr) else "S16LE"


def _bank_frames(sample):
    """Extract (left_array, right_array) for real-time stereo engine playback."""
    _sr, ch, arr, _raw = sample
    if ch == 2:
        return arr[0::2], arr[1::2]
    return arr, arr


class Sound:
    """Real recorded truck diesel engine and sound effects via GStreamer."""

    ENG_BLOCK = 1024  # ~46ms at 22050 Hz
    AMB_RATE = 44100  # background loops (2.12.0: was 22050)

    def __init__(self):
        self.ok = False
        self.engine_on = False
        self.beep_off_id = 0
        self.fx_off_id = 0
        self._timers = set()
        self._fx_pipes = set()
        self._fx_order = []        # 2.29.2: effects in the order they started, oldest first
        self._fx_started = {}      # 2.29.2: sound name -> when it last started
        self._fx_hids = {}         # 2.29.5: pipeline -> its bus handler ids, so it can be freed
        self._samples = {}
        self._last_take = {}
        self._scene_pipes = set()
        self._amb_lock = threading.Lock()
        self._amb_active = False
        self._amb_raw = b""
        self._amb_fmt = ("S16LE", self.AMB_RATE, 4)   # 2.27.1: a 24-bit loop switches this to S32LE at its own rate
        self._amb_pos = 0
        self._amb_pts = 0
        self._amb_name = None
        self._amb_vol = 0.0
        self._eng_lock = threading.Lock()
        self._eng_rate = 0.80
        self._eng_mix = 0.0
        self._eng_active = False
        self._eng_pos = 0.0
        self._eng_rev_pos = 0.0
        self._eng_pts = 0
        self._eng_idle = None
        self._eng_rev = None
        self._eng_banks = {}
        self._eng_kind = "truck"
        self._eng_sr = 22050
        self._eng_uses_wav = False
        self.eng = None
        self.amb = None
        self.beep = None
        self.fx = None
        if Gst is None:
            return
        if SOUNDS_DIR:
            for fn in os.listdir(SOUNDS_DIR):
                if fn.endswith(".wav"):
                    try:
                        loaded = _load_wav(os.path.join(SOUNDS_DIR, fn))
                        if loaded:
                            self._samples[fn[:-4]] = loaded
                    except (OSError, wave.Error):
                        pass
        if "engine_idle" in self._samples and "engine_rev" in self._samples:
            self._eng_sr = self._samples["engine_idle"][0]
            il, ir = _bank_frames(self._samples["engine_idle"])
            rl, rr = _bank_frames(self._samples["engine_rev"])
            self._eng_idle = il
            self._eng_rev = rl
            self._eng_banks["truck"] = ((il, ir), (rl, rr))
            for bank_key, wav_key in (("car", "engine_car"), ("sport", "engine_sport"),
                                      ("chevy", "engine_chevy"), ("ford", "engine_ford"),
                                      ("corvette", "engine_corvette"), ("sedan", "engine_sedan"),
                                      ("diesel", "engine_diesel")):
                if wav_key in self._samples:
                    bl, br = _bank_frames(self._samples[wav_key])
                    self._eng_banks[bank_key] = ((bl, br), (bl, br))
            # 2.20.0: every dealership vehicle has its own engine loop (veh_<id>_loop.wav).
            for wav_key in [n for n in self._samples if n.startswith("veh_") and n.endswith("_loop")]:
                bl, br = _bank_frames(self._samples[wav_key])
                self._eng_banks[wav_key[:-5]] = ((bl, br), (bl, br))
            self._eng_uses_wav = True
        try:
            if self._eng_uses_wav:
                caps = f"audio/x-raw,format=S16LE,channels=2,rate={self._eng_sr},layout=interleaved"
                self.eng = Gst.parse_launch(
                    f"appsrc name=src is-live=true format=time block=false caps=\"{caps}\" ! "
                    "audiocheblimit name=flt mode=low-pass cutoff=20000 ! volume name=vol volume=0 ! autoaudiosink")
                self._el(self.eng, "src").connect("need-data", self._on_eng_need_data)
            else:
                self.eng = Gst.parse_launch(
                    "audiotestsrc name=src wave=saw freq=45 is-live=true ! "
                    "audiocheblimit name=flt mode=low-pass cutoff=500 ! volume name=vol volume=0 ! autoaudiosink")
            self.beep = Gst.parse_launch(
                "audiotestsrc name=src wave=sine freq=800 is-live=true ! audioconvert ! "
                "audiopanorama name=pan method=psychoacoustic ! volume name=vol volume=0 ! autoaudiosink")
            self.fx = Gst.parse_launch(
                "audiotestsrc name=src wave=square freq=330 is-live=true ! audioconvert ! "
                "audiopanorama name=pan method=psychoacoustic ! volume name=vol volume=0 ! autoaudiosink")
            amb_caps = f"audio/x-raw,format=S16LE,channels=2,rate={self.AMB_RATE},layout=interleaved"
            self.amb = Gst.parse_launch(
                f"appsrc name=src is-live=true format=time block=false caps=\"{amb_caps}\" ! "
                "audioconvert ! audioresample ! volume name=vol volume=0 ! autoaudiosink")
            self._el(self.amb, "src").connect("need-data", self._on_amb_need_data)
            for p in (self.eng, self.amb, self.beep, self.fx):
                p.set_state(Gst.State.PLAYING)
            self.ok = True
        except GLib.Error:
            self.ok = False

    @staticmethod
    def _el(pipe, name):
        return pipe.get_by_name(name)

    def _on_eng_need_data(self, src, _length):
        with self._eng_lock:
            active = self._eng_active
            rate = self._eng_rate
            mix = self._eng_mix
            pos = self._eng_pos
            rpos = self._eng_rev_pos
            pts = self._eng_pts
            n = self.ENG_BLOCK * max(1, self._eng_sr // 22050)
            dur = Gst.util_uint64_scale_int(n, Gst.SECOND, self._eng_sr)
            self._eng_pts = pts + dur
            if not active:
                data = b"\x00" * (n * 4)
            elif np is not None:
                data = self._eng_mix_numpy(n, rate, mix, pos, rpos)
            else:
                (il, ir), (rl, rr) = self._eng_banks.get(self._eng_kind, self._eng_banks["truck"])
                li = len(il)
                lr = len(rl)
                out = array.array("h", [0] * (n * 2))
                inv_mix = 1.0 - mix
                rrate = rate * 0.92
                for i in range(n):
                    i0 = int(pos) % li
                    i1 = (i0 + 1) % li
                    f = pos - int(pos)
                    r0 = int(rpos) % lr
                    r1 = (r0 + 1) % lr
                    rf = rpos - int(rpos)
                    vl = int((il[i0] + (il[i1] - il[i0]) * f) * inv_mix + (rl[r0] + (rl[r1] - rl[r0]) * rf) * mix)
                    vr = int((ir[i0] + (ir[i1] - ir[i0]) * f) * inv_mix + (rr[r0] + (rr[r1] - rr[r0]) * rf) * mix)
                    out[2 * i] = 32767 if vl > 32767 else (-32768 if vl < -32768 else vl)
                    out[2 * i + 1] = 32767 if vr > 32767 else (-32768 if vr < -32768 else vr)
                    pos = (pos + rate) % li
                    rpos = (rpos + rrate) % lr
                self._eng_pos = pos
                self._eng_rev_pos = rpos
                data = out.tobytes()
        buf = Gst.Buffer.new_wrapped(data)
        buf.pts = pts
        buf.duration = dur
        src.emit("push-buffer", buf)

    def _eng_mix_numpy(self, n, rate, mix, pos, rpos):
        """The same engine mix as the loop below, done all at once with numpy (called with _eng_lock held)."""
        banks = self.__dict__.setdefault("_eng_np", {})
        kind = self._eng_kind if self._eng_kind in self._eng_banks else "truck"
        if kind not in banks:
            (il, ir), (rl, rr) = self._eng_banks[kind]
            banks[kind] = tuple(np.frombuffer(a.tobytes(), dtype=np.int16).astype(np.float32) for a in (il, ir, rl, rr))
        il, ir, rl, rr = banks[kind]
        li, lr = len(il), len(rl)
        steps = np.arange(n, dtype=np.float64)
        p = (pos + rate * steps) % li
        q = (rpos + rate * 0.92 * steps) % lr
        i0 = p.astype(np.int64)
        f = (p - i0).astype(np.float32)
        i1 = (i0 + 1) % li
        r0 = q.astype(np.int64)
        g = (q - r0).astype(np.float32)
        r1 = (r0 + 1) % lr
        inv = 1.0 - mix
        out = np.empty(n * 2, dtype=np.float32)
        out[0::2] = (il[i0] + (il[i1] - il[i0]) * f) * inv + (rl[r0] + (rl[r1] - rl[r0]) * g) * mix
        out[1::2] = (ir[i0] + (ir[i1] - ir[i0]) * f) * inv + (rr[r0] + (rr[r1] - rr[r0]) * g) * mix
        self._eng_pos = (pos + rate * n) % li
        self._eng_rev_pos = (rpos + rate * 0.92 * n) % lr
        return np.clip(out, -32768, 32767).astype(np.int16).tobytes()

    def _on_amb_need_data(self, src, _length):
        with self._amb_lock:
            active = self._amb_active
            raw = self._amb_raw
            pos = self._amb_pos
            pts = self._amb_pts
            _fmt, rate, bpf = self._amb_fmt
            frames = self.ENG_BLOCK * 2
            need = frames * bpf  # stereo: 4 bytes per frame for S16LE, 8 for S32LE
            dur = Gst.util_uint64_scale_int(frames, Gst.SECOND, rate)
            self._amb_pts = pts + dur
            if not active or not raw:
                data = b"\x00" * need
            else:
                total = len(raw)
                if pos + need <= total:
                    data = raw[pos:pos + need]
                    pos = (pos + need) % total
                else:
                    rem = need - (total - pos)
                    parts = [raw[pos:]]
                    while rem >= total:
                        parts.append(raw)
                        rem -= total
                    if rem > 0:
                        parts.append(raw[:rem])
                    data = b"".join(parts)
                    pos = rem
                self._amb_pos = pos
        buf = Gst.Buffer.new_wrapped(data)
        buf.pts = pts
        buf.duration = dur
        src.emit("push-buffer", buf)

    def engine(self, speed_kmh, throttle, enabled, kind="truck"):
        if not self.ok:
            return
        vol = 0.0
        if enabled:
            vol = (0.34 + 0.16 * throttle) if self._eng_uses_wav else (0.10 + 0.06 * throttle)
        self._el(self.eng, "vol").set_property("volume", vol)
        # Gear-like pitch: rises with speed, drops a little at each "gear change".
        gear_span = 22.0
        within = (speed_kmh % gear_span) / gear_span
        if self._eng_uses_wav:
            rate = 0.78 + min(speed_kmh, 130.0) * 0.0028 + within * 0.30 + throttle * 0.08
            mix = min(1.0, 0.15 + 0.55 * throttle + 0.25 * within)
            cutoff = 20000.0   # 2.17.1: the real recordings play in full, nothing filtered out
            with self._eng_lock:
                self._eng_active = bool(enabled)
                self._eng_kind = kind if kind in self._eng_banks else "truck"
                self._eng_rate = rate
                self._eng_mix = mix
            flt = self._el(self.eng, "flt")
            if flt is not None:
                flt.set_property("cutoff", cutoff)
        else:
            freq = 38 + speed_kmh * 0.45 + within * 18
            self._el(self.eng, "src").set_property("freq", freq)

    def _pick(self, name):
        """Some sounds have several recordings (footstep, footstep_2, ...).
        Choose one at random, never the same one twice running."""
        takes = [n for n in self._samples
                 if n == name or (n.startswith(name + "_") and n[len(name) + 1:].isdigit())]
        fresh = [n for n in takes if n != self._last_take.get(name)] or takes
        if not fresh:
            return name
        self._last_take[name] = random.choice(fresh)
        return self._last_take[name]

    FX_MAX = 12          # 2.29.2: at most this many sound effects at once
    FX_REPEAT_S = 0.09   # 2.29.2: the same sound is not started again sooner than this

    def _stop_fx(self, pipe):
        """2.29.5: stop an effect AND let it be freed. Its bus handlers held the pipeline, so a
        finished effect was never freed and kept two open files. After about 500 effects (a walk
        through the mall's shop bells) the game ran out of open files and crashed."""
        if pipe not in self._fx_pipes:
            return False
        self._fx_pipes.discard(pipe)
        self._scene_pipes.discard(pipe)
        if pipe in self._fx_order:
            self._fx_order.remove(pipe)
        bus = pipe.get_bus()
        for hid in self._fx_hids.pop(pipe, ()):
            bus.disconnect(hid)
        bus.remove_signal_watch()
        pipe.set_state(Gst.State.NULL)
        return False

    def _make_room_for_fx(self):
        """2.29.2: every effect has its own pipeline and its own connection to the sound server.
        Walking through the shops started hundreds at once (475 shop bells in one walk through
        every store), which could stall the game and the screen reader's sound. Stop the oldest."""
        self._fx_order = [p for p in self._fx_order if p in self._fx_pipes]
        while len(self._fx_order) >= self.FX_MAX:
            old = next((p for p in self._fx_order if p not in self._scene_pipes), self._fx_order[0])
            self._fx_order.remove(old)
            self._stop_fx(old)

    def _play_wav(self, name, volume=0.75, pan=0.0):
        base = name
        name = self._pick(name)
        if not self.ok or name not in self._samples:
            return False
        now = time.monotonic()
        if now - self._fx_started.get(base, -1.0) < self.FX_REPEAT_S:
            return True          # the same sound just started; holding an arrow key must not pile them up
        self._fx_started[base] = now
        self._make_room_for_fx()
        sr, ch, _arr, raw = self._samples[name]
        caps = f"audio/x-raw,format={_raw_format(self._samples[name])},channels={ch},rate={sr},layout=interleaved"
        try:
            pipe = Gst.parse_launch(
                f"appsrc name=src format=time caps=\"{caps}\" ! "
                "audioconvert ! audioresample ! audiopanorama name=pan method=psychoacoustic ! volume name=vol ! autoaudiosink")
        except GLib.Error:
            return False
        self._el(pipe, "pan").set_property("panorama", max(-1.0, min(1.0, pan)))
        self._el(pipe, "vol").set_property("volume", volume)
        bus = pipe.get_bus()
        bus.add_signal_watch()
        ref = weakref.ref(pipe)

        def _cleanup(*_args):
            p = ref()
            if p is not None:
                GLib.idle_add(self._stop_fx, p)   # not from inside the bus's own signal

        self._fx_hids[pipe] = (bus.connect("message::eos", _cleanup),
                               bus.connect("message::error", _cleanup))
        self._fx_pipes.add(pipe)
        self._fx_order.append(pipe)
        pipe.set_state(Gst.State.PLAYING)
        src = self._el(pipe, "src")
        buf = Gst.Buffer.new_wrapped(raw)
        buf.pts = 0
        src.emit("push-buffer", buf)
        src.emit("end-of-stream")
        return True

    def tone(self, freq, length_ms=70, pan=0.0, volume=0.35):
        if not self.ok:
            return
        self._el(self.beep, "src").set_property("freq", freq)
        self._el(self.beep, "pan").set_property("panorama", max(-1.0, min(1.0, pan)))
        self._el(self.beep, "vol").set_property("volume", volume)
        if self.beep_off_id:
            GLib.source_remove(self.beep_off_id)
        self.beep_off_id = GLib.timeout_add(length_ms, self._beep_off)

    def _beep_off(self):
        self._el(self.beep, "vol").set_property("volume", 0.0)
        self.beep_off_id = 0
        return False

    def effect(self, wave_name, freq, length_ms, volume=0.4, pan=0.0):
        if not self.ok:
            return
        src = self._el(self.fx, "src")
        Gst.util_set_object_arg(src, "wave", wave_name)
        src.set_property("freq", freq)
        self._el(self.fx, "pan").set_property("panorama", pan)
        self._el(self.fx, "vol").set_property("volume", volume)
        if self.fx_off_id:
            GLib.source_remove(self.fx_off_id)
        self.fx_off_id = GLib.timeout_add(length_ms, self._fx_off)

    def _fx_off(self):
        self._el(self.fx, "vol").set_property("volume", 0.0)
        self.fx_off_id = 0
        return False

    def horn(self, kind="truck"):
        if kind != "truck":
            if self._play_wav("car_horn", 0.72):
                return
        if not self._play_wav("horn", 0.72):
            self.effect("square", 311, 450, 0.25)

    def car_horn(self, pan=0.0):
        if not self._play_wav("car_horn", 0.58, pan):
            self.tone(440, 180, pan, 0.25)

    def side_vehicle(self, direction, kind="car"):
        pan = 0.9 * direction
        name = "lorry_beside" if kind == "lorry" else "car_beside"
        if not self._play_wav(name, 0.52, pan):
            self.effect("triangle", 140, 90, 0.35, pan=pan)

    def hush(self):
        """Stop the constant room, building, or natural scape soundscape."""
        if self.ok:
            with self._amb_lock:
                self._amb_active = False
                self._amb_name = None
                self._amb_vol = 0.0
            if self.amb is not None:
                self._el(self.amb, "vol").set_property("volume", 0.0)
        for p in list(self._scene_pipes & self._fx_pipes):
            self._stop_fx(p)
        self._scene_pipes = set()

    def scene(self, name, volume=0.38, loop=True):
        """Play a constant looping room/building/natural scape sound (or one-shot if loop=False)."""
        if not loop:
            before = set(self._fx_pipes)
            self._play_wav(name, volume)
            self._scene_pipes = self._fx_pipes - before
            return
        if not self.ok:
            return
        with self._amb_lock:
            if self._amb_active and self._amb_name == name and self._amb_raw:
                if abs(volume - self._amb_vol) > 0.02:
                    self._amb_vol = volume
                    if self.amb is not None:
                        self._el(self.amb, "vol").set_property("volume", volume)
                return
        picked = self._pick(name)
        if picked not in self._samples:
            return
        loop = self._amb_loop_for(picked)
        if loop is None:
            return
        raw, fmt = loop[0], loop[1:]
        with self._amb_lock:
            if fmt != self._amb_fmt and self.amb is not None:
                self._amb_fmt = fmt
                self._el(self.amb, "src").set_property("caps", Gst.Caps.from_string(
                    f"audio/x-raw,format={fmt[0]},channels=2,rate={fmt[1]},layout=interleaved"))
            self._amb_raw = raw
            self._amb_pos = 0
            self._amb_active = True
            self._amb_name = name
            self._amb_vol = volume
        if self.amb is not None:
            self._el(self.amb, "vol").set_property("volume", volume)

    def _amb_loop_for(self, name):
        """2.27.1: (raw bytes, format, rate, bytes per frame) for a background loop. 16-bit loops
        play at 44100 Hz as before; 24 and 32-bit loops keep their full quality and own rate."""
        sample = self._samples[name]
        if _raw_format(sample) == "S16LE":
            raw = self._amb_raw_for(name)
            return None if raw is None else (raw, "S16LE", self.AMB_RATE, 4)
        cache = self.__dict__.setdefault("_amb_hi_cache", {})
        if name not in cache:
            sr, ch, _arr, raw = sample
            if ch == 1:
                raw = np.repeat(np.frombuffer(raw, dtype="<i4"), 2).tobytes()
            cache[name] = (raw, "S32LE", sr, 8)
        return cache[name]

    def _amb_raw_for(self, name):
        """Background loops play at 44100 Hz so full-quality recordings stay clear.
        Older 22050 Hz sounds are doubled with in-between samples (once, then kept)."""
        cache = self.__dict__.setdefault("_amb_cache", {})
        if name in cache:
            return cache[name]
        sr, ch, arr, raw = self._samples[name]
        if ch == 1:
            stereo = array.array("h", bytes(len(arr) * 4))
            stereo[0::2] = arr
            stereo[1::2] = arr
            arr = stereo
        if sr == self.AMB_RATE:
            out = arr
        elif sr * 2 == self.AMB_RATE:
            left, right = arr[0::2], arr[1::2]
            n = len(left)
            out = array.array("h", bytes(n * 8))
            out[0::4] = left
            out[1::4] = right
            out[2::4] = array.array("h", ((a + b) >> 1 for a, b in zip(left, left[1:] + left[:1])))
            out[3::4] = array.array("h", ((a + b) >> 1 for a, b in zip(right, right[1:] + right[:1])))
        else:
            return None
        cache[name] = out.tobytes()
        return cache[name]

    def effect_named(self, name, volume=0.7, pan=0.0):
        self._play_wav(name, volume, pan)

    def cab_open(self):
        if not self._play_wav("cab_open", 0.75):
            self.door_open()

    def cab_close(self):
        if not self._play_wav("cab_close", 0.75):
            self.door_close()

    def two_steps(self, name, pan=0.0):
        self._play_wav(name, 0.62, pan)
        self.later(400, lambda: self._play_wav(name, 0.62, pan))

    def door_open(self):
        if not self._play_wav("door_open", 0.68):
            self.tone(360, 80, 0, 0.2)

    def door_close(self):
        if not self._play_wav("door_close", 0.72):
            self.tone(180, 90, 0, 0.25)

    def footstep(self, pan=0.0):
        if not self._play_wav("footstep", 0.58, pan):
            self.tone(240, 35, pan, 0.2)

    def crash(self):
        if not self._play_wav("crash", 0.85):
            self.effect("white-noise", 100, 600, 0.6)

    def chime(self):
        if not self._play_wav("chime", 0.65):
            self.tone(880, 120)
            self.later(150, lambda: self.tone(1320, 160))

    def cash(self):
        if not self._play_wav("cash", 0.72):
            for i, f in enumerate((660, 880, 1100, 1320)):
                self.later(110 * i, lambda f=f: self.tone(f, 90))

    def seq(self, notes, gap=110, length=80, volume=0.35, pan=0.0):
        """Play a little tune: notes is a list of frequencies (0 = rest)."""
        for i, f in enumerate(notes):
            if f:
                self.later(gap * i, lambda f=f: self.tone(f, length, pan, volume))

    def later(self, ms, fn):
        tid = 0

        def _run():
            self._timers.discard(tid)
            fn()
            return False

        tid = GLib.timeout_add(ms, _run)
        self._timers.add(tid)

    def indicator(self, direction):
        pan = -0.8 if direction < 0 else 0.8
        for i in range(3):
            self.later(i * 260, lambda: (
                self._play_wav("indicator_on", 0.65, pan)
                or self.effect("square", 1800, 18, 0.3, pan)))
            self.later(i * 260 + 130, lambda: (
                self._play_wav("indicator_off", 0.55, pan)
                or self.effect("square", 1400, 18, 0.25, pan)))

    def air_brake(self):
        if not self._play_wav("air_brake", 0.72):
            self.effect("pink-noise", 100, 700, 0.35)

    def engine_start(self, kind="truck"):
        if kind.startswith("veh_") and kind in self._samples:
            if self._play_wav(kind, 0.78):     # 2.24.1: the car's own start recording
                return
        name = "engine_start" if kind == "truck" else (
            f"engine_start_{kind}" if f"engine_start_{kind}" in self._samples else "engine_start_car")
        if not self._play_wav(name, 0.78):
            for i, f in enumerate((30, 45, 38, 60, 50)):
                self.later(i * 140, lambda f=f: self.effect("saw", f, 130, 0.5))

    def gear(self):
        if not self._play_wav("gear", 0.62):
            self.effect("saw", 90, 60, 0.25)

    def glug(self):
        if not self._play_wav("glug", 0.75, 0.6):
            for i in range(8):
                self.later(i * 380, lambda i=i: self.tone(320 - i * 12, 120, 0.6, 0.3))

    def fanfare(self):
        if not self._play_wav("fanfare", 0.68):
            self.seq([523, 659, 784, 0, 659, 1047], gap=140, length=120)

    def warning(self):
        if not self._play_wav("warning", 0.68):
            self.seq([880, 0, 880, 0, 880], gap=120, length=90, volume=0.4)

    def flash(self):
        if not self._play_wav("flash", 0.75):
            self.effect("white-noise", 100, 90, 0.5)
            self.later(120, lambda: self.tone(1600, 140, 0, 0.35))

    def rumble(self, pan):
        if not self._play_wav("rumble", 0.78, pan):
            self.effect("red-noise", 100, 200, 0.5, pan)

    def ding(self):
        if not self._play_wav("ding", 0.55):
            self.tone(1175, 90, 0, 0.25)

    def menu_click(self):
        if not self._play_wav("menu_click", 0.45):
            self.tone(1500, 25, 0, 0.15)

    def door_lock(self):
        if not self._play_wav("door_lock", 0.72):
            self.tone(240, 60, 0, 0.3)

    def door_unlock(self):
        if not self._play_wav("door_unlock", 0.72):
            self.tone(420, 60, 0, 0.3)

    def indoor_step(self):
        if not self._play_wav("indoor_step", 0.58):
            self.tone(220, 35, 0, 0.2)

    def couch_sit(self):
        if not self._play_wav("couch_sit", 0.65):
            self.tone(180, 90, 0, 0.25)

    def tv_on(self):
        if not self._play_wav("tv_on", 0.68):
            self.tone(720, 120, 0, 0.25)

    def computer_on(self):
        if not self._play_wav("computer_on", 0.68):
            self.seq([520, 780], gap=100, length=80)

    def smoke(self):
        if not self._play_wav("smoke", 0.75):
            self.effect("pink-noise", 100, 350, 0.3)

    def vape(self):
        if not self._play_wav("vape_hit", 0.75):
            self.effect("pink-noise", 100, 350, 0.3)

    def drink(self):
        if not self._play_wav("drink_open", 0.68):
            self.tone(600, 40, 0, 0.2)
        self.later(420, lambda: self._play_wav("drink", 0.75) or self.tone(320, 150, 0, 0.25))

    def wedding_bells(self):
        if not self._play_wav("wedding_bells", 0.78):
            self.seq([523, 659, 784, 1047], gap=180, length=160)

    def handcuffs(self):
        if not self._play_wav("handcuffs", 0.80):
            self.seq([920, 1280, 960], gap=70, length=45)

    def handcuff_unlock(self):
        if not self._play_wav("handcuff_unlock", 0.78):
            self.seq([620, 880], gap=90, length=55)

    def car_breakin(self):
        if not self._play_wav("car_breakin", 0.78):
            self.seq([360, 520], gap=110, length=65)

    def hotwire(self):
        if not self._play_wav("hotwire", 0.80):
            self.seq([240, 480, 180], gap=120, length=90)

    def car_alarm(self):
        if not self._play_wav("car_alarm", 0.75):
            self.seq([760, 620, 760, 620], gap=120, length=90)

    def jail_door(self):
        if not self._play_wav("jail_door", 0.82):
            self.tone(135, 220, 0, 0.35)

    def gavel(self):
        if not self._play_wav("gavel", 0.82):
            self.seq([280, 260, 290], gap=180, length=75)

    def siren(self):
        if not self._play_wav("siren", 0.72):
            self.seq([680, 940, 680, 940], gap=180, length=160)

    def pass_whoosh(self, pan=0.0):
        if not self._play_wav("pass_whoosh", 0.62, pan):
            self.effect("pink-noise", 220, 240, 0.25, pan)

    def lease_sign(self):
        if not self._play_wav("lease_sign", 0.78):
            self.seq([420, 620], gap=100, length=60)

    def job_hired(self):
        if not self._play_wav("job_hired", 0.78):
            self.seq([523, 659, 784], gap=110, length=80)

    def bank_open(self):
        if not self._play_wav("bank_open", 0.80):
            self.seq([440, 554, 659, 880], gap=100, length=90)

    def bank_denied(self):
        if not self._play_wav("bank_denied", 0.78):
            self.seq([240, 180], gap=130, length=110)

    def bank_atm(self):
        if not self._play_wav("bank_atm", 0.75):
            self.seq([780, 920], gap=80, length=45)

    def phone_dial(self):
        if not self._play_wav("phone_dial", 0.72):
            self.seq([697, 770, 852], gap=75, length=50)

    def phone_ring(self):
        if not self._play_wav("phone_ring", 0.75):
            self.seq([440, 480], gap=140, length=240)

    def phone_text(self):
        if not self._play_wav("phone_text", 0.78):
            self.seq([880, 1175], gap=75, length=55)

    def phone_hangup(self):
        if not self._play_wav("phone_hangup", 0.72):
            self.tone(360, 120, 0, 0.25)

    def coffee_brew(self):
        if not self._play_wav("coffee_brew", 0.75):
            self.seq([420, 560], gap=140, length=80)

    def coffee_pour(self):
        if not self._play_wav("coffee_pour", 0.78):
            self.seq([360, 480, 620], gap=110, length=70)

    def fridge_open(self):
        if not self._play_wav("fridge_open", 0.78):
            self.tone(140, 140, 0, 0.28)

    def fridge_close(self):
        if not self._play_wav("fridge_close", 0.78):
            self.tone(95, 110, 0, 0.30)

    def eat_meal(self):
        if not self._play_wav("eat_meal", 0.76):
            self.seq([660, 880], gap=120, length=60)

    def grocery_scan(self):
        if not self._play_wav("grocery_scan", 0.78):
            self.tone(2400, 90, 0, 0.30)

    def shopping_bag(self):
        if not self._play_wav("shopping_bag", 0.76):
            self.tone(1318, 120, 0, 0.28)

    def plane_start(self):
        if not self._play_wav("plane_start", 0.80):
            self.seq([90, 120, 150], gap=150, length=120)

    def plane_takeoff(self):
        if not self._play_wav("plane_takeoff", 0.82):
            self.seq([110, 160, 220], gap=180, length=160)

    def plane_cruise(self):
        if not self._play_wav("plane_cruise", 0.72):
            self.tone(180, 260, 0, 0.25)

    def plane_land(self):
        if not self._play_wav("plane_land", 0.80):
            self.seq([210, 150, 95], gap=180, length=140)

    def fight_bell(self):
        if not self._play_wav("fight_bell", 0.80):
            self.seq([880, 1175], gap=120, length=180)

    def punch(self):
        if not self._play_wav("punch", 0.80):
            self.tone(180, 70, 0, 0.35)

    def kick(self):
        if not self._play_wav("kick", 0.82):
            self.tone(130, 110, 0, 0.38)

    def heavy_hit(self):
        if not self._play_wav("heavy_hit", 0.85):
            self.tone(95, 160, 0, 0.42)

    def block(self):
        if not self._play_wav("block", 0.78):
            self.tone(240, 60, 0, 0.30)

    def whoosh(self):
        if not self._play_wav("whoosh", 0.72):
            self.effect("pink-noise", 80, 140, 0.25)

    def hurt(self):
        if not self._play_wav("hurt", 0.82):
            self.tone(150, 140, 0, 0.35)

    def ko_hit(self):
        if not self._play_wav("ko_hit", 0.85):
            self.tone(75, 260, 0, 0.45)

    def arena_cheer(self):
        if not self._play_wav("arena_cheer", 0.75):
            self.seq([523, 659, 784, 1047], gap=100, length=120)

    def fingerprint_scan(self):
        if not self._play_wav("fingerprint_scan", 0.76):
            self.seq([720, 960, 1320], gap=75, length=55)

    def fingerprint_denied(self):
        if not self._play_wav("fingerprint_denied", 0.78):
            self.seq([240, 165], gap=110, length=90)

    def silence(self):
        for tid in list(self._timers):
            GLib.source_remove(tid)
        self._timers.clear()
        if not self.ok:
            return
        with self._eng_lock:
            self._eng_active = False
        with self._amb_lock:
            self._amb_active = False
            self._amb_name = None
            self._amb_vol = 0.0
        for p in (self.eng, self.amb, self.beep, self.fx):
            if p is not None:
                self._el(p, "vol").set_property("volume", 0.0)
        for p in list(self._fx_pipes):
            self._stop_fx(p)

    def shutdown(self):
        self.silence()
        if self.ok:
            for p in (self.eng, self.amb, self.beep, self.fx):
                if p is not None:
                    p.set_state(Gst.State.NULL)


screen_reader_running = self_voice.screen_reader_running      # 2.41.0: finds Linda too, not only Orca


def name_widget(widget, name, description=None):
    acc = widget.get_accessible()
    if acc is not None:
        acc.set_name(name)
        if description:
            acc.set_description(description)
    widget.set_tooltip_text(description or name)
    return widget


def big_button(label, tip, callback, *args):
    btn = Gtk.Button.new_with_mnemonic(label)
    btn.get_style_context().add_class("big")
    name_widget(btn, label.replace("_", ""), tip)
    btn.connect("clicked", lambda _b: callback(*args))
    return btn


CSS = b"""
window { background-color: #eef2f5; }
label { color: #111; }
.title { font-size: 24px; font-weight: bold; color: #13324a; }
.hud { font-size: 17px; font-weight: bold; }
.status { font-size: 17px; padding: 8px; background-color: #fff7d6; color: #222;
          border: 2px solid #d9b100; border-radius: 6px; }
.big { font-size: 17px; padding: 8px 14px; }
.warn { color: #a00000; }
.captions { font-size: 15px; padding: 6px; background-color: #ffffff; color: #222; border: 1px solid #9aa; }
"""
CSS_LARGE = b"label, button, list, row { font-size: 22px; } .title { font-size: 32px; } .hud { font-size: 24px; }"
CSS_CONTRAST = b"""
window, list, row, box, notebook, viewport { background-color: #000; }
label, button, row { color: #ffff00; }
button { background-image: none; background-color: #000; border: 3px solid #ffff00; }
.status { background-color: #000; color: #fff; border: 3px solid #fff; }
.title { color: #00ffff; }
row:selected, row:focus { background-color: #0000aa; }
*:focus { outline: 4px solid #00ffff; }
"""


# --------------------------------------------------------------------------
# Save data
# --------------------------------------------------------------------------
# Money every player starts with ($50,000 minimum). The makers of the game get more.
STARTING_MONEY = 50000
DEVELOPERS = ("josh", "joshua", "carol", "chase", "kevin")
DEVELOPER_MONEY, PLAYER_MONEY = 800_000_000, 50467.49
# 2.38.0: every developer gets $800,000,000 once, also when they already had a game going.
DEV_GRANT_FLAG = "dev_grant_800m"


def grant_money(d):
    if not d["driver"].strip():
        return ""
    dev = d["driver"].split()[0].lower() in DEVELOPERS
    if dev:
        if d.get(DEV_GRANT_FLAG):
            return ""
        d["money"] += DEVELOPER_MONEY
        d["grant"] = d[DEV_GRANT_FLAG] = True
        return f"You are a developer of this game, so you were given ${DEVELOPER_MONEY:,}. "
    if d.get("grant"):
        return ""
    topup = max(0.0, round(PLAYER_MONEY - d["money"], 2)) if d["money"] >= STARTING_MONEY else PLAYER_MONEY
    d["money"] = round(d["money"] + topup, 2)
    d["grant"] = True
    return "You were given $50,467.49 to spend. "


def new_save():
    d = _new_save()
    daily_life.ensure(d)
    rides_food.give_everyone(d, TRUCKS)
    rides_food.ensure(d)
    return d


def _new_save():
    reader = screen_reader_running()
    return {
        "driver": "", "grant": False, "money": STARTING_MONEY, "city": "Maple Ridge", "owned": [0], "truck": 0,
        "fuel": TRUCKS[0][5], "damage": 0.0,
        "upgrades": {"0": {"engine": 0, "tank": 0, "eco": 0}},
        "stats": {"deliveries": 0, "km": 0.0, "earned": 0, "fines": 0, "crashes": 0, "on_time": 0},
        "settings": {"speech": not reader, "self_voice": not reader, "reader_messages": True, "bot_voices": True,
                     "touch_reading": False, "rate": 175, "sounds": True,
                     "engine": True, "large": False, "contrast": False,
                     "autobrake": True, "traffic": 2, "chatty": True, "everyday": True,
                     "captions": False, "online_alerts": True, "music": True, "music_volume": 30,
                     "greetings": True, "mall_holiday": "auto", "door_visitors": True},
        "school": {"lessons": [], "written": False, "cdl": False},
        "home": {
            "owned": [], "active": "apt", "inside": False, "locked": True,
            "fingerprint_enrolled": False, "room": 0, "furniture": [], "apt_rented": False, "rent_due": 350,
        },
        "employment": {
            "hired": False, "role_id": None, "role_title": "", "employer": "", "pay": 0, "shifts": 0,
        },
        "bank": {
            "opened": False, "account_no": "", "checking": 0, "savings": 0, "direct_deposit": True,
            "history": [],
        },
        "phone": {
            "model": None, "model_name": "", "tier": 0, "number": "", "messages": [],
        },
        "inventory": {
            "smokes": 2, "drinks": 2, "groceries": 6, "coffee": 6,
            "marriage_license": False, "buzz": 0, "mall_items": [], "gifts": 0,
        },
        "plane": {
            "owned": True, "name": "SkyRunner Prop Plane", "fuel": 100.0, "flights": 0, "air_km": 0.0,
        },
        "combat": {
            "hp": 100, "max_hp": 100, "stamina": 100, "level": 1, "xp": 0,
            "wins": 0, "losses": 0, "ko_count": 0, "combo": 0, "gear": [],
            "champion": False, "active": None,
        },
        "mall_area": 0,
        "law": {
            "wanted": 0, "in_jail": False, "handcuffed": False,
            "jail_seconds": 0, "bail": 0, "charges": [],
            "arrests": 0, "stolen": 0, "passed": 0, "tickets": 0,
        },
        "stolen_vehicle": None,
        "friends": [], "spouse": None,
        "jobs": [], "day": 1,
        "notifications": [],
        "friend_requests": {"sent": [], "received": []},
        "seen_players": [], "seen_init": False,
        "streak": {"last_day": "", "count": 0, "best": 0, "days": 0, "total": 0, "history": []},
        "pregnancy": new_pregnancy(), "children": [],
        "builds": [],
        "routine": {"day": "", "done": []},
        "pets": [], "adopted_names": [],
        "pet_supplies": {"food": 5, "treats": 0, "toy": 0, "bed": 0, "leash": 0, "litter": 0},
        "archery": new_archery(), "college": new_college(),
        "life": life_world.new_life(), "journal": life_world.new_journal(),
        "city_life": city_life.new_city_life(),
        "licenses": {}, "library": fun_world.new_library(), "marina": fun_world.new_marina(), "arcade": fun_world.new_arcade(),
    }


def load_save():
    try:
        with open(SAVE_FILE) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return new_save()
    base = new_save()
    old = data.get("settings")
    if isinstance(old, dict) and "reader_messages" not in old:
        # 2.41.0: whoever hears the messages from the game's own voice does not get them twice.
        old["reader_messages"] = not (old.get("speech") and screen_reader_running())
    for k, v in base.items():
        data.setdefault(k, v)
    for sec in ("settings", "stats", "school", "home", "employment", "bank", "phone", "inventory", "law", "plane",
                "combat", "friend_requests", "streak", "pregnancy", "pet_supplies", "routine", "archery", "college",
                "life", "journal", "city_life", "licenses", "library", "marina", "arcade"):
        if not isinstance(data.get(sec), dict):
            data[sec] = {}
        for k, v in base[sec].items():
            data[sec].setdefault(k, v)
    if data["home"].get("apt_rented") or data["home"].get("owned"):
        data["home"]["fingerprint_enrolled"] = True
    for k, v in base["city_life"]["card"].items():
        data["city_life"]["card"].setdefault(k, v)
    data["city_life"]["interviews"].setdefault("passed", 0)
    data["city_life"]["interviews"].setdefault("failed", 0)
    daily_life.ensure(data)
    rename_built_in_player(data)
    # 2.24.0: everyone has a Driver's License, a CDL and the free cars.
    rides_food.give_everyone(data, TRUCKS)
    rides_food.ensure(data)
    # 2.24.1: home owners get the navy blue 1968 Corvette (2.25.0: with its engine).
    rides_food.give_home_corvette(data, TRUCKS)
    market.ensure(data)
    gas_station.ensure(data)
    vape_shop.ensure(data)
    goals_story.ensure(data)             # 2.33.0: goals, missions, achievements and stories
    home_visits.ensure(data)             # 2.33.0: rooms, the front door and friends who visit
    crafts.ensure(data)                  # 2.34.0: the Craft Center
    cleaning_jobs.migrate(data)          # 2.29.3: pool jobs became water filtration jobs
    cafe_market.ensure_home_cook(data)   # 2.28.2: the cafe counter became home cooking
    return data


# 2.21.2: built-in players that were renamed: old name -> new name.
RENAMED_PLAYERS = {"Carol": "Amy"}


def _joined_names():
    try:
        with open(PLAYERS_FILE) as f:
            return {p.get("name") for p in json.load(f) if isinstance(p, dict) and "joined" in p}
    except (OSError, ValueError):
        return set()


def rename_built_in_player(data):
    """Move friends, spouse, friend requests and players seen from a built-in player's old
    name to the new one, unless someone on this computer really plays under the old name."""
    real = _joined_names()
    for old, new in RENAMED_PLAYERS.items():
        if old in real or old == data.get("driver"):
            continue
        swap = lambda n: new if n == old else n  # noqa: E731
        data["friends"] = list(dict.fromkeys(swap(n) for n in data.get("friends", [])))
        if data.get("spouse") == old:
            data["spouse"] = new
        for k in ("sent", "received"):
            fr = data.get("friend_requests", {})
            if isinstance(fr.get(k), list):
                fr[k] = list(dict.fromkeys(swap(n) for n in fr[k]))
        if isinstance(data.get("seen_players"), list):
            data["seen_players"] = list(dict.fromkeys(swap(n) for n in data["seen_players"]))


def load_players(driver_name, city, truck_name):
    """Load shared Open World player roster and register this player."""
    roster = []
    try:
        with open(PLAYERS_FILE) as f:
            roster = json.load(f)
    except (OSError, ValueError):
        roster = []
    by_name = {p["name"]: p for p in DEFAULT_PLAYERS if isinstance(p, dict) and p.get("name")}
    for p in roster:
        # Built-in players (no "joined") always come from DEFAULT_PLAYERS, so a renamed one
        # (Carol, now Amy) does not linger from an older players.json.
        if isinstance(p, dict) and p.get("name") and "joined" in p:
            by_name[p["name"]] = p
    if driver_name:
        joined = by_name.get(driver_name, {}).get("joined") or today_str()
        by_name[driver_name] = {
            "name": driver_name, "city": city, "vehicle": truck_name,
            "status": "Playing Open World right now", "joined": joined, "last_seen": time.time(),
        }
        os.makedirs(DATA_DIR, exist_ok=True)
        try:
            with open(PLAYERS_FILE + ".tmp", "w") as f:
                json.dump(list(by_name.values()), f, indent=1)
            os.replace(PLAYERS_FILE + ".tmp", PLAYERS_FILE)
        except OSError:
            pass
    return _with_server_players([p for p in by_name.values() if p["name"] != driver_name], driver_name)


# 2.30.0: players on the Open World server you joined (Server tab, Ctrl+H). Filled by ServerPages.
SERVER_PLAYERS = []


def _with_server_players(players, me=""):
    """Add the players on your server; a server player replaces a player of the same name here."""
    if not SERVER_PLAYERS:
        return players
    names = {p["name"] for p in SERVER_PLAYERS}
    return [p for p in players if p["name"] not in names] + [dict(p) for p in SERVER_PLAYERS if p["name"] != me]


def everyone_joined(driver_name=""):
    """Every player who has ever joined Open World on this computer, oldest first."""
    try:
        with open(PLAYERS_FILE) as f:
            roster = [p for p in json.load(f) if isinstance(p, dict) and p.get("name") and "joined" in p]
    except (OSError, ValueError):
        roster = []
    names = {p["name"] for p in roster}
    roster += [p for p in DEFAULT_PLAYERS if p["name"] not in names]
    roster = _with_server_players(roster) if SERVER_PLAYERS else roster
    return sorted(roster, key=lambda p: (p.get("joined") or "0000", p["name"]))


def write_save(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = SAVE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, SAVE_FILE)


# --------------------------------------------------------------------------
# Notifications, friend requests, daily streak, pregnancy, building and pets
# (2.8.0). These are plain functions so they can be tested without a window.
# --------------------------------------------------------------------------

DAILY_STREAK_REWARD = 40000  # dollars for every day you come back to your account
PET_CARE_REWARD = 800        # dollars every time you care for a pet
MAX_NOTIFICATIONS = 200


def today_str(today=None):
    return (today or datetime.date.today()).isoformat()


def nice_date(iso):
    try:
        d = datetime.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso or "unknown"
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def add_notification(d, text, now=None):
    """Put a new unread notification at the top of the list."""
    now = now or datetime.datetime.now()
    d.setdefault("notifications", []).insert(0, {
        "text": text, "when": now.strftime("%Y-%m-%d %H:%M"), "read": False})
    del d["notifications"][MAX_NOTIFICATIONS:]


def unread_count(d):
    return sum(1 for n in d.get("notifications", []) if not n.get("read"))


def claim_daily_streak(d, today=None):
    """Give $40,000 the first time a named player plays on a new day.
    Returns {"reward", "count", "kept"} or None if today was already paid."""
    if not d.get("driver", "").strip():
        return None
    today = today or datetime.date.today()
    s = d.setdefault("streak", {})
    last = s.get("last_day", "")
    if last == today.isoformat():
        return None
    kept = last == (today - datetime.timedelta(days=1)).isoformat()
    s["count"] = s.get("count", 0) + 1 if kept else 1
    s["best"] = max(s.get("best", 0), s["count"])
    s["days"] = s.get("days", 0) + 1
    s["total"] = s.get("total", 0) + DAILY_STREAK_REWARD
    s["last_day"] = today.isoformat()
    s.setdefault("history", []).insert(0, today.isoformat())
    del s["history"][60:]
    d["money"] = round(d["money"] + DAILY_STREAK_REWARD, 2)
    return {"reward": DAILY_STREAK_REWARD, "count": s["count"], "kept": kept or last == ""}


# ---- pregnancy -------------------------------------------------------------
PREGNANCY_MODES = {
    "months": {"name": "Traditional 9 months (40 weeks)", "days": 280},
    "days": {"name": "Quick 9 days: each day is one month, so each trimester is 3 days", "days": 9},
}
TRIMESTER_WEEKS = ((1, 13), (14, 27), (28, 40))

BABY_SIZES = [
    (4, "a poppy seed"), (5, "a sesame seed"), (6, "a lentil"), (7, "a blueberry"),
    (8, "a raspberry"), (9, "a cherry"), (10, "a strawberry"), (11, "a fig"), (12, "a lime"),
    (13, "a lemon"), (14, "a peach"), (15, "an apple"), (16, "an avocado"), (17, "a pear"),
    (18, "a bell pepper"), (19, "a mango"), (20, "a banana"), (21, "a carrot"),
    (22, "a papaya"), (23, "a grapefruit"), (24, "an ear of corn"), (25, "a cauliflower"),
    (26, "a head of lettuce"), (27, "a head of cabbage"), (28, "an eggplant"),
    (29, "a butternut squash"), (30, "a large cucumber"), (31, "a coconut"),
    (32, "a jicama"), (33, "a pineapple"), (34, "a cantaloupe"), (35, "a honeydew melon"),
    (36, "a head of romaine lettuce"), (37, "a bunch of Swiss chard"), (38, "a leek"),
    (39, "a small watermelon"), (40, "a pumpkin"),
]

TRIMESTER_SYMPTOMS = {
    1: "Common now: tiredness, morning sickness, sore breasts, needing to pee often, mood swings.",
    2: "Common now: more energy, a growing bump, first flutters of movement, back aches, heartburn.",
    3: "Common now: strong kicks, trouble sleeping, swollen feet, practice contractions, nesting.",
}

CRAVINGS = [
    "pickles and ice cream", "spicy tacos", "watermelon", "salty potato chips", "chocolate cake",
    "lemons and sour candy", "cheeseburger with fries", "mac and cheese", "fresh oranges",
    "peanut butter on everything", "frozen yogurt", "pizza with extra cheese", "cereal at midnight",
    "strawberries and whipped cream", "spicy ramen", "grilled cheese and tomato soup",
]
CRAVING_PRICE = 14

APPOINTMENTS = [
    {"id": "first_visit", "week": 8, "name": "First prenatal visit and blood work", "cost": 40, "hear": False},
    {"id": "nipt", "week": 10, "name": "NIPT genetic blood screening", "cost": 40, "hear": False},
    {"id": "dating_scan", "week": 12, "name": "First ultrasound: hear the baby's heartbeat", "cost": 40, "hear": True},
    {"id": "check16", "week": 16, "name": "Checkup: weight, blood pressure, and heartbeat", "cost": 30, "hear": True},
    {"id": "anatomy", "week": 20, "name": "Anatomy ultrasound: you can find out boy or girl", "cost": 60, "hear": True},
    {"id": "check24", "week": 24, "name": "Checkup and measuring the bump", "cost": 30, "hear": True},
    {"id": "glucose", "week": 26, "name": "Glucose screening test for gestational diabetes", "cost": 40, "hear": False},
    {"id": "tdap", "week": 28, "name": "Checkup and Tdap whooping cough vaccine", "cost": 30, "hear": True},
    {"id": "growth", "week": 32, "name": "Growth ultrasound and baby's position", "cost": 60, "hear": True},
    {"id": "check34", "week": 34, "name": "Checkup and birth plan talk", "cost": 30, "hear": True},
    {"id": "gbs", "week": 36, "name": "Group B strep test and weekly visits begin", "cost": 40, "hear": True},
    {"id": "check37", "week": 37, "name": "Weekly checkup: full term soon", "cost": 30, "hear": True},
    {"id": "check38", "week": 38, "name": "Weekly checkup and cervix check", "cost": 30, "hear": True},
    {"id": "check39", "week": 39, "name": "Weekly checkup and non-stress test", "cost": 30, "hear": True},
    {"id": "check40", "week": 40, "name": "Due date checkup", "cost": 30, "hear": True},
]


# 2.20.0: one baby, twins, triplets or quadruplets
BABY_COUNTS = [(1, "One baby"), (2, "Twins"), (3, "Triplets"), (4, "Quadruplets")]


def babies_word(n):
    return {1: "a baby", 2: "twins", 3: "triplets", 4: "quadruplets"}.get(n, "a baby")


def new_pregnancy():
    return {"active": False, "mode": "", "start": "", "partner": "", "done_appts": [], "babies": 1, "sexes": [],
            "notified": [], "craving_day": "", "craving": "", "craving_fed": False,
            "cravings_satisfied": 0, "kicks": 0, "sex": "", "sex_known": False,
            "names": [], "talks": 0, "nursery": []}


BABY_NAME_IDEAS = {
    "girl": ["Olivia", "Emma", "Amelia", "Sophia", "Charlotte", "Mia", "Grace", "Hazel", "Ruby", "Lily",
             "Eleanor", "Nora", "Willow", "Ivy", "Naomi", "Hannah", "Abigail", "Claire"],
    "boy": ["Liam", "Noah", "Oliver", "Elijah", "James", "Henry", "Lucas", "Theodore", "Samuel", "Caleb",
            "Ezra", "Jack", "Levi", "Isaac", "Micah", "Gabriel", "Daniel", "Owen"],
}
NAME_OPINIONS = [
    "I love that one! Let's keep it on the list.",
    "It's cute, but let's keep thinking.",
    "That was my grandma's favorite name.",
    "It sounds perfect with our last name.",
    "Hmm, I knew someone with that name in school. Maybe.",
    "Say it out loud again... yes, I really like it.",
]
NURSERY_ITEMS = [
    {"id": "crib", "name": "Crib and mattress", "price": 250},
    {"id": "car_seat", "name": "Infant car seat", "price": 180},
    {"id": "stroller", "name": "Stroller", "price": 220},
    {"id": "diapers", "name": "Diapers and wipes", "price": 45},
    {"id": "clothes", "name": "Baby clothes and swaddles", "price": 60},
    {"id": "bottles", "name": "Bottles and a breast pump", "price": 90},
    {"id": "monitor", "name": "Talking baby monitor", "price": 75},
    {"id": "bag", "name": "Packed hospital bag", "price": 0},
]
PREGNANCY_TIPS = [
    "Take your prenatal vitamin with folic acid every day.",
    "Drink plenty of water and rest when you can.",
    "Skip alcohol, smoking, raw fish, and too much caffeine.",
    "Gentle walks and stretching help with back aches.",
    "Sleeping on your left side helps blood flow to the baby.",
    "Call the doctor right away for bleeding, bad headaches, or if the baby moves less.",
]


def pregnancy_progress(p, today=None):
    """Where a pregnancy is today: week 1-40, trimester 1-3, days left, due date."""
    today = today or datetime.date.today()
    start = datetime.date.fromisoformat(p["start"])
    mode = p.get("mode") if p.get("mode") in PREGNANCY_MODES else "months"
    total = PREGNANCY_MODES[mode]["days"]
    elapsed = max(0, (today - start).days)
    if mode == "months":
        week = min(40, elapsed // 7 + 1)
        month = min(9, elapsed * 9 // total + 1)
        tri = 1 if week <= 13 else (2 if week <= 27 else 3)
    else:
        # quick 9 days: one day per month, three days per trimester
        tri = min(3, elapsed // 3 + 1)
        lo, hi = TRIMESTER_WEEKS[tri - 1]
        week = 40 if elapsed >= total else lo + (elapsed - 3 * (tri - 1)) * (hi - lo + 1) // 3
        month = min(9, elapsed + 1)
    due = start + datetime.timedelta(days=total)
    return {"week": week, "month": month, "trimester": tri, "elapsed": elapsed, "total": total,
            "days_left": max(0, total - elapsed), "due": due.isoformat(),
            "ready": elapsed >= total, "percent": min(100, round(100 * elapsed / total))}


def baby_size(week):
    size = None
    for w, name in BABY_SIZES:
        if week >= w:
            size = name
    return size or "too small to compare yet"


def todays_craving(p, today=None):
    key = today_str(today)
    if p.get("craving_day") != key:
        rng = random.Random(f"{p.get('start')}-{key}")
        p["craving_day"] = key
        p["craving"] = rng.choice(CRAVINGS)
        p["craving_fed"] = False
    return p["craving"]


def appointment_status(p, prog):
    """List of (appointment, status) where status is done, due or upcoming."""
    out = []
    for a in APPOINTMENTS:
        if a["id"] in p.get("done_appts", []):
            out.append((a, "done"))
        elif prog["week"] >= a["week"]:
            out.append((a, "due"))
        else:
            out.append((a, "upcoming"))
    return out


# ---- build your own home or farm ---------------------------------------------
BUILD_LOTS = [
    {"id": "lot_maple", "city": "Maple Ridge", "name": "Maple Ridge hillside lot", "price": 8000},
    {"id": "lot_lake", "city": "Lakeshore", "name": "Lakeshore waterfront lot", "price": 15000},
    {"id": "lot_cedar", "city": "Cedar Falls", "name": "Cedar Falls wooded lot", "price": 10000},
    {"id": "lot_west", "city": "Westbrook", "name": "Westbrook open acres", "price": 12000},
    {"id": "lot_willow", "city": "Willow Farm", "name": "Willow Farm river acres", "price": 14000},
    {"id": "lot_desert", "city": "Desert Springs", "name": "Desert Springs mesa lot", "price": 9000},
    {"id": "lot_snow", "city": "Snowpeak", "name": "Snowpeak mountain lot", "price": 22000},
    {"id": "lot_ocean", "city": "Ocean Bay", "name": "Ocean Bay beach lot", "price": 40000},
]
BUILD_SIZES = [
    {"id": "small", "name": "Small", "mult": 1, "fields": 2},
    {"id": "medium", "name": "Medium", "mult": 2, "fields": 4},
    {"id": "large", "name": "Large", "mult": 4, "fields": 8},
]
BUILD_STAGES = {
    "home": [("Clear the land and pour the foundation", 6000), ("Frame the walls", 8000),
             ("Put on the roof", 6000), ("Run the plumbing and electric", 7000),
             ("Drywall, floors, and a full-size kitchen", 9000), ("Paint, furnish, and move in", 4000)],
    "farm": [("Clear the land and fence the fields", 5000), ("Pour the farmhouse foundation", 6000),
             ("Raise the red barn", 9000), ("Build the chicken coop and animal pens", 4000),
             ("Dig the well and irrigation", 5000), ("Finish the farmhouse and move in", 8000)],
}
CROPS = [
    {"id": "corn", "name": "Corn", "seed": 40, "sell": 150, "minutes": 3},
    {"id": "wheat", "name": "Wheat", "seed": 30, "sell": 110, "minutes": 2},
    {"id": "tomatoes", "name": "Tomatoes", "seed": 50, "sell": 190, "minutes": 4},
    {"id": "strawberries", "name": "Strawberries", "seed": 70, "sell": 260, "minutes": 5},
    {"id": "pumpkins", "name": "Pumpkins", "seed": 60, "sell": 240, "minutes": 6},
]
FARM_ANIMALS = [
    {"id": "chicken", "name": "Chicken", "price": 300, "product": "eggs", "value": 40, "sound": "farm_chicken"},
    {"id": "goat", "name": "Goat", "price": 600, "product": "goat milk", "value": 70, "sound": "farm_goat"},
    {"id": "cow", "name": "Dairy Cow", "price": 1500, "product": "milk", "value": 150, "sound": "farm_cow"},
]
FARM_COLLECT_SECONDS = 300


def build_stage_cost(build, stage):
    size = next((s for s in BUILD_SIZES if s["id"] == build["size"]), BUILD_SIZES[0])
    return BUILD_STAGES[build["kind"]][stage][1] * size["mult"]


def build_as_home(b):
    kind = "farmhouse" if b["kind"] == "farm" else "home"
    return {"id": b["id"], "name": b["name"], "city": b["city"], "price": 0, "built": True,
            "desc": f"Your own {b['size']} {kind} that you built in {b['city']}, with a full-size kitchen, "
                    "Coffee Pot, Fridge, and a fingerprint lock."}


def all_homes(d):
    return HOMES + [build_as_home(b) for b in d.get("builds", []) if b.get("done")]


def farm_crop_ready(field, now=None):
    now = now or time.time()
    return bool(field) and now >= field["ready_at"]


# ---- pets ------------------------------------------------------------------
SHELTER_ANIMALS = [
    {"name": "Buddy", "species": "dog", "breed": "Golden Retriever", "age": "2 years", "fee": 150,
     "about": "Friendly and loves to fetch."},
    {"name": "Luna", "species": "cat", "breed": "Black Shorthair", "age": "1 year", "fee": 80,
     "about": "Gentle, purrs when you pet her."},
    {"name": "Max", "species": "dog", "breed": "German Shepherd mix", "age": "4 years", "fee": 120,
     "about": "Loyal and calm, already house trained."},
    {"name": "Bella", "species": "dog", "breed": "Beagle", "age": "8 months", "fee": 175,
     "about": "A curious puppy who follows her nose."},
    {"name": "Oliver", "species": "cat", "breed": "Orange Tabby", "age": "3 years", "fee": 70,
     "about": "Lazy, sweet, and always hungry."},
    {"name": "Daisy", "species": "dog", "breed": "Labrador Retriever", "age": "6 years", "fee": 90,
     "about": "A senior sweetheart who loves naps and belly rubs."},
    {"name": "Milo", "species": "cat", "breed": "Siamese", "age": "10 months", "fee": 95,
     "about": "Talkative kitten who meows to say hello."},
    {"name": "Rocky", "species": "dog", "breed": "Pit Bull Terrier mix", "age": "3 years", "fee": 100,
     "about": "Strong, playful, and a big cuddler."},
    {"name": "Cleo", "species": "cat", "breed": "Calico", "age": "5 years", "fee": 60,
     "about": "Independent but loves a warm lap."},
    {"name": "Pepper", "species": "rabbit", "breed": "Holland Lop", "age": "1 year", "fee": 50,
     "about": "Soft floppy ears and loves fresh greens."},
    {"name": "Coco", "species": "dog", "breed": "Chihuahua", "age": "2 years", "fee": 130,
     "about": "Tiny but brave, loves to sit in your lap."},
    {"name": "Shadow", "species": "cat", "breed": "Maine Coon", "age": "2 years", "fee": 110,
     "about": "A big fluffy gentle giant."},
]
PET_STORE_ITEMS = [
    {"id": "food", "name": "Bag of pet food (10 meals)", "price": 25, "adds": ("food", 10)},
    {"id": "treats", "name": "Box of pet treats (10 treats)", "price": 12, "adds": ("treats", 10)},
    {"id": "toy", "name": "Squeaky toy and ball", "price": 10, "adds": ("toy", 1)},
    {"id": "bed", "name": "Soft pet bed", "price": 60, "adds": ("bed", 1)},
    {"id": "leash", "name": "Collar, name tag, and leash", "price": 30, "adds": ("leash", 1)},
    {"id": "litter", "name": "Litter box and litter", "price": 35, "adds": ("litter", 1)},
]
GROOMER_SERVICES = [
    {"id": "bath", "name": "Bath and blow dry", "price": 40, "clean": 60, "happy": 5},
    {"id": "haircut", "name": "Haircut and style", "price": 65, "clean": 40, "happy": 10},
    {"id": "nails", "name": "Nail trim", "price": 20, "clean": 10, "happy": 5},
    {"id": "spa", "name": "Full spa day: bath, haircut, nails, and teeth", "price": 110, "clean": 100, "happy": 20},
]
VET_SERVICES = [
    {"id": "checkup", "name": "Wellness checkup", "price": 75, "health": 25},
    {"id": "vaccines", "name": "Vaccines", "price": 120, "health": 30},
    {"id": "dental", "name": "Dental cleaning", "price": 200, "health": 20},
    {"id": "sick", "name": "Treat sickness or injury", "price": 150, "health": 60},
    {"id": "microchip", "name": "Microchip", "price": 45, "health": 5},
]
PET_STAT_DROP_SECONDS = 600   # each stat drops 1 point every 10 minutes


def new_pet(animal, today=None):
    return {"name": animal["name"], "species": animal["species"], "breed": animal["breed"],
            "age": animal["age"], "hunger": 70, "happy": 70, "clean": 70, "health": 90,
            "adopted": today_str(today), "updated": time.time(), "cared": 0}


def decay_pet(pet, now=None):
    now = now or time.time()
    steps = int((now - pet.get("updated", now)) // PET_STAT_DROP_SECONDS)
    if steps <= 0:
        return
    pet["updated"] = pet.get("updated", now) + steps * PET_STAT_DROP_SECONDS
    for k, rate in (("hunger", 1), ("happy", 1), ("clean", 1)):
        pet[k] = max(0, pet[k] - steps * rate)
    if pet["hunger"] < 20 or pet["clean"] < 15:
        pet["health"] = max(0, pet["health"] - steps)


def pet_mood(pet):
    low = min(pet["hunger"], pet["happy"], pet["clean"], pet["health"])
    if pet["health"] < 40:
        return "sick, needs the vet"
    if low >= 75:
        return "very happy"
    if low >= 45:
        return "content"
    if pet["hunger"] < 45:
        return "hungry"
    if pet["clean"] < 45:
        return "dirty, needs a bath"
    return "lonely, wants to play"


# ---- everyday life: morning routine and neighborhood sounds ----------------
DAILY_ROUTINE = [
    {"id": "wake", "name": "Wake up", "sounds": [("alarm_clock", 0), ("light_switch", 2600), ("indoor_step", 3300)],
     "text": "Your alarm clock rings. You stretch, turn on the light, and get out of bed."},
    {"id": "bathroom", "name": "Use the bathroom", "sounds": [("toilet_flush", 0), ("sink_faucet", 7000)],
     "text": "You use the bathroom, flush, and wash your hands."},
    {"id": "shower", "name": "Take a shower", "sounds": [("shower", 0)],
     "text": "You take a nice hot shower with the bathroom fan humming. You feel fresh."},
    {"id": "teeth", "name": "Brush your teeth", "sounds": [("sink_faucet", 0)],
     "text": "You brush your teeth for two minutes and rinse."},
    {"id": "dressed", "name": "Get dressed", "sounds": [("get_dressed", 0)],
     "text": "You slide hangers across the closet rod and pick today's outfit."},
    {"id": "vitamins", "name": "Take your vitamins", "sounds": [("vitamins", 0)],
     "text": "You twist open the bottle and take your daily vitamin with a glass of water."},
    {"id": "toast", "name": "Make toast", "sounds": [("toaster", 0), ("toaster_2", 2500)],
     "text": "You push down the toaster. A minute later it pops up golden brown."},
    {"id": "microwave", "name": "Microwave a meal", "sounds": [("microwave", 0), ("ding", 6200)],
     "text": "You heat up leftovers in the microwave until it beeps.", "uses": "groceries"},
    {"id": "dishes", "name": "Wash the dishes", "sounds": [("sink_faucet", 0), ("dishes", 1200), ("dishes", 2600), ("dishes", 3800)],
     "text": "You run the water and wash, rinse, and stack the dishes."},
    {"id": "mail", "name": "Get the mail", "sounds": [("door_open", 0), ("footstep", 900), ("mail_open", 2000), ("page_turn", 2700)],
     "text": "You walk to the mailbox and open today's mail: a few bills and a postcard from Uncle Ray."},
    {"id": "trash", "name": "Take out the trash", "sounds": [("door_open", 0), ("trash_bin", 900), ("door_close", 3600)],
     "text": "You roll the trash bin down to the curb for pickup day."},
    {"id": "bed", "name": "Go to bed", "sounds": [("light_switch_2", 0), ("couch_sit", 900)],
     "text": "You turn off the lights and climb into bed. Good night!"},
]

CITY_TOWNS = {town for town, snd in PLACE_SOUNDS.items() if snd == "place_city"}


def everyday_life_sound(now=None, city="Maple Ridge", rng=random):
    """Pick a background sound of everyday life for this time and place (or None)."""
    now = now or datetime.datetime.now()
    hour, wd, month = now.hour, now.weekday(), now.month
    choices = []
    if (wd == 6 and 8 <= hour < 12) or (hour in (12, 18) and now.minute < 15):
        choices += ["life_church_bells"] * 3
    if 8 <= hour < 19 and (wd >= 5 or hour >= 15 or hour < 9):
        choices += ["life_playground"] * 2
    if 7 <= hour < 22:
        choices += ["dog_bark", "car_horn"] if city in CITY_TOWNS else ["dog_bark"]
    if city in CITY_TOWNS or 6 <= hour < 21:
        choices += ["life_highway"]
    if 5 <= month <= 9 and 10 <= hour < 21:
        choices += ["life_ac_unit"]
    if hour >= 22 or hour < 6:
        choices = [c for c in choices if c in ("dog_bark", "life_highway")]
    if not choices or rng.random() < 0.15:
        return None
    return rng.choice(choices)


def pet_care_pay(d, pet):
    """Every time you care for a pet you earn $800."""
    d["money"] = round(d["money"] + PET_CARE_REWARD, 2)
    pet["cared"] = pet.get("cared", 0) + 1
    d["stats"]["pet_care_earned"] = d["stats"].get("pet_care_earned", 0) + PET_CARE_REWARD
    return PET_CARE_REWARD


# ---- classes: archery range and college (2.9.0) ----------------------------
# Plain functions that change the save and return the words to say, so the
# Linux window, the phone and Windows apps and the tests all share one logic.
ARCHERY_ARROWS = 6            # arrows in one end
ARCHERY_PRACTICE_FEE = 15
ARCHERY_CLASSES = [
    {"id": "safety", "name": "Archery 1: Safety and Stance", "coach": "Coach Rosa", "price": 45, "distance": 10,
     "pass": 30, "tip": "Stand sideways to the target with your feet shoulder width apart. "
                        "Only draw the bow when it points down the range, and walk to the target only when the whistle says so."},
    {"id": "draw", "name": "Archery 2: Nock, Draw and Anchor", "coach": "Coach Rosa", "price": 60, "distance": 18,
     "pass": 33, "tip": "Clip the arrow's nock onto the string, pull back with three fingers, "
                        "and anchor your hand at the same spot under your chin every time."},
    {"id": "wind", "name": "Archery 3: Aiming and Reading the Wind", "coach": "Coach Malik", "price": 80, "distance": 30,
     "pass": 36, "tip": "Listen for the wind. When it pushes arrows to the right, aim a little left, "
                        "and the wind carries the arrow back to the gold."},
    {"id": "recurve", "name": "Archery 4: Olympic Recurve", "coach": "Coach Malik", "price": 120, "distance": 50,
     "pass": 39, "tip": "Keep your bow arm still, wait for the clicker at full draw, and follow through after the release."},
    {"id": "master", "name": "Archery 5: Master Archer", "coach": "Coach Ingrid", "price": 200, "distance": 70,
     "pass": 42, "tip": "Breathe in, breathe half out, hold, and release. Olympic archers shoot from 70 meters "
                        "at a gold ring only 12 centimeters wide."},
]
COLLEGE_TUITION = 1500        # dollars per course
COLLEGE_CREDITS = 4           # credits per course passed
DEGREE_PAY_BONUS = 0.2        # each degree adds 20 percent to every job shift
COLLEGE_PASS = 2              # right answers out of 3 to pass a final exam
# Each lesson: (what the professor teaches, exam question, right answer, two wrong answers).
COLLEGE_MAJORS = [
    {"id": "business", "name": "Business", "degree": "Bachelor of Business Administration", "professor": "Professor Chen",
     "courses": [
         {"name": "Business 101: Introduction to Business", "lessons": [
             ["A business makes a profit when its revenue, the money it takes in, is more than its expenses.",
              "When does a business make a profit?", "When revenue is more than expenses",
              "When expenses are more than revenue", "When it hires more workers"],
             ["Supply and demand: when many people want something and there is little of it, the price usually goes up.",
              "When demand is high and supply is low, prices usually...", "Go up", "Go down", "Never change"],
             ["A budget is a plan for how money will be earned and spent over a period of time.",
              "What is a budget?", "A plan for earning and spending money", "A kind of bank loan", "A tax form"]]},
         {"name": "Accounting 110: Principles of Accounting", "lessons": [
             ["The basic accounting equation is: assets equal liabilities plus owner's equity.",
              "Assets equal liabilities plus...", "Owner's equity", "Revenue", "Payroll"],
             ["A balance sheet shows what a business owns and owes on one day. An income statement shows profit or loss over a period.",
              "Which report shows what a business owns and owes on one day?", "The balance sheet",
              "The income statement", "The job application"],
             ["Interest is the cost of borrowing money. Simple interest is the amount borrowed times the rate times the years.",
              "What is the simple interest on $1,000 at 5 percent for one year?", "$50", "$5", "$500"]]},
         {"name": "Marketing 220: Principles of Marketing", "lessons": [
             ["The four Ps of marketing are product, price, place, and promotion.",
              "Which one is one of the four Ps of marketing?", "Promotion", "Paperwork", "Parking"],
             ["A target market is the group of customers a business most wants to reach.",
              "What is a target market?", "The customers a business most wants to reach",
              "A store that sells targets", "The yearly sales goal"],
             ["A brand is the name, logo, and feeling that set a company's products apart from others.",
              "What do we call the name, logo, and feeling that set a company apart?", "Its brand", "Its invoice", "Its warehouse"]]},
     ]},
    {"id": "nursing", "name": "Nursing", "degree": "Bachelor of Science in Nursing", "professor": "Professor Okafor",
     "courses": [
         {"name": "Anatomy 101: Human Anatomy", "lessons": [
             ["The heart has four chambers: two atria on top and two ventricles below.",
              "How many chambers does the human heart have?", "Four", "Two", "Six"],
             ["An adult human skeleton has 206 bones.",
              "How many bones are in an adult human skeleton?", "206", "106", "306"],
             ["The lungs bring oxygen into the blood and take carbon dioxide out.",
              "Which gas do the lungs bring into the blood?", "Oxygen", "Carbon dioxide", "Helium"]]},
         {"name": "Nursing 120: Vital Signs", "lessons": [
             ["A normal resting heart rate for an adult is 60 to 100 beats per minute.",
              "What is a normal resting heart rate for an adult?", "60 to 100 beats per minute",
              "20 to 40 beats per minute", "150 to 200 beats per minute"],
             ["Normal body temperature is about 98.6 degrees Fahrenheit, which is 37 degrees Celsius.",
              "Normal body temperature in Celsius is about...", "37 degrees", "27 degrees", "47 degrees"],
             ["Blood pressure is written as two numbers, systolic over diastolic, such as 120 over 80.",
              "In a blood pressure of 120 over 80, what is the top number called?", "Systolic pressure",
              "Diastolic pressure", "The pulse"]]},
         {"name": "Nursing 210: Patient Safety and Care", "lessons": [
             ["Washing your hands is the most important way to stop infections from spreading.",
              "What is the most important way to stop infections from spreading?", "Washing your hands",
              "Wearing a hat", "Drinking coffee"],
             ["Before giving medicine, nurses check the rights: the right patient, drug, dose, route, and time.",
              "Before giving medicine, a nurse checks the right patient, drug, dose, route, and...", "Time", "Color", "Price"],
             ["Adult CPR uses hard, fast chest compressions at 100 to 120 a minute.",
              "How fast should adult CPR chest compressions be?", "100 to 120 a minute",
              "10 to 20 a minute", "200 to 250 a minute"]]},
     ]},
    {"id": "computers", "name": "Computer Science", "degree": "Bachelor of Science in Computer Science",
     "professor": "Professor Alvarez",
     "courses": [
         {"name": "CS 101: Introduction to Programming", "lessons": [
             ["A variable is a named place in a program that stores a value.",
              "In programming, what is a variable?", "A named place that stores a value",
              "A broken program", "A computer screen"],
             ["A loop repeats a set of instructions until a condition is met.",
              "What does a loop do?", "Repeats instructions", "Deletes files", "Turns off the computer"],
             ["A bug is a mistake in a program. Finding and fixing bugs is called debugging.",
              "What is finding and fixing mistakes in a program called?", "Debugging", "Compiling", "Downloading"]]},
         {"name": "CS 150: Computer Systems", "lessons": [
             ["Computers store everything in binary, using only ones and zeros.",
              "Which digits does binary use?", "Ones and zeros", "One through nine", "Only the letters A to F"],
             ["Eight bits make one byte.", "How many bits are in one byte?", "8", "4", "16"],
             ["The CPU, the central processing unit, runs the instructions of a program.",
              "Which part of a computer runs a program's instructions?", "The CPU", "The monitor", "The keyboard"]]},
         {"name": "CS 230: Accessibility and the Web", "lessons": [
             ["A screen reader speaks or shows in braille what is on the screen, for people who are blind or have low vision.",
              "What does a screen reader do?", "Speaks or brailles what is on the screen",
              "Cleans the screen", "Only makes the screen brighter"],
             ["Pictures on a web page need alt text, a short description that a screen reader reads aloud.",
              "What lets a screen reader describe a picture?", "Alt text", "A bigger picture", "A faster internet connection"],
             ["Every button and control should work with the keyboard alone, not only with a mouse.",
              "Accessible controls should work with...", "The keyboard alone", "Only a mouse", "Only a touch screen"]]},
     ]},
    {"id": "education", "name": "Education", "degree": "Bachelor of Arts in Education", "professor": "Professor Whitfield",
     "courses": [
         {"name": "EDU 101: Foundations of Teaching", "lessons": [
             ["A lesson plan sets out the goals, activities, and checks for understanding in one class.",
              "What sets out the goals and activities for one class?", "A lesson plan", "A report card", "A hall pass"],
             ["Formative assessment checks learning during a unit. Summative assessment, like a final exam, checks it at the end.",
              "A final exam at the end of a unit is which kind of assessment?", "Summative", "Formative", "Optional"],
             ["Braille is a reading and writing system of raised dots, invented by Louis Braille in the 1820s.",
              "Who invented the braille reading system?", "Louis Braille", "Thomas Edison", "Noah Webster"]]},
         {"name": "EDU 140: Child Development", "lessons": [
             ["Jean Piaget described four stages of how children's thinking grows.",
              "Who described four stages of children's thinking?", "Jean Piaget", "Isaac Newton", "Charles Dickens"],
             ["Most children say their first words at about 12 months old.",
              "Most children say their first words at about...", "12 months", "3 months", "5 years"],
             ["Play helps children learn language, solve problems, and get along with others.",
              "What does play help children learn?", "Language and problem solving", "Nothing useful", "Only how to sleep"]]},
         {"name": "EDU 250: Inclusive Classrooms", "lessons": [
             ["In the United States, the IDEA law gives students with disabilities the right to a free, appropriate public education.",
              "Which United States law protects the education of students with disabilities?", "IDEA",
              "The Highway Act", "The Farm Bill"],
             ["An IEP, or Individualized Education Program, is a written plan for a student who gets special education.",
              "What does IEP stand for?", "Individualized Education Program", "International Exam Paper",
              "Indoor Exercise Period"],
             ["Universal Design for Learning means giving students more than one way to learn, take part, and show what they know.",
              "Universal Design for Learning gives students...", "More than one way to learn and show what they know",
              "One test for everyone", "No homework at all"]]},
     ]},
    {"id": "justice", "name": "Criminal Justice", "degree": "Bachelor of Science in Criminal Justice",
     "professor": "Professor Reyes",
     "courses": [
         {"name": "CJ 101: Introduction to Criminal Justice", "lessons": [
             ["The criminal justice system has three main parts: police, courts, and corrections.",
              "Which one is a main part of the criminal justice system?", "The courts", "The banks", "The hospitals"],
             ["In the United States, a person accused of a crime is presumed innocent until proven guilty.",
              "In the United States, an accused person is presumed...", "Innocent until proven guilty",
              "Guilty until proven innocent", "Neither innocent nor guilty"],
             ["A felony is a serious crime. A misdemeanor is a less serious one.",
              "What is a less serious crime called?", "A misdemeanor", "A felony", "A verdict"]]},
         {"name": "CJ 150: Constitutional Law", "lessons": [
             ["The Fourth Amendment protects people from unreasonable searches and seizures.",
              "Which amendment protects against unreasonable searches?", "The Fourth Amendment",
              "The First Amendment", "The Tenth Amendment"],
             ["The Fifth Amendment gives you the right not to be a witness against yourself, often called taking the Fifth.",
              "What does taking the Fifth mean?", "Not being a witness against yourself",
              "Asking for five lawyers", "Paying a five dollar fine"],
             ["Miranda rights, from a 1966 Supreme Court case, tell a suspect they have the right to remain silent and to a lawyer.",
              "Miranda rights include the right to...", "Remain silent", "Choose the judge", "Skip the trial"]]},
         {"name": "CJ 230: Courts and Trials", "lessons": [
             ["In a criminal trial, guilt must be proven beyond a reasonable doubt.",
              "In a criminal trial, guilt must be proven...", "Beyond a reasonable doubt",
              "By a coin toss", "By the police alone"],
             ["A jury in a criminal trial usually has 12 members.",
              "How many members does a criminal trial jury usually have?", "12", "3", "50"],
             ["A verdict is the jury's decision. A sentence is the punishment the judge gives.",
              "What is the jury's decision called?", "The verdict", "The sentence", "The warrant"]]},
     ]},
]


def new_archery():
    return {"passed": 0, "arrows": 0, "bullseyes": 0, "best": 0, "ends": 0, "end": None}


def new_college():
    return {"major": "", "course": 0, "lesson": 0, "paid": False, "exam": None,
            "credits": 0, "degrees": [], "grades": []}


# 2.11.0: more majors with matching jobs, starter jobs beyond trucking, and more farm animals.
life_world.merge_into_game(sys.modules[__name__])
# 2.12.0: seven more majors and jobs at schools, the hospital, doctor's offices, stores, restaurants, travel and more.
city_life.merge_into_game(sys.modules[__name__])
# 2.14.0: liquor store, spa, more stock in every store, marina jobs.
fun_world.merge_into_game(sys.modules[__name__])
# 2.17.0: no more deliveries or CDL trucking; everyday cars, IT jobs, the YEAH! Store and more stock.
daily_life.merge_into_game(sys.modules[__name__], city_life)
world_more.extend_vehicles(TRUCKS)
# 2.24.0: a Cadillac, a Dodge Viper, a 1967 Impala and a Nova for everyone (always last, so saves keep their numbers).
rides_food.extend_vehicles(TRUCKS)
# 2.25.0: 8 electric vehicles (always after the free cars, so saves keep their numbers).
market.extend_vehicles(TRUCKS)
# 2.33.1: a black 1977 Pontiac Trans Am for everyone (at the very end, so saves keep their numbers).
rides_food.extend_late(TRUCKS)
# 2.29.0: Aqua Sona and Sona Cleaning Services, cleaning jobs with their own tab.
cleaning_jobs.merge_into_game(sys.modules[__name__], city_life)
# 2.29.1: jobs at the Vape Shop and the coffee shops.
shop_jobs.merge_into_game(sys.modules[__name__], city_life)
mall_world.install(city_life, home_life)
home_life.install(city_life)


def archery_wind(rng=random):
    """-1: the wind pushes arrows left, 0: calm, 1: it pushes them right."""
    return rng.choice([-1, 0, 0, 1])


def wind_text(drift):
    if drift > 0:
        return "A breeze from the left is pushing arrows to the right. Aim a little left."
    if drift < 0:
        return "A breeze from the right is pushing arrows to the left. Aim a little right."
    return "The air is calm. Aim at the center."


def archery_skill(a):
    return a.get("passed", 0) + min(3, a.get("arrows", 0) // 60)


def shot_ring(skill, aim, drift, distance, rng=random):
    """Score one arrow from 0 (miss) to 10 (bullseye). Returns (ring, offset)."""
    off = aim + drift
    wobble = rng.randint(0, max(0, 4 + distance // 25 - skill))
    return max(0, 10 - 3 * abs(off) - wobble), off


def ring_text(ring):
    if ring >= 10:
        return "Bullseye! Inner gold, 10 points"
    if ring == 0:
        return "Miss! The arrow landed in the grass behind the target, 0 points"
    colour = {9: "gold", 8: "red", 7: "red", 6: "blue", 5: "blue", 4: "black", 3: "black"}.get(ring, "white")
    return f"{colour} ring, {ring} point{'s' if ring != 1 else ''}"


def archery_class_status(a, i):
    if i < a.get("passed", 0):
        return "passed"
    return "next" if i == a.get("passed", 0) else "locked"


def archery_distance(a):
    passed = min(a.get("passed", 0), len(ARCHERY_CLASSES))
    return ARCHERY_CLASSES[passed - 1]["distance"] if passed else 10


def archery_begin(d, idx=None, rng=random):
    """Start a class (idx) or a practice end (idx None). Returns (ok, message)."""
    a = d["archery"]
    if a.get("end"):
        return False, "Finish the end you are shooting first, or press Stop this end."
    if idx is None:
        price, dist, name = ARCHERY_PRACTICE_FEE, archery_distance(a), "Practice end"
        intro = f"Practice end at {dist} meters. "
    else:
        c = ARCHERY_CLASSES[idx]
        if archery_class_status(a, idx) == "locked":
            return False, f"Pass {ARCHERY_CLASSES[idx - 1]['name']} first."
        price, dist, name = c["price"], c["distance"], c["name"]
        intro = (f"{c['name']} with {c['coach']}, {dist} meters. {c['coach']} says: {c['tip']} "
                 f"Score {c['pass']} or more out of {ARCHERY_ARROWS * 10} to pass. ")
    if price > d["money"]:
        return False, f"{name} costs {money(price)}. You have {money(d['money'])}."
    d["money"] = round(d["money"] - price, 2)
    a["end"] = {"cls": idx, "distance": dist, "scores": [], "drift": archery_wind(rng)}
    return True, (f"You paid {money(price)}. {intro}Arrow 1 of {ARCHERY_ARROWS}. {wind_text(a['end']['drift'])} "
                  "Shoot aiming left, at the center, or aiming right.")


def archery_shoot(d, aim, rng=random):
    """Shoot one arrow. aim is -1 left, 0 center, 1 right. Returns a result dict with 'msg'."""
    a = d["archery"]
    end = a.get("end")
    if not end:
        return {"ok": False, "msg": "Take a class or start a practice end first."}
    ring, off = shot_ring(archery_skill(a), aim, end["drift"], end["distance"], rng)
    end["scores"].append(ring)
    a["arrows"] = a.get("arrows", 0) + 1
    if ring == 10:
        a["bullseyes"] = a.get("bullseyes", 0) + 1
    side = "" if ring in (0, 10) or off == 0 else (" to the right of center." if off > 0 else " to the left of center.")
    n, total = len(end["scores"]), sum(end["scores"])
    msg = f"Arrow {n}: {ring_text(ring)}{side or '.'} Total {total}."
    res = {"ok": True, "ring": ring, "off": off, "n": n, "total": total, "finished": False,
           "passed_class": False, "failed_class": False}
    if n < ARCHERY_ARROWS:
        end["drift"] = archery_wind(rng)
        res["msg"] = f"{msg} Arrow {n + 1}. {wind_text(end['drift'])}"
        return res
    res["finished"] = True
    a["ends"] = a.get("ends", 0) + 1
    a["best"] = max(a.get("best", 0), total)
    a["end"] = None
    idx = end["cls"]
    if idx is None:
        res["msg"] = f"{msg} End finished: {total} out of {ARCHERY_ARROWS * 10}. Your best end is {a['best']}."
        return res
    c = ARCHERY_CLASSES[idx]
    if total >= c["pass"]:
        first = idx == a.get("passed", 0)
        if first:
            a["passed"] = idx + 1
        res["passed_class"] = first
        nxt = (f" Next up: {ARCHERY_CLASSES[idx + 1]['name']}." if idx + 1 < len(ARCHERY_CLASSES)
               else " You are now a Master Archer!")
        res["msg"] = (f"{msg} You scored {total} and passed {c['name']}! {c['coach']} hands you your certificate."
                      + (nxt if first else ""))
    else:
        res["failed_class"] = True
        res["msg"] = (f"{msg} You scored {total}, and you need {c['pass']} to pass. "
                      f"{c['coach']} says: good effort, listen to the wind and try again.")
    return res


def find_major(mid):
    return next((m for m in COLLEGE_MAJORS if m["id"] == mid), None)


def degree_pay(d, pay):
    """Every college degree adds 20 percent to the pay of a job shift."""
    return int(round(pay * (1 + DEGREE_PAY_BONUS * len(d.get("college", {}).get("degrees", [])))))


def find_role(role_id):
    return next((r for r in EMPLOYMENT_ROLES if r["id"] == role_id), None)


def degree_jobs_for(degree):
    return [r for r in EMPLOYMENT_ROLES if r.get("degree") == degree]


def major_for_degree(degree):
    return next((m for m in COLLEGE_MAJORS if m["degree"] == degree), None)


def has_degree_for_role(d, role):
    req = role.get("degree")
    if not req:
        return True
    return req in d.get("college", {}).get("degrees", [])


def hire_career_role(d, role):
    """Apply for an employment role, checking any required college degree."""
    if not has_degree_for_role(d, role):
        major = major_for_degree(role["degree"])
        mname = major["name"] if major else role["degree"]
        return False, (
            f"You need a {role['degree']} to get hired as a {role['title']}. "
            f"Go to Classes and study {mname} at Open World College to earn it."
        )
    emp = d["employment"]
    emp["hired"] = True
    emp["role_id"] = role["id"]
    emp["role_title"] = role["title"]
    emp["employer"] = role["employer"]
    emp["pay"] = role["pay"]
    eff = degree_pay(d, role["pay"])
    return True, (
        f"You're hired as a {role['title']} at {role['employer']} paying {money(eff)} per shift! "
        "You can now work shifts and verify employment for a bank account."
    )


def complete_career_shift(d):
    """Work one career shift and deposit or pay out wages. Returns a result dict."""
    emp = d["employment"]
    if not emp.get("hired"):
        return {"ok": False, "msg": "You are not hired yet! Choose a job opening and press Apply & Get Hired first."}
    pay = degree_pay(d, int(emp.get("pay", 180)))
    emp["shifts"] = int(emp.get("shifts", 0)) + 1
    d["stats"]["earned"] += pay
    bank = d["bank"]
    if bank.get("opened") and bank.get("direct_deposit", True):
        bank["checking"] += pay
        bank["history"].insert(0, f"Payroll deposit ({emp['employer']}): +{money(pay)}")
        bank["history"] = bank["history"][:15]
        deposit = True
        where = f"deposited directly into Bank Checking ({money(bank['checking'])})"
    else:
        d["money"] += pay
        deposit = False
        where = f"paid in cash ({money(d['money'])} cash on hand)"
    role = find_role(emp.get("role_id"))
    tasks = role.get("tasks") if role else None
    task = tasks[(emp["shifts"] - 1) % len(tasks)] if tasks else ""
    role_sound = role.get("sound") if role else None
    if task:
        msg = f"Completed shift as {emp['role_title']}! {task} Earned {money(pay)}, {where}."
    else:
        msg = f"Completed shift as {emp['role_title']}! {money(pay)} {where}."
    if isinstance(d.get("life"), dict):
        life_world.use_energy(d["life"], 15)
        if d["life"]["energy"] < 20:
            msg += (f" You are worn out. {life_world.energy_meter(d['life']['energy'])} "
                    "Take a nap on the Daily Journal tab (Alt+Q).")
    return {"ok": True, "pay": pay, "deposit": deposit, "task": task, "sound": role_sound, "msg": msg}


def college_status(d):
    c = d["college"]
    m = find_major(c.get("major"))
    if not m:
        return "You are not enrolled yet. Choose a major and press Enroll."
    if c["course"] >= len(m["courses"]):
        return f"You graduated in {m['name']}. Choose another major to study more."
    course = m["courses"][c["course"]]
    where = f"Major: {m['name']}. Course {c['course'] + 1} of {len(m['courses'])}: {course['name']}. "
    if not c.get("paid"):
        return where + f"Pay {money(COLLEGE_TUITION)} tuition to start it."
    if c.get("exam"):
        return where + f"Final exam, question {c['exam']['q'] + 1} of {len(course['lessons'])}."
    n = len(course["lessons"])
    if c["lesson"] < n:
        return where + f"{c['lesson']} of {n} lectures attended."
    return where + "All lectures done. Take the final exam."


def college_enroll(d, mid):
    c = d["college"]
    m = find_major(mid)
    if not m:
        return False, "Choose a major first."
    if m["degree"] in c["degrees"]:
        return False, f"You already have a {m['degree']}. Choose a different major."
    if c.get("paid") and c.get("major") and c["major"] != mid:
        return False, "Finish the course you paid for before you change your major."
    if c.get("major") == mid:
        return False, f"You are already studying {m['name']}. {college_status(d)}"
    c.update({"major": mid, "course": 0, "lesson": 0, "paid": False, "exam": None})
    return True, (f"Welcome to Open World College! You enrolled in {m['name']}. {m['professor']} is your professor. "
                  f"There are {len(m['courses'])} courses. Each costs {money(COLLEGE_TUITION)} tuition and has 3 lectures "
                  "and a final exam. Press Pay tuition to start the first course.")


def college_pay(d):
    c = d["college"]
    m = find_major(c.get("major"))
    if not m:
        return False, "Enroll in a major first."
    if c["course"] >= len(m["courses"]):
        return False, "You already graduated in this major. Choose another one."
    if c.get("paid"):
        return False, f"Your tuition is already paid. {college_status(d)}"
    if COLLEGE_TUITION > d["money"]:
        return False, f"Tuition costs {money(COLLEGE_TUITION)}. You have {money(d['money'])}."
    d["money"] = round(d["money"] - COLLEGE_TUITION, 2)
    c.update({"paid": True, "lesson": 0, "exam": None})
    return True, (f"You paid {money(COLLEGE_TUITION)} tuition for {m['courses'][c['course']]['name']}. "
                  "Press Attend lecture for lecture 1 of 3.")


def college_lecture(d):
    c = d["college"]
    m = find_major(c.get("major"))
    if not m or c["course"] >= len(m["courses"]) or not c.get("paid"):
        return False, college_status(d) if m else "Enroll in a major first."
    course = m["courses"][c["course"]]
    n = len(course["lessons"])
    if c["lesson"] >= n:
        return False, "You have been to every lecture. Take the final exam, or press Review notes."
    fact = course["lessons"][c["lesson"]][0]
    c["lesson"] += 1
    end = (" That was the last lecture. Take the final exam when you are ready." if c["lesson"] == n
           else " Press Attend lecture for the next one.")
    return True, f"Lecture {c['lesson']} of {n}, {course['name']}. {m['professor']} says: {fact}{end}"


def college_notes(d):
    c = d["college"]
    m = find_major(c.get("major"))
    if not m or c["course"] >= len(m["courses"]) or not c.get("lesson"):
        return "You have no notes yet. Attend a lecture first."
    course = m["courses"][c["course"]]
    return "Your notes: " + " ".join(l[0] for l in course["lessons"][:c["lesson"]])


def exam_question(d):
    """Return (question, answers in the order shown) for the current exam question, or None."""
    c = d["college"]
    ex = c.get("exam")
    m = find_major(c.get("major"))
    if not ex or not m:
        return None
    lesson = m["courses"][c["course"]]["lessons"][ex["q"]]
    return lesson[1], [lesson[2 + i] for i in ex["order"][ex["q"]]]


def college_start_exam(d, rng=random):
    c = d["college"]
    m = find_major(c.get("major"))
    if not m or c["course"] >= len(m["courses"]) or not c.get("paid"):
        return False, college_status(d) if m else "Enroll in a major first."
    course = m["courses"][c["course"]]
    if c["lesson"] < len(course["lessons"]):
        return False, f"Attend all {len(course['lessons'])} lectures first. You have been to {c['lesson']}."
    if c.get("exam"):
        q, answers = exam_question(d)
        return False, f"Your exam has started. {q} " + " ".join(f"{i + 1}: {a}." for i, a in enumerate(answers))
    c["exam"] = {"q": 0, "right": 0, "order": [rng.sample(range(3), 3) for _ in course["lessons"]]}
    q, answers = exam_question(d)
    return True, (f"Final exam for {course['name']}. {len(course['lessons'])} questions, get {COLLEGE_PASS} right to pass. "
                  f"Question 1: {q} " + " ".join(f"{i + 1}: {a}." for i, a in enumerate(answers)))


def college_answer(d, pos):
    """Answer the current exam question with the answer shown at position pos."""
    c = d["college"]
    ex = c.get("exam")
    if not ex:
        return {"ok": False, "msg": "There is no exam right now. Attend the lectures, then take the final exam."}
    m = find_major(c["major"])
    course = m["courses"][c["course"]]
    lesson = course["lessons"][ex["q"]]
    correct = ex["order"][ex["q"]][pos] == 0
    if correct:
        ex["right"] += 1
    msg = "Correct!" if correct else f"Not quite. The answer is: {lesson[2]}."
    res = {"ok": True, "correct": correct, "finished": False, "passed": False, "graduated": False}
    ex["q"] += 1
    n = len(course["lessons"])
    if ex["q"] < n:
        q, answers = exam_question(d)
        res["msg"] = f"{msg} Question {ex['q'] + 1}: {q} " + " ".join(f"{i + 1}: {a}." for i, a in enumerate(answers))
        return res
    right = ex["right"]
    c["exam"] = None
    res["finished"] = True
    if right < COLLEGE_PASS:
        res["msg"] = (f"{msg} You got {right} of {n}. You need {COLLEGE_PASS} to pass. "
                      "Press Review notes, then take the exam again. There is no extra tuition.")
        return res
    grade = "A" if right == n else "B"
    c["grades"].append(f"{course['name']}: {grade}")
    c["credits"] += COLLEGE_CREDITS
    c["course"] += 1
    c["paid"] = False
    c["lesson"] = 0
    res["passed"] = True
    res["msg"] = (f"{msg} You got {right} of {n} and passed {course['name']} with an {grade}! "
                  f"You earned {COLLEGE_CREDITS} credits, {c['credits']} in total.")
    if c["course"] >= len(m["courses"]):
        c["degrees"].append(m["degree"])
        res["graduated"] = True
        unlocked = ", ".join(r["title"] for r in degree_jobs_for(m["degree"]))
        jobs_note = f" New jobs unlocked on the Jobs board: {unlocked}." if unlocked else ""
        res["msg"] += (f" Congratulations, graduate! You earned your {m['degree']}.{jobs_note} Every job shift also pays "
                       f"{int(DEGREE_PAY_BONUS * 100 * len(c['degrees']))} percent more.")
    else:
        res["msg"] += f" Next course: {m['courses'][c['course']]['name']}. Pay tuition to start it."
    return res


# --------------------------------------------------------------------------
# A trip: the road, traffic and the truck's motion
# --------------------------------------------------------------------------
class Car:
    COLOURS = [(0.9, 0.9, 0.9), (0.2, 0.2, 0.25), (0.75, 0.1, 0.1), (0.1, 0.3, 0.7),
               (0.95, 0.8, 0.2), (0.3, 0.6, 0.3), (0.6, 0.6, 0.65)]

    def __init__(self, lane, pos, speed, kind):
        self.lane = lane
        self.pos = pos          # metres along the road (front bumper)
        self.want = speed       # preferred speed km/h
        self.speed = speed
        self.kind = kind        # car, van, lorry
        self.length = {"car": 4.5, "van": 6.0, "lorry": 12.0}[kind]
        self.colour = random.choice(self.COLOURS)
        self.seen_ahead = False
        self.passed = False


class Trip:
    TRUCK_LEN = 16.0

    def __init__(self, job, truck_stats, settings, fuel):
        self.job = job
        self.length = job["km"] * 1000.0
        self.stats = truck_stats
        self.settings = settings
        self.weight = job["weight"]
        self.pos = 0.0
        self.speed = 0.0
        self.target = 0.0
        self.lane = 2
        self.lane_anim = 2.0
        self.fuel = fuel
        self.elapsed = 0.0
        self.damage_truck = 0.0
        self.damage_cargo = 0.0
        self.fines = 0
        self.fuel_cost = 0
        self.crashes = 0
        self.cars = []
        self.rain = random.random() < 0.25
        self.night = random.random() < 0.3
        self.done = False
        self.result = None
        self.crash_cool = 0.0
        self.refuelling = 0.0
        self.horn_cool = 0.0
        self.outside = False
        self.walk_x = -1
        self.walk_y = 0
        self.passed_count = 0
        # 2.23.0: every drive drives itself from where you are to where you are going.
        self.auto_fuelled = set()
        self.build_road()

    # ---- the road --------------------------------------------------------
    def build_road(self):
        L = self.length
        self.zones = []     # (start, end, limit, label)
        self.roadworks = []  # (start, end) left lane closed
        self.cameras = []   # positions
        self.stations = []  # positions of fuel stations
        self.lights = []    # traffic stop lights
        school = self.job.get("school")
        if school:
            sid = school["id"]
            self.rain = False
            self.night = False
            if sid == "l1":
                self.zones = [(0, 450, 50, "school yard"), (450, L - 400, 70, "practice track"),
                              (L - 400, L + 2000, 50, "school yard")]
            elif sid == "l2":
                self.zones = [(0, 500, 50, "town"), (500, L - 500, 80, "highway"),
                              (L - 500, L + 2000, 50, "school yard")]
            elif sid == "l3":
                self.zones = [(0, 500, 50, "town"), (500, L - 600, 80, "highway"),
                              (L - 600, L + 2000, 50, "school yard")]
                self.roadworks = [(1100, 1550)]
                self.cameras = [850, L - 350]
                self.stations = [1950]
                self.lights = [self._make_light(420, "red"), self._make_light(L - 450)]
            else:
                self.zones = [(0, 600, 50, "town"), (600, 2100, 90, "highway"),
                              (2100, 2700, 60, "village"), (2700, L - 600, 90, "highway"),
                              (L - 600, L + 2000, 50, "school yard")]
                self.roadworks = [(1300, 1750)]
                self.cameras = [950, 2400, L - 350]
                self.stations = [3000]
                self.lights = [self._make_light(480, "red"), self._make_light(2320), self._make_light(L - 450)]
            self.announced = set()
            self.passed_cameras = set()
            return
        cursor = 0.0
        # leave town
        self.zones.append((0, 700, 50, "town"))
        self.lights.append(self._make_light(480))
        cursor = 700
        while cursor < L - 1200:
            seg = random.uniform(1200, 2600)
            end = min(cursor + seg, L - 900)
            self.zones.append((cursor, end, 90, "highway"))
            if random.random() < 0.45 and end - cursor > 1500:
                rs = cursor + random.uniform(500, end - cursor - 900)
                self.roadworks.append((rs, rs + random.uniform(350, 600)))
            if random.random() < 0.5:
                self.cameras.append(cursor + random.uniform(300, end - cursor - 100))
            cursor = end
            if cursor < L - 1800 and random.random() < 0.35:
                self.zones.append((cursor, cursor + 600, 60, "village"))
                self.lights.append(self._make_light(cursor + 220))
                self.cameras.append(cursor + 420)
                cursor += 600
        self.zones.append((cursor, L + 2000, 50, "town"))
        self.lights.append(self._make_light(max(cursor + 120, L - 420)))
        self.cameras.append(cursor + 250)
        # fuel stations every few km
        p = random.uniform(1500, 2500)
        while p < L - 1000:
            self.stations.append(p)
            p += random.uniform(3000, 4500)
        if not self.stations and L > 2500:
            self.stations.append(L / 2)
        self.cameras.sort()
        self.announced = set()
        self.passed_cameras = set()

    @staticmethod
    def _make_light(pos, state=None):
        st = state or random.choice(["red", "green"])
        return {"pos": pos, "state": st, "timer": random.uniform(8.0, 13.0),
                "stopped_for": 0.0, "warned": False, "done": False}

    def limit_at(self, pos):
        limit = 90
        for s, e, lim, _ in self.zones:
            if s <= pos < e:
                limit = lim
        for s, e in self.roadworks:
            if s <= pos < e:
                limit = min(limit, 60)
        return limit

    def zone_label(self, pos):
        for s, e, _lim, lab in self.zones:
            if s <= pos < e:
                return lab
        return "highway"

    def lane_closed(self, lane, pos):
        return lane == 0 and any(s - 10 <= pos <= e for s, e in self.roadworks)

    def upcoming(self):
        """Things ahead: list of (distance, kind, text) sorted by distance."""
        out = []
        p = self.pos
        for s, _e, lim, lab in self.zones:
            if s > p:
                out.append((s - p, "zone", f"Speed limit {lim}, entering {lab}"))
        for s, e in self.roadworks:
            if s > p:
                out.append((s - p, "works", "Roadworks, left lane closed, speed limit 60"))
            elif s <= p < e:
                out.append((0, "worksend", f"Roadworks end in {e - p:.0f} metres"))
        for c in self.cameras:
            if c > p:
                out.append((c - p, "camera", "Speed camera"))
        for lt in self.lights:
            if not lt["done"] and lt["pos"] > p:
                out.append((lt["pos"] - p, "light", f"Traffic light, {lt['state']}"))
        for st in self.stations:
            if st > p - 30:
                out.append((max(0, st - p), "fuel", "Fuel station on the right"))
        out.append((self.length - p, "depot", f"{'Arrival' if self.job.get('commute') else 'Finish'} at {self.job['to']}"))
        out.sort(key=lambda t: t[0])
        return out

    # ---- traffic ---------------------------------------------------------
    def spawn_traffic(self):
        school = self.job.get("school")
        if school and school["id"] == "l1":
            return
        density = (4, 7, 11)[self.settings.get("traffic", 2) - 1]
        ahead = [c for c in self.cars if c.pos > self.pos + 60]
        if len(ahead) < density and random.random() < 0.08:
            lane = random.randrange(LANES)
            pos = self.pos + random.uniform(300, 520)
            if self.lane_closed(lane, pos) or pos > self.length - 150:
                return
            if any(c.lane == lane and abs(c.pos - pos) < 40 for c in self.cars):
                return
            kind = random.choices(["car", "van", "lorry"], [6, 2, 2])[0]
            base = {0: 95, 1: 82, 2: 70}[lane] + random.uniform(-10, 8)
            if kind == "lorry":
                base = min(base, 78)
            lim = self.limit_at(pos)
            self.cars.append(Car(lane, pos, base, kind))
            self.cars[-1].speed = min(base, lim + 5)

    def car_ahead(self, lane, pos, exclude=None):
        best = None
        for c in self.cars:
            if c is exclude or c.lane != lane:
                continue
            if c.pos - c.length > pos and (best is None or c.pos < best.pos):
                best = c
        return best

    def beside(self, lane):
        if lane < 0 or lane >= LANES:
            return None
        for c in self.cars:
            if c.lane == lane and (self.pos - self.TRUCK_LEN - 3) < c.pos < (self.pos + c.length + 3):
                return c
        return None

    def gap_ahead(self):
        c = self.car_ahead(self.lane, self.pos)
        if c is None:
            return None, None
        return c.pos - c.length - self.pos, c

    def move_traffic(self, dt):
        for c in self.cars:
            lim = self.limit_at(c.pos)
            want = min(c.want, lim + 6)
            if self.lane_closed(c.lane, c.pos + 80):
                c.lane = 1
            front = self.car_ahead(c.lane, c.pos, exclude=c)
            gap = None
            if front is not None:
                gap = front.pos - front.length - c.pos
            # the player's truck is an obstacle too
            if self.lane == c.lane and self.pos - self.TRUCK_LEN > c.pos:
                pg = self.pos - self.TRUCK_LEN - c.pos
                if gap is None or pg < gap:
                    gap, front = pg, None
                    lead_speed = self.speed
                else:
                    lead_speed = front.speed
            else:
                lead_speed = front.speed if front else want
            if gap is not None and gap < 45:
                want = min(want, lead_speed - (8 if gap < 15 else 0))
            for lt in self.lights:
                if lt["state"] in ("red", "yellow") and 0 < lt["pos"] - c.pos < 45:
                    want = 0
                    break
            if c.speed < want:
                c.speed = min(want, c.speed + 10 * dt)
            else:
                c.speed = max(max(want, 0), c.speed - 25 * dt)
            c.pos += c.speed / 3.6 * dt
        self.cars = [c for c in self.cars if self.pos - 200 < c.pos < self.pos + 700]

    # ---- the player's truck ---------------------------------------------
    def top_speed(self):
        return self.stats["top"]

    def change_lane(self, d):
        """Returns (ok, message)."""
        new = self.lane + d
        if new < 0 or new >= LANES:
            return False, "No more lanes that way."
        if self.speed < 3:
            return False, "Get moving before you change lanes."
        if self.lane_closed(new, self.pos) or self.lane_closed(new, self.pos + 40):
            return False, "That lane is closed for roadworks."
        c = self.beside(new)
        if c is not None:
            return False, f"Blocked. A {c.kind} is beside you in the {SIDE_NAMES[new]}."
        self.lane = new
        return True, f"Moved to the {SIDE_NAMES[new]}."

    def walk(self, dx, dy):
        """Move on foot around the parked truck. Returns (moved, pan, message)."""
        nx = max(-1, min(1, self.walk_x + dx))
        ny = max(-1, min(2, self.walk_y + dy))
        if nx == self.walk_x and ny == self.walk_y:
            return False, self.walk_x * 0.7, "Edge of the shoulder. Step back toward the truck."
        self.walk_x, self.walk_y = nx, ny
        pan = nx * 0.7
        spots = {
            (-1, -1): "Front left corner by the steer tire and headlight.",
            (0, -1): "In front of the hood and grille. Engine bay and radiator look solid.",
            (1, -1): "Front right corner by the passenger headlight.",
            (-1, 0): "Beside the driver cab door. Press O to climb back into the cab.",
            (0, 0): "Standing by the cab steps.",
            (1, 0): "Beside the passenger door and mirrors.",
            (-1, 1): "Left side beside the drive wheels and air lines.",
            (0, 1): "Under the fifth-wheel coupling between cab and trailer.",
            (1, 1): "Right side beside the diesel fuel tank. Press R at a fuel station to refuel.",
            (-1, 2): "Left rear corner beside the trailer tires.",
            (0, 2): "Behind the trailer doors and brake lights. Cargo seal is intact.",
            (1, 2): "Right rear corner of the trailer.",
        }
        return True, pan, spots.get((nx, ny), "Walking beside the truck.")

    def update(self, dt, events):
        """Advance the simulation. events is a list the window will announce."""
        if self.done:
            return
        self.elapsed += dt
        self.crash_cool = max(0.0, self.crash_cool - dt)
        self.horn_cool = max(0.0, self.horn_cool - dt)
        if self.outside:
            self.speed = 0.0
            self.target = 0.0
            self.throttle = 0.0
            self.autobraking = False
            self.move_traffic(dt)
            return
        if self.refuelling > 0:
            self.refuelling -= dt
            self.speed = 0
            if self.refuelling <= 0:
                events.append(("refuelled", None))
            self.move_traffic(dt)
            return

        self.autopilot(events)
        target = min(self.target, self.top_speed())
        if self.fuel <= 0:
            target = 0
        # brake assist: the car always keeps a safe gap to the vehicle ahead
        gap, front = self.gap_ahead()
        autobraking = False
        if front is not None:
            closing = self.speed - front.speed
            stop_dist = (self.speed / 3.6) ** 2 / (2 * 5.0) + 12
            if gap < 25 or (closing > 0 and gap < stop_dist):
                if target > front.speed - 3:
                    target = max(0, front.speed - 3)
                    autobraking = True
        accel = self.stats["accel"] * (1.0 - 0.45 * self.weight)
        brake = 18.0 * (0.7 if self.rain else 1.0)
        if autobraking or self.target == 0:
            brake *= 1.6
        if self.speed < target:
            self.speed = min(target, self.speed + accel * dt)
            throttle = 1.0
        else:
            self.speed = max(target, self.speed - brake * dt)
            throttle = 0.0
        self.throttle = throttle
        self.autobraking = autobraking

        dist = self.speed / 3.6 * dt
        self.pos += dist
        use = self.stats["lpk"] * (0.6 + 0.8 * self.weight) * (0.5 + 0.5 * throttle) * dist / 1000
        before = self.fuel
        self.fuel = max(0.0, self.fuel - use)
        tank = self.stats.get("tank", 100)
        if before >= tank * 0.15 > self.fuel:
            events.append(("lowfuel", "Low fuel! Under 15 percent. The car will stop at the next fuel station."))
        gear = int(self.speed // 22)
        if gear != getattr(self, "gear", 0):
            if gear > getattr(self, "gear", 0):
                events.append(("gear", None))
            self.gear = gear
        self.lane_anim += (self.lane - self.lane_anim) * min(1.0, dt * 6)

        self.move_traffic(dt)
        self.spawn_traffic()
        self.update_lights(dt, events)
        self.check_collisions(events)
        self.check_passing(events)
        self.check_road(events)

    def stop_dist(self, v, to=0.0):
        """Metres needed to slow from v to `to` km/h with normal braking."""
        b = 18.0 * (0.7 if self.rain else 1.0) / 3.6
        return max(0.0, ((v / 3.6) ** 2 - (to / 3.6) ** 2) / (2 * b))

    def autopilot(self, events):
        """2.23.0: the vehicle drives itself. It keeps to the right lane and the speed limit,
        stops at red lights, follows traffic, pulls in for fuel when it needs it, and parks
        at the destination. There is no manual driving any more."""
        p, v = self.pos, self.speed
        look = self.stop_dist(v) + 40
        target = min(self.limit_at(p + d) for d in range(0, int(look) + 10, 10))
        target = min(target, self.top_speed())
        if self.lane != 2 and v >= 3:
            self.change_lane(1)
        for lt in self.lights:
            if lt["done"] or lt["state"] == "green":
                continue
            d = lt["pos"] - p
            if d < -10:
                continue      # already across
            if lt["state"] == "yellow" and (d + 18) / max(v / 3.6, 0.1) < lt["timer"] - 0.4:
                continue      # 2.25.0: only go on yellow if it is clear of the crossing before red
            if d < self.stop_dist(v) + 45:
                target = 0
        tank = self.stats.get("tank", 100)
        need = max(0.0, self.length - p) / 1000 * self.stats["lpk"] * 1.5 + 2
        if self.fuel < tank * 0.6 or self.fuel < need:
            for st in self.stations:
                if st in self.auto_fuelled or not -40 <= st - p <= self.stop_dist(v, 35) + 160:
                    continue
                target = min(target, 35)
                ok, _msg = self.can_refuel()
                if ok:
                    self.auto_fuelled.add(st)
                    target = 0
                    events.append(("auto_refuel", None))
                break
        if self.length - p < self.stop_dist(v) + 45:
            target = 0
        self.target = target

    def update_lights(self, dt, events):
        p = self.pos
        for lt in self.lights:
            if lt["done"]:
                continue
            d = lt["pos"] - p
            near = -15 <= d <= 300
            waiting = -8 <= d <= 85 and self.speed < 2.5
            lt["timer"] -= dt
            if lt["state"] == "red" and waiting:
                lt["stopped_for"] += dt
                if lt["stopped_for"] >= 2.8:
                    lt["state"] = "green"
                    lt["timer"] = 12.0
                    lt["warned"] = False
                    events.append(("light_green", "The stop light turned green. Go ahead."))
                    continue
            if lt["timer"] <= 0:
                if lt["state"] == "green":
                    lt["state"] = "yellow"
                    lt["timer"] = 3.0
                    if near:
                        events.append(("light_warn", "Traffic light turns yellow!"))
                elif lt["state"] == "yellow":
                    lt["state"] = "red"
                    lt["timer"] = 11.0
                    lt["stopped_for"] = 0.0
                    lt["warned"] = False
                    if near:
                        events.append(("light_warn", "Traffic light is red. Stop before the line."))
                elif not waiting:
                    lt["state"] = "green"
                    lt["timer"] = 12.0
                    lt["warned"] = False
                    if near:
                        events.append(("light_green", "The stop light turned green. Go ahead."))
            if lt["state"] == "red" and 10 <= d <= 95 and self.speed > 14 and not lt["warned"]:
                lt["warned"] = True
                events.append(("light_warn", "Red stop light ahead. Slowing to a stop."))
            if d < -12:
                lt["done"] = True
                if lt["state"] == "red":
                    self.fines += 150
                    events.append(("light_fine", "Red light violation! $150 fine."))

    def pass_ahead_lane(self):
        """Return (lane_delta, ok, message) to move into an adjacent passing lane."""
        if self.speed < 5:
            return 0, False, "Get moving before trying to pass."
        gap, front = self.gap_ahead()
        if front is None or gap > 120:
            return 0, False, "No slower vehicle ahead right now to pass."
        for d in (-1, 1):
            nl = self.lane + d
            if 0 <= nl < LANES and not self.lane_closed(nl, self.pos) and not self.lane_closed(nl, self.pos + 40):
                if self.beside(nl) is None:
                    self.lane = nl
                    self.target = min(self.top_speed(), max(self.target, front.speed + 15))
                    return d, True, f"Moving to {SIDE_NAMES[nl]} to pass the {front.kind}."
        return 0, False, "Passing lane is blocked right now. Slow down or wait."

    def check_passing(self, events):
        for c in self.cars:
            if c.pos > self.pos - 4:
                c.seen_ahead = True
            elif c.seen_ahead and not c.passed and c.lane != self.lane and self.pos - self.TRUCK_LEN > c.pos and self.speed > c.speed + 3:
                c.passed = True
                self.passed_count += 1
                pan = 0.65 if c.lane > self.lane else -0.65
                lim = self.limit_at(self.pos)
                if self.speed > lim + 18:
                    events.append(("pass_reckless", (pan, f"Reckless high-speed pass on the {c.kind}! Police spotted you.")))
                else:
                    events.append(("passed", (pan, f"Passed the {c.kind}. Total passed {self.passed_count}.")))

    def check_collisions(self, events):
        if self.crash_cool > 0:
            return
        hit = None
        for c in self.cars:
            if c.lane != self.lane:
                continue
            if c.pos - c.length <= self.pos and c.pos >= self.pos - self.TRUCK_LEN:
                hit = c
                break
        cone = self.lane_closed(self.lane, self.pos) and self.lane == 0
        if hit is None and not cone:
            return
        impact = max(10.0, self.speed - (hit.speed if hit else 0))
        self.damage_truck = min(100, self.damage_truck + impact * 0.35)
        mult = 2.0 if self.job["fragile"] else 1.0
        self.damage_cargo = min(100, self.damage_cargo + impact * 0.3 * mult)
        self.crashes += 1
        self.crash_cool = 2.0
        if hit:
            # push the other car forward and slow everyone down
            hit.pos = self.pos + hit.length + 6
            hit.speed = max(hit.speed, self.speed * 0.6 + 10)
            what = f"Crash! You hit a {hit.kind}."
        else:
            self.lane = 1
            what = "Crash! You drove into the roadworks cones."
        self.speed = max(0.0, self.speed * 0.35)
        self.target = min(self.target, self.speed)
        events.append(("crash", f"{what} Cargo damage now {self.damage_cargo:.0f} percent."))

    def check_road(self, events):
        p = self.pos
        # announcements ahead
        for dist_ahead, kind, text in self.upcoming():
            for mark in (600, 200):
                key = (kind, text, round((p + dist_ahead) / 10), mark)
                if kind in ("zone",) and mark == 600:
                    continue
                if dist_ahead <= mark and key not in self.announced and dist_ahead > 0:
                    self.announced.add(key)
                    for m2 in (600, 200):  # do not repeat the further one later
                        self.announced.add((kind, text, round((p + dist_ahead) / 10), m2))
                    events.append(("ahead", f"{text} in {self.round_dist(dist_ahead)}."))
        # entering a new speed zone
        lim = self.limit_at(p)
        if getattr(self, "last_limit", None) != lim:
            if getattr(self, "last_limit", None) is not None:
                events.append(("limit", f"Speed limit now {lim}."))
            self.last_limit = lim
        # cameras
        for cpos in self.cameras:
            if cpos <= p and cpos not in self.passed_cameras:
                self.passed_cameras.add(cpos)
                lim_c = self.limit_at(cpos)
                if self.speed > lim_c + 5:
                    fine = int(100 + (self.speed - lim_c) * 15)
                    self.fines += fine
                    events.append(("fine", f"Flash! Speed camera caught you at {self.speed:.0f} "
                                           f"in a {lim_c} zone. Fine {money(fine)}."))
                else:
                    events.append(("camera_ok", "Passed the speed camera. Good driving."))
        # fuel station
        for st in self.stations:
            key = ("fuelhere", st)
            if st - 120 <= p <= st + 30 and key not in self.announced:
                self.announced.add(key)
                events.append(("fuelhere", "Fuel station here."))
        # depot
        if self.length - 150 <= p <= self.length + 25 and self.speed < 0.5:
            self.done = True
            events.append(("arrived", None))
        elif p > self.length + 60:
            self.pos = self.length - 450
            self.elapsed += 60
            self.cars = []
            self.announced = {k for k in self.announced if k[0] != "depot"}
            events.append(("missed", f"You drove past {self.job['to']}. You turned around, which cost one minute."))
        if self.fuel <= 0 and self.speed < 0.5 and not getattr(self, "towed", False):
            self.towed = True
            events.append(("empty", None))

    def can_refuel(self):
        for st in self.stations:
            if st - 150 <= self.pos <= st + 40:
                if self.lane != 2:
                    return False, "Move into the right lane to reach the fuel station."
                if self.speed > 40:
                    return False, "Too fast to pull in. Slow to 40 or less."
                return True, ""
        return False, "There is no fuel station here."

    @staticmethod
    def round_dist(m):
        if m >= 1000:
            return f"{m / 1000:.1f} kilometres"
        return f"{int(round(m / 50.0) * 50) or 10} metres"


# --------------------------------------------------------------------------
# The road view (drawn with Cairo)
# --------------------------------------------------------------------------
class RoadView(Gtk.DrawingArea):
    PX_PER_M = 3.2

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.set_can_focus(True)
        self.set_size_request(520, 460)
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.add_events(Gdk.EventMask.KEY_PRESS_MASK | Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", lambda *_: self.grab_focus())
        name_widget(self, "Road. Driving area",
                    "Your vehicle drives itself. Number keys 1 to 7 tell you speed, fuel, distance, traffic, "
                    "time, the next sign and damage. Press F1 for all keys.")
        self.rain_seed = [(random.random(), random.random()) for _ in range(120)]

    def on_draw(self, _w, cr):
        w = self.get_allocated_width()
        h = self.get_allocated_height()
        trip = self.win.trip
        night = trip.night if trip else False
        contrast = self.win.data["settings"]["contrast"]
        grass = (0.05, 0.15, 0.05) if night else (0.35, 0.65, 0.3)
        if contrast:
            grass = (0, 0, 0)
        cr.set_source_rgb(*grass)
        cr.paint()
        if trip is None:
            cr.set_source_rgb(1, 1, 1) if (night or contrast) else cr.set_source_rgb(0.1, 0.1, 0.1)
            cr.select_font_face("Sans", 0, 1)
            cr.set_font_size(24)
            msg = "Pick a job on the Jobs tab to start driving"
            ext = cr.text_extents(msg)
            cr.move_to(max(10, (w - ext.width) / 2), h / 2)
            cr.show_text(msg)
            return
        lane_w = min(90, (w - 160) / LANES)
        road_w = lane_w * LANES
        rx = (w - road_w) / 2
        truck_y = h * 0.72       # where the front of your truck is drawn
        k = self.PX_PER_M

        def y_of(pos):
            return truck_y - (pos - trip.pos) * k

        # road surface
        cr.set_source_rgb(0.12, 0.12, 0.14) if not contrast else cr.set_source_rgb(0.2, 0.2, 0.2)
        cr.rectangle(rx - 8, 0, road_w + 16, h)
        cr.fill()
        # edge lines
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(4)
        for x in (rx, rx + road_w):
            cr.move_to(x, 0)
            cr.line_to(x, h)
        cr.stroke()
        # lane dashes
        cr.set_line_width(3)
        offset = (trip.pos * k) % 40
        for i in range(1, LANES):
            x = rx + i * lane_w
            y = -40 + offset
            while y < h:
                cr.move_to(x, y)
                cr.line_to(x, y + 20)
                y += 40
        cr.stroke()

        top_pos = trip.pos + truck_y / k
        bottom_pos = trip.pos - (h - truck_y) / k
        # roadworks: orange cones across the left lane
        for s, e in trip.roadworks:
            if e < bottom_pos or s > top_pos:
                continue
            cr.set_source_rgba(0.9, 0.45, 0.0, 0.25)
            cr.rectangle(rx, y_of(e), lane_w, y_of(s) - y_of(e))
            cr.fill()
            p = max(s, bottom_pos - 10)
            while p < min(e, top_pos + 10):
                y = y_of(p)
                cr.set_source_rgb(1, 0.5, 0)
                cr.move_to(rx + lane_w * 0.75, y - 10)
                cr.line_to(rx + lane_w * 0.75 - 7, y + 6)
                cr.line_to(rx + lane_w * 0.75 + 7, y + 6)
                cr.close_path()
                cr.fill()
                p += 12
        # fuel stations
        for st in trip.stations:
            if bottom_pos - 60 < st < top_pos + 60:
                y = y_of(st)
                cr.set_source_rgb(0.1, 0.4, 0.85)
                cr.rectangle(rx + road_w + 14, y - 50, 62, 70)
                cr.fill()
                self.label(cr, "FUEL", rx + road_w + 20, y - 5, 16, (1, 1, 1))
        # cameras
        for cp in trip.cameras:
            if bottom_pos < cp < top_pos:
                y = y_of(cp)
                cr.set_source_rgb(0.95, 0.8, 0.1)
                cr.rectangle(rx - 46, y - 18, 28, 22)
                cr.fill()
                cr.set_source_rgb(0, 0, 0)
                cr.arc(rx - 32, y - 7, 6, 0, 2 * math.pi)
                cr.fill()
        # traffic stop lights
        for lt in trip.lights:
            lp = lt["pos"]
            if bottom_pos < lp < top_pos:
                y = y_of(lp)
                cr.set_source_rgba(1, 1, 1, 0.7)
                cr.rectangle(rx, y - 2, road_w, 4)
                cr.fill()
                cr.set_source_rgb(0.12, 0.12, 0.14)
                self.rounded(cr, rx + road_w + 16, y - 48, 28, 66, 6)
                cr.fill()
                col = {"red": (1.0, 0.15, 0.15), "yellow": (1.0, 0.85, 0.1), "green": (0.15, 0.95, 0.3)}[lt["state"]]
                dy = {"red": -34, "yellow": -15, "green": 4}[lt["state"]]
                cr.set_source_rgb(*col)
                cr.arc(rx + road_w + 30, y + dy, 8, 0, math.tau)
                cr.fill()
        # speed limit signs at zone starts
        for s, _e, lim, _lab in trip.zones:
            if bottom_pos < s < top_pos and s > 0:
                self.sign(cr, rx - 50, y_of(s), lim)
        for s, _e in trip.roadworks:
            if bottom_pos < s < top_pos:
                self.sign(cr, rx - 50, y_of(s), 60)
        # depot
        if trip.length - 200 < top_pos:
            y = y_of(trip.length)
            cr.set_source_rgb(0.8, 0.8, 0.8)
            cr.rectangle(rx + road_w * 0.66, y - 4, road_w * 0.34, 90 * k / 3.2)
            cr.set_source_rgba(1, 1, 0, 0.35)
            cr.rectangle(rx, y_of(trip.length + 25), road_w, (105) * k)
            cr.fill()
            cr.set_source_rgb(0.55, 0.3, 0.15)
            cr.rectangle(rx + road_w + 14, y - 120, 110, 110)
            cr.fill()
            self.label(cr, "DEPOT", rx + road_w + 26, y - 60, 18, (1, 1, 1))
            self.label(cr, "STOP HERE", rx + 10, y + 30, 18, (1, 1, 0))
        # traffic
        for c in trip.cars:
            y = y_of(c.pos)
            if -60 < y < h + 60:
                x = rx + c.lane * lane_w + lane_w * 0.2
                self.vehicle(cr, x, y, lane_w * 0.6, c.length * k, c.colour, night)
        # your vehicle: car/pickup or cab + trailer
        tx = rx + trip.lane_anim * lane_w + lane_w * 0.14
        tw = lane_w * 0.72
        colour = self.win.truck_def()[7]
        vkind = vehicle_sound_kind(self.win.data["truck"])
        if vkind == "truck" or trip.job.get("school"):
            cr.set_source_rgb(*colour)
            self.rounded(cr, tx, truck_y, tw, 5 * k, 6)
            cr.fill()
            cr.set_source_rgb(0.6, 0.85, 1)
            cr.rectangle(tx + 5, truck_y + 4, tw - 10, 7)
            cr.fill()
            cr.set_source_rgb(0.92, 0.92, 0.92)
            self.rounded(cr, tx - 2, truck_y + 5 * k + 3, tw + 4, 11 * k, 3)
            cr.fill()
            self.label(cr, trip.job["cargo"][:12], tx + 2, truck_y + 5 * k + 22, 11, (0.1, 0.1, 0.1))
        else:
            self.vehicle(cr, tx, truck_y, tw, 6 * k, colour, night)
        if getattr(trip, "outside", False):
            wx = tx + tw / 2 + trip.walk_x * (tw * 0.85)
            wy = truck_y + 2.5 * k + trip.walk_y * (4.5 * k)
            cr.set_source_rgb(1.0, 0.85, 0.15)
            cr.arc(wx, wy, 7, 0, math.tau)
            cr.fill()
            cr.set_source_rgb(0.1, 0.1, 0.1)
            cr.set_line_width(2)
            cr.arc(wx, wy, 7, 0, math.tau)
            cr.stroke()
        if night:
            cr.set_source_rgba(1, 1, 0.7, 0.18)
            cr.move_to(tx + 4, truck_y)
            cr.line_to(tx - 20, truck_y - 170)
            cr.line_to(tx + tw + 20, truck_y - 170)
            cr.line_to(tx + tw - 4, truck_y)
            cr.fill()
        if trip.rain:
            cr.set_source_rgba(0.7, 0.8, 1, 0.5)
            cr.set_line_width(1.5)
            t = time.monotonic()
            for (a, b) in self.rain_seed:
                x = (a * w + t * 40) % w
                y = (b * h + t * 700) % h
                cr.move_to(x, y)
                cr.line_to(x - 3, y + 14)
            cr.stroke()
        # HUD
        self.hud(cr, w, h, trip)

    def hud(self, cr, w, h, trip):
        cr.set_source_rgba(0, 0, 0, 0.6)
        self.rounded(cr, 10, 10, 170, 100, 10)
        cr.fill()
        lim = trip.limit_at(trip.pos)
        over = trip.speed > lim + 2
        self.label(cr, f"{trip.speed:.0f}", 20, 62, 46, (1, 0.3, 0.3) if over else (1, 1, 1))
        self.label(cr, "km/h", 110, 60, 16, (1, 1, 1))
        self.label(cr, f"Target {trip.target:.0f}", 20, 95, 15, (0.8, 0.9, 1))
        self.sign(cr, w - 45, 55, lim)
        # fuel gauge
        frac = trip.fuel / max(1, self.win.tank_size())
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.rectangle(w - 40, h - 160, 26, 140)
        cr.fill()
        cr.set_source_rgb(*((0.9, 0.2, 0.1) if frac < 0.2 else (0.2, 0.8, 0.3)))
        cr.rectangle(w - 36, h - 24 - 132 * frac, 18, 132 * frac)
        cr.fill()
        self.label(cr, "FUEL", w - 50, h - 166, 12, (1, 1, 1))
        # progress
        prog = min(1.0, trip.pos / trip.length)
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.rectangle(10, h - 30, w - 70, 18)
        cr.fill()
        cr.set_source_rgb(1, 0.8, 0.1)
        cr.rectangle(12, h - 28, (w - 74) * prog, 14)
        cr.fill()
        if getattr(trip, "autobraking", False):
            self.label(cr, "AUTO BRAKE", w / 2 - 60, 30, 20, (1, 0.4, 0.2))
        if self.win.paused:
            cr.set_source_rgba(0, 0, 0, 0.55)
            cr.paint()
            self.label(cr, "PAUSED - press P", w / 2 - 110, h / 2, 28, (1, 1, 1))

    @staticmethod
    def label(cr, text, x, y, size, rgb):
        cr.select_font_face("Sans", 0, 1)
        cr.set_font_size(size)
        cr.set_source_rgb(*rgb)
        cr.move_to(x, y)
        cr.show_text(text)

    def sign(self, cr, x, y, lim):
        cr.set_source_rgb(1, 1, 1)
        cr.arc(x, y, 22, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(0.85, 0.05, 0.05)
        cr.set_line_width(5)
        cr.arc(x, y, 20, 0, 2 * math.pi)
        cr.stroke()
        self.label(cr, str(lim), x - (13 if lim < 100 else 18), y + 7, 18, (0, 0, 0))

    @staticmethod
    def rounded(cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def vehicle(self, cr, x, y, w, length, colour, night):
        cr.set_source_rgb(*colour)
        self.rounded(cr, x, y, w, length, 5)
        cr.fill()
        cr.set_source_rgb(0.15, 0.2, 0.3)
        cr.rectangle(x + 4, y + length - 12, w - 8, 6)
        cr.fill()
        cr.set_source_rgb(1, 0.1, 0.1) if night else cr.set_source_rgb(0.6, 0.05, 0.05)
        cr.rectangle(x + 2, y + length - 4, 6, 4)
        cr.rectangle(x + w - 8, y + length - 4, 6, 4)
        cr.fill()


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# 2.12.0 City Life: stores, restaurants, travel, music and movies, the bank card,
# job interviews, the journal's 8 questions, places on the map, and texting players.
# --------------------------------------------------------------------------
MESSAGES_FILE = os.path.join(DATA_DIR, "messages.json")
CITY_SCENES = {"restaurants": ("restaurant", 0.30), "travel": ("airport", 0.26), "fun": ("concert_crowd", 0.16),
               "marina": ("marina", 0.30), "arcade": ("arcade", 0.18)}


class CityLifePages:
    """Pages and helpers added in 2.12.0. Mixed into TruckWindow."""

    # ---- dialogs ------------------------------------------------------------
    def _ask_choice(self, title, question, options, intro=""):
        """Ask a multiple-choice question. Returns the chosen index, or None if cancelled."""
        dlg = Gtk.Dialog(title=title, transient_for=self, modal=True)
        dlg.add_button("_Cancel", Gtk.ResponseType.CANCEL)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)
        text = (intro + "\n\n" if intro else "") + question
        lab = Gtk.Label(label=text, wrap=True, xalign=0, selectable=False)
        lab.set_max_width_chars(70)
        box.pack_start(lab, False, False, 0)
        first = None
        for i, opt in enumerate(options):
            b = Gtk.Button(label=f"{chr(65 + i)}. {opt}")
            b.get_style_context().add_class("big")
            name_widget(b, f"{chr(65 + i)}. {opt}", f"Answer {chr(65 + i)} of {len(options)}")
            b.get_child().set_xalign(0)
            b.get_child().set_line_wrap(True)
            b.connect("clicked", lambda _b, i=i: dlg.response(i))
            box.pack_start(b, False, False, 0)
            first = first or b
        dlg.show_all()
        if first:
            first.grab_focus()
        self.say(text + " " + " ".join(f"{chr(65 + i)}: {o}." for i, o in enumerate(options)), urgent=True)
        resp = dlg.run()
        dlg.destroy()
        return resp if isinstance(resp, int) and 0 <= resp < len(options) else None

    def _ask_finger(self, what, amount):
        """The card reader asks for the fingerprint PIN. Returns a finger name, or None."""
        dlg = Gtk.Dialog(title="Fingerprint PIN", transient_for=self, modal=True)
        dlg.add_button("_Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("_Scan finger", Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)
        q = (f"Pay {money(amount)} for {what} by bank card. Place your fingerprint PIN finger on the reader. "
             "Which finger do you scan?")
        lab = Gtk.Label.new_with_mnemonic("_Finger to scan:")
        combo = Gtk.ComboBoxText()
        for f in city_life.FINGERS:
            combo.append_text(f)
        combo.set_active(0)
        lab.set_mnemonic_widget(combo)
        name_widget(combo, "Finger to scan", "Choose the finger you picked as your fingerprint PIN")
        info = Gtk.Label(label=q, wrap=True, xalign=0)
        box.pack_start(info, False, False, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(lab, False, False, 0)
        row.pack_start(combo, False, False, 0)
        box.pack_start(row, False, False, 0)
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.show_all()
        combo.grab_focus()
        self.say(q, urgent=True)
        ok = dlg.run() == Gtk.ResponseType.OK
        finger = city_life.FINGERS[max(0, combo.get_active())]
        dlg.destroy()
        return finger if ok else None

    # ---- paying: cash or bank card --------------------------------------------
    def _cl(self):
        return self.data["city_life"]

    def _pay_with_row(self, box):
        combo, row = self._combo(box, "Pay _with:", ["Cash", "Bank card with fingerprint PIN"],
                                 "Pay with cash, or with your bank card from checking")
        combo.set_active(1 if self._cl().get("pay_with") == "card" else 0)
        combo.connect("changed", self._on_pay_with_changed)
        self._pay_combos = getattr(self, "_pay_combos", []) + [combo]
        return combo

    def _on_pay_with_changed(self, combo):
        want = "card" if combo.get_active() == 1 else "cash"
        if self._cl().get("pay_with") == want:
            return
        self._cl()["pay_with"] = want
        for c in getattr(self, "_pay_combos", []):
            if c is not combo and c.get_active() != combo.get_active():
                c.set_active(combo.get_active())
        if want == "card" and not self._cl()["card"].get("has"):
            self.say("You do not have a bank card yet. Open a bank account and get a card on the Bank and Phone tab (Alt+B).")
        else:
            self.say("You will pay with your bank card." if want == "card" else "You will pay with cash.")
        self.save()

    def _checkout(self, price, what):
        """Pay for something with cash or the bank card, whichever the player chose."""
        price = round(float(price), 2)
        if self._cl().get("pay_with") == "card" and price > 0:
            card = self._cl()["card"]
            if not card.get("has"):
                self.say("You do not have a bank card yet. Get one on the Bank and Phone tab (Alt+B), or choose Cash under Pay with.")
                return False
            if card.get("locked"):
                if self.snd():
                    self.sound.fingerprint_denied()
                self.say("Your bank card is locked. Unlock it on the Bank and Phone tab (Alt+B).")
                return False
            if self.snd():
                self.sound.effect_named("card_tap", 0.7)
            finger = self._ask_finger(what, price)
            if finger is None:
                self.say("Card payment cancelled.")
                return False
            ok, msg = city_life.card_pay(self.data, price, finger, what)
            if self.snd():
                self.sound.fingerprint_scan() if ok else self.sound.fingerprint_denied()
            if not ok:
                self.save()
                self.say(msg)
                return False
            self._last_pay_note = msg
            return True
        if price > self.data["money"]:
            self.say(f"{what} costs {money(price)}. You have {money(self.data['money'])} cash.")
            return False
        self.data["money"] = round(self.data["money"] - price, 2)
        self._last_pay_note = ""
        return True

    def _paid_note(self):
        note = getattr(self, "_last_pay_note", "")
        self._last_pay_note = ""
        if note:
            return f" Paid by card. Checking {money(self.data['bank']['checking'])}."
        return f" {money(self.data['money'])} cash left."

    # ---- shops (Mall and Store tabs) ---------------------------------------------
    def _shop_section(self, box, stores, key, heading):
        """2.20.0: choose a department, then a shop in it, then an item and its color."""
        self._heading(box, heading)
        depts = ["All departments"] + mall_world.departments(stores)
        dept_combo, _ = self._combo(box, "Department:", depts, "Show the shops in one department")
        combo, _ = self._combo(box, "Choose a s_hop:" if key == "mall" else "Choose a sho_p:",
                               [mall_world.shop_label(s) for s in stores], "Choose which shop to walk into")
        self.shop_desc = getattr(self, "shop_desc", {})
        lst = self._list(box, "Items for sale", "Select an item and press Enter or Buy item", 200,
                         lambda k=key: self._shop_buy(k))
        color_combo, _ = self._combo(box, "Color:", ["No color choice"], "Choose the color of the item you are buying")
        self._pay_with_row(box)
        self._button_row(box, [("Buy ite_m" if key == "mall" else "Buy _item", "Buy the selected item", lambda k=key: self._shop_buy(k))])
        setattr(self, f"_shop_{key}", {"all": stores, "shown": list(stores), "dept": dept_combo, "combo": combo,
                                       "lst": lst, "color": color_combo})
        setattr(self, f"{key}_dept_combo", dept_combo)
        setattr(self, f"{key}_color_combo", color_combo)
        dept_combo.connect("changed", lambda _c, k=key: self._shop_dept_changed(k))
        combo.connect("changed", lambda _c, k=key: self._shop_changed(k))
        color_combo.connect("changed", lambda c, k=key: self._shop_color_chosen(k, c))
        self._shop_fill(key)

    def _shop_state(self, key):
        st = getattr(self, f"_shop_{key}")
        shown = st["shown"]
        return st, shown[max(0, min(len(shown) - 1, st["combo"].get_active()))]

    def _shop_dept_changed(self, key):
        st = getattr(self, f"_shop_{key}")
        i = st["dept"].get_active()
        depts = mall_world.departments(st["all"])
        st["shown"] = list(st["all"]) if i <= 0 else [s for s in st["all"] if s["kind"] == depts[i - 1]]
        st["refilling"] = True       # 2.29.2: emptying the chooser is not walking into a shop
        st["combo"].remove_all()
        for s in st["shown"]:
            st["combo"].append_text(mall_world.shop_label(s))
        st["refilling"] = False
        st["combo"].set_active(0)
        if st["dept"].has_focus() or st["dept"].get_property("popup-shown"):
            if self.snd():
                self.sound.effect_named("shop_chime", 0.5)
            self.say(f"{'All departments' if i <= 0 else depts[i - 1]}: {len(st['shown'])} shops.", urgent=False)

    def _shop_color_chosen(self, key, combo):
        if (combo.has_focus() or combo.get_property("popup-shown")) and combo.get_active() > 0 and self.snd():
            self.sound.effect_named("hangers" if self._shop_state(key)[1].get("colors") in ("clothes", "shoes") else "chime", 0.5)

    def _shop_changed(self, key):
        if getattr(self, f"_shop_{key}").get("refilling") or getattr(self, f"_shop_{key}")["combo"].get_active() < 0:
            return
        st, s = self._shop_state(key)
        self._shop_fill(key, keep=False)
        if self.snd():
            self.sound.effect_named("shop_chime" if s.get("scene") else "shop_bell", 0.55)
            scene = s.get("scene") or daily_life.STORE_SCENES.get(s["id"]) or ("page_mall" if key == "mall" else "page_store")
            if scene == "page_mall" and self.mall_holiday():
                scene = holidays.HOLIDAYS[self.mall_holiday()]["scene"]
            self.sound.later(700, lambda: self.sound.scene(scene, 0.3, loop=True))
        colors = mall_world.colors_for(s)
        extra = f" Comes in {len(colors)} colors." if colors else ""
        adult = " Adults only, 18 and over." if s["id"] == "velvetrose" else ""
        self.say(f"You walk into {s['name']}. {len(s['items'])} items for sale.{extra}{adult}", urgent=False)

    def _shop_fill(self, key, keep=True):
        st, s = self._shop_state(key)
        owned = self._cl()["owned_items"]
        rows = []
        for it in s["items"]:
            n = sum(v for k, v in owned.items() if k == f"{s['id']}:{it['name']}" or (k.startswith(f"{s['id']}:") and k.endswith(" " + it["name"])))
            cat = f" ({it['category']})" if it.get("category") else ""
            rows.append(f"{it['name']}{cat} - {money(it['price'])}. {it['desc']}" + (f" You have bought {n}." if n else ""))
        self._fill_list(st["lst"], rows, keep_index=keep)
        colors = mall_world.colors_for(s)
        cc = st["color"]
        choices = ["No color choice" if not colors else "Any color (the store's usual)"] + list(colors)
        if keep and st.get("color_choices") == choices:
            return      # 2.28.1: same shop, same colors; keep the color you picked
        st["color_choices"] = choices
        cc.remove_all()
        for c in choices:
            cc.append_text(c)
        cc.set_active(0)

    def _adult_ok(self):
        if self.data.get("adult_ok"):
            return True
        ans = self._ask_choice("Adults only", "The Velvet Rose Adult Boutique is for adults 18 and older. Are you 18 or older?",
                               ["Yes, I am 18 or older", "No, take me back"])
        if ans == 0:
            self.data["adult_ok"] = True
            self.save()
            return True
        self.say("Okay. The boutique stays closed for you.")
        return False

    def _shop_buy(self, key):
        if not self.check_not_handcuffed():
            return False
        st, s = self._shop_state(key)
        row = st["lst"].get_selected_row()
        if row is None:
            self.say("Choose an item first.")
            return False
        if s["id"] == "velvetrose" and not self._adult_ok():
            return False
        it = s["items"][row.get_index()]
        colors = mall_world.colors_for(s)
        ci = st["color"].get_active()
        if colors and ci > 0:
            it = dict(it, name=f"{colors[ci - 1]} {it['name']}", base_name=it["name"])
        if not self._checkout(it["price"], f"{it['name']} at {s['name']}"):
            return False
        effect = city_life.apply_item(self.data, s, it)
        if self.snd():
            self.sound.cash()
            self.sound.later(450, lambda: self.sound.effect_named(s.get("sound") or "shopping_bag", 0.6))
        self.save()
        self.refresh_all()
        self.say(f"You bought {it['name']} at {s['name']} for {money(it['price'])}. "
                 + (effect[0].upper() + effect[1:] + "." if effect else "") + self._paid_note())
        return True

    # ---- Restaurants, bars and clubs tab ---------------------------------------
    def build_restaurants(self):
        sc_win, box = self._page_box("rest_title", "rest_info")
        self.rest_combo, _ = self._combo(box, "Choose a _place:", [
            f"{v['name']}: {v['cuisine']} ({'restaurant' if v['kind'] == 'restaurant' else v['kind']}) in {v['city']}"
            for v in city_life.RESTAURANTS], "Choose a restaurant, bar or club")
        self.rest_combo.connect("changed", lambda _c: self._rest_changed())
        self._heading(box, "Menu:")
        self.rest_menu = self._list(box, "Menu", "Select something and press Enter or Order", 220, self.rest_order)
        self._pay_with_row(box)
        self._button_row(box, [
            ("_Order selected", "Order and pay for the selected menu item", self.rest_order),
            ("Enjoy the place", "Chat at the bar, dance at the club, or relax over your meal", self.rest_enjoy),
            ("Call a taxi home ($20)", "Get a safe ride home after a night out", self.rest_taxi),
        ])
        return sc_win

    def _venue(self):
        return city_life.RESTAURANTS[max(0, self.rest_combo.get_active())]

    def _rest_changed(self):
        self.refresh_restaurants(keep=False)
        v = self._venue()
        if self.snd():
            self.sound.effect_named("door_open", 0.55)
            scene = "club_music" if v["kind"] == "club" else ("bar_crowd" if v["kind"] == "bar" else "restaurant")
            self.sound.later(500, lambda s=scene: self.sound.scene(s, 0.3, loop=True))
        greet = {"restaurant": "A host smiles and seats you", "bar": "The bartender waves you over",
                 "club": "The bouncer checks your ID and the music thumps"}[v["kind"]]
        self.say(f"{v['name']} in {v['city']}, {v['cuisine']}. {greet}. {len(v['menu'])} things on the menu.", urgent=False)

    def refresh_restaurants(self, keep=True):
        if not hasattr(self, "rest_menu"):
            return
        v = self._venue()
        life = self.data["life"]
        self.rest_title.set_text("Restaurants, Bars and Clubs")
        self.rest_info.set_text(f"{len([x for x in city_life.RESTAURANTS if x['kind'] == 'restaurant'])} restaurants and "
                                f"{len([x for x in city_life.RESTAURANTS if x['kind'] != 'restaurant'])} bars and clubs. "
                                f"Energy {life['energy']} of 100, health {life['health']}, mental health {life['mental']}. "
                                f"Cash {money(self.data['money'])}.")
        rows = [f"{m[0]} - {money(m[1])}. {m[2]}" + (" Contains alcohol, 21 and over." if m[6] else "") for m in v["menu"]]
        self._fill_list(self.rest_menu, rows, keep_index=keep)

    def rest_order(self):
        if not self.check_not_handcuffed():
            return False
        v = self._venue()
        row = self.rest_menu.get_selected_row()
        if row is None:
            self.say("Choose something from the menu first.")
            return False
        item = v["menu"][row.get_index()]
        if not self._checkout(item[1], f"{item[0]} at {v['name']}"):
            return False
        msg = city_life.order_food(self.data, v, item)
        if self.snd():
            self.sound.cash()
            if item[6] or v["kind"] != "restaurant":
                self.sound.later(500, lambda: self.sound.effect_named("glass_clink", 0.65))
                self.sound.later(1100, lambda: self.sound.effect_named("drink", 0.6))
            else:
                self.sound.later(500, lambda: self.sound.effect_named("silverware", 0.55))
                self.sound.later(1100, self.sound.eat_meal)
        self.save()
        self.refresh_all()
        self.say(f"You ordered {item[0]} at {v['name']} for {money(item[1])}. {msg}" + self._paid_note())
        return True

    def rest_enjoy(self):
        v = self._venue()
        life = self.data["life"]
        life["mental"] = min(100, life["mental"] + 5)
        if v["kind"] == "club":
            life["energy"] = max(0, life["energy"] - 8)
            life["health"] = min(100, life["health"] + 2)
        if self.snd():
            self.sound.effect_named({"club": "club_music", "bar": "glass_clink"}.get(v["kind"], "restaurant"), 0.6)
        self.save()
        self.refresh_restaurants()
        self.say(f"{city_life.VENUE_ACTIONS[v['kind']]} {v['name']} is a great place to unwind.")

    def rest_taxi(self):
        if not self._checkout(20, "a taxi ride home"):
            return False
        self.data["inventory"]["buzz"] = 0
        if self.snd():
            self.sound.car_horn()
            self.sound.later(700, lambda: self.sound.effect_named("door_close", 0.6))
        self.save()
        self.refresh_all()
        self.say("A taxi picked you up and drove you home safely. Good choice!" + self._paid_note())
        return True

    # ---- Airport, train and bus tab ----------------------------------------------
    def build_travel(self):
        sc_win, box = self._page_box("travel_title", "travel_info")
        self.travel_combo, _ = self._combo(box, "_Station:", [m["name"] for m in city_life.TRAVEL],
                                           "Choose the airport, the train station or the bus station")
        self.travel_combo.connect("changed", lambda _c: self._travel_changed())
        self._heading(box, "Where can you go from here:")
        self.travel_list = self._list(box, "Destinations", "Select a city and press Enter or Buy ticket and go", 240,
                                      self.travel_go)
        self._pay_with_row(box)
        self._button_row(box, [("Buy ticket and _go", "Buy a ticket to the selected city and travel there", self.travel_go)])
        # 2.17.3: your own plane lives here at the airport now (it used to have its own Plane tab).
        self._heading(box, "Your own plane, at the airport hangar:")
        box.pack_start(self.build_plane(), False, False, 0)
        return sc_win

    def _mode(self):
        return city_life.TRAVEL[max(0, self.travel_combo.get_active())]

    def _travel_dests(self):
        return city_life.travel_options(self._mode(), self.data["city"], list(CITIES))

    def _travel_changed(self):
        self.refresh_travel(keep=False)
        m = self._mode()
        if self.snd():
            self.sound.scene(m["sounds"][0], 0.3, loop=True)
        dests = self._travel_dests()
        self.say(f"{m['name']}. {m['about']} " + (f"{len(dests)} places to go from {self.data['city']}." if dests else
                 f"There is no {m['short']} stop in {self.data['city']}. Take the bus to a city that has one."), urgent=False)

    def refresh_travel(self, keep=True):
        if not hasattr(self, "travel_list"):
            return
        m, here = self._mode(), self.data["city"]
        self.travel_title.set_text(f"Airport, Train and Bus  -  you are in {here}")
        stops = ", ".join(m["stations"]) if m["stations"] else "every town"
        self.travel_info.set_text(f"{m['name']}: {m['about']} Stops in {stops}. Trips taken: {len(self._cl()['trips'])}. "
                                  f"Cash {money(self.data['money'])}.")
        rows = []
        for c in self._travel_dests():
            km = city_distance(here, c)
            rows.append(f"{c}: {km} km, {money(city_life.fare(m, km))}, about {city_life.travel_minutes(m, km)} minutes.")
        self._fill_list(self.travel_list, rows or [f"No {m['short']} stop in {here}. Take the bus to another town first."],
                        keep_index=keep)

    def travel_go(self):
        if self.trip:
            self.say("Finish or abandon your delivery first.")
            return False
        if not self.check_not_handcuffed():
            return False
        dests = self._travel_dests()
        row = self.travel_list.get_selected_row()
        if not dests or row is None:
            self.say("Choose where to go first.")
            return False
        m, here = self._mode(), self.data["city"]
        dest = dests[row.get_index()]
        km = city_distance(here, dest)
        price = city_life.fare(m, km)
        if not self._checkout(price, f"a {m['short']} ticket to {dest}"):
            return False
        self.data["city"] = dest
        self._cl()["trips"].append({"mode": m["id"], "from": here, "to": dest, "day": today_str()})
        del self._cl()["trips"][:-50]
        self.data["inventory"]["buzz"] = 0
        self.new_jobs()
        if self.snd():
            self.sound.hush()
            if m["id"] == "air":
                self.sound.effect_named("airport", 0.5)
                self.sound.later(2600, lambda: self.sound.effect_named("plane_takeoff", 0.7))
                self.sound.later(6000, lambda: self.sound.effect_named("plane_land", 0.7))
            else:
                self.sound.effect_named(m["sounds"][0], 0.95 if m["id"] == "bus" else 0.65)
            self.sound.later(8000, lambda: self.sound.scene(PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.26, loop=True))
        ride = {"air": "You checked in, went through security, boarded at the gate, and flew",
                "train": "You waited on the platform, the train pulled in, and you rode",
                "bus": "You paid the driver, found a window seat, and rode"}[m["id"]]
        self.save()
        self.refresh_all()
        self.say(f"{ride} {km} km from {here} to {dest} in about {city_life.travel_minutes(m, km)} minutes. "
                 f"Welcome to {dest}!" + self._paid_note())
        return True

    # ---- Music and movies tab ---------------------------------------------------
    def build_fun(self):
        sc_win, box = self._page_box("fun_title", "fun_info")
        self._heading(box, "Concerts:")
        self.concert_list = self._list(box, "Concerts", "Select a concert and press Enter or Buy concert ticket", 180,
                                       self.fun_concert)
        self._heading(box, f"{city_life.CINEMA['name']} movie theater in {city_life.CINEMA['city']}:")
        self.movie_list = self._list(box, "Movies showing now", "Select a movie and press Enter or Buy movie ticket", 200,
                                     self.fun_movie)
        self.snack_combo, _ = self._combo(box, "S_nack:", ["No snack"] + [f"{s[0]} - {money(s[1])}" for s in city_life.SNACKS],
                                          "Choose a snack from the concession stand")
        self._pay_with_row(box)
        self._button_row(box, [
            ("Buy _concert ticket", "Buy a ticket and go to the selected concert", self.fun_concert),
            ("Buy movie _ticket", "Buy a ticket and watch the selected movie", self.fun_movie),
            ("Hear a concert preview", "Hear 15 seconds of the music the selected concert plays", self.concert_preview),
            ("Leave the concert", "Stop the concert music and go back to the tab's music", self.leave_concert),
        ])
        return sc_win

    def refresh_fun(self):
        if not hasattr(self, "movie_list"):
            return
        cl = self._cl()
        self.fun_title.set_text("Music and Movies")
        self.fun_info.set_text(f"Concerts seen: {len(cl['concerts'])}. Movies seen: {len(cl['movies'])}. "
                               f"Mental health {self.data['life']['mental']} of 100. Cash {money(self.data['money'])}.")
        self._fill_list(self.concert_list, [f"{c['artist']} ({c['genre']}) at {c['venue']} - {money(c['price'])}. {c['about']}"
                                            for c in city_life.CONCERTS])
        self._fill_list(self.movie_list, [f"{m['title']} ({m['genre']}, rated {m['rating']}, {m['minutes']} minutes) - "
                                          f"{money(m['price'])}. {m['about']}" for m in city_life.MOVIES])

    def fun_concert(self):
        if not self.check_not_handcuffed():
            return False
        row = self.concert_list.get_selected_row()
        if row is None:
            return self.say("Choose a concert first.")
        c = city_life.CONCERTS[row.get_index()]
        if not self._checkout(c["price"], f"a ticket to {c['artist']}"):
            return False
        msg = city_life.attend_concert(self.data, c)
        if self.snd():
            self.sound.hush()
            self.sound.effect_named("concert_crowd", 0.75)
            self.start_concert_music(c)
            if self.data["settings"].get("music", True):
                msg += (f" The band plays {music_world.track_title(music_world.concert_music(c)[0])}."
                        " Press Leave the concert to go early.")
        self.save()
        self.refresh_all()
        self.say(msg + self._paid_note())
        return True

    def fun_movie(self):
        if not self.check_not_handcuffed():
            return False
        row = self.movie_list.get_selected_row()
        if row is None:
            return self.say("Choose a movie first.")
        m = city_life.MOVIES[row.get_index()]
        si = self.snack_combo.get_active()
        snacks = [city_life.SNACKS[si - 1]] if si > 0 else []
        price = m["price"] + sum(s[1] for s in snacks)
        what = f"a ticket to {m['title']}" + (f" and {snacks[0][0].lower()}" if snacks else "")
        if not self._checkout(price, what):
            return False
        msg = city_life.watch_movie(self.data, m, [s[0] for s in snacks])
        if self.snd():
            self.sound.hush()
            if snacks:
                self.sound.effect_named("popcorn", 0.6)
            self.sound.later(1500, lambda: self.sound.effect_named("cinema", 0.6))
        self.save()
        self.refresh_all()
        self.say(msg + self._paid_note())
        return True

    # ---- Jobs: categories and interviews ----------------------------------------
    def _jobs_category_row(self, box):
        self.job_cat_combo, _ = self._combo(box, "Show jobs _at:", [c[1] for c in city_life.JOB_CATEGORIES],
                                            "Choose which kind of workplace to see jobs for")
        self.job_cat_combo.connect("changed", lambda _c: (self.refresh_jobs(), self._section_sound(
            daily_life.JOB_CATEGORY_SOUNDS.get(city_life.JOB_CATEGORIES[max(0, self.job_cat_combo.get_active())][0])), self.say(
            f"{len(self._emp_roles)} jobs at {city_life.JOB_CATEGORIES[max(0, self.job_cat_combo.get_active())][1].lower()}.",
            urgent=False)))

    def _filtered_roles(self):
        cat = city_life.JOB_CATEGORIES[max(0, self.job_cat_combo.get_active())][0] if hasattr(self, "job_cat_combo") else "all"
        return [r for r in EMPLOYMENT_ROLES if cat == "all" or city_life.role_category(r) == cat]

    def run_interview(self, role):
        """Four multiple-choice questions. Three right answers and you are hired."""
        qs = city_life.interview_questions(role)
        intro = (f"Job interview for {role['title']} at {role['employer']}. Answer 4 questions. "
                 "Get 3 or more right and you are hired.")
        choices = []
        for i, q in enumerate(qs):
            c = self._ask_choice(f"Interview question {i + 1} of 4", f"Question {i + 1} of 4: {q['q']}", q["options"],
                                 intro if i == 0 else "")
            if c is None:
                self.say("You left the interview. You can apply again any time.")
                return False
            choices.append(c)
            if self.snd():
                self.sound.effect_named("chime" if c == q["answer"] else "warning", 0.5)
        right, passed = city_life.grade_interview(qs, choices)
        self._cl()["interviews"]["passed" if passed else "failed"] += 1
        missed = [f"{q['q']} The best answer is: {q['options'][q['answer']]}." for q, c in zip(qs, choices) if c != q["answer"]]
        self._interview_note = (f"You answered {right} of 4 interview questions correctly. "
                                + (" ".join(missed[:2]) + " " if missed else ""))
        if not passed:
            if self.snd():
                self.sound.effect_named("bank_denied", 0.6)
            self.save()
            self.say(self._interview_note + f"You need 3 to be hired as a {role['title']}. Study up and apply again.")
        return passed

    # ---- Bank: any amount, the bank card, and texting players -------------------
    def _build_bank_extras(self, box):
        self._heading(box, "Deposit or withdraw any amount:")
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("A_mount in dollars:")
        self.bank_amount = Gtk.Entry()
        self.bank_amount.set_placeholder_text("For example 250 or 1200.50")
        lab.set_mnemonic_widget(self.bank_amount)
        name_widget(self.bank_amount, "Amount in dollars", "Type any amount, then choose Deposit, Withdraw, or a savings button")
        self.bank_amount.connect("activate", lambda _e: self.bank_any("deposit"))
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.bank_amount, False, False, 0)
        box.pack_start(row, False, False, 0)
        self._button_row(box, [
            ("Deposit amount", "Put this much cash into checking", lambda: self.bank_any("deposit")),
            ("Withdraw amount", "Take this much cash out of checking", lambda: self.bank_any("withdraw")),
            ("Move amount to savings", "Move this much from checking to savings", lambda: self.bank_any("save")),
            ("Move amount from savings", "Move this much from savings to checking", lambda: self.bank_any("unsave")),
        ])
        self._heading(box, "Bank card with fingerprint PIN:")
        self.card_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.card_info, False, False, 0)
        self.card_finger_combo, _ = self._combo(box, "Fingerprint PIN _finger:", city_life.FINGERS,
                                                "The finger you will scan to pay with your card")
        self._button_row(box, [
            ("Get my bank card", "Get a bank card and register your fingerprint PIN", self.bank_get_card),
            ("Unlock my card", "Unlock your card after too many wrong fingerprints", self.bank_unlock_card),
        ])
        self._pay_with_row(box)
        self._heading(box, "Text other players on your phone:")
        self.text_to_combo, _ = self._combo(box, "Te_xt to:", ["Nobody yet"], "Choose a player to text")
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Messa_ge:")
        self.text_entry = Gtk.Entry()
        self.text_entry.set_max_length(300)
        lab.set_mnemonic_widget(self.text_entry)
        name_widget(self.text_entry, "Message", "Type your text, then press Enter or Send text to player")
        self.text_entry.connect("activate", lambda _e: self.text_player())
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.text_entry, True, True, 0)
        box.pack_start(row, False, False, 0)
        self._button_row(box, [
            ("Send text to player", "Send your message to the chosen player", self.text_player),
            ("Read texts from players", "Hear the newest texts other players sent you", self.read_player_texts),
        ])
        self.player_texts = self._list(box, "Texts from players", "Texts other players sent you, newest first", 140)

    def _refresh_bank_extras(self):
        if not hasattr(self, "card_info"):
            return
        card = self._cl()["card"]
        if card.get("has"):
            state = "locked, unlock it below" if card.get("locked") else "active"
            self.card_info.set_text(f"Bank card ending in {card['number'][-4:]}, {state}. Pays from checking "
                                    f"({money(self.data['bank'].get('checking', 0))}). Card purchases: {card.get('purchases', 0)}. "
                                    "Your fingerprint PIN finger is a secret; the reader asks for it every time you pay by card.")
        else:
            self.card_info.set_text("No bank card yet. Open your bank account, choose a finger for your fingerprint PIN, "
                                    "and press Get my bank card.")
        me = self.data.get("driver", "")
        names = [p["name"] for p in everyone_joined(me) if p["name"] != me]
        if names != getattr(self, "_text_names", None):
            cur = self.text_to_combo.get_active_text()
            self._text_names = names
            self.text_to_combo.remove_all()
            for n in names:
                self.text_to_combo.append_text(n)
            self.text_to_combo.set_active(names.index(cur) if cur in names else 0)
        msgs = city_life.inbox(MESSAGES_FILE, me, mark_read=False)[:20] if me else []
        self._fill_list(self.player_texts, [f"{'NEW: ' if not m.get('read') else ''}From {m['from']}: {m['text']} "
                                            f"({time.strftime('%b %d, %I:%M %p', time.localtime(m['time']))})" for m in msgs]
                        or ["No texts from players yet."])

    def bank_any(self, kind):
        ok, msg = city_life.bank_move(self.data, kind, self.bank_amount.get_text())
        if self.snd():
            self.sound.bank_atm() if ok else self.sound.bank_denied()
        if ok:
            self.bank_amount.set_text("")
            self.save()
            self.refresh_all()
        self.say(msg)
        return ok

    def bank_get_card(self):
        finger = city_life.FINGERS[max(0, self.card_finger_combo.get_active())]
        ok, msg = city_life.issue_card(self.data, finger)
        if self.snd():
            if ok:
                self.sound.fingerprint_scan()
                self.sound.later(600, lambda: self.sound.fingerprint_scan())
                self.sound.later(1300, self.sound.bank_open)
            else:
                self.sound.bank_denied()
        if ok:
            self._cl()["pay_with"] = "card"
            for c in getattr(self, "_pay_combos", []):
                c.set_active(1)
            msg = "The teller scanned your finger twice to register it. " + msg + " Pay with is now set to your bank card."
            self.save()
            self.refresh_all()
        self.say(msg)
        return ok

    def bank_unlock_card(self):
        finger = city_life.FINGERS[max(0, self.card_finger_combo.get_active())]
        ok, msg = city_life.unlock_card(self.data, finger)
        if self.snd():
            self.sound.fingerprint_scan() if ok else self.sound.fingerprint_denied()
        self.save()
        self.refresh_bank_phone()
        self.say(msg)
        return ok

    def text_player(self):
        if not self.data["phone"].get("model"):
            return self.say("You need a phone to text. Buy one on this tab or in the Store (Alt+E).")
        to = self.text_to_combo.get_active_text()
        regulars = {p["name"] for p in DEFAULT_PLAYERS}
        ok, msg, reply = city_life.send_text(MESSAGES_FILE, self.data.get("driver", ""), to, self.text_entry.get_text(), regulars)
        if not ok:
            return self.say(msg)
        if self.is_server_player(to):
            self.server_text(to, self.text_entry.get_text())    # 2.30.0: it goes to their computer too
        self.text_entry.set_text("")
        ph = self.data["phone"]
        ph.setdefault("messages", []).insert(0, f"You to {to}: {msg}")
        if reply:
            ph["messages"].insert(0, f"{to}: {reply}")
        del ph["messages"][15:]
        if self.snd():
            self.sound.effect_named("phone_text", 0.6)
            if reply:
                self.sound.later(1500, lambda: self.sound.effect_named("phone_text", 0.7))
        self.save()
        self.refresh_bank_phone()
        self.say(msg + (f" {to} texted back: {reply}" if reply else (f" It is on its way to {to}." if self.is_server_player(to)
                                                                  else f" {to} will see it the next time they play.")))
        return True

    def read_player_texts(self):
        me = self.data.get("driver", "")
        msgs = city_life.inbox(MESSAGES_FILE, me)
        self._cl()["messages_seen"] = len(msgs)
        if self.snd():
            self.sound.effect_named("phone_text", 0.6)
        self.refresh_bank_phone()
        if not msgs:
            return self.say("No texts from other players yet.")
        self.say("Texts from players, newest first: " + " ".join(f"From {m['from']}: {m['text']}." for m in msgs[:5]))

    def check_player_texts(self):
        me = self.data.get("driver", "")
        if not me:
            return
        n = city_life.unread_count(MESSAGES_FILE, me)
        if n and n != self._cl().get("unread_told"):
            self._cl()["unread_told"] = n
            self.notify(f"You have {n} new {'text' if n == 1 else 'texts'} from other players. Read them on Bank and Phone (Alt+B).",
                        "phone_text")

    # ---- Map: places to live and work --------------------------------------------
    def _build_map_places(self, box):
        self._heading(box, "Places to live, work, shop, eat and have fun:")
        self.place_combo, _ = self._combo(box, "S_how:", [k[1] for k in city_life.PLACE_KINDS], "Which kind of places to list")
        self.place_combo.connect("changed", lambda _c: (self.refresh_map_places(keep=False),
                                                       self.say(f"{len(self._places)} places.", urgent=False)))
        self.place_list = self._list(box, "Places", "Every place in Open World, nearest first. Press Enter to go to its tab", 220,
                                     self.map_open_place)
        self._button_row(box, [
            ("Go to this place's tab", "Open the tab where you can use the selected place", self.map_open_place),
            ("Rent and move in here", "Sign a lease for the selected place for rent", self.map_rent),
        ])

    def refresh_map_places(self, keep=True):
        if not hasattr(self, "place_list"):
            return
        kind = city_life.PLACE_KINDS[max(0, self.place_combo.get_active())][0]
        here = self.data["city"]
        allp = city_life.places(HOMES, EMPLOYMENT_ROLES, list(CITIES))
        if kind == "care":
            ps = [p for p in allp if p["kind"] == "work" and any(w in p["name"] for w in
                                                                 ("School", "Preschool", "Hospital", "Doctors", "Clinic", "Dental"))]
        else:
            ps = [p for p in allp if kind == "all" or p["kind"] == kind]
        ps.sort(key=lambda p: (0 if p["city"] == here else (city_distance(here, p["city"]) if p["city"] in CITIES else 99), p["name"]))
        self._places = ps
        rental = self._cl().get("rental")
        rows = []
        for p in ps:
            km = city_distance(here, p["city"]) if p["city"] != here else 0
            where = "here in " + here if not km else f"in {p['city']}, {km} km away"
            mine = " This is your home." if p.get("rental") and p.get("rental") == rental else ""
            rows.append(f"{p['name']}, {where}. {p['about']}{mine}")
        self._fill_list(self.place_list, rows or ["No places of that kind."], keep_index=keep)

    def _selected_place(self):
        row = self.place_list.get_selected_row()
        ps = getattr(self, "_places", [])
        return ps[row.get_index()] if row is not None and row.get_index() < len(ps) else None

    def map_open_place(self):
        p = self._selected_place()
        if not p:
            return self.say("Choose a place first.")
        tab = p.get("tab")
        if tab == "map" or tab not in self.pages:
            return self.say(f"{p['name']} in {p['city']}. {p['about']}")
        self.notebook.set_current_page(self.notebook.page_num(self.pages[tab]))
        if tab == "restaurants":
            idx = next((i for i, v in enumerate(city_life.RESTAURANTS) if v["name"] == p["name"]), 0)
            self.rest_combo.set_active(idx)
        elif tab in ("mall", "store"):
            st = getattr(self, f"_shop_{tab}")
            st["dept"].set_active(0)
            st["combo"].set_active(next((i for i, s in enumerate(st["shown"]) if s["name"] == p["name"]), 0))
        self.say(f"{p['name']} in {p['city']}. {p['about']}", urgent=False)

    def map_rent(self):
        p = self._selected_place()
        if not p or not p.get("rental"):
            return self.say("Choose a place that is for rent. Show Places to live to see them.")
        r = next(x for x in city_life.RENTALS if x["id"] == p["rental"])
        if self._cl().get("rental") == r["id"]:
            return self.say(f"You already live at {r['name']}.")
        if not self._checkout(r["rent"], f"the first month's rent at {r['name']}"):
            return False
        ok, msg = city_life.rent_place(self.data, r["id"])
        self.data["home"].setdefault("fingerprint_enrolled", True)
        if self.snd():
            self.sound.effect_named("lease_sign", 0.7)
            self.sound.later(900, lambda: self.sound.effect_named("keys_jingle", 0.6))
        self.save()
        self.refresh_all()
        self.say(msg + self._paid_note())
        return ok

    # ---- 2.13.0: Willow Farm Livestock Market (Store tab) -------------------------
    def _build_livestock(self, box):
        self._heading(box, f"{city_life.LIVESTOCK_MARKET['name']}: buy farm animals to start or grow your farm:")
        self.livestock_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.livestock_info, False, False, 0)
        self.livestock_list = self._list(box, "Farm animals for sale", "Select an animal to hear about it, then press Enter or Buy this animal", 220,
                                         self.livestock_buy)
        self.livestock_list.connect("row-selected", lambda _l, r: self._livestock_selected(r))
        self._button_row(box, [
            ("Buy this animal", "Buy the selected farm animal for your farm", self.livestock_buy),
            ("Hear this animal", "Play the sound the selected animal makes", self.livestock_hear),
        ])

    def refresh_livestock(self):
        if not hasattr(self, "livestock_list"):
            return
        farms = city_life.finished_farms(self.data)
        if farms:
            f = farms[0]
            herd = ", ".join(f"{n} {a['name'].lower()}" for a in FARM_ANIMALS for n in [f.get("animals", {}).get(a["id"], 0)] if n)
            self.livestock_info.set_text(f"Animals you buy go to {f['name']} in {f['city']}. Your animals there: {herd or 'none yet'}.")
        else:
            self.livestock_info.set_text(
                f"You do not have a farm yet. Your first animal can come with a Starter Farm at {city_life.STARTER_FARM['city']} "
                f"for {money(city_life.STARTER_FARM['price'])}: {city_life.STARTER_FARM['about']}. Or build your own farm on the Build tab (Alt+W).")
        self._fill_list(self.livestock_list, [f"{a['name']} - {money(a['price'])}. Gives {a['product']} worth {money(a['value'])} "
                                              f"each time you collect. {a.get('about', '')}" for a in FARM_ANIMALS])

    def _livestock_selected(self, row):
        """While you arrow through the animals, each one makes its sound."""
        if row is not None and row.has_focus() and self.snd():
            self.sound.effect_named(FARM_ANIMALS[row.get_index()]["sound"], 0.6)

    def livestock_hear(self):
        row = self.livestock_list.get_selected_row()
        if row is None:
            return self.say("Choose an animal first.")
        a = FARM_ANIMALS[row.get_index()]
        if self.snd():
            self.sound.effect_named(a["sound"], 0.8)
        self.say(f"This is the {a['name'].lower()}. {a.get('about', '')}", urgent=False)

    def livestock_buy(self):
        if not self.check_not_handcuffed():
            return False
        row = self.livestock_list.get_selected_row()
        if row is None:
            self.say("Choose an animal first.")
            return False
        a = FARM_ANIMALS[row.get_index()]
        start = False
        price = a["price"]
        if not city_life.finished_farms(self.data):
            c = self._ask_choice("Start your farm?", f"You do not have a farm yet. Start a Starter Farm at "
                                 f"{city_life.STARTER_FARM['city']} for {money(city_life.STARTER_FARM['price'])}, with your "
                                 f"{a['name'].lower()}? That is {money(price + city_life.STARTER_FARM['price'])} in all.",
                                 ["Yes, start my farm", "No, not now"])
            if c != 0:
                self.say("No farm started. You can build your own farm on the Build tab (Alt+W).")
                return False
            start = True
            price += city_life.STARTER_FARM["price"]
        what = f"a {a['name'].lower()}" + (" and a Starter Farm" if start else "")
        if not self._checkout(price, what):
            return False
        farm, msg = city_life.buy_livestock(self.data, a, [x["id"] for x in FARM_ANIMALS], start)
        if start:
            self.notify(f"You started {farm['name']} at {farm['city']}.", None)
        if self.snd():
            self.sound.cash()
            self.sound.later(500, lambda: self.sound.effect_named(a["sound"], 0.8))
            if start:
                self.sound.later(2200, lambda: self.sound.effect_named("fanfare", 0.5))
        self.save()
        self.refresh_all()
        self.say(f"You bought {what} for {money(price)}. {msg}" + self._paid_note())
        return True

    # ---- Journal: the 8 questions about your day ----------------------------------
    def _build_journal_questions(self, box):
        self._heading(box, "Today's 8 questions about your day:")
        self._button_row(box, [("Answer today's _8 questions", "Answer 8 multiple-choice questions about your day, your job and more",
                                self.journal_answer_questions)])
        self.journal_answers = self._list(box, "Your answers", "Your answers to the day's questions", 160)

    def refresh_journal_answers(self):
        if not hasattr(self, "journal_answers"):
            return
        days = getattr(self, "_journal_days", None) or [life_world.today()]
        idx = max(0, self.journal_day_combo.get_active()) if hasattr(self, "journal_day_combo") else 0
        day = days[min(idx, len(days) - 1)]
        ans = self._cl()["journal_answers"].get(day, [])
        self._fill_list(self.journal_answers, [f"{i + 1}. {a['q']} {a['a']}." for i, a in enumerate(ans)]
                        or ["Not answered yet for this day. Press Answer today's 8 questions."], keep_index=False)

    def journal_answer_questions(self):
        j = self.data["journal"]
        life_world.journal_money(j, self.money_total())
        day = life_world.today()
        qs = city_life.journal_questions(self.data, j["earned"].get(day, 0), j["spent"].get(day, 0))
        choices = []
        for i, q in enumerate(qs):
            c = self._ask_choice(f"Journal question {i + 1} of 8", f"Question {i + 1} of 8: {q['q']}", q["options"],
                                 "Answer 8 questions about your day. Choose the answer that fits best." if i == 0 else "")
            if c is None:
                self.say("You can answer the journal questions later.")
                return False
            choices.append(c)
        story = city_life.record_journal_answers(self.data, day, qs, choices)
        life_world.journal_add(j, "Today's 8 questions answered: " + story, kind="checkin")
        if self.snd():
            self.sound.effect_named("class_writing", 0.6)
        self.save()
        self.refresh_journal()
        self.say("Your answers are saved in today's journal. " + story)
        return True


# --------------------------------------------------------------------------
# 2.14.0: the Library (audiobooks), the Marina and Yacht Club, the Arcade, and written license tests.
# --------------------------------------------------------------------------
class BookPlayer:
    """Plays one audiobook chapter at a time from the internet with GStreamer."""

    def __init__(self, on_end=None):
        self.pipe = None
        self.on_end = on_end
        self._seek_to = 0
        self.playing = False

    @property
    def ok(self):
        return Gst is not None

    def play(self, url, start=0):
        if not self.ok:
            return False
        self.stop()
        self.pipe = Gst.ElementFactory.make("playbin", "book")
        if self.pipe is None:
            return False
        self.pipe.set_property("uri", url)
        self.pipe.set_property("volume", 1.0)
        bus = self.pipe.get_bus()
        bus.add_signal_watch()
        bus.connect("message::eos", lambda *_a: self._ended())
        bus.connect("message::error", lambda *_a: self._ended(error=True))
        bus.connect("message::async-done", lambda *_a: self._do_seek())
        self._seek_to = int(start)
        self.pipe.set_state(Gst.State.PLAYING)
        self.playing = True
        return True

    def _do_seek(self):
        if self.pipe is not None and self._seek_to > 0:
            t, self._seek_to = self._seek_to, 0
            self.pipe.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, t * Gst.SECOND)

    def _ended(self, error=False):
        self.playing = False
        if self.on_end:
            GLib.idle_add(self.on_end, error)

    def pause(self):
        if self.pipe is not None:
            self.pipe.set_state(Gst.State.PAUSED)
            self.playing = False

    def resume(self):
        if self.pipe is not None:
            self.pipe.set_state(Gst.State.PLAYING)
            self.playing = True

    def stop(self):
        if self.pipe is not None:
            self.pipe.get_bus().remove_signal_watch()
            self.pipe.set_state(Gst.State.NULL)
        self.pipe = None
        self.playing = False

    def position(self):
        if self.pipe is None:
            return 0
        ok, pos = self.pipe.query_position(Gst.Format.TIME)
        return int(pos / Gst.SECOND) if ok and pos >= 0 else 0

    def skip(self, seconds):
        if self.pipe is None:
            return 0
        t = max(0, self.position() + seconds)
        self.pipe.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, t * Gst.SECOND)
        return t


class MusicPlayer:
    """2.18.0: background music and concert songs, in sounds/music. Since 2.22.0 every song is an
    uncompressed WAV (an .ogg is still played if there is no .wav); sound effects play through Sound."""

    FADE_STEPS = 10

    def __init__(self):
        self.pipe = None
        self.slug = None
        self.queue = []
        self.loop = True
        self.volume = 0.3
        self.on_done = None
        self.cycle = None
        self._fade_id = 0
        self._stop_id = 0
        self._fail_until = 0.0

    @property
    def ok(self):
        return Gst is not None and bool(SOUNDS_DIR) and time.monotonic() >= self._fail_until

    @property
    def playing(self):
        return self.pipe is not None

    @staticmethod
    def path(slug):
        """2.22.0: an uncompressed .wav is used when there is one, else the .ogg."""
        base = os.path.join(SOUNDS_DIR or "", music_world.MUSIC_DIR_NAME, slug)
        return base + ".wav" if os.path.exists(base + ".wav") else base + ".ogg"

    def play(self, slugs, volume, loop=True, on_done=None, seconds=0, cycle=False):
        """Play one song or a list of songs. loop=True repeats the last one for background music.
        cycle=True plays the whole list again and again (Christmas carols at the mall).
        seconds > 0 stops after that long (for previews)."""
        if isinstance(slugs, str):
            slugs = [slugs]
        slugs = [s for s in slugs if s and os.path.exists(self.path(s))]
        if not self.ok or not slugs:
            self.stop()
            return False
        if cycle and getattr(self, "cycle", None) and set(self.cycle) == set(slugs) and self.pipe is not None:
            self.set_volume(volume)   # the carols are already playing
            return True
        self.cycle = list(slugs) if cycle else None
        if loop and not cycle and self.loop and self.slug == slugs[0] and self.pipe is not None and not seconds:
            self.set_volume(volume)   # already playing this tab's song
            return True
        self.stop()
        self.queue = slugs[1:]
        self.loop = loop
        self.on_done = on_done
        self.volume = volume
        if seconds:
            self._stop_id = GLib.timeout_add(int(seconds * 1000), self._preview_over)
        return self._start(slugs[0])

    def _start(self, slug):
        pipe = Gst.ElementFactory.make("playbin", "music")
        if pipe is None:
            return False
        pipe.set_property("uri", "file://" + urllib.parse.quote(os.path.realpath(self.path(slug))))
        pipe.set_property("volume", 0.0)
        bus = pipe.get_bus()
        bus.add_signal_watch()
        bus.connect("message::eos", lambda *_a: GLib.idle_add(self._ended))
        bus.connect("message::error", lambda *_a: GLib.idle_add(self._failed))
        self.pipe = pipe
        self.slug = slug
        pipe.set_state(Gst.State.PLAYING)
        self._fade_in(0)
        return True

    def _fade_in(self, step):
        if self._fade_id:
            GLib.source_remove(self._fade_id)
            self._fade_id = 0
        if self.pipe is None:
            return False
        self.pipe.set_property("volume", self.volume * min(step, self.FADE_STEPS) / self.FADE_STEPS)
        if step < self.FADE_STEPS:
            self._fade_id = GLib.timeout_add(120, self._fade_tick, step + 1)
        return False

    def _fade_tick(self, step):
        self._fade_id = 0
        self._fade_in(step)
        return False

    def _ended(self):
        if self.pipe is None:
            return False
        if self.queue:
            nxt = self.queue.pop(0)
            self._drop_pipe()
            self._start(nxt)
        elif getattr(self, "cycle", None):
            self.queue = list(self.cycle[1:])
            self._drop_pipe()
            self._start(self.cycle[0])
        elif self.loop:
            self.pipe.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, 0)
        else:
            done = self.on_done
            self.stop()
            if done:
                done()
        return False

    def _failed(self):
        """No sound device or a bad file: wait half a minute before trying again."""
        self._fail_until = time.monotonic() + 30
        return self.stop()

    def _preview_over(self):
        self._stop_id = 0
        done = self.on_done
        self.stop()
        if done:
            done()
        return False

    def set_volume(self, volume):
        self.volume = volume
        if self.pipe is not None and not self._fade_id:
            self.pipe.set_property("volume", volume)

    def _drop_pipe(self):
        if self.pipe is not None:
            self.pipe.get_bus().remove_signal_watch()
            self.pipe.set_state(Gst.State.NULL)
        self.pipe = None
        self.slug = None

    def stop(self):
        for attr in ("_fade_id", "_stop_id"):
            if getattr(self, attr):
                GLib.source_remove(getattr(self, attr))
                setattr(self, attr, 0)
        self._drop_pipe()
        self.queue = []
        self.on_done = None
        return False


def fetch_json(url, done):
    """Download JSON in the background; done(result or None) runs on the main thread."""
    def work():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OpenWorldLibrary/2.14 (accessible game)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)
        except Exception:  # noqa: BLE001 - no network or a bad answer
            res = None
        GLib.idle_add(done, res)
    threading.Thread(target=work, daemon=True).start()


class FunPages:
    """Pages added in 2.14.0. Mixed into TruckWindow."""

    # ---- written license tests ----------------------------------------------------
    def run_license_test(self, kind, reward=0):
        t = fun_world.LICENSE_TESTS[kind]
        if fun_world.has_license(self.data, kind):
            self.say(f"You already have your {t['name']}.")
            return True
        if not self._checkout(t["fee"], f"the {t['name']} test fee"):
            return False
        qs = fun_world.license_test(kind)
        choices = []
        for i, q in enumerate(qs):
            c = self._ask_choice(f"{t['name']} written test", f"Question {i + 1} of {len(qs)}: {q['q']}", q["options"],
                                 f"{t['name']} written test. {len(qs)} questions; get {fun_world.TEST_PASS} right to pass." if i == 0 else "")
            if c is None:
                self.say("Test cancelled. Your fee covers one more try today.")
                return False
            choices.append(c)
            if self.snd():
                self.sound.effect_named("chime" if c == q["answer"] else "warning", 0.5)
        right, passed = fun_world.grade_test(qs, choices)
        msg = f"{t['name']} written test: {right} of {len(qs)} correct. "
        if passed:
            fun_world.grant_license(self.data, kind)
            if reward:
                self.data["money"] = round(self.data["money"] + reward, 2)
                msg += f"You earned a {money(reward)} bonus. "
            msg += f"You passed! Your {t['name']} is ready."
            if self.snd():
                self.sound.fanfare()
                self.sound.later(1300, lambda: self.sound.effect_named("applause", 0.6))
            self.notify(f"You earned your {t['name']}.", None)
        else:
            msg += f"You need {fun_world.TEST_PASS} to pass. Study and try again."
            if self.snd():
                self.sound.effect_named("bank_denied", 0.6)
        self.save()
        self.refresh_all()
        self.say(msg)
        return passed

    # ---- Library ----------------------------------------------------------------
    def build_library(self):
        sc_win, box = self._page_box("lib_title", "lib_info")
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Find _any book:")
        self.lib_search = Gtk.SearchEntry()
        self.lib_search.set_placeholder_text("A title or an author, then press Enter")
        lab.set_mnemonic_widget(self.lib_search)
        name_widget(self.lib_search, "Find any book", "Type a title or author and press Enter to search thousands of free audiobooks")
        self.lib_search.connect("activate", lambda _e: self.library_search())
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.lib_search, True, True, 0)
        box.pack_start(row, False, False, 0)
        self._button_row(box, [("Search", "Search the whole LibriVox collection", self.library_search),
                               ("Show the bookshelf", "Go back to the library's bookshelf", self.library_show_shelf)])
        self.lib_books_heading = self._heading(box, "Bookshelf:")
        self.lib_books = self._list(box, "Books", "Select a book and press Enter to open it", 220, self.library_open)
        self._heading(box, "Chapters:")
        self.lib_chapters = self._list(box, "Chapters", "Select a chapter and press Enter to listen", 200, self.library_play_selected)
        self.lib_now = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.lib_now, False, False, 0)
        self._button_row(box, [
            ("Play or pause", "Play the selected chapter, or pause and resume", self.library_toggle),
            ("Resume my bookmark", "Go back to where you stopped in the last book", self.library_resume),
            ("Back 30 seconds", "Go back 30 seconds", lambda: self.library_skip(-30)),
            ("Forward 30 seconds", "Go forward 30 seconds", lambda: self.library_skip(30)),
            ("Previous chapter", "Go to the chapter before", lambda: self.library_chapter_step(-1)),
            ("Next chapter", "Go to the next chapter", lambda: self.library_chapter_step(1)),
            ("Where am I", "Hear the book, chapter and time", self.library_where),
            ("Stop", "Stop listening and save your place", self.library_stop),
        ])
        self._lib_books = list(fun_world.SHELF)
        self._lib_book = None
        self._lib_chapters = []
        self._lib_ch = 0
        self.book_player = BookPlayer(self._library_chapter_ended)
        GLib.timeout_add_seconds(15, self._library_autosave)
        return sc_win

    def _lib(self):
        return self.data["library"]

    def refresh_library(self):
        if not hasattr(self, "lib_books"):
            return
        lib = self._lib()
        self.lib_title.set_text(f"{fun_world.LIBRARY_NAME}: listen to any book")
        last = lib["bookmarks"].get(lib.get("last_book"))
        self.lib_info.set_text(
            "Free audiobooks read by volunteers from LibriVox, kept by the Internet Archive. Choose from the bookshelf or search "
            "for any title or author. The book keeps playing while you play the rest of the game, and each player keeps their "
            f"own bookmarks. Books you are listening to: {len(lib['bookmarks'])}. Time listened: {fun_world.time_text(lib['listened_seconds'])}. "
            + (f"Your bookmark: {last['title']}, chapter {last['chapter'] + 1}, at {fun_world.time_text(last['seconds'])}." if last else ""))
        rows = []
        for b in self._lib_books:
            bm = lib["bookmarks"].get(b["id"])
            rows.append(f"{b['title']} by {b['author']}" + (f" ({b['genre']})" if b.get("genre") not in (None, "search") else "")
                        + (f". Bookmarked at chapter {bm['chapter'] + 1}." if bm else "."))
        self._fill_list(self.lib_books, rows or ["No books found. Try another title or author."])
        self._library_now_text()

    def _library_now_text(self):
        if self._lib_book and self._lib_chapters:
            ch = self._lib_chapters[self._lib_ch]
            state = "Playing" if self.book_player.playing else "Paused"
            self.lib_now.set_text(f"{state}: {self._lib_book['title']}, {ch['title']} "
                                  f"({self._lib_ch + 1} of {len(self._lib_chapters)}).")
        else:
            self.lib_now.set_text("Nothing playing. Open a book, choose a chapter and press Enter.")

    def library_show_shelf(self):
        self._lib_books = list(fun_world.SHELF)
        self.lib_books_heading.set_text("Bookshelf:")
        self.refresh_library()
        self.say(f"The bookshelf has {len(self._lib_books)} books.", urgent=False)

    def library_search(self):
        q = self.lib_search.get_text().strip()
        if not q:
            return self.say("Type a title or an author first.")
        self.say(f"Searching the library for {q}.")
        if self.snd():
            self.sound.effect_named("page_turn", 0.5)

        def got(res):
            if res is None:
                return self.say("The library could not be reached. Check your internet connection and try again.")
            books = fun_world.parse_search(res)
            self._lib_books = books
            self.lib_books_heading.set_text(f"Search results for {q}:")
            self.refresh_library()
            self.say(f"Found {len(books)} audiobooks for {q}." + (f" First: {books[0]['title']} by {books[0]['author']}." if books else ""))
            if books:
                self.lib_books.grab_focus()
        fetch_json(fun_world.search_url(q), got)

    def library_open(self, then=None):
        row = self.lib_books.get_selected_row()
        if row is None or row.get_index() >= len(self._lib_books):
            return self.say("Choose a book first.")
        book = self._lib_books[row.get_index()]
        return self._library_load(book, then)

    def _library_load(self, book, then=None):
        self.say(f"Opening {book['title']} by {book['author']}.")
        if self.snd():
            self.sound.effect_named("class_book", 0.5)

        def got(meta):
            chs = fun_world.chapters(meta) if meta else []
            if not chs:
                return self.say("That book could not be opened. Check your internet connection, or choose another book.")
            self._lib_book, self._lib_chapters = book, chs
            bm = self._lib()["bookmarks"].get(book["id"])
            self._lib_ch = min(bm["chapter"], len(chs) - 1) if bm else 0
            self._fill_list(self.lib_chapters, [f"{i + 1}. {c['title']}" + (f", {fun_world.time_text(c['seconds'])}" if c["seconds"] else "")
                                                for i, c in enumerate(chs)], keep_index=False)
            self.lib_chapters.select_row(self.lib_chapters.get_row_at_index(self._lib_ch))
            self._library_now_text()
            if then:
                return then()
            self.lib_chapters.grab_focus()
            self.say(f"{book['title']} has {len(chs)} chapters." + (f" Your bookmark is chapter {self._lib_ch + 1}." if bm else "")
                     + " Press Enter on a chapter to listen.")
        fetch_json(fun_world.META_URL + urllib.parse.quote(book["id"]), got)

    def library_play_selected(self):
        row = self.lib_chapters.get_selected_row()
        if not self._lib_chapters or row is None:
            return self.say("Open a book first.")
        self._library_play(row.get_index(), 0)

    def _library_play(self, idx, start):
        self._library_save_place()
        self._lib_ch = max(0, min(idx, len(self._lib_chapters) - 1))
        ch = self._lib_chapters[self._lib_ch]
        self.sound.hush()
        if not self.book_player.play(ch["url"], start):
            return self.say("Audio playback is not available on this computer.")
        fun_world.bookmark(self._lib(), self._lib_book, self._lib_ch, start)
        self._lib_started = time.monotonic()
        self.save()
        self._library_now_text()
        self.say(f"Now playing {self._lib_book['title']}, {ch['title']}." + (f" From {fun_world.time_text(start)}." if start else ""),
                 urgent=False)

    def library_toggle(self):
        if not self._lib_book:
            return self.library_open(self.library_play_selected)
        if self.book_player.pipe is None:
            return self.library_play_selected()
        if self.book_player.playing:
            self.book_player.pause()
            self._library_save_place()
            self.say("Paused. Your place is saved.")
        else:
            self.book_player.resume()
            self._lib_started = time.monotonic()
            self.say("Playing.", urgent=False)
        self._library_now_text()

    def library_resume(self):
        lib = self._lib()
        bm = lib["bookmarks"].get(lib.get("last_book"))
        if not bm:
            return self.say("No bookmark yet. Open a book and start listening.")
        book = next((b for b in fun_world.SHELF if b["id"] == lib["last_book"]), None) or \
            {"id": lib["last_book"], "title": bm["title"], "author": bm["author"]}
        self._library_load(book, lambda: self._library_play(bm["chapter"], bm["seconds"]))

    def library_skip(self, secs):
        if not self.book_player.pipe:
            return self.say("Nothing is playing.")
        t = self.book_player.skip(secs)
        self.say(f"{'Back' if secs < 0 else 'Forward'} 30 seconds, now at {fun_world.time_text(t)}.", urgent=False)

    def library_chapter_step(self, step):
        if not self._lib_chapters:
            return self.say("Open a book first.")
        idx = self._lib_ch + step
        if not 0 <= idx < len(self._lib_chapters):
            return self.say("That is the " + ("first" if step < 0 else "last") + " chapter.")
        self.lib_chapters.select_row(self.lib_chapters.get_row_at_index(idx))
        self._library_play(idx, 0)

    def library_where(self):
        if not self._lib_book:
            return self.say("Nothing is open. Choose a book.")
        ch = self._lib_chapters[self._lib_ch]
        self.say(f"{self._lib_book['title']} by {self._lib_book['author']}, {ch['title']}, chapter {self._lib_ch + 1} of "
                 f"{len(self._lib_chapters)}, at {fun_world.time_text(self.book_player.position())}"
                 + (f" of {fun_world.time_text(ch['seconds'])}." if ch["seconds"] else "."))

    def library_stop(self):
        self._library_save_place()
        self.book_player.stop()
        self._library_now_text()
        self.save()
        self.say("Stopped. Your place is saved. Press Resume my bookmark to pick up where you left off.")

    def _library_save_place(self):
        if self._lib_book and self.book_player.pipe is not None:
            lib = self._lib()
            fun_world.bookmark(lib, self._lib_book, self._lib_ch, self.book_player.position())
            if self.book_player.playing and getattr(self, "_lib_started", None):
                lib["listened_seconds"] += int(time.monotonic() - self._lib_started)
                self._lib_started = time.monotonic()

    def _library_autosave(self):
        if self.book_player.playing:
            self._library_save_place()
            self.save()
        return True

    def _library_chapter_ended(self, error):
        if error:
            self.say("The audiobook stopped. Check your internet connection, then press Play or pause.")
            return False
        if self._lib_ch + 1 < len(self._lib_chapters):
            self.lib_chapters.select_row(self.lib_chapters.get_row_at_index(self._lib_ch + 1))
            self._library_play(self._lib_ch + 1, 0)
        else:
            lib = self._lib()
            if self._lib_book["id"] not in lib["finished"]:
                lib["finished"].append(self._lib_book["id"])
            self.data["life"]["mental"] = min(100, self.data["life"]["mental"] + 10)
            self.save()
            self.notify(f"You finished listening to {self._lib_book['title']}!", "applause")
        return False

    # ---- Marina and Yacht Club ----------------------------------------------------
    def build_marina(self):
        sc_win, box = self._page_box("marina_title", "marina_info")
        self._pay_with_row(box)
        self._button_row(box, [
            ("Boating License written test", "6 questions, 4 right to pass. Needed for motorboats", lambda: self.run_license_test("boating")),
            ("Ship Captain's License written test", "6 questions, 4 right to pass. Needed for yachts and ships",
             lambda: self.run_license_test("captain")),
            ("Join the yacht club", f"One-time membership, {money(fun_world.YACHT_CLUB_FEE)}. Needed for large boats and ships",
             self.marina_join),
        ])
        self._heading(box, "Boats and ships for sale:")
        self.boat_shop = self._list(box, "Boats and ships for sale", "Select a boat and press Enter or Buy this boat", 220, self.marina_buy)
        self._button_row(box, [("Buy this boat", "Buy the selected boat or ship", self.marina_buy)])
        self._heading(box, "Your boats:")
        self.my_boats = self._list(box, "Your boats", "Select one of your boats to take out", 120)
        self.boat_trip_combo, _ = self._combo(box, "_Trip:", ["Work trip: earn money"] + [t["name"] for t in fun_world.FUN_TRIPS],
                                              "Take your boat out for work or for fun")
        self._button_row(box, [("Take it out on the water", "Take the selected boat on the chosen trip", self.marina_trip)])
        return sc_win

    def _marina(self):
        return self.data["marina"]

    def refresh_marina(self):
        if not hasattr(self, "boat_shop"):
            return
        m = self._marina()
        lic = [fun_world.LICENSE_TESTS[k]["name"] for k in ("boating", "captain") if fun_world.has_license(self.data, k)]
        self.marina_title.set_text(fun_world.MARINA_NAME)
        self.marina_info.set_text(f"Licenses: {', '.join(lic) or 'none yet'}. Yacht club: {'member' if m['club'] else 'not a member'}. "
                                  f"Trips: {m['trips']}. Earned on the water: {money(m['earned'])}. Cash {money(self.data['money'])}.")
        rows = []
        for b in fun_world.BOATS:
            need = fun_world.LICENSE_TESTS[b["license"]]["name"] if b.get("license") else "no license"
            own = " You own this." if b["id"] in m["boats"] else ""
            rows.append(f"{b['name']} ({b['size']}) - {money(b['price'])}. Needs {need}. {b['about']}{own}")
        self._fill_list(self.boat_shop, rows)
        mine = [fun_world.boat(x) for x in m["boats"] if fun_world.boat(x)]
        self._fill_list(self.my_boats, [f"{b['name']}: fuel per trip {money(b['fuel'])}" + (f", work trips pay about {money(b['work'])}"
                                         if b["work"] else ", for fun only") for b in mine] or ["You do not own a boat yet."])

    def marina_join(self):
        m = self._marina()
        if m["club"]:
            return self.say("You are already a yacht club member.")
        if not self._checkout(fun_world.YACHT_CLUB_FEE, "yacht club membership"):
            return False
        m["club"] = True
        if self.snd():
            self.sound.effect_named("ship_horn", 0.6)
            self.sound.later(1500, lambda: self.sound.effect_named("glass_clink", 0.6))
        self.save()
        self.refresh_all()
        self.say("Welcome to the yacht club! Your boat slip, the club dining room and the regatta are yours." + self._paid_note())
        return True

    def marina_buy(self):
        row = self.boat_shop.get_selected_row()
        if row is None:
            return self.say("Choose a boat first.")
        b = fun_world.BOATS[row.get_index()]
        if b["id"] in self._marina()["boats"]:
            return self.say(f"You already own the {b['name']}.")
        if not self._checkout(b["price"], f"the {b['name']}"):
            return False
        self._marina()["boats"].append(b["id"])
        if self.snd():
            self.sound.cash()
            self.sound.later(500, lambda: self.sound.effect_named("waves", 0.6))
        self.save()
        self.refresh_all()
        ok, why = fun_world.can_take_out(self.data, b)
        self.say(f"You bought the {b['name']}! It is waiting in its slip at the marina. " + ("" if ok else why) + self._paid_note())
        return True

    def marina_trip(self):
        if self.trip:
            return self.say("Finish your drive first.")
        m = self._marina()
        row = self.my_boats.get_selected_row()
        if not m["boats"] or row is None or row.get_index() >= len(m["boats"]):
            return self.say("Buy a boat first, then choose it in Your boats.")
        b = fun_world.boat(m["boats"][row.get_index()])
        ok, why = fun_world.can_take_out(self.data, b)
        if not ok:
            return self.say(why)
        ti = self.boat_trip_combo.get_active()
        if ti <= 0 and not b["work"]:
            return self.say(f"The {b['name']} is for fun. Choose a fun trip.")
        if b["fuel"] and not self._checkout(b["fuel"], f"fuel for the {b['name']}"):
            return False
        life = self.data["life"]
        m["trips"] += 1
        if self.snd():
            self.sound.hush()
            if b["size"] == "ship":
                self.sound.effect_named("ship_horn", 0.7)
            self.sound.later(1200, lambda: self.sound.effect_named("boat_engine" if b["fuel"] else "splash", 0.7))
            self.sound.later(4500, lambda: self.sound.effect_named("waves", 0.6))
        if ti <= 0:
            pay = int(b["work"] * random.uniform(0.85, 1.25))
            self.data["money"] = round(self.data["money"] + pay, 2)
            m["earned"] += pay
            life_world.use_energy(life, 15)
            msg = f"You took the {b['name']} out to work. {fun_world.WORK_TRIPS[b['size']]} You earned {money(pay)}."
            if self.snd():
                self.sound.later(5200, self.sound.cash)
        else:
            t = fun_world.FUN_TRIPS[ti - 1]
            life["mental"] = min(100, life["mental"] + t["mental"])
            life["energy"] = max(0, life["energy"] + t["energy"])
            life["health"] = min(100, life["health"] + t.get("health", 0))
            msg = f"{t['name']} on your {b['name']}. {t['text']}"
        self.save()
        self.refresh_all()
        self.say(msg + (self._paid_note() if b["fuel"] else ""))
        return True

    # ---- Arcade -------------------------------------------------------------------
    def build_arcade(self):
        sc_win, box = self._page_box("arcade_title", "arcade_info")
        self._pay_with_row(box)
        self._button_row(box, [("Buy 10 tokens ($10)", "Ten arcade tokens", lambda: self.arcade_tokens(10, 10)),
                               ("Buy 50 tokens ($45)", "Fifty tokens, a little cheaper", lambda: self.arcade_tokens(50, 45))])
        self._heading(box, "Games:")
        self.arcade_list = self._list(box, "Arcade games", "Select a game and press Enter or Start game", 160, self.arcade_start)
        self._button_row(box, [("Start game", "Put in tokens and start the selected game", self.arcade_start)])
        self.arcade_play = Gtk.Label(xalign=0, wrap=True)
        self.arcade_play.get_style_context().add_class("title")
        box.pack_start(self.arcade_play, False, False, 0)
        self._button_row(box, [
            ("Left, low or soft (1)", "Left in Sound Whack, the low tone in Tone Memory, a soft roll in Skee-Ball", lambda: self.arcade_input(0)),
            ("Middle (2)", "Middle, the middle tone, or a medium roll", lambda: self.arcade_input(1)),
            ("Right, high or hard (3)", "Right, the high tone, or a hard roll", lambda: self.arcade_input(2)),
            ("Stop (Space)", "Stop the climb", lambda: self.arcade_input("stop")),
        ])
        self._heading(box, "Prize counter:")
        self.prize_list = self._list(box, "Prizes", "Select a prize and press Enter to trade your tickets", 160, self.arcade_redeem)
        self._button_row(box, [("Trade tickets for this prize", "Get the selected prize", self.arcade_redeem)])
        self._game = None
        self._game_timers = []
        self.connect("key-press-event", self._arcade_key)
        return sc_win

    def _arc(self):
        return self.data["arcade"]

    def refresh_arcade(self):
        if not hasattr(self, "arcade_list"):
            return
        a = self._arc()
        self.arcade_title.set_text(fun_world.ARCADE_NAME)
        self.arcade_info.set_text(f"Tokens: {a['tokens']}. Tickets: {a['tickets']}. Games played: {a['plays']}. "
                                  f"Prizes won: {', '.join(a['prizes'][-5:]) or 'none yet'}. Every game is played by sound, "
                                  "and the screen shows what you hear. Use the buttons, or the keys 1, 2, 3 and Space.")
        self._fill_list(self.arcade_list, [f"{g['name']} ({g['tokens']} token{'s' if g['tokens'] > 1 else ''}). {g['how']}"
                                           + (f" Your best: {a['best'][g['id']]}." if g["id"] in a["best"] else "")
                                           for g in fun_world.ARCADE_GAMES])
        self._fill_list(self.prize_list, [f"{p['name']} - {p['tickets']} tickets" for p in fun_world.PRIZES])
        if not self._game:
            self.arcade_play.set_text("Choose a game and press Start game.")

    def arcade_tokens(self, n, price):
        if not self._checkout(price, f"{n} arcade tokens"):
            return False
        self._arc()["tokens"] += n
        if self.snd():
            self.sound.effect_named("arcade_coin", 0.7)
        self.save()
        self.refresh_all()
        self.say(f"You have {self._arc()['tokens']} tokens." + self._paid_note())
        return True

    def _later(self, ms, fn):
        tid = [0]

        def run():
            if tid[0] in self._game_timers:
                self._game_timers.remove(tid[0])
            fn()
            return False
        tid[0] = GLib.timeout_add(ms, run)
        self._game_timers.append(tid[0])

    def _arcade_clear(self):
        for t in self._game_timers:
            GLib.source_remove(t)
        self._game_timers = []

    def arcade_start(self):
        row = self.arcade_list.get_selected_row()
        if row is None:
            return self.say("Choose a game first.")
        g = fun_world.ARCADE_GAMES[row.get_index()]
        a = self._arc()
        if a["tokens"] < g["tokens"]:
            return self.say(f"{g['name']} needs {g['tokens']} tokens. You have {a['tokens']}. Buy tokens first.")
        a["tokens"] -= g["tokens"]
        a["plays"] += 1
        self._arcade_clear()
        self._game = {"g": g, "round": 0, "score": 0, "wait": None}
        self.sound.hush()
        if self.snd():
            self.sound.effect_named("arcade_coin", 0.7)
            self.sound.later(400, lambda: self.sound.effect_named("arcade_start", 0.7))
        self.say(f"{g['name']}. {g['how']}")
        self.arcade_play.set_text(f"{g['name']}: get ready!")
        delay = 2500 + len(g["how"]) * 45
        first = {"whack": self._whack_next, "simon": self._simon_round, "stop": self._stop_round, "skee": self._skee_prompt}[g["id"]]
        self._later(delay, first)
        self.save()
        return True

    def _tone(self, which, ms=260):
        if self.snd():
            self.sound.tone([330, 523, 784][which], ms, [-0.7, 0, 0.7][which], 0.4)

    # Sound Whack
    def _whack_next(self):
        gm = self._game
        if gm["round"] >= gm["g"]["rounds"]:
            return self._arcade_end()
        gm["round"] += 1
        side = random.choice([0, 1, 2])
        gm["wait"] = side
        self.arcade_play.set_text(f"Mole {gm['round']}: {['LEFT', 'MIDDLE', 'RIGHT'][side]}!")
        if self.snd():
            self.sound.effect_named("arcade_start", 0.55, [-0.9, 0, 0.9][side])
        self._later(2200, lambda r=gm["round"]: self._whack_timeout(r))

    def _whack_timeout(self, r):
        gm = self._game
        if gm and gm["round"] == r and gm["wait"] is not None:
            gm["wait"] = None
            if self.snd():
                self.sound.effect_named("arcade_miss", 0.6)
            self.arcade_play.set_text("Too slow!")
            self._later(700, self._whack_next)

    # Tone Memory
    def _simon_round(self):
        gm = self._game
        gm["round"] += 1
        if gm["round"] == 1:
            gm["seq"] = []
        gm["seq"].append(random.choice([0, 1, 2]))
        gm["pos"] = 0
        gm["wait"] = None
        self.arcade_play.set_text(f"Round {gm['round']}: listen.")
        for i, t in enumerate(gm["seq"]):
            self._later(600 * i, lambda t=t: (self._tone(t, 380),
                                               self.arcade_play.set_text(f"Listen: {['LOW', 'MIDDLE', 'HIGH'][t]}")))
        self._later(600 * len(gm["seq"]) + 300, self._simon_your_turn)

    def _simon_your_turn(self):
        gm = self._game
        gm["wait"] = "simon"
        self.arcade_play.set_text("Your turn: play it back.")
        self.say("Your turn.", urgent=False)

    # Stop the Climb
    def _stop_round(self):
        gm = self._game
        if gm["round"] >= gm["g"]["rounds"]:
            return self._arcade_end()
        gm["round"] += 1
        gm["step"] = 0
        gm["wait"] = "stop"
        self._stop_tick()

    def _stop_tick(self):
        gm = self._game
        if not gm or gm.get("wait") != "stop":
            return
        gm["step"] += 1
        if gm["step"] > 12:
            gm["wait"] = None
            if self.snd():
                self.sound.effect_named("arcade_miss", 0.6)
            self.arcade_play.set_text("Missed it! Too late.")
            return self._later(900, self._stop_round)
        self.arcade_play.set_text(f"Climb {gm['round']}: {gm['step']}")
        if self.snd():
            self.sound.tone(300 + gm["step"] * 70, 120, 0, 0.35)
        self._later(330, self._stop_tick)

    # Skee-Ball
    def _skee_prompt(self):
        gm = self._game
        if gm["round"] >= gm["g"]["rounds"]:
            return self._arcade_end()
        gm["wait"] = "skee"
        self.arcade_play.set_text(f"Ball {gm['round'] + 1} of {gm['g']['rounds']}: soft, medium or hard?")

    def arcade_input(self, choice):
        gm = self._game
        if not gm or gm.get("wait") is None:
            return
        gid = gm["g"]["id"]
        if gid == "whack" and choice != "stop":
            hit = choice == gm["wait"]
            gm["wait"] = None
            if hit:
                gm["score"] += 1
            if self.snd():
                self.sound.effect_named("arcade_hit" if hit else "arcade_miss", 0.6)
            self.arcade_play.set_text("Whack! Got it!" if hit else "Missed!")
            self._later(700, self._whack_next)
        elif gid == "simon" and gm["wait"] == "simon" and choice != "stop":
            self._tone(choice, 220)
            if choice != gm["seq"][gm["pos"]]:
                gm["wait"] = None
                if self.snd():
                    self.sound.later(300, lambda: self.sound.effect_named("arcade_miss", 0.6))
                self.arcade_play.set_text("Oops, wrong tone!")
                return self._later(900, self._arcade_end)
            gm["pos"] += 1
            if gm["pos"] == len(gm["seq"]):
                gm["score"] += 1
                gm["wait"] = None
                if self.snd():
                    self.sound.later(300, lambda: self.sound.effect_named("arcade_hit", 0.6))
                if gm["round"] >= gm["g"]["rounds"]:
                    return self._later(900, self._arcade_end)
                self._later(1200, self._simon_round)
        elif gid == "stop" and choice == "stop" and gm["wait"] == "stop":
            gm["wait"] = None
            pts = fun_world.stop_score(gm["step"])
            gm["score"] += pts
            if self.snd():
                self.sound.effect_named("arcade_win" if pts >= 50 else ("arcade_hit" if pts else "arcade_miss"), 0.6)
            self.arcade_play.set_text(f"Stopped on {gm['step']}: {pts} points!")
            self.say(f"{gm['step']}. {pts} points.", urgent=False)
            self._later(1300, self._stop_round)
        elif gid == "skee" and gm["wait"] == "skee" and choice != "stop":
            gm["wait"] = None
            gm["round"] += 1
            pts = fun_world.skee_roll(choice)
            gm["score"] += pts
            if self.snd():
                self.sound.effect_named("pass_whoosh", 0.5)
                self.sound.later(700, lambda: self.sound.effect_named("arcade_win" if pts == 50 else "arcade_hit", 0.6))
            self.arcade_play.set_text(f"Ball {gm['round']}: {pts}!")
            self.say(f"{pts}.", urgent=False)
            self._later(1300, self._skee_prompt)

    def _arcade_key(self, _w, ev):
        if not self._game or self.notebook.get_current_page() != self.notebook.page_num(self.pages["arcade"]):
            return False
        k = ev.keyval
        keys = {Gdk.KEY_1: 0, Gdk.KEY_KP_1: 0, Gdk.KEY_2: 1, Gdk.KEY_KP_2: 1, Gdk.KEY_3: 2, Gdk.KEY_KP_3: 2,
                Gdk.KEY_Left: 0, Gdk.KEY_Down: 1, Gdk.KEY_Right: 2, Gdk.KEY_space: "stop"}
        if k in keys and not ev.state & (Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.CONTROL_MASK):
            self.arcade_input(keys[k])
            return True
        return False

    def _arcade_end(self):
        gm, self._game = self._game, None
        if not gm:
            return
        self._arcade_clear()
        g, score = gm["g"], gm["score"]
        tickets = fun_world.tickets_for(g["id"], score)
        a = self._arc()
        a["tickets"] += tickets
        a["best"][g["id"]] = max(a["best"].get(g["id"], 0), score)
        self.data["life"]["mental"] = min(100, self.data["life"]["mental"] + 4)
        if self.snd():
            self.sound.effect_named("arcade_win", 0.7)
        self.save()
        self.refresh_all()
        self.arcade_play.set_text(f"Game over! Score {score}. {tickets} tickets.")
        self.say(f"Game over! {g['name']} score: {score}. The machine prints {tickets} tickets. You have {a['tickets']} tickets.")

    def arcade_redeem(self):
        row = self.prize_list.get_selected_row()
        if row is None:
            return self.say("Choose a prize first.")
        p = fun_world.PRIZES[row.get_index()]
        a = self._arc()
        if a["tickets"] < p["tickets"]:
            return self.say(f"The {p['name']} costs {p['tickets']} tickets. You have {a['tickets']}.")
        a["tickets"] -= p["tickets"]
        a["prizes"].append(p["name"])
        for k in self.data.get("children", []):
            k["care"] = min(100, int(k.get("care", 85)) + 5)
        if self.snd():
            self.sound.effect_named("arcade_prize", 0.7)
        self.save()
        self.refresh_all()
        self.say(f"You traded {p['tickets']} tickets for a {p['name']}! {a['tickets']} tickets left.")
        return True


class DailyLifePages:
    """2.17.0 screens: the commute on the Drive tab, Mechanic, Gym, Kitchen and Home Office."""

    # ---- shared helpers ---------------------------------------------------
    def _daily(self):
        return daily_life.ensure(self.data)

    def _section_sound(self, name):
        """2.17.2: a short sound when you choose a section inside a tab."""
        if name and hasattr(self, "data") and self.snd():
            self.sound.effect_named(name, 0.55)

    def _play_seq(self, seq):
        """Play (sound name, delay ms) pairs."""
        if not self.snd():
            return
        for name, delay in seq:
            if name == "engine_start":
                fn = (lambda: self.sound.engine_start(self.active_sound_kind()))
            elif name == "engine_off":
                kind = self.active_sound_kind()
                fn = (lambda k=kind: self.sound.effect_named("engine_off_diesel" if k in ("diesel", "truck") else "engine_off", 0.75))
            else:
                fn = (lambda n=name: self.sound.effect_named(n, 0.7))
            if delay <= 0:
                fn()
            else:
                self.sound.later(delay, fn)

    def _task_area(self, box, key, name):
        """A focusable line that shows the current step and takes the key presses."""
        # 2.24.1: selectable, because GTK 3 never gives the keyboard focus to a plain label. Before this,
        # "Press O" and every other step key went to the list or button instead, so nothing happened.
        lab = Gtk.Label(label="No task started.", xalign=0, wrap=True, selectable=True)
        lab.get_style_context().add_class("hud")
        lab.set_can_focus(True)
        name_widget(lab, name, "When a task starts, the focus moves here. Press the key that each step asks for. Escape stops.")
        lab.connect("key-press-event", self._task_key)
        box.pack_start(lab, False, False, 4)
        setattr(self, f"task_label_{key}", lab)
        return lab

    def _start_task(self, page_key, task, on_done, intro=""):
        self.task = task
        self.task_page = page_key
        self.task_done_cb = on_done
        lab = getattr(self, f"task_label_{page_key}")
        text = task_text = daily_life.task_prompt(task)
        lab.set_text(text)
        lab.grab_focus()
        self.say((intro + " " if intro else "") + task_text)

    def _task_key(self, _w, ev):
        t = getattr(self, "task", None)
        if t is None:
            return False
        if ev.state & (Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.CONTROL_MASK):
            return False
        k = ev.keyval
        if k == Gdk.KEY_Escape:
            self.task = None
            getattr(self, f"task_label_{self.task_page}").set_text("Task stopped.")
            self.say(f"You stopped: {t['title']}.")
            return True
        if k in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab):
            return False
        if k == Gdk.KEY_space:
            name = "space"
        elif k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            name = "enter"
        else:
            ch = Gdk.keyval_to_unicode(k)
            if not ch:
                return False
            name = chr(ch).lower()
        if name == "?" or name == "/":
            self.say(daily_life.task_prompt(t))
            return True
        status, st = daily_life.task_press(t, name)
        lab = getattr(self, f"task_label_{self.task_page}")
        if status == "wrong":
            if self.snd():
                self.sound.effect_named("menu_click", 0.4)
            self.say(f"Not that key. {st['prompt']} Press {daily_life.key_name(st['key'])}.")
            return True
        if self.snd():
            self.sound.effect_named(st["sound"], 0.75)
        if status == "ok":
            nxt = daily_life.task_prompt(t)
            lab.set_text(nxt)
            self.say(f"{st['done']} {nxt}")
            return True
        self.task = None
        lab.set_text(f"Done: {t['title']}.")
        msg = self.task_done_cb(t)
        self.track("task")
        self.save()
        self.refresh_all()
        self.say(f"{st['done']} {msg}")
        return True

    # ---- the commute (Drive tab) ------------------------------------------
    def _employer(self):
        emp = self.data["employment"]
        return emp.get("employer", "") if emp.get("hired") else ""

    def refresh_commute(self):
        if hasattr(self, "commute_label"):
            self.commute_label.set_text(daily_life.commute_status(self.data, self.truck_def()[0], self._employer()))

    def commute_step(self, action):
        if self.trip:
            return self.say("You are driving. Stop and end the drive first.")
        if action == "walk_out" and self._daily()["commute"]["place"] == "home" and not self.check_home_door():
            return False
        ok, msg, seq = daily_life.commute_action(self.data, action, self.truck_def()[0], self._employer(),
                                                 today=today_str())
        if ok:
            self._play_seq(seq)
            if action == "walk_in":
                place = self._daily()["commute"]["place"]
                scene = {"gym": "gym_ambience", "mall": "page_mall", "grocery": "store_supermarket",
                         "mechanic": "page_garage", "church": "life_church_bells"}.get(place)
                if scene and self.snd():
                    self.sound.later(3300, lambda: self.sound.scene(scene, 0.28, loop=scene != "life_church_bells"))
            elif action == "walk_out" and self.snd():
                self.sound.later(800, lambda: self.sound.scene(PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.26, loop=True))
            self.save()
        self.refresh_commute()
        self.refresh_topbar()
        self.say(msg)
        return ok

    def start_commute(self, easy):
        """2.23.0: both ways are automatic; manual driving is gone. easy=False is the full
        self-driving trip on the road (you hear the whole drive); easy=True is the quick drive."""
        if self.trip:
            return self.say("You are already driving.")
        if not self.check_not_handcuffed():
            return False
        ok, why = daily_life.can_drive(self.data)
        if not ok:
            return self.say(why)
        dest = daily_life.DESTINATIONS[max(0, self.dest_combo.get_active())][0]
        here = self._daily()["commute"]["place"]
        if dest == here:
            return self.say(f"You are already at {daily_life.place_name(dest, self._employer())}.")
        if dest == "work" and not self.data["employment"].get("hired"):
            return self.say("You do not have a job yet. Get hired on the Jobs tab (Alt+J) first.")
        if self.data["fuel"] < 2:
            return self.say("Your tank is nearly empty. Press Buy fuel first.")
        job = daily_life.commute_job(self.data, dest, self.data["city"], self._employer())
        if easy:
            km = job["km"]
            self.data["fuel"] = max(0, self.data["fuel"] - km * self.truck_stats()["lpk"] * 0.1)
            if self.snd():
                kind = self.active_sound_kind()
                self.sound.engine(45, 0.5, self.data["settings"]["engine"], kind)
                self.sound.later(2500, lambda: self.sound.engine(70, 0.3, self.data["settings"]["engine"], kind))
                self.sound.later(5000, lambda: self.sound.engine(25, 0.1, self.data["settings"]["engine"], kind))
                self.sound.later(6500, lambda: self.sound.engine(0, 0, False, kind))
                self.sound.later(6600, self.sound.air_brake)
            self.say(f"You pull out and drive {km:.1f} km to {job['to']}.")
            GLib.timeout_add(6800, lambda: (self.track("trip"), self._arrive(job, 0, 0)) and False)
            return True
        self.trip = Trip(job, self.truck_stats(), self.data["settings"], self.data["fuel"])
        self._leave_building()
        self.trip.rain = False if random.random() < 0.7 else self.trip.rain
        self.paused = False
        self.notebook.set_current_page(0)
        self.road.grab_focus()
        self.sound.hush()
        self.say(f"Driving to {job['to']}, {job['km']:.1f} km. Your car drives itself and stops when you get there. "
                 "Press 3 for the distance left, 6 for the next sign, or P to pause.")
        self.refresh_all()
        return True

    def drive_all_steps(self, dest):
        """2.17.1: one tap to go to work or home. Each step plays its own sounds, then the car drives itself."""
        if self.trip:
            return self.say("You are already driving.")
        if dest == "work" and not self.data["employment"].get("hired"):
            return self.say("You do not have a job yet. Get hired on the Jobs tab (Alt+J) first.")
        c = self._daily()["commute"]
        if c["place"] == dest:
            return self.say(f"You are already at {daily_life.place_name(dest, self._employer())}.")
        order = {"inside": ["walk_out", "get_in", "start"], "at_vehicle": ["get_in", "start"],
                 "seated": ["start"], "running": []}[c["stage"]]
        self.dest_combo.set_active([k for k, _n in daily_life.DESTINATIONS].index(dest))

        def next_step(steps):
            if not steps:
                self.start_commute(False)
                return False
            if not self.commute_step(steps[0]):
                return False
            GLib.timeout_add(3600 if steps[0] == "walk_out" else 2800, next_step, steps[1:])
            return False

        next_step(order)
        return True

    def _arrive(self, job, crashes, fines):
        dest = job["dest"]
        daily_life.arrive(self.data, dest)
        st = daily_life.wear(self.data, self.data["truck"], job["km"])
        self.data["stats"]["km"] += job["km"]
        self.data["stats"]["fines"] += fines
        self.data["stats"]["crashes"] += crashes
        self.data["money"] -= fines
        warn = daily_life.warnings(self.data, self.data["truck"])
        lines = [f"You arrived at {job['to']}."]
        if fines:
            lines.append(f"Speeding fines {money(fines)}.")
        if warn:
            lines.append("Your vehicle needs work: " + ", ".join(warn).lower() + ". Visit the Mechanic tab, Alt+9.")
        lines.append("Turn off the engine, get out, and walk inside.")
        self.save()
        self.refresh_all()
        self.say(" ".join(lines))
        return True

    # ---- Mechanic tab -------------------------------------------------------
    def build_mechanic(self):
        sc_win, box = self._page_box("mech_title", "mech_info")
        self.mech_car_combo, _ = self._combo(box, "Vehicle to work on:", [TRUCKS[i][0] for i in self._mech_owned()],
                                             "Choose which of your vehicles to work on")
        self.mech_car_combo.connect("changed", lambda _c: (self.refresh_mechanic(), self._section_sound("keys_jingle")))
        self.mech_list = self._list(box, "Mechanic jobs", "Select a job. Do it yourself with a tool set, or pay the shop.",
                                    200, lambda: self.mech_start(True))
        self._button_row(box, [
            ("Do it myself", "Do the work yourself, step by step, for the cost of parts", lambda: self.mech_start(True)),
            ("Pay the shop", "The shop mechanic does it for you", lambda: self.mech_start(False)),
            ("Check my vehicle", "Hear the condition of every part", self.mech_check),
        ])
        self._task_area(box, "mechanic", "Mechanic work in progress")
        return sc_win

    def _mech_owned(self):
        return sorted(set(self.data.get("owned", [0])) | {self.data["truck"]})

    def _mech_idx(self):
        owned = self._mech_owned()
        a = self.mech_car_combo.get_active() if hasattr(self, "mech_car_combo") else -1
        return owned[a] if 0 <= a < len(owned) else self.data["truck"]

    def refresh_mechanic(self):
        if not hasattr(self, "mech_list"):
            return
        if getattr(self, "_mech_filling", False):
            return       # refilling the vehicle list below fires "changed"; do not start over
        owned = self._mech_owned()
        if self.mech_car_combo.get_model() is not None and len(self.mech_car_combo.get_model()) != len(owned):
            act = max(0, self.mech_car_combo.get_active())
            self._mech_filling = True
            try:
                self.mech_car_combo.remove_all()
                for i in owned:
                    self.mech_car_combo.append_text(TRUCKS[i][0])
                self.mech_car_combo.set_active(min(act, len(owned) - 1))
            finally:
                self._mech_filling = False
        idx = self._mech_idx()
        dmg = self.data["damage"] if idx == self.data["truck"] else 0
        tools = "You have a Mechanic Tool Set." if self._daily()["tool_set"] else \
            "To do work yourself, buy a Mechanic Tool Set at the YEAH! Store, Auto Parts or the Hardware store."
        self.mech_title.set_text(f"Mechanic Shop  -  {money(self.data['money'])}")
        self.mech_info.set_text(daily_life.condition_text(self.data, idx, TRUCKS[idx][0], dmg) + " " + tools)
        st = daily_life.car_state(self.data, idx)
        rows = []
        for j in daily_life.MECHANIC_JOBS:
            now = (f"body damage {dmg:.0f} percent" if j["part"] == "damage" else f"now {st[j['part']]:.0f} percent")
            rows.append(f"{j['name']}: {now}. Do it yourself {money(daily_life.mech_cost(j, True, dmg))}, "
                        f"shop {money(daily_life.mech_cost(j, False, dmg))}. {len(j['steps'])} steps.")
        self._fill_list(self.mech_list, rows)

    def mech_check(self):
        idx = self._mech_idx()
        dmg = self.data["damage"] if idx == self.data["truck"] else 0
        if self.snd():
            self.sound.effect_named("cab_open", 0.6)
            self.sound.later(1500, lambda: self.sound.effect_named("hood_close", 0.7))
        self.say("You open the hood and look it over. " + daily_life.condition_text(self.data, idx, TRUCKS[idx][0], dmg))

    def mech_start(self, diy):
        if self.trip:
            return self.say("Stop driving first.")
        row = self.mech_list.get_selected_row()
        if row is None:
            return self.say("Choose a job first.")
        job = daily_life.MECHANIC_JOBS[row.get_index()]
        idx = self._mech_idx()
        dmg = self.data["damage"] if idx == self.data["truck"] else 0
        if job["part"] == "damage" and dmg < 0.5:
            return self.say("This vehicle has no body damage.")
        if job["part"] != "damage" and daily_life.car_state(self.data, idx)[job["part"]] >= 99:
            return self.say(f"{job['name']} is not needed yet. That part is in good shape.")
        if diy and not self._daily()["tool_set"]:
            return self.say("You need a Mechanic Tool Set first. Buy one at the YEAH! Store at the Mall, "
                            "or at Auto Parts or the Hardware store on the Store tab.")
        cost = daily_life.mech_cost(job, diy, dmg)
        if not self._checkout(cost, f"{job['name']} {'parts' if diy else 'at the shop'}"):
            return False

        def done(_t, job=job, idx=idx):
            daily_life.mech_finish(self.data, idx, job)
            if job["part"] == "damage":
                self.data["damage"] = 0
            return f"{job['name']} finished on your {TRUCKS[idx][0]}. Paid {money(cost)}.{self._paid_note()}"

        if not diy:
            if self.snd():
                self._play_seq([("air_compressor", 0), ("impact_wrench", 1800), ("ratchet", 3600), ("cash", 5200)])
            msg = done(None)
            self.save()
            self.refresh_all()
            return self.say(f"The shop mechanic takes your keys and gets to work. {msg}")
        if self.snd():
            self.sound.scene("page_garage", 0.22, loop=True)
        self._start_task("mechanic", daily_life.new_task("mech", job["id"], job["name"], job["steps"]), done,
                         intro=f"You roll your toolbox over to the {TRUCKS[idx][0]}.")
        return True

    # ---- Gym tab --------------------------------------------------------------
    def build_gym(self):
        sc_win, box = self._page_box("gym_title", "gym_info")
        self._button_row(box, [
            (f"Buy a day pass ({money(daily_life.GYM_DAY_PASS)})", "One day at the gym", lambda: self.gym_join(False)),
            (f"Buy a month ({money(daily_life.GYM_MONTH)})", "Thirty days at the gym", lambda: self.gym_join(True)),
            ("Shower in the locker room", "Shower after your workout", self.gym_shower),
        ])
        self.gym_list = self._list(box, "Gym equipment", "Choose a machine and press Enter or Start workout", 200, self.gym_start)
        self._button_row(box, [("Start workout", "Start on the selected machine. Press Space to keep going.", self.gym_start)])
        self._task_area(box, "gym", "Workout in progress")
        return sc_win

    def refresh_gym(self):
        if not hasattr(self, "gym_list"):
            return
        dl = self._daily()
        member = daily_life.gym_member(self.data, today_str())
        self.gym_title.set_text(f"{daily_life.GYM_NAME}  -  {money(self.data['money'])}")
        self.gym_info.set_text(
            ("You can work out today" + (f", member until {nice_date(dl['gym_member_until'])}" if dl["gym_member_until"] > today_str() else "")
             + "." if member else "Buy a day pass or a month to work out.")
            + f" Fitness {dl['fitness']} of 100. Workouts done: {dl['workouts']}. "
            + f"Energy {self.data['life']['energy']} of 100. You feel {daily_life.hunger_words(dl['hunger'])}.")
        self._fill_list(self.gym_list, [f"{e['name']}: {len(e['rounds'])} parts. " + e["rounds"][0]
                                        for e in daily_life.GYM_EQUIPMENT])

    def gym_join(self, monthly):
        price = daily_life.GYM_MONTH if monthly else daily_life.GYM_DAY_PASS
        if not self._checkout(price, "Gym month" if monthly else "Gym day pass"):
            return False
        daily_life.gym_join(self.data, monthly, today_str())
        self._daily()["gym_visits"] += 1
        if self.snd():
            self.sound.effect_named("card_tap", 0.6)
            self.sound.later(400, lambda: self.sound.scene("gym_ambience", 0.26, loop=True))
        self.save()
        self.refresh_all()
        self.say(f"The front desk scans your card. Welcome to {daily_life.GYM_NAME}!{self._paid_note()}")
        return True

    def gym_start(self):
        if self.trip:
            return self.say("Stop driving first.")
        if not daily_life.gym_member(self.data, today_str()):
            return self.say("Buy a day pass or a month first.")
        row = self.gym_list.get_selected_row()
        if row is None:
            return self.say("Choose a machine first.")
        eq = daily_life.GYM_EQUIPMENT[row.get_index()]
        if self.data["life"]["energy"] < 10 and eq["energy"] > 0:
            return self.say(f"You are too tired to work out. {life_world.energy_meter(self.data['life']['energy'])} "
                            "Eat something or rest first.")
        if self.snd():
            self.sound.scene("gym_ambience", 0.18, loop=True)

        def done(_t, eq=eq):
            self.track("gym")
            return daily_life.finish_workout(self.data, eq, self.data["life"])

        self._start_task("gym", daily_life.workout_task(eq), done, intro=f"You step onto the {eq['name'].lower()}.")
        return True

    def gym_shower(self):
        if self.snd():
            self._play_seq([("door_open", 0), ("shower", 600)])
        self.data["life"]["mental"] = min(100, self.data["life"]["mental"] + 2)
        self.save()
        self.say("You take a hot shower in the locker room and change into clean clothes.")

    # ---- Kitchen tab ------------------------------------------------------------
    def build_kitchen(self):
        sc_win, box = self._page_box("kitchen_title", "kitchen_info")
        self.meal_combo, _ = self._combo(box, "Meal:", ["Breakfast", "Lunch", "Dinner", "Snack"],
                                         "Choose which meal to see recipes for")
        self.meal_combo.connect("changed", lambda _c: (self.refresh_kitchen(), self._section_sound(
            daily_life.MEAL_SOUNDS.get(self._meal()))))
        self.recipe_list = self._list(box, "Recipes", "Choose a recipe and press Enter or Cook it", 180, self.cook_selected)
        self._button_row(box, [
            ("Cook it", "Cook the selected recipe, pressing a key for each step", self.cook_selected),
            ("Put it on today's menu", "Make the selected recipe today's breakfast, lunch or dinner", self.menu_selected),
            ("Cook the next meal on my menu", "The clock picks breakfast, lunch or dinner", self.cook_from_menu),
            ("Hear today's menu", "Say what is on today's menu", lambda: self.say("Today's menu. " + daily_life.menu_text(self.data))),
        ])
        self._task_area(box, "kitchen", "Cooking in progress")
        self.build_cafe_section(box)    # 2.28.2: Cook for Yourself and Your Family
        self.build_cookschool(box)      # 2.35.0: cooking classes
        return sc_win

    # ---- 2.35.0: cooking classes on the Kitchen tab --------------------------------
    def build_cookschool(self, box):
        self._heading(box, "Cooking classes: learn a cuisine from a real chef, three classes each:")
        self.cook_classes = self._list(box, "Cooking classes", "Choose a cuisine, then press Enter or Take the next cooking class",
                                       150, self.cookschool_class)
        self.cook_classes.connect("row-selected", self._cookschool_selected)
        self._button_row(box, [("Take the next cooking class", "Pay for the next class and cook along step by step",
                                self.cookschool_class)])
        self._task_area(box, "cookschool", "Cooking class in progress")
        self._heading(box, "Dishes you learned to cook:")
        self.cook_dishes = self._list(box, "Dishes you can cook", "Choose a dish, then press Enter or Cook this dish", 90,
                                      self.cookschool_cook)
        self._button_row(box, [("Cook this dish", "Buy the ingredients and cook it step by step. You eat it, and the leftovers go in the fridge",
                                self.cookschool_cook)])

    def _cookschool_selected(self, _l, _r):
        if getattr(self, "_cook_filling", False):
            return
        self._refresh_cook_dishes()
        self._section_sound("cook_timer")

    def _cuisine(self):
        row = self.cook_classes.get_selected_row()
        return crafts.COOKING[row.get_index() if row is not None else 0]

    def refresh_cookschool(self):
        if not hasattr(self, "cook_classes"):
            return
        self._cook_filling = True
        try:
            self._fill_list(self.cook_classes, crafts.cooking_rows(self.data))
        finally:
            self._cook_filling = False
        self._refresh_cook_dishes()

    def _refresh_cook_dishes(self):
        c = self._cuisine()
        dishes = crafts.project_choices(self.data, c["id"])
        self._fill_list(self.cook_dishes, [f"{name}: ingredients ${crafts.MATERIALS[lv]}." for lv, name in dishes]
                        or [f"Pass the Beginner {c['name']} class to cook your first dish."])

    def cookschool_class(self):
        if getattr(self, "task", None) is not None:
            return self.say("Finish what you are doing first, or press Escape to stop it.")
        c = self._cuisine()
        ok, msg, title, steps = crafts.start_class(self.data, c["id"])
        if not ok:
            return self.say(msg)
        if self.snd():
            self.sound.scene("room_kitchen", 0.2, loop=True)

        def done(_t, cid=c["id"]):
            text = crafts.finish_class(self.data, cid)
            self.track("cook")
            if self.snd():
                self.sound.later(400, self.sound.fanfare)
            return text
        self.save()
        self.refresh_cookschool()
        self._start_task("cookschool", daily_life.new_task("cookschool", c["id"], title, steps), done, intro=msg)
        return True

    def cookschool_cook(self):
        if getattr(self, "task", None) is not None:
            return self.say("Finish what you are doing first, or press Escape to stop it.")
        c = self._cuisine()
        dishes = crafts.project_choices(self.data, c["id"])
        if not dishes:
            return self.say(f"Take the Beginner {c['name']} class first.")
        row = self.cook_dishes.get_selected_row()
        lv = dishes[row.get_index() if row is not None and row.get_index() < len(dishes) else 0][0]
        ok, msg, title, steps = crafts.start_project(self.data, c["id"], lv)
        if not ok:
            return self.say(msg)
        if self.snd():
            self.sound.scene("room_kitchen", 0.2, loop=True)

        def done(_t, cid=c["id"], lv=lv):
            text = crafts.finish_dish(self.data, cid, lv)
            self.track("cook")
            if self.snd():
                self.sound.later(400, lambda: self.sound.effect_named("eat_meal", 0.6))
            return text
        self.save()
        self.refresh_cookschool()
        self._start_task("cookschool", daily_life.new_task("cookschool", c["id"], title, steps), done, intro=msg)
        return True

    def _meal(self):
        return daily_life.MEALS[max(0, self.meal_combo.get_active())] if hasattr(self, "meal_combo") else "breakfast"

    def refresh_kitchen(self):
        if not hasattr(self, "recipe_list"):
            return
        self.refresh_cookschool()
        dl = self._daily()
        now = daily_life.game_now(self.data)
        self.kitchen_title.set_text(f"Kitchen  -  {daily_life.time_words(now)}, {daily_life.meal_for_time(now)} time")
        self.kitchen_info.set_text(
            f"You feel {daily_life.hunger_words(dl['hunger'])} (hunger {dl['hunger']} of 100). "
            f"Today's menu: {daily_life.menu_text(self.data)} "
            + (f"Last meal: {dl['last_meal']}." if dl["last_meal"] else ""))
        self._fill_list(self.recipe_list, [
            f"{r['name']}: {len(r['steps'])} steps, groceries {money(r['cost'])}." for r in daily_life.recipes_for(self._meal())])

    def _cook(self, r):
        if self.trip:
            return self.say("Stop driving first.")
        if self._daily()["commute"]["place"] != "home" or self._daily()["commute"]["stage"] != "inside":
            return self.say("You need to be inside at home to cook. Drive home and walk inside on the Drive tab.")
        if not self._checkout(r["cost"], f"Groceries for {r['name']}"):
            return False
        if self.snd():
            self.sound.scene("room_kitchen", 0.2, loop=True)

        def done(_t, r=r):
            self.track("cook")
            return daily_life.finish_meal(self.data, r, self.data["life"]) + self._paid_note()

        self._start_task("kitchen", daily_life.cook_task(r), done, intro=f"Let's make {r['name'].lower()}.")
        return True

    def cook_selected(self):
        row = self.recipe_list.get_selected_row()
        if row is None:
            return self.say("Choose a recipe first.")
        return self._cook(daily_life.recipes_for(self._meal())[row.get_index()])

    def menu_selected(self):
        row = self.recipe_list.get_selected_row()
        if row is None:
            return self.say("Choose a recipe first.")
        meal = self._meal()
        if meal == "snack":
            return self.say("The daily menu has breakfast, lunch and dinner. Choose one of those meals.")
        ok, msg = daily_life.set_menu(self.data, meal, daily_life.recipes_for(meal)[row.get_index()]["id"])
        if ok and self.snd():
            self.sound.effect_named("class_writing", 0.5)
        self.save()
        self.refresh_kitchen()
        self.say(msg)

    def cook_from_menu(self):
        return self._cook(daily_life.next_menu_recipe(self.data))

    # ---- Home Office tab ------------------------------------------------------
    def build_office(self):
        sc_win, box = self._page_box("office_title", "office_info")
        self._button_row(box, [
            (f"Set up a home office ({money(daily_life.HOME_OFFICE_PRICE)})", "Buy " + daily_life.HOME_OFFICE_ITEMS, self.office_buy),
            ("Turn the computer on or off", "Power the home office computer on or off", self.office_power),
            ("Work from home shift", "Work your shift at the computer, a key for each step", self.office_wfh),
            ("Check email", "Read your email", self.office_email),
            ("Take a _cab to work", "A taxi picks you up at home and drives you to work, so you can work your shift on site",
             self.office_cab),
        ])
        self._task_area(box, "office", "Computer work in progress")
        self._heading(box, "Apply for jobs online:")
        srow = Gtk.Box(spacing=8)
        slab = Gtk.Label.new_with_mnemonic("Search jobs:")
        self.office_search = Gtk.SearchEntry()
        slab.set_mnemonic_widget(self.office_search)
        name_widget(self.office_search, "Search jobs", "Type a job title, employer or IT. The list updates as you type.")
        self.office_search.connect("search-changed", lambda _e: self.refresh_office(announce=True))
        self.office_search.connect("activate", lambda _e: self.office_jobs.grab_focus())
        srow.pack_start(slab, False, False, 0)
        srow.pack_start(self.office_search, True, True, 0)
        box.pack_start(srow, False, False, 0)
        self.office_jobs = self._list(box, "Online job listings", "Select a job and press Enter or Apply online", 200, self.office_apply)
        self._button_row(box, [("Apply online", "Fill in the application, then a video interview", self.office_apply)])
        self.office_apps = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.office_apps, False, False, 0)
        return sc_win

    def _office_roles(self):
        q = " ".join(self.office_search.get_text().lower().split()) if hasattr(self, "office_search") else ""
        roles = [r for r in EMPLOYMENT_ROLES]
        if q:
            roles = [r for r in roles if q in r["title"].lower() or q in r["employer"].lower()
                     or q in city_life.role_category(r) or (q == "remote" and daily_life.remote_ok(r))]
        return roles

    def refresh_office(self, announce=False):
        if not hasattr(self, "office_jobs"):
            return
        dl = self._daily()
        role = find_role(self.data["employment"].get("role_id")) if self.data["employment"].get("hired") else None
        self.office_title.set_text(f"Home Office  -  computer {'on' if dl['computer_on'] else 'off'}")
        if not dl["home_office"]:
            info = f"No home office yet. Set one up for {money(daily_life.HOME_OFFICE_PRICE)}: {daily_life.HOME_OFFICE_ITEMS}."
        else:
            info = "Your home office has " + daily_life.HOME_OFFICE_ITEMS + "."
        if role:
            info += (f" Your job as {role['title']} can be done from home." if daily_life.remote_ok(role)
                     else f" Your job as {role['title']} is on site. Drive to work on the Drive tab.")
        info += f" Work from home shifts: {dl['wfh_shifts']}."
        self.office_info.set_text(info)
        roles = self._office_roles()
        self._office_shown = roles
        rows = []
        for r in roles:
            tag = "Degree needed: " + r["degree"] + ". " if r.get("degree") and not has_degree_for_role(self.data, r) else ""
            rows.append(f"{r['title']} at {r['employer']}, {money(degree_pay(self.data, r['pay']))} per shift. "
                        + ("Remote OK. " if daily_life.remote_ok(r) else "") + tag)
        self._fill_list(self.office_jobs, rows or ["No jobs match your search."])
        apps = dl["applications"]
        self.office_apps.set_text("Applications sent: " + ("; ".join(apps[:5]) + "." if apps else "none yet."))
        if announce:
            q = self.office_search.get_text().strip()
            names = ", ".join(r["title"] for r in roles[:3])
            self.say(f"{len(roles)} jobs match {q}. {names}." if q else f"Showing all {len(roles)} jobs.", urgent=False)

    def _need_computer(self):
        dl = self._daily()
        if not dl["home_office"]:
            self.say(f"Set up a home office first, for {money(daily_life.HOME_OFFICE_PRICE)}.")
            return False
        if dl["commute"]["place"] != "home" or dl["commute"]["stage"] != "inside":
            self.say("Your home office is at home. Drive home and walk inside first.")
            return False
        if not dl["computer_on"]:
            self.say("Turn the computer on first.")
            return False
        return True

    def office_buy(self):
        dl = self._daily()
        if dl["home_office"]:
            return self.say("You already have a home office.")
        if not self._checkout(daily_life.HOME_OFFICE_PRICE, "Home office setup"):
            return False
        dl["home_office"] = True
        if self.snd():
            self._play_seq([("cash", 0), ("build_hammer", 900), ("computer_on", 2600)])
        self.save()
        self.refresh_all()
        self.say("The delivery crew sets up your home office: " + daily_life.HOME_OFFICE_ITEMS + "." + self._paid_note())
        return True

    def office_power(self):
        dl = self._daily()
        if not dl["home_office"]:
            return self.say("Set up a home office first.")
        dl["computer_on"] = not dl["computer_on"]
        if self.snd():
            self.sound.effect_named("computer_on" if dl["computer_on"] else "mouse_click", 0.7)
            if dl["computer_on"]:
                self.sound.scene("room_desk", 0.2, loop=True)
        self.save()
        self.refresh_office()
        self.say("The computer starts up. You are at your desk." if dl["computer_on"] else "You shut down the computer.")

    def office_email(self):
        if not self._need_computer():
            return
        apps = self._daily()["applications"]
        if self.snd():
            self._play_seq([("mouse_click", 0), ("notification", 500)])
        msg = (f"You have {len(apps)} job applications sent. The latest: {apps[0]}." if apps
               else "No new email. Apply for a job below.")
        self.say(msg)

    def office_wfh(self):
        if not self.check_not_handcuffed():
            return False
        if not self._need_computer():
            return False
        emp = self.data["employment"]
        if not emp.get("hired"):
            return self.say("You do not have a job yet. Apply for one below.")
        role = find_role(emp.get("role_id"))
        if not daily_life.remote_ok(role):
            return self.say(f"Your job as {emp['role_title']} has to be done on site. Drive to work on the Drive tab.")

        def done(_t):
            res = complete_career_shift(self.data)
            self._daily()["wfh_shifts"] += 1
            if self.snd():
                self.sound.later(300, self.sound.bank_atm if res.get("deposit") else self.sound.cash)
            return "You worked from home. " + res["msg"]

        self._start_task("office", daily_life.wfh_task(role), done, intro="You put on your headset.")
        return True

    def office_apply(self):
        if not self._need_computer():
            return False
        row = self.office_jobs.get_selected_row()
        roles = getattr(self, "_office_shown", [])
        if row is None or row.get_index() >= len(roles):
            return self.say("Choose a job first.")
        role = roles[row.get_index()]
        emp = self.data["employment"]
        if emp.get("hired") and emp.get("role_id") == role["id"]:
            return self.say(f"You already work as a {role['title']}.")
        if not has_degree_for_role(self.data, role):
            return self.say(f"This job needs a {role['degree']}. Earn it on the Classes tab (Alt+R).")

        def done(_t, role=role):
            daily_life.record_application(self.data, role, today_str())
            GLib.timeout_add(1500, lambda: (self._video_interview(role) and False))
            if self.snd():
                self.sound.later(900, lambda: self.sound.effect_named("notification", 0.7))
            return f"Application sent to {role['employer']}. An email arrives: they want a video interview right now."

        self._start_task("office", daily_life.apply_task(role), done, intro=f"You open the listing for {role['title']}.")
        return True

    def _video_interview(self, role):
        if self.snd():
            self.sound.effect_named("phone_ring", 0.7)
        if not self.run_interview(role):
            self.save()
            self.refresh_all()
            return False
        ok, msg = hire_career_role(self.data, role)
        if ok and self.snd():
            self.sound.job_hired()
        self.save()
        self.refresh_all()
        self.say(getattr(self, "_interview_note", "") + msg)
        return ok

    # ---- 2.42.0: the AI Work tab (Ctrl+Y): everything the bots and Sona AI do, each on a tab of its own ----
    def my_homes(self):
        """[(id, name)] of the homes you rent or own."""
        h = self.data["home"]
        return [(x["id"], x["name"]) for x in all_homes(self.data)
                if x["id"] in h.get("owned", []) or (x["id"] == "apt" and h.get("apt_rented"))]

    AI_PARTS = (("workers", "Worker Bots", "computer_on_2"), ("cleaners", "Cleaner Bots", "vacuum"),
                ("helis", "AI Helicopters", "heli_land"), ("vehicles", "Vehicle Delivery", "dealer_lock"),
                ("missions", "Missions and Achievements", "arcade_win"))

    def build_ai_work(self):
        self.ai_nb = Gtk.Notebook()
        name_widget(self.ai_nb, "AI Work tabs", ", ".join(title for _k, title, _s in self.AI_PARTS))
        builders = (self.build_worker_bots, self.build_cleaner_bots, self.build_ai_helis, self.build_ai_vehicles,
                    self.build_ai_missions)
        self.ai_pages = {}
        for (key, title, _sound), builder in zip(self.AI_PARTS, builders):
            self.ai_pages[key] = builder()
            self.ai_nb.append_page(self.ai_pages[key], Gtk.Label(label=title))
        self.ai_nb.connect("switch-page", self._ai_part_switched)
        return self.ai_nb

    def _ai_part_switched(self, _nb, _page, num):
        if hasattr(self, "data") and self.snd():
            self.sound.effect_named(self.AI_PARTS[num][2], 0.5)

    def open_ai_work(self, key):
        self.notebook.set_current_page(self.notebook.page_num(self.pages["aiwork"]))
        num = [p[0] for p in self.AI_PARTS].index(key)
        self.ai_nb.set_current_page(num)
        self.say(f"AI Work. {self.AI_PARTS[num][1]}.")

    # ---- the bots do your missions (ai_missions.py)
    def build_ai_missions(self):
        sc_win, box = self._page_box("aim_title", "aim_info")
        self.aim_bots = self._list(box, "Worker bots for missions", "Choose a bot. Enter sends it, or calls it back", 190,
                                   self.aim_enter)
        self.aim_job_combo, _ = self._combo(box, "What it should do:", [n for _i, n in ai_missions.JOBS],
                                            "Which list the chosen bot works on")
        self._button_row(box, [
            ("Send this bot", "The chosen bot does things from your list, one every five minutes", self.aim_send),
            ("Call this bot back", "The chosen bot goes back to its own work for pay", self.aim_back),
        ])
        self._heading(box, "Today's missions:")
        self.aim_missions = self._list(box, "Today's missions", "Three missions for today and how far along they are", 100)
        self._heading(box, "Today's achievements:")
        self.aim_ach = self._list(box, "Today's achievements", "Four achievements to earn today", 110)
        self._heading(box, "The mission you started:")
        self.aim_mission = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.aim_mission, False, False, 0)
        return sc_win

    def refresh_ai_missions(self):
        if not hasattr(self, "aim_mission"):
            return
        self.aim_title.set_text("Missions and Achievements")
        self.aim_info.set_text(ai_missions.summary(self.data))
        self._fill_list(self.aim_bots, [ai_missions.line(self.data, b) for b in bots.WORKERS])
        self._fill_list(self.aim_missions, goals_story.daily_mission_rows(self.data))
        self._fill_list(self.aim_ach, goals_story.daily_ach_rows(self.data))
        self.aim_mission.set_text(goals_story.mission_status(self.data) if self.data["goals"]["mission"] else
                                  "No mission running. Start one on the Goals, Missions and Story tab, Control D.")

    def _aim_bot(self):
        row = self.aim_bots.get_selected_row()
        return bots.WORKERS[row.get_index()] if row is not None else None

    def aim_enter(self):
        b = self._aim_bot()
        return self.aim_back() if b and (bots.have(self.data, b["id"]) or {}).get("job") else self.aim_send()

    def aim_send(self):
        b = self._aim_bot()
        if b is None:
            return self.say("Choose a worker bot in the list first.")
        ok, msg = ai_missions.send(self.data, b["id"], ai_missions.JOBS[max(0, self.aim_job_combo.get_active())][0])
        return self._bot_done(ok, msg, b["sound"], voice=bots.voice(b["id"], "hi") if ok else None)

    def aim_back(self):
        b = self._aim_bot()
        if b is None:
            return self.say("Choose a worker bot in the list first.")
        return self._bot_done(*ai_missions.call_back(self.data, b["id"]), "computer_on")

    def check_ai_missions(self):
        voices = []
        lines, rewards = ai_missions.update(self.data, voices=voices)
        for text in lines:
            self.notify(text)
            self.say(text, urgent=False)
        for text in voices[:1]:
            self.bot_say(text)
        self._tell_goals(rewards)

    def build_worker_bots(self):
        sc_win, box = self._page_box("bots_title", "bots_info")
        self.worker_bots = self._list(box, "Worker bots", "Choose a bot. Enter collects its pay, or hires it", 190,
                                      self.worker_bot_enter)
        self._button_row(box, [
            ("Hire worker bot for a day", "Pay for one day. Hire again to add a day", lambda: self.bot_get("worker", False)),
            ("Buy worker bot", "Pay once, and the bot is yours to keep", lambda: self.bot_get("worker", True)),
            ("Collect pay", "Take the pay of the chosen bot and send it out again", self.bot_collect),
            ("Collect pay from all bots", "Take the pay of all your worker bots", self.bot_collect_all),
        ])
        return sc_win

    def build_cleaner_bots(self):
        sc_win, box = self._page_box("cleaners_title", "cleaners_info")
        self.cleaner_bots = self._list(box, "Cleaner bots", "Choose a bot. Enter has it clean now, or hires it", 120,
                                       self.cleaner_bot_enter)
        self._button_row(box, [
            ("Hire cleaner bot for a day", "Pay for one day. Hire again to add a day", lambda: self.bot_get("cleaner", False)),
            ("Buy cleaner bot", "Pay once, and the bot is yours to keep", lambda: self.bot_get("cleaner", True)),
            ("Clean now", "The chosen bot cleans right away", self.bot_clean),
        ])
        self.bot_homes = self._list(box, "Your homes", "Choose the apartment or house for the chosen cleaner bot", 110,
                                    self.bot_assign)
        self._button_row(box, [
            ("Look after this home", "The chosen cleaner bot looks after the chosen home from now on", self.bot_assign),
        ])
        return sc_win

    def refresh_bots(self):
        if not hasattr(self, "bot_homes"):
            return
        homes = self.my_homes()
        self.bots_title.set_text("Worker Bots")
        self.cleaners_title.set_text("Cleaner Bots")
        self.cleaners_info.set_text(bots.CLEANER_INFO)
        self.bots_info.set_text(bots.summary(self.data, []))
        self._fill_list(self.worker_bots, [bots.line(self.data, b, homes) for b in bots.WORKERS])
        self._fill_list(self.cleaner_bots, [bots.line(self.data, b, homes) for b in bots.CLEANERS])
        self._fill_list(self.bot_homes, [bots.home_text(self.data, h, n) for h, n in homes]
                        or ["You have no home yet. Rent the apartment or buy a home on the Home tab."])
        self.refresh_home_clean()
        self.refresh_ai_missions()

    def _chosen_bot(self, kind):
        lst, all_bots = ((self.worker_bots, bots.WORKERS) if kind == "worker" else (self.cleaner_bots, bots.CLEANERS))
        row = lst.get_selected_row()
        return all_bots[row.get_index()] if row is not None else None

    def _bot_done(self, ok, msg, *sounds, voice=None):
        if ok and self.snd():
            for i, name in enumerate(sounds):
                self.sound.later(1 + i * 900, lambda name=name: self.sound.effect_named(name, 0.6))
        if ok:
            self.save()
            self.refresh_all()
        self.say(msg)
        self.bot_say(voice, msg)
        return ok

    def bot_get(self, kind, buy):
        b = self._chosen_bot(kind)
        if b is None:
            return self.say(f"Choose a {kind} bot in the list first.")
        ok, msg = bots.get_bot(self.data, b["id"], buy, self.my_homes(), self.data["home"].get("active", "apt"))
        return self._bot_done(ok, msg, "cash", b["sound"], voice=bots.voice_for(self.data, b["id"], "get", ok))

    def worker_bot_enter(self):
        b = self._chosen_bot("worker")
        return self.bot_collect() if b and bots.have(self.data, b["id"]) else self.bot_get("worker", False)

    def cleaner_bot_enter(self):
        b = self._chosen_bot("cleaner")
        return self.bot_clean() if b and bots.have(self.data, b["id"]) else self.bot_get("cleaner", False)

    def bot_collect(self):
        b = self._chosen_bot("worker")
        if b is None:
            return self.say("Choose a worker bot in the list first.")
        ok, msg = bots.collect(self.data, b["id"])
        return self._bot_done(ok, msg, "cash", voice=bots.voice_for(self.data, b["id"], "collect", ok))

    def bot_collect_all(self):
        mine = [b["id"] for b in bots.WORKERS if bots.waiting_pay(self.data, b["id"])]
        ok, msg = bots.collect_all(self.data)
        return self._bot_done(ok, msg, "cash", voice=bots.voice(random.choice(mine), "work") if mine else None)

    def bot_clean(self, b=None):
        b = b or self._chosen_bot("cleaner")
        if b is None:
            return self.say("Choose a cleaner bot in the list first.")
        ok, msg = bots.clean_now(self.data, b["id"], self.my_homes(), self.data["home"].get("active", "apt"))
        return self._bot_done(ok, msg, b["sound"], voice=bots.voice_for(self.data, b["id"], "clean", ok))

    def bot_assign(self):
        b, row, homes = self._chosen_bot("cleaner"), self.bot_homes.get_selected_row(), self.my_homes()
        if b is None:
            return self.say("Choose a cleaner bot in the list first.")
        if row is None or row.get_index() >= len(homes):
            return self.say("Choose one of your homes first.")
        ok, msg = bots.assign(self.data, b["id"], homes[row.get_index()][0], homes)
        return self._bot_done(ok, msg, "computer_on", voice=bots.voice_for(self.data, b["id"], "assign", ok))

    # ---- 2.41.0: AI helicopters (Ctrl+Shift+H) and vehicle delivery ------------
    def build_ai_helis(self):
        sc_win, box = self._page_box("heli_title", "heli_info")
        self.heli_list = self._list(box, "AI helicopters", "Choose one. Enter flies yours to the chosen city, or buys it", 150,
                                    self.heli_enter)
        self.heli_city_combo, _ = self._combo(box, "Fly to:", sorted(CITIES), "The city your helicopter takes you to")
        self._button_row(box, [
            ("Buy this helicopter", "Pay for the chosen helicopter with cash", self.heli_buy),
            ("Fly there", "The chosen helicopter flies you to the chosen city", self.heli_fly),
            ("Fly there with cargo", "Take a delivery along and get paid", lambda: self.heli_fly(True)),
            ("Charge this helicopter", f"{money(ai_garage.CHARGE_PRICE)} for each percent of battery", self.heli_charge),
            ("Sell this helicopter", "Sell it for 60 percent of its price", self.heli_sell),
        ])
        return sc_win

    def build_ai_vehicles(self):
        sc_win, box = self._page_box("aig_title", "aig_info")
        self._heading(box, "Order a vehicle, delivered by Sona AI:")
        self.aig_cars = self._list(box, "Vehicles Sona AI can bring", "Choose a vehicle. Enter orders it", 200, self.aig_order)
        self.aig_deal_combo, _ = self._combo(box, "Buy or try:", [n for _i, n in ai_garage.DEALS],
                                             "Buy it, or try it for three days and then return it or buy it")
        self.aig_way_combo, _ = self._combo(
            box, "How you get it:", [w["name"] + (f", {money(w['fee'])}" if w["fee"] else "") for w in ai_garage.WAYS],
            "It drives itself to you, a cargo helicopter brings it, or you pick it up")
        self._button_row(box, [("Order this vehicle", "Pay, and Sona AI sends it or gets it ready", self.aig_order)])
        self._heading(box, "Your vehicles from Sona AI:")
        self.aig_mine = self._list(box, "Your vehicles from Sona AI", "On their way, on trial, or bought in the last seven days", 110,
                                   self.aig_drive)
        self._button_row(box, [
            ("Pick up my vehicle", "Get every vehicle that is ready for you", self.aig_pick_up),
            ("Return this vehicle", "It drives itself back. Bought ones give all of the price back. Also cancels an order",
             self.aig_return),
            ("Buy the one I am trying", "Pay the rest of the price and keep it", self.aig_keep),
            ("Drive it now", "Make it your active vehicle", self.aig_drive),
        ])
        return sc_win

    def _aig_cars(self):
        """What Sona AI can bring: the dealership's vehicles and the electric ones, without those you have."""
        cars = [(v[1], v[3]) for v in world_more.VEHICLES] + [(e[1], e[2]) for e in market.EVS]
        return cars, [t[0] for t in TRUCKS]

    def refresh_aigarage(self):
        if not hasattr(self, "aig_mine"):
            return
        cars, trucks = self._aig_cars()
        self.heli_title.set_text("AI Helicopters")
        self.heli_info.set_text(ai_garage.summary(self.data) + f" You are in {self.data['city']}.")
        self.aig_title.set_text("Vehicle Delivery")
        self.aig_info.set_text(ai_garage.VEHICLE_INFO + f" Cash {money(self.data['money'])}.")
        self._fill_list(self.heli_list, [ai_garage.heli_line(self.data, h) for h in ai_garage.HELIS])
        orders = ai_garage.state(self.data)["orders"]
        self._aig_shown = [c for c in cars if not ai_garage.owns(self.data, trucks, c[0]) and c[0] not in orders]
        self._fill_list(self.aig_cars, [ai_garage.car_line(*c) for c in self._aig_shown] or ["You have every vehicle there is."])
        self._aig_rows = ai_garage.my_rows(self.data, trucks)
        self._fill_list(self.aig_mine, [r[1] for r in self._aig_rows] or ["No vehicles from Sona AI right now."])

    def _aig_done(self, ok, msg, sounds=(), voice=None):
        if ok:
            self._play_seq(list(sounds))
            self.data["fuel"] = min(self.data.get("fuel", 0), self.tank_size()) if not self.trip else self.data["fuel"]
            self.save()
            self.refresh_all()
        self.say(msg)
        self.bot_say(voice, msg)
        return ok

    def _heli(self):
        row = self.heli_list.get_selected_row()
        return ai_garage.HELIS[row.get_index()] if row is not None else None

    def heli_enter(self):
        h = self._heli()
        return self.heli_fly() if h and h["id"] in ai_garage.state(self.data)["helis"] else self.heli_buy()

    def heli_buy(self):
        h = self._heli()
        if h is None:
            return self.say("Choose a helicopter in the list first.")
        ok, msg = ai_garage.buy_heli(self.data, h["id"])
        return self._aig_done(ok, msg, [("cash", 0), ("heli_land", 1000)], bots.voice(h["id"], "mine") if ok else None)

    def heli_sell(self):
        h = self._heli()
        if h is None:
            return self.say("Choose a helicopter in the list first.")
        return self._aig_done(*ai_garage.sell_heli(self.data, h["id"]), [("cash", 0)])

    def heli_charge(self):
        h = self._heli()
        if h is None:
            return self.say("Choose a helicopter in the list first.")
        return self._aig_done(*ai_garage.charge_heli(self.data, h["id"]), [("computer_on", 0), ("cash", 900)])

    def heli_fly(self, cargo=False):
        h, dest, here = self._heli(), self.heli_city_combo.get_active_text(), self.data["city"]
        if h is None:
            return self.say("Choose a helicopter in the list first.")
        if self.trip:
            return self.say("Finish your drive before you fly.")
        if not self.check_not_handcuffed():
            return False
        mine = h["id"] in ai_garage.state(self.data)["helis"]
        ok, msg = ai_garage.fly_heli(self.data, h["id"], dest, city_distance(here, dest) if dest != here else 0, cargo)
        if ok:
            if self.data["home"].get("inside") and self._active_home()["city"] != dest:
                self.data["home"].update({"inside": False, "room": 0})
            self.new_jobs()
            if self.snd():
                self.sound.hush()
                self.sound.later(11000, lambda d=dest: self._tab_key() == "aiwork" and not self.trip and
                                 self.sound.scene(PLACE_SOUNDS.get(d, "outdoors"), 0.26, loop=True))
        return self._aig_done(ok, msg, [("heli_start", 0), ("heli_fly", 3000), ("heli_land", 7500)] + ([("cash", 9500)] if cargo else []),
                              bots.voice(h["id"], "work" if ok else "wait") if mine and dest != here else None)

    def aig_order(self):
        row = self.aig_cars.get_selected_row()
        if row is None or row.get_index() >= len(self._aig_shown):
            return self.say("Choose a vehicle in the list first.")
        cars, trucks = self._aig_cars()
        name = self._aig_shown[row.get_index()][0]
        ok, msg = ai_garage.order(self.data, cars, trucks, name, ai_garage.DEALS[max(0, self.aig_deal_combo.get_active())][0],
                                  ai_garage.WAYS[max(0, self.aig_way_combo.get_active())]["id"])
        self._aig_done(ok, msg, [("cash", 0), ("computer_on", 900)])
        if ok:
            self._aig_wait()
        return ok

    def _aig_wait(self):
        """Look again when the next vehicle is due (also once a minute, in life_checks)."""
        due = ai_garage.next_due(self.data)
        if due is not None:
            GLib.timeout_add(max(200, int((due - time.time()) * 1000) + 200), self.check_aigarage)

    def check_aigarage(self):
        news = ai_garage.update(self.data, self._aig_cars()[1], busy=bool(self.trip))
        for text, what in news:
            self._play_seq({"arrived": [("veh_ev_bolt", 0), ("dealer_lock", 2500)], "heli": [("heli_land", 0), ("dealer_lock", 4000)],
                            "ready": [("phone_text", 0)], "gone": [("veh_ev_bolt", 0)]}[what])
            self.notify(text, None)
            self.say(text, urgent=False)
            self.bot_say(bots.voice(*{"arrived": ("valet", "hi"), "heli": ("heli", "work"), "ready": ("valet", "ready"),
                                      "gone": ("valet", "bye")}[what]), text)
        if news:
            self.save()
            self.refresh_all()
            self._aig_wait()
        return False

    def _aig_mine(self):
        row = self.aig_mine.get_selected_row()
        rows = getattr(self, "_aig_rows", [])
        return rows[row.get_index()][0] if row is not None and row.get_index() < len(rows) else None

    def aig_pick_up(self):
        ok, msg = ai_garage.pick_up(self.data, self._aig_cars()[1])
        return self._aig_done(ok, msg, [("dealer_door", 0), ("keys_jingle", 1500)])

    def aig_return(self):
        name = self._aig_mine()
        if name is None:
            return self.say("Choose one of your vehicles from Sona AI first.")
        if self.trip:
            return self.say("Finish your drive first.")
        had = ai_garage.owns(self.data, self._aig_cars()[1], name)
        ok, msg = ai_garage.give_back(self.data, self._aig_cars()[1], name)
        return self._aig_done(ok, msg, [("veh_ev_bolt", 0), ("cash", 2500)] if had else [("cash", 0)],
                              bots.voice("valet", "bye") if ok and had else None)

    def aig_keep(self):
        name = self._aig_mine()
        if name is None:
            return self.say("Choose the vehicle that you are trying first.")
        return self._aig_done(*ai_garage.keep(self.data, *self._aig_cars(), name), [("cash", 0), ("dealer_lock", 1000)])

    def aig_drive(self):
        name, trucks = self._aig_mine(), self._aig_cars()[1]
        if name is None or not ai_garage.owns(self.data, trucks, name):
            return self.say("Choose a vehicle that has already come to you.")
        if self.trip:
            return self.say("Finish your drive first.")
        i = trucks.index(name)
        self.data["truck"] = i
        self.data["fuel"] = min(self.data.get("fuel", 0), TRUCKS[i][5]) or TRUCKS[i][5]
        return self._aig_done(True, f"The {name} is now your active vehicle. It is ready on the Drive tab.",
                              [(vehicle_sound_kind(i), 0)])

    def refresh_home_clean(self):
        if not hasattr(self, "home_clean_label"):
            return
        hid = self.data["home"].get("active", "apt")
        name = dict(self.my_homes()).get(hid)
        self.home_clean_label.set_text(bots.home_text(self.data, hid, name) if name else
                                       "Cleaner bots can look after your apartment or house once you have one.")
        self.home_clean_btn.set_sensitive(bool(name and bots.cleaners_of(self.data, hid)))

    def home_clean_now(self):
        hid = self.data["home"].get("active", "apt")
        mine = bots.cleaners_of(self.data, hid)
        if not mine:
            return self.say("No cleaner bot looks after this home. Hire or buy one on the AI Work tab, Control Y.")
        return self.bot_clean(mine[-1])         # the strongest one

    # ---- 2.29.0: Aqua Sona and Sona Cleaning Services tab (Ctrl+U) ---------------
    def build_cleaning(self):
        sc_win, box = self._page_box("cleaning_title", "cleaning_info")
        self.cleaning_jobs = self._list(box, "Cleaning jobs", "Select a job and press Enter or Get hired", 170,
                                        self.cleaning_hire)
        self._button_row(box, [
            ("Get hired", "A short interview, then you work for Aqua Sona or Sona Cleaning Services", self.cleaning_hire),
            ("Work in person", "The work van takes you to the customer, then a key for each step", self.cleaning_shift),
            ("Work from home", "Aqua Sona only: repair systems and set up new ones remotely from your home office",
             self.cleaning_wfh),
        ])
        self._task_area(box, "cleaning", "Cleaning job in progress")
        return sc_win

    def refresh_cleaning(self):
        if not hasattr(self, "cleaning_jobs"):
            return
        self.cleaning_title.set_text(cleaning_jobs.TAB_TITLE)
        self.cleaning_info.set_text(cleaning_jobs.summary(self.data))
        emp = self.data["employment"]
        rows = []
        for r in cleaning_jobs.ROLES:
            mine = " Your job now." if emp.get("hired") and emp.get("role_id") == r["id"] else ""
            rows.append(f"{r['title']} at {r['employer']}, {money(degree_pay(self.data, r['pay']))} per shift. "
                        f"{r['desc'].split(' $')[0]}{mine}")
        self._fill_list(self.cleaning_jobs, rows)

    def cleaning_hire(self, *_a):
        if not self.check_not_handcuffed():
            return False
        row = self.cleaning_jobs.get_selected_row()
        role = cleaning_jobs.ROLES[row.get_index()] if row is not None else None
        if role is None:
            return self.say("Choose a cleaning job in the list first.")
        emp = self.data["employment"]
        if emp.get("hired") and emp.get("role_id") == role["id"]:
            return self.say(f"You already work as a {role['title']} at {role['employer']}. Press Work in person.")
        if not self.run_interview(role):
            self.save()
            self.refresh_all()
            return False
        ok, msg = hire_career_role(self.data, role)
        if ok and self.snd():
            self.sound.job_hired()
        self.save()
        self.refresh_all()
        self.say(getattr(self, "_interview_note", "") + msg)
        return ok

    def cleaning_shift(self, *_a):
        if not self.check_not_handcuffed():
            return False
        if not cleaning_jobs.is_cleaning_job(self.data):
            return self.say("Get hired by Aqua Sona or Sona Cleaning Services first. Choose a job and press Get hired.")
        role = find_role(self.data["employment"]["role_id"])

        def done(_t):
            res = complete_career_shift(self.data)
            if self.snd() and res.get("ok"):
                self.sound.later(300, self.sound.bank_atm if res.get("deposit") else self.sound.cash)
            return res["msg"]

        title = ("In-person service visit for Aqua Sona" if role["employer"] == cleaning_jobs.AQUA
                 else f"Cleaning shift for {role['employer']}")
        task = daily_life.new_task("cleaning", role["id"], title, cleaning_jobs.shift_steps(role))
        self._start_task("cleaning", task, done, intro=f"The {role['employer']} van honks outside.")
        return True

    def cleaning_wfh(self, *_a):
        """2.29.3: Aqua Sona jobs can be done from home, like on the Home Office tab."""
        emp = self.data["employment"]
        if not (cleaning_jobs.is_cleaning_job(self.data) and emp.get("employer") == cleaning_jobs.AQUA):
            return self.say("Only Aqua Sona jobs can be done from home. Get hired by Aqua Sona first.")
        self.notebook.set_current_page(self.notebook.page_num(self.pages["office"]))
        return self.office_wfh()

    # ---- clock, top bar, captions and online players ----------------------------
    def refresh_topbar(self):
        if not hasattr(self, "topbar"):
            return
        dl = self._daily()
        now = daily_life.game_now(self.data)
        c = dl["commute"]
        where = daily_life.place_name(c["place"], self._employer())
        state = {"inside": "inside", "at_vehicle": "by your vehicle", "seated": "in your vehicle",
                 "running": "in your vehicle, engine on"}[c["stage"]]
        if self.trip:
            state, where = "driving", self.trip.job["to"]
        self.topbar.set_text(f"{daily_life.time_words(now)}, {now.strftime('%A')}  |  {money(self.data['money'])} cash  |  "
                             f"{where}, {state}  |  {daily_life.hunger_words(dl['hunger']).capitalize()}  |  "
                             f"{life_world.energy_meter(self.data['life']['energy'])}")
        self.energy_bar.set_value(life_world.clamp(self.data["life"]["energy"]))

    def say_clock(self):
        self.say(daily_life.clock_text(self.data))

    def add_caption(self, text):
        if not hasattr(self, "captions"):
            return
        self._caption_lines = ([f"{daily_life.game_now(self.data).strftime('%H:%M')}  {text}"]
                               + getattr(self, "_caption_lines", []))[:8]
        self.captions.set_text("\n".join(self._caption_lines))

    def apply_captions(self):
        if hasattr(self, "captions"):
            self.captions.set_visible(bool(self.data["settings"].get("captions")))

    def daily_tick(self, dt):
        self._daily_acc = getattr(self, "_daily_acc", 0.0) + dt
        if self._daily_acc < 20:
            return
        self._daily_acc = 0.0
        before = self._daily()["hunger"]
        h = daily_life.hunger_tick(self.data)
        if before >= 30 > h and not self.trip:
            self.say("Your stomach growls. You are getting hungry. Cook something on the Kitchen tab, Alt+X.", urgent=False)
        self.refresh_topbar()
        self.check_online_players()

    def check_online_players(self):
        me = self.data.get("driver", "")
        if not me:
            return
        self._roster()       # keeps your own "last seen" fresh for other players
        now_ts = time.time()
        online = {p["name"] for p in everyone_joined(me) if p["name"] != me and "joined" in p
                  and life_world.online_status(p, now_ts, me)}
        prev = getattr(self, "_online_seen", None)
        self._online_seen = online
        if prev is None:
            return
        for name in sorted(online - prev):
            add_notification(self.data, f"{name} came online.")
            if self.data["settings"].get("online_alerts", True):
                if self.snd():
                    self.sound.effect_named("friend_request", 0.6)
                if not self.trip:
                    self.say(f"{name} came online.", urgent=False)
        if online != prev:
            self.save()
            if hasattr(self, "friends_list"):
                self.refresh_friends()
            self.refresh_notifications()


class FamilyWorkPages:
    """2.18.0: the Work Day and Children tabs, every player on the Friends tab, music for every tab
    and every concert, and an uncompressed sound for every tab and every category."""

    # ---- music --------------------------------------------------------------
    def _tab_key(self):
        page = self.notebook.get_nth_page(self.notebook.get_current_page())
        return next((k for k, p in self.pages.items() if p is page), "")

    def _music_volume(self):
        return max(0, min(100, int(self.data["settings"].get("music_volume", 30)))) / 100 * 0.6

    def _concert_volume(self):
        return max(0.3, min(0.9, self._music_volume() * 2))

    def update_music(self, key=None):
        """Play the music for the tab you are on (no music while you drive or listen to an audiobook)."""
        if not hasattr(self, "music") or self.concert_on:
            return
        key = key or self._tab_key()
        bp = getattr(self, "book_player", None)
        if not self.data["settings"].get("music", True) or self.trip or (bp is not None and bp.playing):
            self.music.stop()
            return
        hol = self.mall_holiday() if key == "mall" else None
        if hol:
            songs = holidays.HOLIDAYS[hol]["music"]
            cyc = getattr(self.music, "cycle", None)
            start = getattr(self, "_carol_start", -1)
            if start < 0 or not isinstance(cyc, list) or set(cyc) != set(songs) or not self.music.playing:
                start += 1      # a different song first on each visit
            self._carol_start = start % len(songs)
            self.music.play(holidays.playlist(hol, self._carol_start), self._music_volume(), loop=True, cycle=True)
            return
        slug = music_world.music_for_tab(key)
        if slug:
            self.music.play(slug, self._music_volume(), loop=True)
        else:
            self.music.stop()

    def _music_watch(self):
        """Once a second: the music stops when you drive and comes back when you stop."""
        if self.trip:
            if self.music.playing:
                self.concert_on = False
                self.music.stop()
        elif not self.concert_on and not self.music.playing and self.data["settings"].get("music", True):
            self.update_music()
        return True

    def toggle_music(self):
        on = not self.data["settings"].get("music", True)
        if hasattr(self, "music_check") and self.music_check.get_active() != on:
            self.music_check.set_active(on)    # calls set_setting
        else:
            self.set_setting("music", on)
        self.say("Music on." if on else "Music off. Sound effects still play. Press Control M to turn music back on.")

    def _music_setting_changed(self, key, value):
        if key == "music":
            if value:
                self.update_music()
            else:
                self.concert_on = False
                self.music.stop()
        elif key == "music_volume":
            self.music.set_volume(self._concert_volume() if self.concert_on else self._music_volume())

    # ---- concerts -------------------------------------------------------------
    def _selected_concert(self):
        row = self.concert_list.get_selected_row() if hasattr(self, "concert_list") else None
        return city_life.CONCERTS[row.get_index()] if row is not None else None

    def start_concert_music(self, concert):
        """Country plays country, jazz plays jazz, and so on. Plays the whole song, then the crowd cheers."""
        if not self.snd() or not self.data["settings"].get("music", True):
            return
        songs = music_world.concert_music(concert)
        self.concert_on = True
        self.music.stop()
        self.sound.later(2500, lambda: self.concert_on and self.music.play(
            songs, self._concert_volume(), loop=False, on_done=lambda: self._concert_over(concert)))

    def _concert_over(self, concert):
        self.concert_on = False
        if self.snd():
            self.sound.effect_named("applause", 0.7)
        self.say(f"{concert['artist']} takes a bow. The crowd cheers for more! The concert is over.", urgent=False)
        GLib.timeout_add(4000, lambda: (self.update_music() and False))

    def concert_preview(self):
        c = self._selected_concert()
        if c is None:
            return self.say("Choose a concert first.")
        if not self.data["settings"].get("music", True):
            return self.say("Music is off. Turn it on in Settings or with Ctrl+M.")
        songs = music_world.concert_music(c)
        self.concert_on = True
        self.music.play(songs[:1], self._concert_volume(), loop=False, seconds=15,
                        on_done=self._preview_over)
        self.say(f"A 15 second preview of {c['artist']}, {c['genre']}: {music_world.track_title(songs[0])}.")
        return True

    def _preview_over(self):
        self.concert_on = False
        self.update_music()

    def leave_concert(self):
        if not self.concert_on:
            return self.say("You are not at a concert right now.")
        self.concert_on = False
        self.music.stop()
        self.update_music()
        self.say("You leave the concert and head back out.")
        return True

    # ---- a sound for every category ------------------------------------------
    def connect_combo_sounds(self):
        self._combo_pop = {}
        for name in music_world.COMBO_SOUNDS:
            combo = getattr(self, name, None)
            if combo is None:
                continue
            combo.connect("notify::popup-shown", lambda _c, _p, n=name: self._combo_pop.__setitem__(n, time.monotonic()))
            combo.connect("changed", lambda c, n=name: self._combo_changed(c, n))

    def _combo_changed(self, combo, name):
        """Only when you choose: not when the game refills the list by itself."""
        chosen = (combo.has_focus() or combo.get_property("popup-shown")
                  or time.monotonic() - self._combo_pop.get(name, 0) < 1.0)
        if chosen and self.snd():
            snd = music_world.combo_sound(name, combo.get_active())
            if snd:
                self.sound.effect_named(snd, 0.55)

    # ---- Work Day tab -----------------------------------------------------------
    def build_workday(self):
        sc_win, box = self._page_box("workday_title", "workday_info")
        self._heading(box, "Get to work and back home:")
        self._button_row(box, [
            ("Drive to work", "Walk out, get in, drive to work, park and walk inside. Every step plays its own sound",
             lambda: self.workday_drive("work")),
            ("Drive home", "Walk out to your car, drive home, park and walk inside",
             lambda: self.workday_drive("home")),
        ])
        self._heading(box, "Your shift:")
        self._button_row(box, [
            ("Start shift", "Clock in at the time clock and start working", self.workday_start_shift),
            ("End shift", "Clock out and get paid for your shift", self.workday_end_shift),
        ])
        self._heading(box, "Recent shifts:")
        self.workday_log = self._list(box, "Recent shifts", "Your last shifts, with the times you clocked in and out", 140)
        return sc_win

    def refresh_workday(self):
        if not hasattr(self, "workday_info"):
            return
        self.workday_title.set_text("Work Day")
        place = daily_life.commute_status(self.data, self.truck_def()[0], self._employer())
        self.workday_info.set_text(family_work.workday_status(self.data, place))
        log = family_work.ensure_workday(self.data)["log"]
        self._fill_list(self.workday_log, log or ["No shifts yet. Drive to work, then press Start shift."])

    def _run_steps(self, steps, done=None):
        def nxt(rest):
            if not rest:
                if done:
                    done()
                return False
            if not self.commute_step(rest[0]):
                return False
            GLib.timeout_add(3600 if rest[0] in ("walk_out", "walk_in") else 2800, nxt, rest[1:])
            return False
        nxt(list(steps))

    def workday_drive(self, dest):
        """One button: out the door, into the car, an easy drive, park, and inside."""
        if self.trip:
            return self.say("You are already driving.")
        if not self.check_not_handcuffed():
            return False
        if dest == "work" and not self.data["employment"].get("hired"):
            return self.say("You do not have a job yet. Get hired on the Jobs tab (Alt+J) first.")
        w = family_work.ensure_workday(self.data)
        if dest == "home" and w["on_shift"] and w["where"] == "work":
            return self.say("You are still on shift. Press End shift before you drive home.")
        c = self._daily()["commute"]
        where = daily_life.place_name(dest, self._employer())
        park = ["turn_off", "get_out", "walk_in"]
        if c["place"] == dest:
            steps = {"running": park, "seated": park[1:], "at_vehicle": park[2:], "inside": []}[c["stage"]]
            if not steps:
                return self.say(f"You are already inside at {where}.")
            self._run_steps(steps, done=self.refresh_workday)
            return True
        order = {"inside": ["walk_out", "get_in", "start"], "at_vehicle": ["get_in", "start"],
                 "seated": ["start"], "running": []}[c["stage"]]
        self.dest_combo.set_active([k for k, _n in daily_life.DESTINATIONS].index(dest))

        def drive():
            if self.start_commute(True):
                GLib.timeout_add(7600, lambda: self._run_steps(park, done=self.refresh_workday) or False)

        self._run_steps(order, done=drive)
        return True

    def workday_start_shift(self):
        if not self.check_not_handcuffed():
            return False
        c = self._daily()["commute"]
        role = find_role(self.data["employment"].get("role_id"))
        onsite = daily_life.onsite_today(self.data, today_str())
        home_remote = c["place"] == "home" and c["stage"] == "inside" and bool(role) and daily_life.remote_ok(role)
        ok, msg = family_work.start_shift(self.data, onsite, home_remote)
        if ok and self.snd():
            seq = [("card_tap", 0), ("shift_bell", 800)]
            if role and role.get("sound"):
                seq.append((role["sound"], 2800))
            self._play_seq(seq)
        if ok:
            self.journal_record(f"Started a shift as {self.data['employment'].get('role_title')}.", kind="work")
            self.save()
        self.refresh_workday()
        self.say(msg)
        return ok

    def workday_end_shift(self):
        w = family_work.ensure_workday(self.data)
        where = w.get("where")
        ok, msg, _minutes = family_work.end_shift(self.data)
        if not ok:
            return self.say(msg)
        res = complete_career_shift(self.data)
        if res["ok"]:
            msg += " " + res["msg"]
            if where == "work" and daily_life.onsite_today(self.data, today_str()):
                bonus = round(res["pay"] * daily_life.ONSITE_BONUS, 2)
                self.data["money"] += bonus
                self.data["stats"]["earned"] += bonus
                msg += f" You worked on site: {money(bonus)} in-person bonus, in cash."
            elif where == "home":
                self._daily()["wfh_shifts"] += 1
        else:
            msg += " " + res["msg"]
        if self.snd():
            self.sound.effect_named("shift_bell", 0.6)
            if res["ok"]:
                self.sound.later(1500, self.sound.bank_atm if res.get("deposit") else self.sound.cash)
        self.save()
        self.refresh_all()
        self.say(msg)
        return True

    # ---- Children tab ------------------------------------------------------------
    def build_children(self):
        sc_win, box = self._page_box("children_title", "children_info")
        self.child_combo, _ = self._combo(box, "Child:", ["No children yet"], "Choose which child to care for")
        self.child_combo.connect("changed", lambda _c: self.refresh_child_details())
        self.child_details = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.child_details, False, False, 0)
        self._heading(box, "Care for this child:")
        self._button_row(box, [(a[1], a[2], (lambda aid=a[0]: self.child_care(aid))) for a in family_work.CHILD_CARE])
        self._heading(box, "More:")
        self._button_row(box, [
            ("Care for all my children", "Feed, bathe, read to and play with every child at once", self.life_care_children),
            ("Children's checkup", "Go to the hospital on the Town Plaza tab for a children's checkup", self.children_checkup),
            ("School for my children", "Enroll your children in school on the Town Plaza tab", self.children_school),
        ])
        self._heading(box, "Every child:")
        self.children_list = self._list(box, "Every child", "Each child, their age and their care today", 140)
        return sc_win

    def _kids(self):
        return self.data.get("children", [])

    def _selected_kid(self):
        kids = self._kids()
        i = self.child_combo.get_active() if hasattr(self, "child_combo") else -1
        return kids[i] if 0 <= i < len(kids) else None

    def refresh_children(self):
        if not hasattr(self, "children_list"):
            return
        page = self.pages.get("children") if hasattr(self, "pages") else None
        show = family_work.show_children_tab(self.data)
        if page is not None and page.get_visible() != show:
            page.set_visible(show)
        kids = self._kids()
        names = [k["name"] for k in kids] or ["No children yet"]
        if names != getattr(self, "_child_names", None):
            self._child_names = names
            keep = max(0, self.child_combo.get_active())
            self.child_combo.remove_all()
            for n in names:
                self.child_combo.append_text(n)
            self.child_combo.set_active(min(keep, len(names) - 1))
        self.children_title.set_text(f"Children ({len(kids)})")
        if kids:
            self.children_info.set_text("Choose a child, then feed, bathe, read, play and more. "
                                        "Each kind of care helps once a day.")
        else:
            self.children_info.set_text("Your baby is on the way! After the baby is born (Pregnancy tab, Alt+Y), "
                                        "you care for your children here.")
        today = today_str()
        self._fill_list(self.children_list, [
            family_work.child_summary(k, life_world.child_stage(k), today) for k in kids] or ["No children yet."])
        self.refresh_child_details()

    def refresh_child_details(self):
        if not hasattr(self, "child_details"):
            return
        kid = self._selected_kid()
        if kid is None:
            self.child_details.set_text("No children yet.")
            return
        self.child_details.set_text(family_work.child_summary(kid, life_world.child_stage(kid), today_str()))

    def child_care(self, action_id):
        kid = self._selected_kid()
        if kid is None:
            return self.say("You do not have any children yet.")
        ok, msg, seq = family_work.care_for_child(kid, action_id, life_world.child_stage(kid), today_str())
        if ok:
            self._play_seq(seq)
            self.data["life"]["mental"] = life_world.clamp(self.data["life"]["mental"] + 1)
            self.save()
            self.refresh_children()
            self.refresh_family()
        self.say(msg)
        return ok

    def children_checkup(self):
        self.notebook.set_current_page(self.notebook.page_num(self.pages["town"]))
        services = life_world.HOSPITAL["services"]
        idx = next((i for i, s in enumerate(services) if "hildren" in s["name"]), 0)
        self.hospital_combo.set_active(idx)
        self.hospital_combo.grab_focus()
        self.say("Town Plaza. The children's checkup is chosen. Press Visit the hospital.")

    def children_school(self):
        self.notebook.set_current_page(self.notebook.page_num(self.pages["town"]))
        self.say("Town Plaza. Press Enroll my children to start school.")

    # ---- Friends: every player, online and offline ---------------------------------
    def build_all_players(self, box):
        self.allp_title = Gtk.Label(xalign=0)
        self.allp_title.get_style_context().add_class("hud")
        box.pack_start(self.allp_title, False, False, 4)
        self.players_filter_combo, _ = self._combo(box, "Show:", [n for _k, n in family_work.PLAYER_FILTERS],
                                                   "Every player, only online players, or only offline players")
        self.players_filter_combo.connect("changed", lambda _c: self.refresh_all_players(announce=True))
        self.all_players_list = Gtk.ListBox()
        name_widget(self.all_players_list, "All players, online and offline",
                    "Every Open World player, online first, then offline with when they were last seen")
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(160)
        sc.add(self.all_players_list)
        box.pack_start(sc, False, True, 0)

    def refresh_all_players(self, announce=False):
        if not hasattr(self, "all_players_list"):
            return
        me = self.data.get("driver", "")
        query = self.player_search.get_text() if hasattr(self, "player_search") else ""
        now_ts = time.time()
        players = life_world.search_players(everyone_joined(me), query)
        which = family_work.PLAYER_FILTERS[max(0, self.players_filter_combo.get_active())][0]
        rows, n_on, n_off = family_work.all_players_rows(
            players, me, self.data.get("friends", []), self.data.get("spouse"),
            lambda p: life_world.online_status(p, now_ts, me), now_ts, which)
        self.allp_title.set_text(f"All players: {n_on + n_off} ({n_on} online, {n_off} offline)"
                                 + (f", matching \"{query}\"" if query else "") + ":")
        self._fill_list(self.all_players_list, rows or ["No players to show."])
        if announce:
            self.say(f"{len(rows)} players shown. {n_on} online, {n_off} offline.", urgent=False)


class HomeLifePages:
    """2.19.0: the Closet and Put Things Away tabs inside the Home tab."""

    HOME_SUBTABS = ("My Home", "Closet (Ctrl+L)", "Put Things Away (Ctrl+P)", "Nursery", "Playroom")

    def _wrap_home(self, home_page):
        self.home_nb = Gtk.Notebook()
        name_widget(self.home_nb, "Home tabs", "My Home, Closet, and Put Things Away")
        for page, title in zip((home_page, self.build_closet(), self.build_putaway(), self.build_nursery(),
                                self.build_playroom()), self.HOME_SUBTABS):
            self.home_nb.append_page(page, Gtk.Label(label=title))
        self.home_nb.connect("switch-page", self._home_sub_switched)
        return self.home_nb

    def _home_sub_switched(self, _nb, _page, num):
        if hasattr(self, "data") and self.snd():
            self.sound.effect_named(("door_unlock", "hangers", "shopping_bag", "music_box", "toy_squeak")[num], 0.5)

    def open_home_sub(self, num):
        self.notebook.set_current_page(self.notebook.page_num(self.pages["home"]))
        self.home_nb.set_current_page(num)
        self.say(self.HOME_SUBTABS[num].split(" (")[0] + ". " + (
            home_life.wearing(self.data) if num == 1 else self._bags_text()))

    # ---- Closet -------------------------------------------------------------
    def build_closet(self):
        sc_win, box = self._page_box("closet_title", "closet_info")
        self.outfit_combo, _ = self._combo(box, "Outfit:", ["-"], "Choose what to wear")
        self.shoe_combo, _ = self._combo(box, "Shoes:", ["-"], "Choose your shoes")
        self.closet_detail = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.closet_detail, False, False, 0)
        for combo in (self.outfit_combo, self.shoe_combo):
            combo.connect("changed", lambda c: self._closet_chosen(c))
        self._button_row(box, [
            ("Get dressed", "Put on the outfit and shoes you chose", self.closet_dress),
            ("What am I wearing?", "Hear what you have on", lambda: self.say(home_life.wearing(self.data))),
        ])
        self._heading(box, "Clothes and shoes you bought show up here once they are put away in the closet, "
                           "the dresser or on the shoe rack.")
        return sc_win

    def refresh_closet(self):
        if not hasattr(self, "outfit_combo"):
            return
        h = home_life.ensure(self.data)
        outfits, shoes = home_life.outfits(self.data), home_life.shoes(self.data)
        for combo, items, cur, attr in ((self.outfit_combo, outfits, h["outfit"], "_outfit_names"),
                                        (self.shoe_combo, shoes, h["shoes"], "_shoe_names")):
            names = [f"{n} (for {w})" for n, w in items]
            if names != getattr(self, attr, None):
                setattr(self, attr, names)
                combo.remove_all()
                for n in names:
                    combo.append_text(n)
                combo.set_active(next((i for i, (n, _w) in enumerate(items) if n == cur), 0))
        self.closet_title.set_text("Closet")
        self.closet_detail.set_text(self._closet_detail_text())
        self.closet_info.set_text(home_life.wearing(self.data) + f" {len(outfits)} outfits and {len(shoes)} pairs of shoes.")

    def _closet_detail_text(self):
        o, s = home_life.outfits(self.data), home_life.shoes(self.data)
        oi, si = self.outfit_combo.get_active(), self.shoe_combo.get_active()
        parts = []
        if 0 <= oi < len(o):
            parts.append(f"{o[oi][0]}: {home_life.outfit_detail(o[oi][0])[0]}")
        if 0 <= si < len(s):
            parts.append(f"{s[si][0]}: {home_life.shoe_detail(s[si][0])[0]}")
        return " ".join(parts)

    def _closet_chosen(self, combo):
        if not hasattr(self, "closet_detail"):
            return
        self.closet_detail.set_text(self._closet_detail_text())
        if combo.has_focus() or combo.get_property("popup-shown"):
            items = home_life.outfits(self.data) if combo is self.outfit_combo else home_life.shoes(self.data)
            i = combo.get_active()
            if 0 <= i < len(items):
                detail = (home_life.outfit_detail if combo is self.outfit_combo else home_life.shoe_detail)(items[i][0])
                if self.snd():
                    self.sound.effect_named(detail[1], 0.55)
                self.say(detail[0], urgent=False)

    def closet_dress(self):
        ok, msg, seq = home_life.get_dressed(self.data, self.outfit_combo.get_active(), self.shoe_combo.get_active())
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_closet()
        self.say(msg)
        return ok

    # ---- Put Things Away ------------------------------------------------------
    def build_putaway(self):
        sc_win, box = self._page_box("putaway_title", "putaway_info")
        self._heading(box, "Your shopping bags:")
        self.bags_list = self._list(box, "Shopping bags", "Things you bought. Select one and put it away", 170,
                                    lambda: self.putaway_selected(False))
        self.putaway_place_combo, _ = self._combo(box, "Or put it in:", [p[1] for p in home_life.PLACES],
                                                  "Choose your own place for the selected thing")
        self._button_row(box, [
            ("Put it where it belongs", "Put the selected thing in its usual place", lambda: self.putaway_selected(False)),
            ("Put it in the place I chose", "Put the selected thing in the place chosen above", lambda: self.putaway_selected(True)),
            ("Put everything away", "Unpack every bag and put each thing where it belongs", self.putaway_all),
        ])
        self._heading(box, "Look in a place at home:")
        self.look_place_combo, _ = self._combo(box, "Place:", [p[1] for p in home_life.PLACES], "Choose a place to look in")
        self._button_row(box, [
            ("Look inside", "Open the chosen place and hear what is in it", self.putaway_look),
            ("Take the first thing out", "Take something back out into your bag", self.putaway_take_out),
        ])
        return sc_win

    def _bags_text(self):
        bags = home_life.ensure(self.data)["bags"]
        return (f"{len(bags)} {'thing' if len(bags) == 1 else 'things'} in your shopping bags." if bags
                else "Your shopping bags are empty. Everything is put away.")

    def refresh_putaway(self):
        if not hasattr(self, "bags_list"):
            return
        bags = home_life.ensure(self.data)["bags"]
        self.putaway_title.set_text("Put Things Away")
        self.putaway_info.set_text(self._bags_text())
        self._fill_list(self.bags_list, [f"{b['name']}: goes in the {home_life.PLACE_NAMES[b['place']].lower()}"
                                         for b in bags] or ["Nothing to put away. Things you buy show up here."])

    def putaway_selected(self, chosen):
        row = self.bags_list.get_selected_row()
        idx = row.get_index() if row is not None else 0
        place = home_life.PLACES[max(0, self.putaway_place_combo.get_active())][0] if chosen else None
        ok, msg, seq = home_life.put_away(self.data, idx, place)
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_putaway()
            self.refresh_closet()
        self.say(msg)
        return ok

    def putaway_all(self):
        ok, msg, seq = home_life.put_all_away(self.data)
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_putaway()
            self.refresh_closet()
        self.say(msg)
        return ok

    def putaway_look(self):
        pid, _n, open_s, close_s = home_life.PLACES[max(0, self.look_place_combo.get_active())]
        self._play_seq([(open_s, 0), (close_s, 1800)])
        self.say(home_life.PLACE_DETAILS.get(pid, "") + " " + home_life.look_in(self.data, pid))

    def putaway_take_out(self):
        pid = home_life.PLACES[max(0, self.look_place_combo.get_active())][0]
        things = home_life.ensure(self.data)["stored"].get(pid, [])
        if not things:
            return self.say(home_life.look_in(self.data, pid))
        ok, msg = home_life.take_out(self.data, pid, things[0])
        if ok:
            self._play_seq([("drawer_open", 0), ("shopping_bag", 900)])
            self.save()
            self.refresh_putaway()
            self.refresh_closet()
        self.say(msg)
        return ok


class MorePages:
    """2.20.0: Car Dealership, Playground and Park, Day Care, Nursery and Playroom (Home tabs),
    School for the Blind and Guide Dog School."""

    # ---- Car Dealership ---------------------------------------------------------
    def build_dealership(self):
        sc_win, box = self._page_box("dealer_title", "dealer_info")
        self.dealer_cat_combo, _ = self._combo(box, "Kind of vehicle:", ["All 40 vehicles"] + world_more.DEALER_CATEGORIES,
                                               "Cars, trucks and vans, motorcycles, four wheelers and off-road, farm and yard")
        self.dealer_cat_combo.connect("changed", lambda _c: self.refresh_dealership(keep=False))
        self.dealer_list = self._list(box, "Vehicles for sale", "Select a vehicle. Press Hear it start to hear its own sound", 240,
                                      self.dealer_hear)
        self.dealer_color_combo, _ = self._combo(box, "Color:", mall_world.COLORS["vehicle"], "Choose the color of your vehicle")
        self._button_row(box, [
            ("Hear it start", "Hear this vehicle's own engine", self.dealer_hear),
            ("Test drive", "Take it around the block", self.dealer_test_drive),
            ("Buy this vehicle", "Pay for it and take it home in the color you chose", self.dealer_buy),
            ("Drive it now", "Make a vehicle you own your active vehicle", self.dealer_use),
        ])
        return sc_win

    def _dealer_shown(self):
        i = self.dealer_cat_combo.get_active() if hasattr(self, "dealer_cat_combo") else 0
        return [v for v in world_more.VEHICLES if i <= 0 or v[2] == i - 1]

    def _dealer_selected(self):
        row = self.dealer_list.get_selected_row()
        shown = self._dealer_shown()
        return shown[row.get_index()] if row is not None and row.get_index() < len(shown) else None

    def _truck_index(self, v):
        return next(i for i, t in enumerate(TRUCKS) if t[0] == v[1])

    def refresh_dealership(self, keep=True):
        if not hasattr(self, "dealer_list"):
            return
        owned = set(self.data.get("owned", []))
        colors = self.data.get("vehicle_colors", {})
        self.dealer_title.set_text("Open Road Auto Mall: Car Dealership")
        self.dealer_info.set_text(f"40 vehicles, each with its own real engine recording, in 20 colors. "
                                  f"Cash {money(self.data['money'])}.")
        rows = []
        for v in self._dealer_shown():
            i = self._truck_index(v)
            own = f" You own it ({colors.get(str(i), 'factory color')})." if i in owned else ""
            rows.append(f"{v[1]} ({world_more.DEALER_CATEGORIES[v[2]].lower()}) - {money(v[3])}. {v[8]} "
                        f"Top speed {v[4]} km per hour.{own}")
        self._fill_list(self.dealer_list, rows, keep_index=keep)

    def dealer_hear(self):
        v = self._dealer_selected()
        if v is None:
            return self.say("Choose a vehicle first.")
        if self.snd():
            self.sound.hush()
            self.sound.effect_named("veh_" + v[0], 0.8)
        self.say(f"The {v[1]} starts up.", urgent=False)
        return True

    def dealer_test_drive(self):
        v = self._dealer_selected()
        if v is None:
            return self.say("Choose a vehicle first.")
        if self.snd():
            self.sound.hush()
            self._play_seq([("dealer_door", 0), ("seat_belt", 1500), ("veh_" + v[0], 2600)])
        self.say(f"The salesperson hands you the keys. You get in the {v[1]}, buckle up and take it around the block.")
        return True

    def dealer_buy(self):
        v = self._dealer_selected()
        if v is None:
            return self.say("Choose a vehicle first.")
        i = self._truck_index(v)
        if i in self.data.get("owned", []):
            return self.say(f"You already own the {v[1]}.")
        color = mall_world.COLORS["vehicle"][max(0, self.dealer_color_combo.get_active())]
        if not self._checkout(v[3], f"a {color} {v[1]}"):
            return False
        self.data.setdefault("owned", []).append(i)
        self.data.setdefault("vehicle_colors", {})[str(i)] = color
        if self.snd():
            self._play_seq([("cash", 0), ("dealer_lock", 1200), ("veh_" + v[0], 2400)])
        self.save()
        self.refresh_all()
        self.say(f"Congratulations! You bought a {color} {v[1]}. Press Drive it now to make it your active vehicle."
                 + self._paid_note())
        return True

    def dealer_use(self):
        v = self._dealer_selected()
        if v is None:
            return self.say("Choose a vehicle first.")
        i = self._truck_index(v)
        if i not in self.data.get("owned", []):
            return self.say(f"You do not own the {v[1]} yet. Buy it first.")
        if self.trip:
            return self.say("Finish your drive first.")
        self.data["truck"] = i
        self.data["fuel"] = min(self.data.get("fuel", 0), TRUCKS[i][5]) or TRUCKS[i][5]
        if self.snd():
            self.sound.effect_named("veh_" + v[0], 0.75)
        self.save()
        self.refresh_all()
        self.say(f"Your {self.data.get('vehicle_colors', {}).get(str(i), '')} {v[1]} is now your active vehicle. "
                 "It is parked outside, ready on the Drive tab.")
        return True

    # ---- Playground and Park --------------------------------------------------
    def build_playground(self):
        sc_win, box = self._page_box("pg_title", "pg_info")
        self._heading(box, "Playground equipment:")
        self.pg_list = self._list(box, "Playground equipment", "Choose something and press Play here", 220, self.pg_play)
        self._button_row(box, [
            ("Play here", "Play on the chosen equipment", self.pg_play),
            ("Listen to my children", "Hear where each of your children is playing", self.pg_listen),
            ("Have a picnic", "Eat lunch at a picnic table with your family", self.pg_picnic),
        ])
        self._heading(box, "Bicycles and the park bike path:")
        self.bike_combo, _ = self._combo(box, "Bicycle:", [f"{b[1]} - {money(b[2])}" for b in world_more.BIKES],
                                         "Choose a bicycle to buy")
        self.bike_color_combo, _ = self._combo(box, "Bike color:", mall_world.COLORS["vehicle"], "Choose the bike's color")
        self._button_row(box, [
            (f"Rent a bike for today ({money(world_more.BIKE_RENT_PRICE)})", "Rent a bike and helmet at the park kiosk", self.bike_rent),
            ("Buy this bike", "Buy the chosen bicycle in the chosen color", self.bike_buy),
            ("Ride the bike path", "Ride the 3 kilometer path around the park", self.bike_ride),
            ("Ring the bell", "Ring your bike bell", lambda: self._play_seq([("bike_bell", 0)])),
        ])
        return sc_win

    def refresh_playground(self):
        if not hasattr(self, "pg_list"):
            return
        b = world_more.ensure_bikes(self.data)
        bikes = [next(x[1] for x in world_more.BIKES if x[0] == o["id"]) for o in b["owned"]]
        self.pg_title.set_text("Playground and Park")
        rented = " You rented a bike today." if b["rented_day"] == today_str() else ""
        self.pg_info.set_text(f"Swings, slides, a merry-go-round, a seesaw, picnic tables and a bike path. "
                              f"Your bikes: {', '.join(bikes) or 'none yet'}.{rented} Bike rides: {b['rides']}.")
        self._fill_list(self.pg_list, [f"{p[1]}: {p[2]}" for p in world_more.PLAYGROUND])

    def pg_play(self):
        row = self.pg_list.get_selected_row()
        if row is None:
            return self.say("Choose something on the playground first.")
        p = world_more.PLAYGROUND[row.get_index()]
        self._play_seq(p[3])
        kids = self.data.get("children", [])
        who = (" with " + " and ".join(k["name"] for k in kids[:4])) if kids else ""
        for k in kids:
            k["care"] = max(20, min(100, int(k.get("care", 85)) + 3))
        self.data["life"]["mental"] = life_world.clamp(self.data["life"]["mental"] + 2)
        self.save()
        self.say(f"{p[1]}{who}: {p[2]}")
        return True

    def pg_listen(self):
        kids = self.data.get("children", [])
        if not kids:
            if self.snd():
                self._play_seq([("pg_kids", 0)])
            return self.say("You sit on a bench and listen to the children playing. You do not have children yet.")
        report = world_more.child_playground_report(kids)
        seq = []
        for _n, _where, s in report:
            seq += s
        self._play_seq(seq)
        self.say("You listen for your children. " + " ".join(f"{n} is laughing on the {w.lower()}." for n, w, _s in report))
        return True

    def pg_picnic(self):
        if not self._checkout(15, "a picnic lunch"):
            return False
        self._play_seq([("silverware", 0), ("eat_meal", 1300), ("pg_kids", 3000)])
        self.data["life"]["energy"] = life_world.clamp(self.data["life"]["energy"] + 10)
        self.save()
        self.say("You spread a picnic at a shady table: sandwiches, fruit and lemonade. The children play nearby."
                 + self._paid_note())
        return True

    def _bike_color(self):
        return mall_world.COLORS["vehicle"][max(0, self.bike_color_combo.get_active())]

    def bike_rent(self):
        ok, msg = world_more.rent_bike(self.data, today_str())
        if ok and not self._checkout(world_more.BIKE_RENT_PRICE, "a bike rental"):
            world_more.ensure_bikes(self.data)["rented_day"] = ""
            return False
        if ok:
            self._play_seq([("bike_bell", 0)])
            self.save()
            self.refresh_playground()
        self.say(msg)
        return ok

    def bike_buy(self):
        b = world_more.BIKES[max(0, self.bike_combo.get_active())]
        if any(o["id"] == b[0] for o in world_more.ensure_bikes(self.data)["owned"]):
            return self.say(f"You already own a {b[1]}.")
        if not self._checkout(b[2], f"a {self._bike_color()} {b[1]}"):
            return False
        _ok, msg, _price = world_more.buy_bike(self.data, b[0], self._bike_color())
        self._play_seq([("cash", 0), ("bike_bell", 900)])
        self.save()
        self.refresh_playground()
        self.say(msg)
        return True

    def bike_ride(self):
        ok, msg, seq = world_more.ride_path(self.data, today_str())
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_playground()
        self.say(msg)
        return ok

    # ---- Day Care ------------------------------------------------------------------
    def build_daycare(self):
        sc_win, box = self._page_box("dc_title", "dc_info")
        self._button_row(box, [
            (f"Drop off my children ({money(world_more.DAYCARE_DAY)} each a day)", "Take your children to day care before work", self.dc_drop),
            ("Pick up my children", "Pick your children up and hear about their day", self.dc_pick),
            ("Visit the classroom", "Listen to the day care classroom", self.dc_visit),
        ])
        return sc_win

    def refresh_daycare(self):
        if not hasattr(self, "dc_info"):
            return
        kids = self.data.get("children", [])
        there = [k["name"] for k in kids if k.get("daycare", {}).get("there")]
        self.dc_title.set_text(world_more.DAYCARE_NAME)
        self.dc_info.set_text("A safe, happy place for your children while you work. "
                              + (f"At day care now: {', '.join(there)}." if there else "Nobody is at day care right now.")
                              + ("" if kids else " You do not have children yet."))

    def dc_drop(self):
        kids = [k for k in self.data.get("children", []) if not k.get("daycare", {}).get("there")]
        if not kids:
            return self.say("No children to drop off." if not self.data.get("children") else "Your children are already at day care.")
        if not self._checkout(world_more.DAYCARE_DAY * len(kids), "day care"):
            return False
        msgs = [world_more.daycare_drop(self.data, k, today_str())[1] for k in kids]
        self._play_seq([("door_open", 0), ("daycare_room", 600), ("door_close", 4000)])
        self.save()
        self.refresh_all()
        self.say(" ".join(msgs) + self._paid_note())
        return True

    def dc_pick(self):
        kids = [k for k in self.data.get("children", []) if k.get("daycare", {}).get("there")]
        if not kids:
            return self.say("Nobody is at day care right now.")
        msgs = [world_more.daycare_pick(self.data, k, today_str())[1] for k in kids]
        self._play_seq([("door_open", 0), ("child_laugh", 900)])
        self.save()
        self.refresh_all()
        self.say(" ".join(msgs))
        return True

    def dc_visit(self):
        if self.snd():
            self.sound.scene("daycare_room", 0.3, loop=True)
        self.say("You peek into the classroom: songs, blocks, finger paint and a cozy nap corner.")

    # ---- Nursery and Playroom (Home tabs) --------------------------------------------
    def build_nursery(self):
        sc_win, box = self._page_box("nursery_title", "nursery_info")
        self.nursery_color_combo, _ = self._combo(box, "Paint color:", world_more.NURSERY_COLORS, "Wall paint color")
        self.nursery_theme_combo, _ = self._combo(box, "Theme:", world_more.NURSERY_THEMES, "Nursery decorating theme")
        self._button_row(box, [
            ("Paint the walls ($80)", "Paint the nursery the chosen color", self.nursery_paint),
            ("Decorate in this theme ($150)", "Decorate with the chosen theme", self.nursery_theme),
            ("Tour the nursery", "Hear what the nursery looks like", lambda: self.say(world_more.nursery_tour(self.data))),
        ])
        self.nursery_item_combo, _ = self._combo(box, "Furniture and decor:",
                                                 [f"{x[1]} - {money(x[2])}" for x in world_more.NURSERY_ITEMS],
                                                 "Something to add to the nursery")
        self._button_row(box, [("Add it to the nursery", "Buy and set up the chosen item", self.nursery_add)])
        self._heading(box, "Clean the nursery:")
        self._button_row(box, [(c[1], c[2], (lambda cid=c[0]: self.nursery_clean(cid))) for c in world_more.NURSERY_CLEAN])
        return sc_win

    def refresh_nursery(self):
        if hasattr(self, "nursery_info"):
            self.nursery_title.set_text("Nursery")
            self.nursery_info.set_text(world_more.nursery_tour(self.data))

    def nursery_paint(self):
        if not self._checkout(80, "nursery paint"):
            return False
        msg = world_more.nursery_paint(self.data, world_more.NURSERY_COLORS[max(0, self.nursery_color_combo.get_active())])
        self._play_seq([("paint_brush", 0), ("paint_brush", 2600)])
        self.save()
        self.refresh_nursery()
        self.say(msg + self._paid_note())
        return True

    def nursery_theme(self):
        if not self._checkout(150, "nursery decorations"):
            return False
        msg = world_more.nursery_theme(self.data, world_more.NURSERY_THEMES[max(0, self.nursery_theme_combo.get_active())])
        self._play_seq([("build_hammer_2", 0), ("page_turn_2", 900), ("music_box", 2200)])
        self.save()
        self.refresh_nursery()
        self.say(msg + self._paid_note())
        return True

    def nursery_add(self):
        it = world_more.NURSERY_ITEMS[max(0, self.nursery_item_combo.get_active())]
        if it[0] in world_more.ensure_rooms(self.data)["nursery"]["items"]:
            return self.say(f"The nursery already has the {it[1].lower()}.")
        if not self._checkout(it[2], it[1].lower()):
            return False
        _ok, msg, _p = world_more.nursery_add(self.data, it[0])
        self._play_seq([(it[3], 0)])
        self.save()
        self.refresh_nursery()
        self.say(msg + self._paid_note())
        return True

    def nursery_clean(self, cid):
        msg, seq = world_more.nursery_clean(self.data, cid, today_str())
        self._play_seq(seq)
        self.save()
        self.refresh_nursery()
        self.say(msg)

    def build_playroom(self):
        sc_win, box = self._page_box("playroom_title", "playroom_info")
        self._button_row(box, [
            (f"Build a playroom ({money(world_more.PLAYROOM_BUILD)})", "Turn the spare room into a playroom", self.playroom_build),
            ("Play in the playroom", "Play with your children in the playroom", self.playroom_play),
        ])
        self.playroom_item_combo, _ = self._combo(box, "Add to the playroom:",
                                                  [f"{x[1]} - {money(x[2])}" for x in world_more.PLAYROOM_ITEMS],
                                                  "Something to add to the playroom")
        self._button_row(box, [("Add it", "Buy and set up the chosen item", self.playroom_add)])
        return sc_win

    def refresh_playroom(self):
        if not hasattr(self, "playroom_info"):
            return
        p = world_more.ensure_rooms(self.data)["playroom"]
        items = [x[1].lower() for x in world_more.PLAYROOM_ITEMS if x[0] in p["items"]]
        self.playroom_title.set_text("Playroom")
        self.playroom_info.set_text(("Your playroom has: " + (", ".join(items) or "nothing yet") + ".") if p["built"]
                                    else "No playroom yet. Build one, then fill it with toys and fun.")

    def playroom_build(self):
        if world_more.ensure_rooms(self.data)["playroom"]["built"]:
            return self.say("Your home already has a playroom.")
        if not self._checkout(world_more.PLAYROOM_BUILD, "building a playroom"):
            return False
        _ok, msg = world_more.playroom_build(self.data)
        self._play_seq([("build_hammer", 0), ("build_saw", 800), ("build_hammer_3", 3200), ("paint_brush", 4200)])
        self.save()
        self.refresh_playroom()
        self.say(msg + self._paid_note())
        return True

    def playroom_add(self):
        it = world_more.PLAYROOM_ITEMS[max(0, self.playroom_item_combo.get_active())]
        p = world_more.ensure_rooms(self.data)["playroom"]
        if not p["built"]:
            return self.say("Build the playroom first.")
        if it[0] in p["items"]:
            return self.say(f"The playroom already has the {it[1].lower()}.")
        if not self._checkout(it[2], it[1].lower()):
            return False
        _ok, msg, _p = world_more.playroom_add(self.data, it[0])
        self._play_seq([(it[3], 0)])
        self.save()
        self.refresh_playroom()
        self.say(msg + self._paid_note())
        return True

    def playroom_play(self):
        ok, msg, seq = world_more.playroom_play(self.data, self.data.get("children", []))
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_all()
        self.say(msg)
        return ok

    # ---- School for the Blind and Guide Dog School --------------------------------
    def build_blindschool(self):
        sc_win, box = self._page_box("bs_title", "bs_info")
        self._heading(box, world_more.BLIND_SCHOOL_NAME + ":")
        self.bs_course_combo, _ = self._combo(box, "Class:", [c[1] for c in world_more.BLIND_COURSES], "Choose a class")
        self._button_row(box, [("Take the next lesson", "Hear the lesson and answer its question", self.bs_lesson)])
        self._heading(box, world_more.GUIDE_DOG_SCHOOL + ":")
        self.gd_combo, _ = self._combo(box, "Dog:", [f"{n}, a {c} {b}: {a}" for n, b, c, a in world_more.GUIDE_DOGS],
                                       "Choose the guide dog you are matched with")
        self._button_row(box, [
            ("Apply to the guide dog school", "Apply and meet the instructors", self.gd_apply),
            ("Be matched with this dog", "Choose the dog above", self.gd_choose),
            ("Next training lesson", "Train with your guide dog", self.gd_lesson),
            ("Walk with my guide dog", "Go for a walk together", self.gd_walk),
        ])
        return sc_win

    def refresh_blindschool(self):
        if not hasattr(self, "bs_info"):
            return
        b, g = world_more.ensure_blind(self.data)
        self.bs_title.set_text("School for the Blind and Guide Dogs")
        dog = (f"Your guide dog: {g['dog']}, {g.get('breed', '')}. Training lessons {len(g['lessons'])} of "
               f"{len(world_more.GUIDE_TRAINING)}." + (" Graduated!" if g["graduated"] else "")) if g["dog"] else \
            ("You applied to the guide dog school. Choose your dog." if g["applied"] else "No guide dog yet.")
        self.bs_info.set_text(f"Certificates: {', '.join(b['certificates']) or 'none yet'}. {dog}")

    def bs_lesson(self):
        c = world_more.BLIND_COURSES[max(0, self.bs_course_combo.get_active())]
        lesson = world_more.course_lesson(self.data, c[0])
        if lesson is None:
            return self.say(f"You already finished {c[1]}. Choose another class.")
        self._play_seq(c[2])
        options = [lesson[2], lesson[3], lesson[4]]
        random.shuffle(options)
        pick = self._ask_choice(c[1], lesson[1], options, intro=lesson[0])
        if pick is None:
            return self.say("Lesson stopped.")
        ok, msg = world_more.answer_lesson(self.data, c[0], options[pick])
        if self.snd():
            self.sound.effect_named("ding" if ok else "warning", 0.6)
        self.save()
        self.refresh_blindschool()
        self.say(msg)
        return ok

    def gd_apply(self):
        ok, msg = world_more.guide_apply(self.data)
        if ok:
            self._play_seq([("door_open", 0), ("dog_bark_4", 1200)])
            self.save()
            self.refresh_blindschool()
        self.say(msg)
        return ok

    def gd_choose(self):
        ok, msg = world_more.guide_choose(self.data, max(0, self.gd_combo.get_active()))
        if ok:
            self._play_seq([("dog_bark_4", 0), ("pet_adopt", 1000)])
            self.save()
            self.refresh_blindschool()
        self.say(msg)
        return ok

    def gd_lesson(self):
        ok, msg, seq = world_more.guide_next_lesson(self.data)
        if ok:
            self._play_seq(seq)
            self.save()
            self.refresh_blindschool()
        self.say(msg)
        return ok

    def gd_walk(self):
        ok, msg, seq = world_more.guide_walk(self.data)
        if ok:
            self._play_seq(seq)
            self.data["life"]["mental"] = life_world.clamp(self.data["life"]["mental"] + 3)
            self.save()
        self.say(msg)
        return ok


class CafeMarketPages:
    """2.28.0: home cooking on the Kitchen tab (2.28.2), the Coffee Shops tab, and the
    Flea Markets and Antique Stores tab. The rules are in cafe_market.py."""

    # ---- Cook for Yourself and Your Family (inside the Kitchen tab) -------------------
    # 2.28.2: home cooking, not a cafe. You must be inside at home, like the rest of the Kitchen.
    def build_cafe_section(self, box):
        self._heading(box, cafe_market.HOME_COOK_NAME)
        self.cafe_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.cafe_info, False, False, 0)
        self._button_row(box, [
            ("Who is hungry?", "Find out who at home is hungry and what they would like", self.cafe_next),
            ("Make it", "Buy the groceries, cook it with a key press for each step, then H to bring it to the table",
             self.cafe_make),
            ("Hear what they asked for", "Say what is waiting to be cooked", self.cafe_hear),
        ])
        self._task_area(box, "cafe", "Home cooking in progress")
        self.cafe_up_list = self._list(box, "Kitchen appliances and comforts",
                                       "Choose an appliance or comfort, then press Enter or Buy for my kitchen", 150,
                                       self.cafe_buy)
        self._button_row(box, [("Buy for my kitchen", "Buy the chosen appliance or comfort with cash", self.cafe_buy)])

    def refresh_cafe(self):
        if not hasattr(self, "cafe_info"):
            return
        self.cafe_info.set_text(cafe_market.home_cook_summary(self.data))
        have = set(cafe_market.ensure_home_cook(self.data)["items"])
        self._fill_list(self.cafe_up_list, [
            f"{u['name']}: " + ("you have it." if u["id"] in have else f"{money(u['price'])}.") + f" {u['about']}"
            for u in cafe_market.HOME_KITCHEN_ITEMS])

    def _at_home_inside(self):
        c = self._daily()["commute"]
        return c["place"] == "home" and c["stage"] == "inside"

    def cafe_next(self):
        if self.trip:
            return self.say("Stop driving first.")
        if not self._at_home_inside():
            return self.say("You need to be inside at home to cook. Drive home and walk inside on the Drive tab.")
        ok, msg = cafe_market.next_request(self.data)
        if ok and self.snd():
            self.sound.scene("room_kitchen", 0.2, loop=True)
            self.sound.effect_named("fridge_open", 0.5)
        self.save()
        self.refresh_cafe()
        self.say(msg + (" Press Make it." if ok else ""))

    def cafe_hear(self):
        req = cafe_market.ensure_home_cook(self.data)["request"]
        self.say(cafe_market.request_words(req) if req else "Nobody is hungry yet. Press Who is hungry.")

    def cafe_make(self):
        if self.trip:
            return self.say("Stop driving first.")
        if not self._at_home_inside():
            return self.say("You need to be inside at home to cook. Drive home and walk inside on the Drive tab.")
        req = cafe_market.ensure_home_cook(self.data)["request"]
        task = cafe_market.request_task(self.data)
        if task is None:
            return self.say("Nobody is hungry yet. Press Who is hungry first.")
        if not self._checkout(cafe_market.request_cost(req), "Groceries"):
            return False
        if self.snd():
            self.sound.scene("room_kitchen", 0.2, loop=True)

        def done(t):
            return cafe_market.finish_request(self.data, t["misses"]) + self._paid_note()

        who = "yourself" if req["who"] == "you" else req["name"]
        self._start_task("cafe", task, done, intro=f"Let's cook for {who}.")
        return True

    def cafe_buy(self):
        row = self.cafe_up_list.get_selected_row()
        if row is None:
            return self.say("Choose an appliance or comfort first.")
        ok, msg = cafe_market.buy_kitchen_item(self.data, cafe_market.HOME_KITCHEN_ITEMS[row.get_index()]["id"])
        if ok and self.snd():
            self.sound.effect_named("register_beep", 0.6)
        self.save()
        self.refresh_all()
        self.say(msg)

    # ---- Coffee Shops tab ------------------------------------------------------
    def build_coffee(self):
        sc_win, box = self._page_box("coffee_title", "coffee_info")
        self.coffee_combo, _ = self._combo(box, "_Coffee shop:", [s["name"] for s in cafe_market.COFFEE_SHOPS],
                                           "Choose a coffee shop in town")
        self.coffee_combo.connect("changed", lambda _c: (self.refresh_coffee(), self._section_sound("shop_bell")))
        self.coffee_list = self._list(box, "Menu", "Choose a drink or snack, then press Enter or Order it", 200,
                                      self.coffee_buy)
        self._button_row(box, [
            ("_Order it", "Buy and enjoy the chosen drink or snack", self.coffee_buy),
            ("Hear my punch card", "How many more until a free one here",
             lambda: self.say(cafe_market.punch_words(self.data, self._coffee_shop()))),
        ])
        return sc_win

    def _coffee_shop(self):
        return cafe_market.COFFEE_SHOPS[max(0, self.coffee_combo.get_active())]

    def refresh_coffee(self):
        if not hasattr(self, "coffee_list"):
            return
        shop = self._coffee_shop()
        self.coffee_title.set_text(f"Coffee Shops  -  {money(self.data['money'])}")
        self.coffee_info.set_text(f"{shop['name']}. {shop['about']} {cafe_market.punch_words(self.data, shop)}")
        texts = []
        for it in shop["items"]:
            p = cafe_market.coffee_price(self.data, shop, it)
            texts.append(f"{it['name']}: {'free with your punch card' if p == 0 else money(p)}. {it['desc']}")
        self._fill_list(self.coffee_list, texts)

    def coffee_buy(self):
        row = self.coffee_list.get_selected_row()
        if row is None:
            return self.say("Choose something from the menu first.")
        shop = self._coffee_shop()
        it = shop["items"][row.get_index()]
        price = cafe_market.coffee_price(self.data, shop, it)
        if price > 0 and not self._checkout(price, it["name"]):
            return False
        msg = cafe_market.enjoy(self.data, shop, it, price)
        if self.snd():
            self.sound.effect_named("register_beep" if price else "shop_bell", 0.6)
            self.sound.effect_named("coffee_pour", 0.6)
        self.save()
        self.refresh_all()
        self.say(msg + (self._paid_note() if price else ""))
        return True

    # ---- Flea Markets and Antique Stores tab ------------------------------------
    def build_fleamarket(self):
        sc_win, box = self._page_box("flea_title", "flea_info")
        self.flea_market_combo, _ = self._combo(
            box, "_Market or store:",
            [f"{m['name']} ({'flea market' if m['kind'] == 'flea' else 'antique store'})" for m in cafe_market.MARKETS],
            "Choose a flea market or an antique store")
        self.flea_vendor_combo, _ = self._combo(box, "_Seller:", [], "Choose a vendor or dealer")
        self.flea_market_combo.connect("changed", lambda _c: self._flea_market_changed())
        self.flea_vendor_combo.connect("changed", lambda _c: (self.refresh_fleamarket(), self._section_sound("shop_bell_2")))
        self.flea_list = self._list(box, "Things for sale", "Choose something, then press Enter or Buy it", 220,
                                    self.flea_buy)
        self._button_row(box, [
            ("_Buy it", "Buy the chosen thing", self.flea_buy),
            ("Make an _offer", "Haggle for a lower price, once for each thing", self.flea_haggle),
            ("Hear about this seller", "Say what this seller sells and if they haggle", self.flea_hear_seller),
        ])
        self._fill_vendors()
        return sc_win

    def _flea_market(self):
        return cafe_market.MARKETS[max(0, self.flea_market_combo.get_active())]

    def _flea_vendor(self):
        m = self._flea_market()
        return m["vendors"][min(len(m["vendors"]) - 1, max(0, self.flea_vendor_combo.get_active()))]

    def _fill_vendors(self):
        self._flea_filling = True
        self.flea_vendor_combo.remove_all()
        for v in self._flea_market()["vendors"]:
            self.flea_vendor_combo.append_text(v["name"])
        self.flea_vendor_combo.set_active(0)
        self._flea_filling = False

    def _flea_market_changed(self):
        self._fill_vendors()
        m = self._flea_market()
        if self.snd():
            self.sound.scene(m["scene"], 0.24, loop=True)
            self._section_sound("shop_door")
        self.refresh_fleamarket()

    def refresh_fleamarket(self):
        if not hasattr(self, "flea_list") or getattr(self, "_flea_filling", False):
            return
        m, v = self._flea_market(), self._flea_vendor()
        self.flea_title.set_text(f"Flea Markets and Antique Stores  -  {money(self.data['money'])}")
        self.flea_info.set_text(cafe_market.market_summary(self.data, m) + f" Seller: {v['name']}. {v['about']}")
        self._fill_list(self.flea_list, [cafe_market.item_words(self.data, m, v, it) for it in v["items"]])

    def _flea_item(self):
        row = self.flea_list.get_selected_row()
        if row is None:
            self.say("Choose something first.")
            return None
        return self._flea_vendor()["items"][row.get_index()]

    def flea_buy(self):
        it = self._flea_item()
        if it is None:
            return False
        m, v = self._flea_market(), self._flea_vendor()
        if cafe_market.is_sold(self.data, m, v, it):
            return self.say(f"The {it['name']} is already sold. Antiques are one of a kind.")
        price = cafe_market.market_price(self.data, m, v, it)
        if not self._checkout(price, it["name"]):
            return False
        msg = cafe_market.bought(self.data, m, v, it, price)
        if self.snd():
            self.sound.effect_named("cash", 0.6)
            self.sound.effect_named("shopping_bag", 0.6)
        self.save()
        self.refresh_all()
        self.say(msg + self._paid_note())
        return True

    def flea_haggle(self):
        it = self._flea_item()
        if it is None:
            return False
        ok, msg = cafe_market.haggle(self.data, self._flea_market(), self._flea_vendor(), it)
        if ok and self.snd():
            self.sound.effect_named("cash", 0.4)
        self.save()
        self.refresh_fleamarket()
        self.say(msg)
        return ok

    def flea_hear_seller(self):
        v = self._flea_vendor()
        deal = (f"They will come down {v['haggle']} percent if you make an offer." if v["haggle"]
                else "Prices are firm here.")
        self.say(f"{v['name']}. {v['about']} {deal}")


# --------------------------------------------------------------------------
# 2.30.0 Server: host an Open World server inside the game, or join one, so
# players on different computers see each other online, text each other and
# send real friend requests. The server itself is ow_server.py (no GTK); the
# network calls are in ow_net.py and never make the window wait.
# --------------------------------------------------------------------------
SERVER_SYNC_SECONDS = 10
SERVER_RETRY_SECONDS = 60       # 2.32.0: try the central or friend's server again after this


class ServerPages:
    """The Server tab (Ctrl+H). Mixed into TruckWindow."""

    def _srv(self):
        s = self.data.setdefault("server", {})
        s.setdefault("url", "")
        s.setdefault("key", ow_net.new_key())
        s.setdefault("host", False)
        s.setdefault("port", ow_server.DEFAULT_PORT)
        s.setdefault("host_name", "")
        s.setdefault("since", {})
        s.setdefault("names", [])
        s.setdefault("last_address", "")
        s.setdefault("apps", {})            # 2.31.0: folder -> host it (True/False); new apps are hosted
        s.setdefault("app_folders", [])     # folders added with "Add a folder"
        s.setdefault("programs", {})        # program id -> share it
        # 2.32.0: how you want to play: alone, host (your computer), central or friend.
        s.setdefault("mode", "host" if s["host"] else ("friend" if s["url"] else "alone"))
        s.setdefault("central", "")         # the central server's address, if you typed one
        return s

    def is_server_player(self, name):
        if not getattr(self, "server_link", None):
            return False
        return name in {p["name"] for p in SERVER_PLAYERS} or name in self._srv()["names"]

    # ---- the page -----------------------------------------------------------
    def build_server(self):
        self.server_link = None
        self.server_host = None
        self._server_timer = 0
        self._server_lost = False
        sc_win, box = self._page_box("server_title", "server_info")
        self.server_title.set_text("Server: Play Together")
        self.server_info.set_text(
            "Play Open World with people on other computers. You choose how: host a server on your own "
            "computer, or connect to the central Open World server, or join a friend's server. On a server "
            "you see who is online, you can text each other on the Bank and Phone tab, and friend requests "
            "go to the real person, who answers them. The server also has a web page that shows who is "
            "online, how to join, and the apps and games it hosts.")
        self._build_play_mode(box)

        self._heading(box, "Host a server on this computer")
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Server name:")
        self.server_name_entry = Gtk.Entry(max_length=60, hexpand=True)
        lab.set_mnemonic_widget(self.server_name_entry)
        name_widget(self.server_name_entry, "Server name", "The name other players see")
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.server_name_entry, True, True, 0)
        box.pack_start(row, False, False, 0)
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Port number:")
        self.server_port_spin = Gtk.SpinButton.new_with_range(1024, 65535, 1)
        lab.set_mnemonic_widget(self.server_port_spin)
        name_widget(self.server_port_spin, "Port number", f"Usually {ow_server.DEFAULT_PORT}. Change it only if "
                                                         "another program uses that port")
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.server_port_spin, False, False, 0)
        box.pack_start(row, False, False, 0)
        self.server_host_buttons = self._button_row(box, [
            ("Start hosting", "Start your own Open World server, so others can join you", self.start_hosting),
            ("Stop hosting", "Stop your server. Everyone on it is disconnected", self.stop_hosting),
            ("Say the address", "Hear the address others type to join your server", self.say_server_address),
            ("Copy the address", "Copy your server's address, to paste it in an email or a text", self.copy_server_address),
            ("Open the web page", "Open your server's web page in your web browser", self.open_server_page),
        ])
        self.server_host_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.server_host_label.set_can_focus(True)
        name_widget(self.server_host_label, "Your server")
        box.pack_start(self.server_host_label, False, False, 0)

        self._build_server_apps(box)

        self._heading(box, "Join a server")
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Server address to join:")
        self.server_addr_entry = Gtk.Entry(hexpand=True, activates_default=False)
        self.server_addr_entry.set_placeholder_text("for example 192.168.1.20:8475")
        lab.set_mnemonic_widget(self.server_addr_entry)
        name_widget(self.server_addr_entry, "Server address to join",
                    "Type the address the host gave you, then press Enter or Join")
        self.server_addr_entry.connect("activate", lambda _e: self.join_server())
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.server_addr_entry, True, True, 0)
        box.pack_start(row, False, False, 0)
        self._button_row(box, [
            ("Join", "Join the server at this address", self.join_server),
            ("Leave the server", "Leave the server and play on your own again", self.leave_server),
            ("Who is online?", "Hear who is online on the server", self.say_server_players),
        ])
        self.server_join_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.server_join_label.set_can_focus(True)
        name_widget(self.server_join_label, "Server connection")
        box.pack_start(self.server_join_label, False, False, 0)
        self.server_list_title = self._heading(box, "Players on the server:")
        self.server_list = self._list(box, "Players on the server", "Everyone who has joined this server, "
                                      "online players first. Use the Friends tab to send a friend request.", 180,
                                      self.say_server_players)
        self._heading(box, "Good to know")
        tips = Gtk.Label(xalign=0, wrap=True, selectable=True, label=(
            "Players on the same Wi-Fi or network can join with the address shown above. Their computer's "
            "firewall must let the game out, and the host's firewall must let the port in. To play with "
            "people anywhere on the internet, the server must run on a computer the internet can reach, "
            "for example with: open-world-server --port 8475 --name \"My Server\". "
            "Each player name can be used by only one person on a server. Your game, money and things stay "
            "on your own computer; the server only knows your name, city, vehicle, what you are doing, "
            "your texts and your friend requests."))
        box.pack_start(tips, False, False, 0)
        self.refresh_server()
        return sc_win

    def refresh_server(self):
        if not hasattr(self, "server_host_label"):
            return
        s = self._srv()
        self.server_mode_label.set_text(self._mode_words())
        if not self.server_name_entry.get_text():
            self.server_name_entry.set_text(s["host_name"] or f"{self.data.get('driver') or 'My'}'s Open World Server")
        if not self.server_host:
            self.server_port_spin.set_value(s["port"])
        if not self.server_addr_entry.get_text() and s.get("last_address"):
            self.server_addr_entry.set_text(s["last_address"])
        if self.server_host:
            addrs = self.server_host.addresses()
            self.server_host_label.set_text(
                f"Your server \"{self.server_host.httpd.name}\" is running. Others join with this address: "
                + " or ".join(addrs) + ". You are on it too. " + self._hosting_words())
        else:
            self.server_host_label.set_text("Your server is not running. Press Start hosting to start it.")
        if self.server_link:
            on = [p for p in SERVER_PLAYERS if p.get("online")]
            state = (" The connection was lost; the game keeps trying." if self._server_lost else "")
            self.server_join_label.set_text(
                f"You are on the server at {self.server_link.url}. {len(on)} of {len(SERVER_PLAYERS)} "
                f"players online.{state}")
        else:
            self.server_join_label.set_text("You are not on a server. You play on your own.")
        me = self.data.get("driver", "")
        self.server_list_title.set_text(f"Players on the server ({len(SERVER_PLAYERS)}):")
        self._fill_list(self.server_list, [
            f"{p['name']}{' (you)' if p['name'] == me else ''}, "
            + ("online" if p.get("online") else "offline") + f", in {p['city']}, driving {p['vehicle']}. {p['status']}"
            for p in SERVER_PLAYERS] or ["Nobody yet. Join or host a server."])

    # ---- hosting ------------------------------------------------------------
    def start_hosting(self, quiet=False):
        self._set_mode("host")
        if self.server_host:
            return self.say("Your server is already running. " + self._address_words())
        s = self._srv()
        name = " ".join(self.server_name_entry.get_text().split()) or "Open World Server"
        port = int(self.server_port_spin.get_value())
        try:
            self.server_host = ow_server.Host(os.path.join(DATA_DIR, "server"), port, name)
        except OSError as e:
            s["host"] = False
            self.save()
            return self.say(f"The server could not start on port {port}. Another program may be using it; "
                            f"choose another port number. ({e.strerror or e})")
        s.update(host=True, port=port, host_name=name)
        self.save()
        if self.snd():
            self.sound.effect_named("notification", 0.6)
        self.notify(f"Your server \"{name}\" is running.", None)
        self.apply_server_apps(quiet=True)
        self.say(f"Your server is running. {self._hosting_words()} {self._address_words()} Joining it now.")
        self.join_server(f"http://127.0.0.1:{self.server_host.port}", quiet=quiet)
        self.refresh_server()

    def stop_hosting(self):
        if not self.server_host:
            return self.say("Your server is not running.")
        if self.server_link and self.server_link.url.startswith("http://127.0.0.1:"):
            self.leave_server(quiet=True)
        self.server_host.stop()
        self.server_host = None
        self._srv()["host"] = False
        if self._srv()["mode"] == "host":
            self._set_mode("alone")
        self.save()
        self.refresh_server()
        self.say("Your server is stopped. Players on it can no longer reach it.")

    def _address_words(self):
        if not self.server_host:
            return "Your server is not running."
        addrs = self.server_host.addresses()
        return "Others join with " + " or ".join(ow_net.spoken_address(a) for a in addrs) + "."

    def say_server_address(self):
        if not self.server_host:
            return self.say("Your server is not running. Press Start hosting first.")
        self.say(self._address_words() + " On their Server tab, they type it in Server address to join, "
                 "then press Join.")

    def copy_server_address(self):
        if not self.server_host:
            return self.say("Your server is not running. Press Start hosting first.")
        addr = self.server_host.addresses()[0]
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(addr, -1)
        self.say(f"Copied {addr}. You can paste it with Ctrl+V.")

    def open_server_page(self):
        url = (self.server_host and f"http://127.0.0.1:{self.server_host.port}/") or \
              (self.server_link and self.server_link.url + "/")
        if not url:
            return self.say("Host or join a server first.")
        try:
            Gtk.show_uri_on_window(self, url, Gdk.CURRENT_TIME)
            self.say("Opening the server's web page in your web browser.")
        except GLib.Error as e:
            self.say(f"The web browser could not open. The page is at {url}. ({e.message})")

    # ---- joining ------------------------------------------------------------
    def _me_now(self):
        if self.trip:
            doing = f"Driving to {self.trip.job.get('to', 'a new town')}"
        elif self.data["law"].get("in_jail"):
            doing = "In jail"
        elif self.data["home"].get("inside"):
            doing = "At home"
        else:
            doing = f"Out and about in {self.data.get('city', 'town')}"
        return {"city": self.data.get("city", "Maple Ridge"), "vehicle": self.truck_def()[0], "status": doing}

    def join_server(self, address=None, quiet=False):
        if address is None:
            self._set_mode("friend")         # the Join button: a friend's server
        me = self.data.get("driver", "")
        if not me:
            return self.say("Choose your player name first.")
        typed = address or self.server_addr_entry.get_text()
        url = ow_net.normalize(typed)
        if not url:
            return self.say("Type the server's address first, for example 192.168.1.20:8475.")
        if self.server_link:
            self.leave_server(quiet=True)
        s = self._srv()
        link = ow_net.Link(url, me, s["key"], GLib.idle_add)
        if not quiet:
            self.say(f"Joining the server at {url}...")

        mode = self._srv()["mode"]

        def done(res, err):
            if err:
                self.say(f"Could not join. {err}" + (" The game tries again every minute."
                                                     if mode in ("central", "friend") else ""))
                self.refresh_server()
                if mode in ("central", "friend"):
                    GLib.timeout_add_seconds(SERVER_RETRY_SECONDS, self._server_retry, mode, url)
                return False
            self.server_link = link
            self._server_lost = False
            s["url"] = url
            if not address:
                s["last_address"] = typed.strip()
            self.save()
            if self.snd():
                self.sound.effect_named("friend_accept", 0.6)
            self.notify(f"You joined the server \"{res.get('name', url)}\".", None)
            if not quiet:
                self.say(f"You joined \"{res.get('name', url)}\". Players on it now see you online, "
                         "and you can text them and be friends.")
            if self._server_timer:
                GLib.source_remove(self._server_timer)
            self._server_timer = GLib.timeout_add_seconds(SERVER_SYNC_SECONDS, self.server_sync)
            self.server_sync()
            self.refresh_server()
            return False
        link.call("/api/hello", dict(self._me_now()), done)

    def leave_server(self, quiet=False):
        if not self.server_link:
            if not quiet:
                self.say("You are not on a server.")
            return
        link, self.server_link = self.server_link, None
        link.call("/api/bye", {})
        if self._server_timer:
            GLib.source_remove(self._server_timer)
            self._server_timer = 0
        SERVER_PLAYERS.clear()
        s = self._srv()
        s["url"] = ""
        s["names"] = []
        self.save()
        self.refresh_server()
        if hasattr(self, "friends_list"):
            self.refresh_friends()
        if not quiet:
            self._set_mode("alone")
            self.say("You left the server. You play on your own again.")

    def server_resume(self):
        """When the game starts, play the way you chose: host, the central server or a friend's."""
        s = self._srv()
        if s["mode"] == "host":
            self.start_hosting(quiet=True)
        elif s["mode"] == "central":
            if self.central_address():
                self.join_server(self.central_address(), quiet=True)
        elif s["mode"] == "friend" and (s["url"] or s["last_address"]):
            self.join_server(s["url"] or s["last_address"], quiet=True)
        return False

    def _server_retry(self, mode, url):
        if self.server_link is None and self._srv()["mode"] == mode and self.data.get("driver"):
            self.join_server(url, quiet=True)
        return False

    # ---- 2.32.0: how do you want to play? -----------------------------------
    PLAY_MODES = [
        ("alone", "Play on my own", "No server. Only the players made by the game."),
        ("host", "Host a server on my computer", "Your computer is the server. Others join with its address."),
        ("central", "Connect to the central Open World server",
         "Play with everyone on the central server, without hosting anything yourself."),
        ("friend", "Join a friend's server", "Type the address your friend gives you."),
    ]

    def central_address(self):
        return ow_net.normalize(self._srv()["central"] or ow_net.CENTRAL_SERVER)

    def _build_play_mode(self, box):
        self._heading(box, "How do you want to play?")
        self._mode_quiet = True
        self.server_mode_radios = {}
        group = None
        for mode, label, tip in self.PLAY_MODES:
            r = Gtk.RadioButton.new_with_mnemonic_from_widget(group, label)
            group = group or r
            name_widget(r, label.replace("_", ""), tip)
            r.connect("toggled", lambda b, m=mode: b.get_active() and not self._mode_quiet and self.set_play_mode(m))
            self.server_mode_radios[mode] = r
            box.pack_start(r, False, False, 0)
        self._mode_quiet = True
        self.server_mode_radios[self._srv()["mode"]].set_active(True)
        self._mode_quiet = False
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic("Central server address:")
        self.central_entry = Gtk.Entry(hexpand=True)
        self.central_entry.set_text(self._srv()["central"] or ow_net.CENTRAL_SERVER)
        self.central_entry.set_placeholder_text("for example https://openworld.example.com")
        lab.set_mnemonic_widget(self.central_entry)
        name_widget(self.central_entry, "Central server address",
                    "The address of the central Open World server. Ask the person who runs Open World Central Server. "
                    "Press Enter to connect")
        self.central_entry.connect("activate", lambda _e: self.use_central_address())
        row.pack_start(lab, False, False, 0)
        row.pack_start(self.central_entry, True, True, 0)
        box.pack_start(row, False, False, 0)
        self.server_mode_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.server_mode_label.set_can_focus(True)
        name_widget(self.server_mode_label, "How you play now")
        box.pack_start(self.server_mode_label, False, False, 0)

    def _set_mode(self, mode):
        """Remember the choice and show it, without starting anything."""
        s = self._srv()
        s["mode"] = mode
        r = getattr(self, "server_mode_radios", {}).get(mode)
        if r is not None and not r.get_active():
            self._mode_quiet = True
            r.set_active(True)
            self._mode_quiet = False

    def use_central_address(self):
        s = self._srv()
        typed = self.central_entry.get_text().strip()
        if typed and not ow_net.normalize(typed):
            return self.say("That is not a server address. It looks like https://openworld.example.com.")
        s["central"] = typed
        self.save()
        if s["mode"] == "central" or typed:
            return self.set_play_mode("central")
        return None

    def set_play_mode(self, mode):
        s = self._srv()
        if mode == "central":
            typed = self.central_entry.get_text().strip()
            if typed != (s["central"] or ow_net.CENTRAL_SERVER) and ow_net.normalize(typed):
                s["central"] = typed
        self._set_mode(mode)
        self.save()
        if mode == "alone":
            if self.server_host:
                self.stop_hosting()
            self.leave_server(quiet=True)
            self.say("You play on your own. No server.")
        elif mode == "host":
            if self.server_link and not self.server_link.url.startswith("http://127.0.0.1:"):
                self.leave_server(quiet=True)
            self.start_hosting()
        elif mode == "central":
            if self.server_host:
                self.stop_hosting()
                self._set_mode("central")
            url = self.central_address()
            if not url:
                self.central_entry.grab_focus()
                self.say("No central server address is set yet. Type it in Central server address and press "
                         "Enter. Ask the person who runs Open World Central Server for it.")
            elif not (self.server_link and self.server_link.url == url):
                self.join_server(url)
        elif mode == "friend":
            if self.server_host:
                self.stop_hosting()
                self._set_mode("friend")
            if self.server_addr_entry.get_text().strip():
                self.join_server()
            else:
                self.server_addr_entry.grab_focus()
                self.say("Type your friend's server address in Server address to join, then press Enter.")
        self.refresh_server()
        return True

    def _mode_words(self):
        s = self._srv()
        mode = s["mode"]
        if mode == "alone":
            return "You play on your own. No server."
        if mode == "host":
            return ("You host a server on your computer." if self.server_host else
                    "You chose to host a server on your computer, but it is not running.")
        where = self.server_link.url if self.server_link else ""
        if mode == "central":
            if not self.central_address():
                return "You chose the central server, but no central server address is set yet."
            return (f"You are connected to the central server at {where}." if where else
                    f"You chose the central server at {self.central_address()}, but you are not connected.")
        return (f"You are on your friend's server at {where}." if where else
                "You chose a friend's server, but you are not connected.")

    def server_shutdown(self):
        if getattr(self, "server_link", None):
            self.server_link.call_now("/api/bye", {})
            self.server_link = None
        if getattr(self, "server_host", None):
            self.server_host.stop()
            self.server_host = None

    # ---- checking in every 10 seconds --------------------------------------
    def server_sync(self):
        link = self.server_link
        if not link:
            self._server_timer = 0
            return False
        s = self._srv()
        body = dict(self._me_now(), since=s["since"].get(link.url, 0))
        link.sync(body, lambda res, err: self._server_synced(link, res, err))
        return True

    def _server_synced(self, link, res, err):
        if link is not self.server_link:
            return False
        if err:
            if not self._server_lost:
                self._server_lost = True
                self.say(f"Lost the connection to the server. The game keeps trying. {err}", urgent=False)
                self.refresh_server()
            return False
        if self._server_lost:
            self._server_lost = False
            self.say("Connected to the server again.", urgent=False)
        now = time.time()
        SERVER_PLAYERS[:] = [{"name": p["name"], "city": p.get("city") or "Open World",
                              "vehicle": p.get("vehicle") or "a car", "status": p.get("status") or "",
                              "joined": p.get("joined") or today_str(), "online": bool(p.get("online")),
                              "last_seen": now - float(p.get("seconds_ago", 0)), "server": True}
                             for p in res.get("players", []) if isinstance(p, dict) and p.get("name")]
        s = self._srv()
        s["names"] = [p["name"] for p in SERVER_PLAYERS]
        s["since"][link.url] = max(int(res.get("latest", 0)), s["since"].get(link.url, 0))
        me = self.data.get("driver", "")
        texts = [t for t in res.get("texts", []) if t.get("to") == me and t.get("from")]
        if texts:
            msgs = city_life.load_messages(MESSAGES_FILE)
            msgs += [{"from": t["from"], "to": me, "text": str(t.get("text", ""))[:ow_server.MAX_TEXT],
                      "time": t.get("time") or now, "read": False} for t in texts]
            city_life.save_messages(MESSAGES_FILE, msgs)
            last = texts[-1]
            if not self.trip:
                self.say(f"New text from {last['from']}: {last['text']}", urgent=False)
            self.check_player_texts()
        for ev in res.get("friends", []):
            self._server_friend_news(ev.get("from", ""), ev.get("action", ""))
        self.save()
        self.refresh_server()
        self.check_online_players()
        if hasattr(self, "friends_list"):
            self.refresh_friends()
        return False

    def _server_friend_news(self, name, action):
        if not name:
            return
        fr = self.data["friend_requests"]
        friends = self.data["friends"]
        if action == "request":
            if name in fr["sent"]:          # you both asked: you are friends
                self.accept_sent_request(name)
                self.server_friend(name, "accept")
            elif name not in friends and name not in fr["received"]:
                fr["received"].append(name)
                self.notify(f"{name} sent you a friend request. Accept it on the Friends tab (Alt+F).",
                            "friend_request")
        elif action == "accept":
            if name in fr["sent"]:
                self.accept_sent_request(name)
            elif name not in friends:
                friends.append(name)
                self.track("friend")
                self.notify(f"You and {name} are now friends.", "friend_accept")
        elif action == "decline":
            if name in fr["sent"]:
                fr["sent"].remove(name)
                self.notify(f"{name} said no to your friend request.", None)

    def server_text(self, to, text):
        if self.server_link:
            self.server_link.call("/api/text", {"to": to, "text": text},
                                  lambda _r, err: err and self.say(f"Your text to {to} was not delivered. {err}"))

    def server_friend(self, name, action):
        if self.server_link:
            self.server_link.call("/api/friend", {"to": name, "action": action},
                                  lambda _r, err: err and self.say(f"The server did not get that. {err}"))

    # ---- 2.31.0: other apps and games on your server ---------------------------
    APP_ROOTS = ("~/Projects", "~/sona-education")

    def _build_server_apps(self, box):
        self._heading(box, "Apps and games to host")
        self.server_apps_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.server_apps_info, False, False, 0)
        self.server_apps_list = Gtk.ListBox()
        self.server_apps_list.set_selection_mode(Gtk.SelectionMode.NONE)
        name_widget(self.server_apps_list, "Apps and games to host",
                    "Checked apps are on your server's web page while your server runs. Press Space to check or uncheck")
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(220)
        sc.add(self.server_apps_list)
        box.pack_start(sc, False, True, 0)
        self._button_row(box, [
            ("Host all of them", "Check every app and game in the list", lambda: self.server_apps_all(True)),
            ("Host none of them", "Uncheck every app and game in the list", lambda: self.server_apps_all(False)),
            ("Add a folder", "Host another web app: choose a folder that has an index.html", self.server_add_folder),
            ("Look for apps again", "Look again for apps with a web version on this computer", self.fill_server_apps),
        ])
        self.server_progs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.pack_start(self.server_progs_box, False, False, 0)
        self.fill_server_apps()

    def found_server_apps(self):
        s = self._srv()
        roots = list(self.APP_ROOTS) + list(s["app_folders"])
        return ow_apps.find_apps(roots)

    def fill_server_apps(self):
        s = self._srv()
        self._server_found = self.found_server_apps()
        for c in self.server_apps_list.get_children():
            self.server_apps_list.remove(c)
        for a in self._server_found:
            chk = Gtk.CheckButton(label=a["name"])
            chk.set_active(s["apps"].get(a["folder"], True))
            name_widget(chk, a["name"], f"Host {a['name']}. Its folder is {a['folder']}")
            chk.connect("toggled", lambda c, f=a["folder"], n=a["name"]: self._server_app_toggled(f, n, c.get_active()))
            row = Gtk.ListBoxRow()
            row.add(chk)
            self.server_apps_list.add(row)
        if not self._server_found:
            row = Gtk.ListBoxRow()
            row.add(Gtk.Label(label="No apps with a web version were found. Use Add a folder.", xalign=0))
            self.server_apps_list.add(row)
        self.server_apps_list.show_all()
        for c in self.server_progs_box.get_children():
            self.server_progs_box.remove(c)
        self._server_progs = []
        for prog in ow_apps.PROGRAMS:
            if not (ow_apps.find_program(prog["command"], prog.get("also", ())) or ow_apps.answers(prog["local"])):
                continue
            self._server_progs.append(prog)
            chk = Gtk.CheckButton(label=f"Share {prog['name']} too (on port {prog['share']})")
            chk.set_active(s["programs"].get(prog["id"], True))
            name_widget(chk, f"Share {prog['name']} too", prog["about"] + f" Other computers use port {prog['share']}.")
            chk.connect("toggled", lambda c, p=prog: self._server_prog_toggled(p, c.get_active()))
            self.server_progs_box.pack_start(chk, False, False, 0)
        self.server_progs_box.show_all()
        self._server_apps_words()
        if getattr(self, "server_host", None):
            self.apply_server_apps(quiet=True)
        return len(self._server_found)

    def _chosen_server_apps(self):
        s = self._srv()
        return [a for a in getattr(self, "_server_found", []) if s["apps"].get(a["folder"], True)]

    def _server_apps_words(self):
        chosen = len(self._chosen_server_apps())
        self.server_apps_info.set_text(
            f"{chosen} of {len(self._server_found)} apps and games are checked. While your server runs, they are "
            "on its web page, where anyone who opens the server's address in a web browser can use them. "
            "Each app keeps its own saved progress in that web browser.")

    def _server_app_toggled(self, folder, name, on):
        self._srv()["apps"][folder] = on
        self.save()
        self._server_apps_words()
        if self.server_host:
            self.apply_server_apps(quiet=True)
        self.say(f"{name} {'will be' if on else 'will not be'} hosted." if not self.server_host else
                 f"{name} is {'now' if on else 'no longer'} on your server.", urgent=False)

    def _server_prog_toggled(self, prog, on):
        self._srv()["programs"][prog["id"]] = on
        self.save()
        if not self.server_host:
            return self.say(f"{prog['name']} {'will be' if on else 'will not be'} shared when your server runs.")
        if on:
            ok, msg = self.server_host.share_program(prog)
        else:
            self.server_host.unshare_program(prog["id"])
            ok, msg = True, f"{prog['name']} is no longer shared."
        self.refresh_server()
        self.say(msg)

    def server_apps_all(self, on):
        s = self._srv()
        for a in self._server_found:
            s["apps"][a["folder"]] = on
        self.save()
        self.fill_server_apps()
        self.say(f"{'Every' if on else 'No'} app and game is checked. {len(self._chosen_server_apps())} will be hosted.")

    def server_add_folder(self):
        dlg = Gtk.FileChooserDialog(title="Choose an app's web folder", transient_for=self,
                                    action=Gtk.FileChooserAction.SELECT_FOLDER)
        dlg.add_button("_Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("_Choose", Gtk.ResponseType.OK)
        self.say("Choose the folder of an app's web version. It has a file called index.html.")
        folder = dlg.get_filename() if dlg.run() == Gtk.ResponseType.OK else None
        dlg.destroy()
        if folder:
            self.server_add_folder_path(folder)

    def server_add_folder_path(self, folder):
        found = ow_apps.find_apps([folder])
        if not found:
            return self.say("That folder has no index.html, and no app folders inside it.")
        s = self._srv()
        real = os.path.realpath(folder)
        if real not in s["app_folders"]:
            s["app_folders"].append(real)
        for a in found:
            s["apps"][a["folder"]] = True
        self.save()
        self.fill_server_apps()
        self.say("Added " + ", ".join(a["name"] for a in found) + ".")
        return True

    def apply_server_apps(self, quiet=False):
        """Give the running server the checked apps, and share the checked programs."""
        if not self.server_host:
            return
        hosted = self.server_host.set_apps(self._chosen_server_apps())
        s = self._srv()
        msgs = []
        for prog in getattr(self, "_server_progs", []):
            if s["programs"].get(prog["id"], True):
                ok, msg = self.server_host.share_program(prog)
                if not ok:
                    msgs.append(msg)
            else:
                self.server_host.unshare_program(prog["id"])
        self.refresh_server()
        if msgs:
            self.say(" ".join(msgs), urgent=False)
        elif not quiet:
            self.say(f"Your server hosts {len(hosted)} apps and games.")

    def _hosting_words(self):
        if not self.server_host:
            return ""
        n = len(self.server_host.httpd.apps.list())
        progs = [p["name"] for p in self.server_host.httpd.programs]
        return (f"It hosts {n} {'app or game' if n == 1 else 'apps and games'}"
                + (f", and shares {', '.join(progs)}" if progs else "") + ". Open the web page to see them.")

    def say_server_players(self):
        if not self.server_link:
            return self.say("You are not on a server. Join or host one on this tab.")
        me = self.data.get("driver", "")
        on = [p["name"] + (" (you)" if p["name"] == me else "") for p in SERVER_PLAYERS if p.get("online")]
        off = len(SERVER_PLAYERS) - len(on)
        self.say((f"Online on the server: {', '.join(on)}." if on else "Nobody is online on the server.")
                 + (f" {off} more {'player is' if off == 1 else 'players are'} offline." if off else ""))


class TruckWindow(ServerPages, CafeMarketPages, MorePages, HomeLifePages, FamilyWorkPages, DailyLifePages, FunPages, CityLifePages, Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=APP_NAME)
        self.set_default_size(980, 760)
        self.data = load_save()
        self.speaker = Speaker()
        self.speaker.rate = self.data["settings"]["rate"]
        self.sound = Sound()
        self.music = MusicPlayer()
        self.greeter = greetings.Greeter(SOUNDS_DIR)
        self._greet_id = 0
        self.greet_pipe = None
        self.concert_on = False
        self.trip = None
        self.paused = False
        self.beep_timer = 0.0
        self.side_timer = 0.0
        self.last_tick = time.monotonic()
        self.hud_timer = 0.0
        self.jail_tick_acc = 0.0
        self.broken_in_targets = set()
        self.roadside_idx = 0

        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.apply_style()

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=10)
        self.add(outer)
        self.status = Gtk.Label(label=f"Welcome to {APP_NAME}!", xalign=0, wrap=True, selectable=True)
        self.status.get_style_context().add_class("status")
        name_widget(self.status, "Latest message")
        try:
            from gi.repository import Atk
            self.status.get_accessible().set_role(Atk.Role.NOTIFICATION)
        except Exception:
            pass

        self.topbar = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.topbar.get_style_context().add_class("hud")
        name_widget(self.topbar, "Time, money and where you are")
        outer.pack_start(self.topbar, False, False, 0)
        # 2.42.0: the energy meter, drawn. The line above says the same number for a screen reader.
        self.energy_bar = Gtk.LevelBar(min_value=0, max_value=100)
        name_widget(self.energy_bar, "Energy meter")
        outer.pack_start(self.energy_bar, False, False, 0)
        self.notebook = Gtk.Notebook()
        self.notebook.set_scrollable(True)
        outer.pack_start(self.notebook, True, True, 0)
        outer.pack_start(self.status, False, False, 0)
        self.captions = Gtk.Label(xalign=0, yalign=0, wrap=True, selectable=True)
        self.captions.get_style_context().add_class("captions")
        name_widget(self.captions, "Recent messages")
        outer.pack_start(self.captions, False, False, 0)

        self.pages = {}
        for key, title, builder in (
            ("drive", "_Drive", self.build_drive), ("jobs", "_Jobs", self.build_jobs),
            ("workday", "Work Day (Ctrl+W)", self.build_workday),
            ("garage", "_Garage", self.build_garage),
            ("dealership", "Car Dealership", self.build_dealership),
            ("market", "Electric Vehicles and Marketplace (Ctrl+E)", self.build_market),
            ("gas", "Gas Station (Ctrl+G)", self.build_gas),
            ("vape", "Vape Shop (Ctrl+V)", self.build_vape),
            ("coffee", "Coffee Shops (Ctrl+J)", self.build_coffee),
            ("fleamarket", "Flea Markets and Antique Stores (Ctrl+B)", self.build_fleamarket),
            ("mechanic", "Mechanic (_9)", self.build_mechanic),
            ("delivery", "Food De_livery, Uber & Lyft", self.build_delivery),
            ("home", "H_ome", lambda: self._wrap_home(self.build_home())),
            ("rooms", "Rooms, Front Door and Visitors (Ctrl+R)", self.build_rooms),
            ("office", "Home Office (Ctrl+O)", self.build_office),
            ("cleaning", "Aqua Sona and Sona Cleaning Services (Ctrl+U)", self.build_cleaning),
            ("aiwork", "AI Work (Ctrl+Y)", self.build_ai_work),
            ("kitchen", "Kitchen (_X)", self.build_kitchen), ("gym", "Gym (_0)", self.build_gym),
            ("store", "Stor_e", self.build_store),
            ("mall", "M_all", self.build_mall), ("combat", "_Combat", self.build_combat),
            ("friends", "_Friends", self.build_friends),
            ("server", "Server: Play Together (Ctrl+H)", self.build_server),
            ("notifications", "_Notifications", self.build_notifications),
            ("streak", "Daily Strea_k", self.build_streak),
            ("goals", "Goals, Missions and Story (Ctrl+D)", self.build_goals),
            ("dailygoals", "Daily Goals (Ctrl+Shift+G)", self.build_daily_goals),
            ("mustdo", "Must Do Today (Ctrl+Shift+D)", self.build_must_do),
            ("dailymissions", "Daily Missions (Ctrl+Shift+M)", self.build_daily_missions),
            ("dailyach", "Daily Achievements (Ctrl+Shift+A)", self.build_daily_ach),
            ("pregnancy", "Pregnanc_y", self.build_pregnancy),
            ("build", "Build Your O_wn Home or Farm", self.build_build),
            ("pets", "Pets, Shelter & _Vet", self.build_pets),
            ("classes", "Classes: A_rchery and College", self.build_classes),
            ("crafts", "Craft Center: Learn Crafts (Ctrl+I)", self.build_crafts),
            ("bowling", "Bowling Alley (Ctrl+Shift+B)", self.build_bowling),
            ("journal", "Daily Journal and Life (_Q)", self.build_journal),
            ("family", "Family and Joint Banking (_7)", self.build_family),
            ("children", "Children (Ctrl+K)", self.build_children),
            ("daycare", "Day Care", self.build_daycare),
            ("playground", "Playground and Park", self.build_playground),
            ("church", "Church (_8)", self.build_church),
            ("town", "Town Pla_za: Schools and Hospital", self.build_town),
            ("blindschool", "School for the Blind and Guide Dogs", self.build_blindschool),
            ("restaurants", "Restaurants, Bars & Clubs (_1)", self.build_restaurants),
            ("travel", "Airport, Plane, Train & Bus (_2)", self.build_travel),
            ("fun", "Music & Movies (_3)", self.build_fun),
            ("library", "Library: Audiobooks (_4)", self.build_library),
            ("marina", "Marina & Yacht Club (_5)", self.build_marina),
            ("arcade", "Arcade (_6)", self.build_arcade),
            ("jail", "Ja_il", self.build_jail), ("court", "Co_urthouse", self.build_court),
            ("bank_phone", "_Bank & Phone", self.build_bank_phone),
            ("map", "_Map", self.build_map), ("stats", "_Stats", self.build_stats),
            ("settings", "Se_ttings", self.build_settings), ("help", "_Help", self.build_help)):
            page = builder()
            lab = Gtk.Label.new_with_mnemonic(title)
            self.notebook.append_page(page, lab)
            self.pages[key] = page
            if key == "notifications":
                self.notif_tab_label = lab
        self.notebook.connect("switch-page", self.on_switch_page)
        self.connect("key-press-event", self.on_key)
        self.connect("destroy", self.on_destroy)
        # 2.41.0: self-voicing, touchscreen gestures, and the robots' own voices
        self.voice = self_voice.SelfVoice(self, self._talk, lambda: self.data["settings"]["self_voice"],
                                          lambda: self.data["settings"]["touch_reading"], self.toggle_touch_reading)
        self._bot_says = []
        Gdk.event_handler_set(self._on_event)

        GLib.timeout_add(33, self.tick)
        self.show_all()
        self.connect_combo_sounds()
        self.refresh_children()
        GLib.timeout_add(1000, self._music_watch)
        self.apply_captions()
        if not self.data["jobs"]:
            self.new_jobs()
        self.refresh_all()
        GLib.idle_add(self.first_run)
        GLib.idle_add(self.server_resume)
        self._ai_busy_until = 0
        GLib.timeout_add_seconds(60, self.ai_auto_watch)
        GLib.timeout_add_seconds(60, self.visit_watch)

    # ---- general helpers -------------------------------------------------
    def apply_style(self):
        s = self.data["settings"]
        css = CSS + (CSS_LARGE if s["large"] else b"") + (CSS_CONTRAST if s["contrast"] else b"")
        self.css.load_from_data(css)

    def say(self, text, speak=True, urgent=True):
        self.status.set_text(text)
        self.add_caption(text)
        self.journal_record(text)
        self._tell_reader(text)
        self.last_message = text
        if speak and self.voice_on():
            self.speaker.say(text, urgent)
            self.voice.last_said = time.monotonic()

    # ---- 2.41.0: self-voicing, screen reader messages, touch and the robots' voices ------------------
    def voice_on(self):
        """True when the game speaks its messages itself."""
        s = self.data["settings"]
        return bool(s["speech"] or s["self_voice"])

    def _talk(self, text, urgent=True):
        self.speaker.say(text, urgent)

    def _tell_reader(self, text):
        """Hand a message to Orca or Linda, unless Screen reader speech is off."""
        acc = self.status.get_accessible()
        if acc is None:
            return
        on = self.data["settings"]["reader_messages"]
        acc.set_description(text if on else "")
        if on and text:
            try:
                from gi.repository import Atk
                acc.emit("notification", text, Atk.Live.POLITE)
            except (ImportError, TypeError):
                pass                # an older ATK cannot announce; the description is still there

    def _on_event(self, ev, *_a):
        try:
            if ev.type in (Gdk.EventType.TOUCH_BEGIN, Gdk.EventType.TOUCH_UPDATE, Gdk.EventType.TOUCH_END,
                           Gdk.EventType.TOUCH_CANCEL) and self.voice.touch_event(ev):
                return
        except Exception as e:      # a gesture must never stop the window from working
            print("touch:", e, file=sys.stderr)
        Gtk.main_do_event(ev)

    def switch_setting(self, key, on):
        """Change a switch from the keyboard or by touch, and show it on the Settings tab too."""
        box = getattr(self, "setting_checks", {}).get(key)
        if box is not None and box.get_active() != on:
            box.set_active(on)      # calls set_setting
        elif self.data["settings"][key] != on:
            self.set_setting(key, on)

    def toggle_self_voice(self):
        self.switch_setting("self_voice", not self.data["settings"]["self_voice"])

    def toggle_touch_reading(self):
        self.switch_setting("touch_reading", not self.data["settings"]["touch_reading"])

    def _voice_setting_changed(self, key, on):
        s = self.data["settings"]
        if key == "self_voice":
            if on:
                self.voice.forget()
                both = " Your screen reader is on too. If you hear things twice, turn one of them off." \
                    if screen_reader_running() else ""
                self.say("Self-voicing is on. The game reads everything you move to. F3 reads the screen, F4 repeats "
                         "the last message, Control stops the voice, and F7 turns self-voicing off." + both)
            else:
                text = "Self-voicing is off." + (" Game messages are still spoken." if s["speech"] else "")
                self.say(text, speak=False)
                self.speaker.say(text, True)
        elif key == "speech":
            if not self.voice_on():
                self.speaker.stop()
        elif key == "reader_messages":
            text = ("Screen reader speech is on. The game gives its messages to your screen reader." if on else
                    "Screen reader speech is off. Your screen reader still reads what you move to, but not the game's messages.")
            self.say(text)
        elif key == "touch_reading":
            if on:
                self.switch_setting("self_voice", True)
                self.say("Touch reading is on. Slide one finger to hear what is under it, and double tap to press it. Swipe "
                         "right or left for the next or previous thing, up or down to change a value or scroll. Swipe with "
                         "two fingers for the next tab, tap with two fingers to stop the voice, and tap with three fingers "
                         "to turn touch reading off.")
            else:
                self.voice.gestures.cancel()
                self.say("Touch reading is off. A tap presses a button right away. Tap with three fingers to turn it on.")

    def bot_say(self, line, after=""):
        """A robot speaks with its own voice, once the message about it has been read. line: from bots.voice()."""
        if not line or not self.data["settings"]["bot_voices"]:
            return
        self.add_caption(line[1])
        wait = 1.2
        if not self.voice_on() and self.data["settings"]["reader_messages"] and screen_reader_running():
            wait = min(7.0, max(wait, len(after) / 17))     # time for the screen reader to read the message
        self._bot_says = (self._bot_says + [(time.monotonic() + wait, line)])[-3:]

    def _bot_tick(self):
        if self._bot_says and time.monotonic() >= self._bot_says[0][0] and not self.speaker.busy():
            _at, (sound, _caption, words) = self._bot_says.pop(0)
            self._bot_says = [(max(at, time.monotonic() + 3.5), line) for at, line in self._bot_says]
            if self.snd():
                self.sound.effect_named(sound, 0.8)
            elif self.voice_on():
                self.speaker.say(words, False)

    def save(self):
        if self.trip:
            self.data["fuel"] = self.trip.fuel
        write_save(self.data)

    def truck_def(self):
        sv = self.data.get("stolen_vehicle")
        if sv:
            return (f"{sv['name']} (Stolen)", 2, 0, sv["top"], sv["accel"], sv["tank"], sv["lpk"],
                    tuple(sv["colour"]), sv["desc"])
        return TRUCKS[self.data["truck"]]

    def active_sound_kind(self):
        sv = self.data.get("stolen_vehicle")
        if sv:
            return sv.get("sound", "car")
        if TRUCKS[self.data["truck"]][0] == rides_food.CORVETTE_NAME:
            return rides_food.corvette_sound(self.data)
        return vehicle_sound_kind(self.data["truck"])

    def is_electric_now(self):
        """2.25.0: an electric vehicle, or the Corvette after its conversion."""
        if self.data.get("stolen_vehicle"):
            return False
        name = TRUCKS[self.data["truck"]][0]
        return market.is_ev_name(name) or (name == rides_food.CORVETTE_NAME and rides_food.is_electric(self.data))

    def upgrades(self, idx=None):
        idx = self.data["truck"] if idx is None else idx
        return self.data["upgrades"].setdefault(str(idx), {"engine": 0, "tank": 0, "eco": 0})

    def tank_size(self):
        if self.data.get("stolen_vehicle"):
            return self.truck_def()[5]
        return self.truck_def()[5] + 40 * self.upgrades()["tank"]

    def truck_stats(self):
        t = self.truck_def()
        if self.data.get("stolen_vehicle"):
            return {"top": t[3], "accel": t[4], "lpk": t[6], "tank": self.tank_size()}
        u = self.upgrades()
        top, accel, lpk = t[3], t[4], t[6]
        if t[0] == rides_food.CORVETTE_NAME and rides_food.is_electric(self.data):
            ev = rides_food.CORVETTE_EV
            top, accel, lpk = ev["top"], ev["accel"], ev["lpk"]
        return {"top": top + 5 * u["engine"], "accel": accel * (1 + 0.12 * u["engine"]),
                "lpk": lpk * (1 - 0.08 * u["eco"]), "tank": self.tank_size()}

    def first_run(self):
        if not self.data["driver"]:
            dlg = Gtk.Dialog(title="Welcome, driver", transient_for=self, modal=True)
            dlg.add_button("_Start", Gtk.ResponseType.OK)
            box = dlg.get_content_area()
            box.set_spacing(8)
            box.set_border_width(12)
            intro = Gtk.Label(label=f"Welcome to {APP_NAME}! You arrive in Maple Ridge with "
                                    f"$50,467.49 cash, a starter truck, and your own SkyRunner Prop Plane at the airport (Alt+2). "
                                    f"Every home includes a full-size kitchen with a Coffee Pot and Fridge. "
                                    f"Shop and buy groceries at the Mall (Alt+A), fight and train in the Combat Arena (Alt+C), "
                                    f"rent your apartment ($350) in Home (Alt+O), apply for a job on the Job Board (Alt+J), "
                                    f"open your Bank Account and buy a Phone (Alt+B), and lock your front door before heading out!\n\n"
                                    "What is your player name?", wrap=True, xalign=0)
            entry = Gtk.Entry(activates_default=True)
            entry.set_text("Driver")
            name_widget(entry, "Driver name")
            intro.set_mnemonic_widget(entry)
            box.pack_start(intro, False, False, 0)
            box.pack_start(entry, False, False, 0)
            dlg.set_default_response(Gtk.ResponseType.OK)
            dlg.show_all()
            self.say(intro.get_text())
            dlg.run()
            self.data["driver"] = entry.get_text().strip() or "Driver"
            dlg.destroy()
            gift = grant_money(self.data)
            gift += self.life_checks()
            self.save()
            self.refresh_all()
            self.notebook.set_current_page(1)
            if self.snd() and not self.trip:
                self.sound.scene("page_jobs", 0.34, loop=True)
            self.say(f"Hi {self.data['driver']}! {gift}Here are the jobs. Pick one and press Apply & Get Hired. "
                     "Press F1 any time for help.")
        else:
            gift = grant_money(self.data)
            gift += self.life_checks()
            self.save()
            self.refresh_all()
            if self.snd() and not self.trip:
                self.sound.scene(PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.26, loop=True)
            self.say(f"Welcome back, {self.data['driver']}. {gift}You are in {self.data['city']} "
                     f"with {money(self.data['money'])}.")

    # ---- Drive page ------------------------------------------------------
    def build_drive(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=6)
        grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4,
                           column_spacing=12, homogeneous=True)
        self.hud_labels = {}
        for key in ("speed", "limit", "fuel", "left", "time", "damage", "lane", "next"):
            lab = Gtk.Label(xalign=0, selectable=True)
            lab.get_style_context().add_class("hud")
            lab.set_can_focus(True)
            self.hud_labels[key] = lab
            grid.add(lab)
        box.pack_start(grid, False, False, 0)
        self.commute_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.commute_label.get_style_context().add_class("hud")
        box.pack_start(self.commute_label, False, False, 0)
        crow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=7, column_spacing=6)
        for label, tip, act in (
                ("Walk out to vehicle (W)", "Walk outside to your parked vehicle", "walk_out"),
                ("Get in (I)", "Unlock your vehicle, get in and buckle up", "get_in"),
                ("Start engine (N)", "Turn the key and start the engine", "start"),
                ("Turn off engine (N)", "Park and turn off the engine", "turn_off"),
                ("Get out (O)", "Get out and lock your vehicle", "get_out"),
                ("Walk inside (W)", "Walk from the parking lot into the building", "walk_in")):
            crow.add(big_button(label, tip, self.commute_step, act))
        box.pack_start(crow, False, False, 0)
        drow = Gtk.Box(spacing=8)
        self.dest_combo, _ = self._combo(drow, "Drive to:", [n for _k, n in daily_life.DESTINATIONS],
                                         "Where to drive: work, home, the gym, the mall and more")
        self.dest_combo.connect("changed", lambda _c: self._section_sound(daily_life.DESTINATION_SOUNDS.get(
            daily_life.DESTINATIONS[max(0, self.dest_combo.get_active())][0])))
        drow.pack_start(big_button("Drive there (D)", "Your car drives itself there while you listen to the whole drive",
                                   self.start_commute, False), False, False, 0)
        drow.pack_start(big_button("Quick drive (A)", "Your car drives itself there in a few seconds",
                                   self.start_commute, True), False, False, 0)
        drow.pack_start(big_button("Buy fuel", "Fill your tank at the gas station", self.town_refuel), False, False, 0)
        box.pack_start(drow, False, False, 0)
        drow = Gtk.Box(spacing=8)
        drow.pack_start(big_button("Drive to work (all steps)", "Walk out, get in, start the engine and drive to work (K)",
                                   self.drive_all_steps, "work"), False, False, 0)
        drow.pack_start(big_button("Drive home (all steps)", "Walk out, get in, start the engine and drive home (H)",
                                   self.drive_all_steps, "home"), False, False, 0)
        box.pack_start(drow, False, False, 0)
        self.road = RoadView(self)
        self.road.connect("key-press-event", self.on_road_key)
        box.pack_start(self.road, True, True, 0)
        row = Gtk.Box(spacing=8)
        self.pause_btn = big_button("_Pause", "Pause or carry on driving", self.toggle_pause)
        self.cab_btn = big_button("_Exit or enter cab", "Step out of the cab to walk around, or climb back in (O)",
                                  self.toggle_cab)
        row.pack_start(big_button("_Focus road", "Put the keyboard focus on the road to hear the info keys",
                                  lambda: self.road.grab_focus()), False, False, 0)
        row.pack_start(self.cab_btn, False, False, 0)
        row.pack_start(self.pause_btn, False, False, 0)
        row.pack_start(big_button("End _drive", "Stop this drive and pull over where you are",
                                  self.abandon), False, False, 0)
        box.pack_start(row, False, False, 0)
        return box

    def update_hud_labels(self):
        t = self.trip
        L = self.hud_labels
        if t is None:
            for lab in L.values():
                lab.set_text("")
            L["speed"].set_text("Parked.")
            L["fuel"].set_text(f"Fuel {self.data['fuel']:.0f} of {self.tank_size()} litres")
            return
        lim = t.limit_at(t.pos)
        L["speed"].set_text("Outside truck (walking)" if t.outside else f"Speed {t.speed:.0f} km/h (target {t.target:.0f})")
        L["limit"].set_text(f"Limit {lim}")
        L["fuel"].set_text(f"Fuel {t.fuel:.0f} L")
        L["left"].set_text(f"{'Arrive' if t.job.get('commute') else 'Finish'} in {max(0, t.length - t.pos) / 1000:.2f} km")
        rem = t.job["deadline"] - t.elapsed
        L["time"].set_text(daily_life.time_words(daily_life.game_now(self.data)) if t.job.get("commute") else ("Time left " if rem >= 0 else "Over by ") + self.fmt_time(abs(rem)))
        L["damage"].set_text(f"Damage {self.data['damage'] + t.damage_truck:.0f}%")
        L["lane"].set_text(SIDE_NAMES[t.lane].capitalize())
        nxt = [u for u in t.upcoming() if u[0] > 0]
        L["next"].set_text(f"Next: {nxt[0][2]} in {Trip.round_dist(nxt[0][0])}" if nxt else "")

    @staticmethod
    def fmt_time(s):
        s = int(s)
        return f"{s // 60} min {s % 60} s" if s >= 60 else f"{s} s"

    # ---- Jobs page -------------------------------------------------------
    def build_jobs(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.jobs_title = Gtk.Label(xalign=0)
        self.jobs_title.get_style_context().add_class("title")
        box.pack_start(self.jobs_title, False, False, 0)
        hint = Gtk.Label(label="Choose a job, pass the interview and work shifts. Drive to work on the Drive tab "
                               "(Alt+D) for a 10 percent in-person bonus, or work from home on the Home Office tab "
                               "(Ctrl+O) if your job allows it. Apply online from the Home Office computer too.",
                         xalign=0, wrap=True)
        box.pack_start(hint, False, False, 0)
        self.emp_status = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.emp_status, False, False, 0)
        self._jobs_category_row(box)
        self.emp_list = self._list(
            box,
            "Job openings",
            "Choose a steady job. Pass a 4-question interview (3 right) to get hired. Starter jobs need no degree; degree jobs unlock after you graduate from College on the Classes tab. Press Enter or Apply & Get Hired.",
            180,
            self.apply_career_job,
        )
        emp_row = Gtk.Box(spacing=8)
        emp_row.pack_start(big_button("Apply & _Get Hired", "Get hired at the selected job", self.apply_career_job), False, False, 0)
        emp_row.pack_start(big_button("Work _Shift", "Work a paid shift at your job", self.work_career_shift), False, False, 0)
        box.pack_start(emp_row, False, False, 0)
        return box

    def new_jobs(self):
        here = self.data["city"]
        cls = self.truck_def()[1]
        jobs = []
        others = [c for c in CITIES if c != here]
        random.shuffle(others)
        for dest in others[:7]:
            options = [c for c in CARGO if c[1] <= max(cls, 1)]
            if random.random() < 0.25:
                options = [c for c in CARGO if c[1] == min(4, cls + 1)] or options
            cargo = random.choice(options)
            km = city_distance(here, dest)
            pay = int(km * cargo[2] * random.uniform(0.9, 1.15) / 10) * 10
            jobs.append({
                "to": dest, "km": km, "cargo": cargo[0], "class": cargo[1], "pay": pay,
                "weight": cargo[3], "fragile": cargo[4], "hazard": cargo[5],
                "deadline": int(km * 1000 / (72 / 3.6) * 1.3 + 30),
            })
        jobs.sort(key=lambda j: j["km"])
        self.data["jobs"] = jobs

    def refresh_jobs(self):
        emp = self.data["employment"]
        emp_pay = degree_pay(self.data, int(emp.get("pay", 180))) if emp.get("hired") else 0
        emp_txt = (f"Employment: {emp['role_title']} at {emp['employer']} ({money(emp_pay)}/shift, {emp['shifts']} shifts)"
                   if emp.get("hired") else "Employment: Unemployed (apply below to get hired; earn college degrees on the Classes tab to unlock degree careers)")
        self.jobs_title.set_text(f"Jobs in {self.data['city']}  -  {money(self.data['money'])}")
        if hasattr(self, "emp_status"):
            self.emp_status.set_text(emp_txt)
        if hasattr(self, "emp_list"):
            rows = []
            self._emp_roles = self._filtered_roles()
            for role in self._emp_roles:
                if emp.get("hired") and emp.get("role_id") == role["id"]:
                    tag = "Current job"
                elif role.get("degree"):
                    tag = "Degree unlocked" if has_degree_for_role(self.data, role) else f"Locked (needs {role['degree']})"
                else:
                    tag = "Open job"
                eff = degree_pay(self.data, role["pay"])
                rows.append(f"{tag}: {role['title']} at {role['employer']} - {money(eff)} per shift. {role['desc']}")
            self._fill_list(self.emp_list, rows)

    def apply_career_job(self):
        if not self.check_not_handcuffed():
            return False
        row = self.emp_list.get_selected_row()
        if row is None:
            return False
        roles = getattr(self, "_emp_roles", EMPLOYMENT_ROLES)
        if row.get_index() >= len(roles):
            return False
        role = roles[row.get_index()]
        emp = self.data["employment"]
        if emp.get("hired") and emp.get("role_id") == role["id"]:
            self.say(f"You already work as a {role['title']} at {role['employer']}. Press Work Shift.")
            return False
        if has_degree_for_role(self.data, role) and not self.run_interview(role):
            return False
        ok, msg = hire_career_role(self.data, role)
        if ok:
            msg = getattr(self, "_interview_note", "") + msg
        if not ok:
            if self.snd():
                self.sound.effect_named("warning", 0.6)
            self.say(msg)
            return False
        if self.snd():
            self.sound.job_hired()
        self.save()
        self.refresh_all()
        self.say(msg)
        return True

    def work_career_shift(self):
        if not self.check_not_handcuffed():
            return False
        onsite = daily_life.onsite_today(self.data, today_str())
        res = complete_career_shift(self.data)
        if not res["ok"]:
            self.say(res["msg"])
            return False
        if onsite:
            bonus = round(res["pay"] * daily_life.ONSITE_BONUS, 2)
            self.data["money"] += bonus
            self.data["stats"]["earned"] += bonus
            res["msg"] += f" You drove in and worked on site: {money(bonus)} in-person bonus, in cash."
        if self.snd():
            pay_fn = self.sound.bank_atm if res["deposit"] else self.sound.cash
            if res.get("sound"):
                self.sound.effect_named(res["sound"], 0.6)
                self.sound.later(500, pay_fn)
            else:
                pay_fn()
        self.save()
        self.refresh_all()
        self.say(res["msg"])
        return True

    def town_refuel(self):
        if self.trip:
            return self.say("You are on the road. Use R at a fuel station.")
        need = self.tank_size() - self.data["fuel"]
        if self.is_electric_now():
            return self._charge(need)
        if need < 1:
            return self.say("Your tank is already full.")
        litres = min(need, self.data["money"] / FUEL_PRICE)
        if litres < 1:
            return self.say("You cannot afford any fuel.")
        cost = litres * FUEL_PRICE
        self.data["money"] -= cost
        self.data["fuel"] += litres
        self.save()
        self.refresh_all()
        self.say(f"Bought {litres:.0f} litres for {money(cost)}. Tank {self.data['fuel']:.0f} "
                 f"of {self.tank_size()} litres.")

    def _charge(self, need):
        """2.25.0: electric vehicles plug in at a charging station instead of buying gas."""
        if need < 1:
            return self.say("Your battery is already full.")
        units = min(need, self.data["money"] / market.CHARGE_PRICE)
        if units < 1:
            return self.say("You cannot afford to charge.")
        cost = units * market.CHARGE_PRICE
        self.data["money"] -= cost
        self.data["fuel"] += units
        if self.snd():
            self._play_seq([("dealer_lock", 0), ("chime", 1500)])
        self.save()
        self.refresh_all()
        self.say(f"You plug in at the charging station. Charged for {money(cost)}. Battery {self.data['fuel']:.0f} "
                 f"of {self.tank_size()}.")

    def check_not_handcuffed(self):
        law = self.data["law"]
        if law.get("in_jail") or law.get("handcuffed"):
            if self.snd():
                self.sound.handcuffs()
            self.say("You are in handcuffs! Settle your charges in Jail (Alt+I) or Courthouse (Alt+U) first.")
            return False
        return True

    def check_home_door(self):
        h = self.data["home"]
        if h.get("inside"):
            if self.snd():
                self.sound.fingerprint_denied()
            self.say("You are still inside your home! Go to Home (Alt+O), scan your fingerprint to unlock, step outside, and lock it before leaving.")
            return False
        if not h.get("locked"):
            if self.snd():
                self.sound.warning()
            self.say("Your apartment or house door fingerprint lock is unlocked! Go to Home (Alt+O) and lock your door before leaving.")
            return False
        return True

    def abandon(self):
        if not self.trip:
            return self.say("You are not driving.")
        if self.trip.job.get("gig"):
            who = self.trip.job["rider"]
            self.data["fuel"] = self.trip.fuel
            self.trip = None
            self.sound.silence()
            self.save()
            self.refresh_all()
            return self.say(f"You cancel the trip. {who} gets another driver. No pay this time.")
        if self.trip.job.get("commute"):
            self.data["fuel"] = self.trip.fuel
            self.data["damage"] = min(100, self.data["damage"] + self.trip.damage_truck)
            dest = self.trip.job["to"]
            self.trip = None
            self.sound.silence()
            self.save()
            self.refresh_all()
            return self.say(f"You pull over and stop. You did not reach {dest}. Your engine is still running; "
                            "choose where to drive, or turn off the engine.")
        if self.trip.job.get("school"):
            title = self.trip.job["cargo"]
            self.trip = None
            self.sound.silence()
            self.save()
            self.refresh_all()
            return self.say(f"Ended {title}. Back at the driving school.")
        fee = int(self.trip.job["pay"] * 0.2)
        self.data["money"] -= fee
        self.data["fuel"] = self.trip.fuel
        self.trip = None
        self.sound.silence()
        self.new_jobs()
        self.save()
        self.refresh_all()
        self.say(f"Job abandoned. You paid a {money(fee)} fee and drove back to {self.data['city']}.")

    # ---- 2.26.0: Gas Station page --------------------------------------------------
    def build_gas(self):
        sc_win, box = self._page_box("gas_title", "gas_info")
        self._button_row(box, [("_Fill up or charge", "Fill your tank with gas, or charge an electric vehicle", self.town_refuel)])
        self._heading(box, "In the store:")
        self.gas_list = self._list(box, "Gas station store", "Choose something, then press Enter or Buy it", 160, self.gas_buy)
        self._button_row(box, [("_Buy it", "Buy the chosen thing", self.gas_buy)])
        self._heading(box, "Scratch-off lotto tickets:")
        self.lotto_combo, _ = self._combo(box, "Ticket:", [f"{t['name']}, ${t['price']}, top prize ${t['prizes'][-1][0]:,}"
                                                            for t in gas_station.TICKETS], "Choose a scratch-off ticket")
        self.lotto_combo.connect("changed", lambda _c: self._section_sound("gas_scratch"))
        self._button_row(box, [("Buy and _scratch a ticket", "Buy the chosen ticket and scratch it", self.gas_lotto)])
        return sc_win

    def refresh_gas(self):
        if not hasattr(self, "gas_list"):
            return
        self.gas_title.set_text(f"Gas Station  -  {money(self.data['money'])}")
        fuel = (f"Battery {self.data['fuel']:.0f} of {self.tank_size()}." if self.is_electric_now()
                else f"Tank {self.data['fuel']:.0f} of {self.tank_size()} litres, gas ${FUEL_PRICE:.2f} a litre.")
        self.gas_info.set_text(fuel + " " + gas_station.summary(self.data))
        self._fill_list(self.gas_list, [f"{i['name']}: ${i['price']:.2f}. {i['about']}" for i in gas_station.ITEMS])

    def gas_buy(self):
        row = self.gas_list.get_selected_row()
        if row is None:
            return self.say("Choose something first.")
        ok, msg, snd = gas_station.buy(self.data, gas_station.ITEMS[row.get_index()]["id"])
        if ok and self.snd():
            self._play_seq([("register_beep", 0), (snd, 400)] + ([("gas_crunch", 3200)] if snd == "gas_chips" else []))
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def gas_lotto(self):
        t = gas_station.TICKETS[max(0, self.lotto_combo.get_active())]
        ok, msg, prize = gas_station.scratch(self.data, t["id"])
        if not ok:
            return self.say(msg)
        if self.snd():
            seq = [("register_beep", 0), ("gas_scratch", 500), ("gas_scratch", 1600)]
            if prize:
                seq += [("lotto_win", 2700), ("cash", 3500)] + ([("arena_cheer", 4000)] if prize >= 1000 else [])
            self._play_seq(seq)
        self.save()
        self.refresh_all()
        GLib.timeout_add(2600, lambda: (self.say(msg) and False))
        self.say(f"You buy a {t['name']} ticket and start scratching.")
        return True

    # ---- 2.27.0: Vape Shop page --------------------------------------------------
    def build_vape(self):
        sc_win, box = self._page_box("vape_title", "vape_info")
        self.vape_flavor_combo, _ = self._combo(box, "_Flavor:", vape_shop.FLAVORS, "Choose a flavor for your vape and refills")
        self.vape_flavor_combo.connect("changed", lambda _c: self.vape_flavor())
        self._heading(box, "Vapes and refills:")
        self.vape_list = self._list(box, "Vape shop shelf", "Choose something, then press Enter or Buy it", 160, self.vape_buy)
        self._button_row(box, [("_Buy it", "Buy the chosen vape or refill", self.vape_buy),
                               ("_Take a vape hit", "Take a hit from your vape (K)", self.do_vape),
                               ("Switch between vape and _cigarettes", "Choose whether K vapes or smokes", self.vape_toggle)])
        # 2.29.4: work at the Vape Shop right from its own tab
        self._heading(box, "Work at the Vape Shop:")
        self.vape_work_info = Gtk.Label(label="", xalign=0, wrap=True, selectable=True)
        box.pack_start(self.vape_work_info, False, False, 2)
        self.vape_jobs = self._list(box, "Vape Shop jobs", "Select a job and press Enter or Get hired", 80,
                                    self.vape_hire)
        self._button_row(box, [
            ("Get hired", "A short interview, then you work at The Vape Shop", self.vape_hire),
            ("Work a shift", "Open the shop and work a shift, one key press at a time", self.vape_shift),
        ])
        self._task_area(box, "vape", "Vape Shop shift in progress")
        return sc_win

    def _vape_shelf(self):
        return [("device", v) for v in vape_shop.DEVICES] + [("refill", r) for r in vape_shop.REFILLS]

    def refresh_vape(self):
        if not hasattr(self, "vape_list"):
            return
        v = vape_shop.ensure(self.data)
        self.vape_title.set_text(f"Vape Shop  -  {money(self.data['money'])}")
        self.vape_info.set_text(vape_shop.summary(self.data))
        self._fill_list(self.vape_list, [f"{it['name']}: ${it['price']:.2f}. {it['about']}" for _k, it in self._vape_shelf()])
        i = vape_shop.FLAVORS.index(v["flavor"])
        if self.vape_flavor_combo.get_active() != i:
            self.vape_flavor_combo.set_active(i)
        self.vape_work_info.set_text(shop_jobs.work_summary(self.data))
        self._fill_list(self.vape_jobs, shop_jobs.role_rows(self.data))

    def vape_hire(self, *_a):
        if not self.check_not_handcuffed():
            return False
        row = self.vape_jobs.get_selected_row()
        role = shop_jobs.VAPE_ROLES[row.get_index()] if row is not None else None
        if role is None:
            return self.say("Choose a Vape Shop job in the list first.")
        emp = self.data["employment"]
        if emp.get("hired") and emp.get("role_id") == role["id"]:
            return self.say(f"You already work as a {role['title']} at The Vape Shop. Press Work a shift.")
        if not self.run_interview(role):
            self.save()
            self.refresh_all()
            return False
        ok, msg = hire_career_role(self.data, role)
        if ok and self.snd():
            self.sound.job_hired()
        self.save()
        self.refresh_all()
        self.say(getattr(self, "_interview_note", "") + msg)
        return ok

    def vape_shift(self, *_a):
        if not self.check_not_handcuffed():
            return False
        if not shop_jobs.is_vape_job(self.data):
            return self.say("Get hired at The Vape Shop first. Choose a job and press Get hired.")

        def done(_t):
            res = complete_career_shift(self.data)
            if self.snd() and res.get("ok"):
                self.sound.later(300, self.sound.bank_atm if res.get("deposit") else self.sound.cash)
            return res["msg"]

        role = find_role(self.data["employment"]["role_id"])
        task = daily_life.new_task("vape", role["id"], f"{role['title']} shift at The Vape Shop", shop_jobs.VAPE_STEPS)
        self._start_task("vape", task, done, intro="You walk in to start your shift.")
        return True

    def vape_flavor(self):
        f = vape_shop.FLAVORS[max(0, self.vape_flavor_combo.get_active())]
        if f == self.data["vape_shop"]["flavor"]:
            return False
        ok, msg = vape_shop.set_flavor(self.data, f)
        self.save()
        self.vape_info.set_text(vape_shop.summary(self.data))
        self.say(msg)
        return ok

    def vape_buy(self):
        row = self.vape_list.get_selected_row()
        if row is None:
            return self.say("Choose something first.")
        kind, it = self._vape_shelf()[row.get_index()]
        ok, msg = (vape_shop.buy_device if kind == "device" else vape_shop.buy_refill)(self.data, it["id"])
        if ok and self.snd():
            self._play_seq([("register_beep", 0), ("shopping_bag", 400)])
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def vape_toggle(self):
        ok, msg = vape_shop.toggle(self.data)
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def do_vape(self):
        if self.trip and not self.trip.outside and self.trip.speed >= 1.0:
            return self.say("Stop and step out of the cab before vaping.")
        ok, msg = vape_shop.hit(self.data)
        if ok and self.snd():
            self.sound.vape()
        self.save()
        self.refresh_home()
        self.refresh_vape()
        self.say(msg)
        return ok

    # ---- 2.25.0: Electric Vehicles and Marketplace page -------------------------
    def build_market(self):
        sc_win, box = self._page_box("mkt_title", "mkt_info")
        self._heading(box, "Electric vehicles. Buy one, drive one you own, or sell it:")
        self.ev_list = self._list(box, "Electric vehicles", "Choose an electric vehicle, then press Enter to buy or drive it",
                                  170, self.ev_buy_or_drive)
        self._button_row(box, [
            ("Buy or _drive it", "Buy this electric vehicle, or drive it if you own it", self.ev_buy_or_drive),
            ("Sell this _electric vehicle", "Sell it for 60 percent of its price", self.ev_sell),
            ("_Charge my battery", "Plug in at the charging station", self.town_refuel),
        ])
        self._heading(box, "Marketplace. Sell what you own for extra cash:")
        self.mkt_list = self._list(box, "Things you can sell", "Choose something, then press Enter or Sell it", 220,
                                   self.market_sell)
        self._button_row(box, [("_Sell it", "Sell the chosen thing for cash", self.market_sell)])
        return sc_win

    def market_lists(self):
        return types.SimpleNamespace(
            TRUCKS=TRUCKS, HOMES=HOMES, BOATS=fun_world.BOATS, BIKES=world_more.BIKES, STORE_ITEMS=STORE_ITEMS,
            MALL_ITEMS=MALL_ITEMS, COMBAT_GEAR=COMBAT_GEAR, find_store=city_life.find_store,
            PLAYROOM_ITEMS=world_more.PLAYROOM_ITEMS, ROOM_NURSERY_ITEMS=world_more.NURSERY_ITEMS,
            CORVETTE_NAME=rides_food.CORVETTE_NAME, CORVETTE_VALUE=rides_food.CORVETTE_VALUE,
            GIVEN_CARS=rides_food.GIVEN_CARS)

    def _ev_index(self):
        row = self.ev_list.get_selected_row()
        if row is None:
            return None
        name = market.EVS[row.get_index()][1]
        return next(i for i, t in enumerate(TRUCKS) if t[0] == name)

    def refresh_market(self):
        if not hasattr(self, "ev_list"):
            return
        self.mkt_title.set_text(f"Electric Vehicles and Marketplace  -  {money(self.data['money'])}")
        now = "an electric vehicle" if self.is_electric_now() else "a gas vehicle"
        self.mkt_info.set_text(f"You are driving the {self.truck_def()[0]}, {now}. "
                               f"Charging costs {money(market.CHARGE_PRICE * 100)} for 100 units of charge. "
                               + market.summary(self.data))
        rows = []
        for e in market.EVS:
            i = next(j for j, t in enumerate(TRUCKS) if t[0] == e[1])
            if i == self.data["truck"]:
                state = "Driving now."
            elif i in self.data["owned"]:
                state = f"You own it. Sells for {money(e[2] * market.SELL_BIG)}."
            else:
                state = f"{money(e[2])}."
            rows.append(f"{e[1]}: {state} Top speed {e[3]} km/h, battery {e[5]}. {e[8]}")
        self._fill_list(self.ev_list, rows)
        self._mkt_shown = market.sellables(self.data, self.market_lists())
        self._fill_list(self.mkt_list, [f"{x['kind']}: {x['name']}. Sells for {money(x['value'])}." for x in self._mkt_shown]
                        or ["Nothing to sell yet. Things you buy show up here."])

    def ev_buy_or_drive(self):
        i = self._ev_index()
        if i is None:
            return self.say("Choose an electric vehicle first.")
        had = i in self.data["owned"]
        self.buy_truck(i)
        if self.data["truck"] == i and self.snd():
            self._play_seq([("cash", 0)] if not had else [])
            self.sound.later(1200, lambda: self.sound.effect_named(vehicle_sound_kind(i), 0.8))
        return self.data["truck"] == i

    def _sold_sound(self):
        if self.snd():
            self._play_seq([("register_beep", 0), ("cash", 400)])

    def ev_sell(self):
        i = self._ev_index()
        if i is None:
            return self.say("Choose an electric vehicle first.")
        if i not in self.data["owned"]:
            return self.say(f"You do not own the {TRUCKS[i][0]}.")
        if i == self.data["truck"]:
            return self.say("You are driving it. Drive a different vehicle first, then sell this one.")
        if self.trip:
            return self.say("Finish your drive first.")
        ok, msg = market.sell(self.data, self.market_lists(), f"veh:{i}")
        if ok:
            self._sold_sound()
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def market_sell(self):
        if self.trip:
            return self.say("Finish your drive first.")
        row = self.mkt_list.get_selected_row()
        shown = getattr(self, "_mkt_shown", [])
        if row is None or row.get_index() >= len(shown):
            return self.say("Choose something to sell first.")
        ok, msg = market.sell(self.data, self.market_lists(), shown[row.get_index()]["key"])
        if ok:
            self._sold_sound()
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    # ---- 2.24.0: Food Delivery, Uber and Lyft page -----------------------------
    def build_delivery(self):
        sc_win, box = self._page_box("deliv_title", "deliv_info")
        self._heading(box, "Order food delivery to your door:")
        self.food_place_combo, _ = self._combo(
            box, "Restaurant:", [f"{p['name']} ({p['kind']})" for p in rides_food.FOOD_PLACES],
            "Choose a restaurant that delivers")
        self.food_place_combo.connect("changed", lambda _c: (self.refresh_delivery(), self._section_sound("mall_food_court")))
        self.food_list = self._list(box, "Menu", "Choose something to eat, then press Enter or Order delivery",
                                    140, self.order_food)
        self._button_row(box, [("_Order delivery", "Pay, and a driver brings it to your door", self.order_food)])
        # 2.33.0: Sona AI food delivery
        self._heading(box, "Sona AI food delivery: say what you feel like, and the AI picks and sends it:")
        crow = Gtk.Box(spacing=8)
        clab = Gtk.Label.new_with_mnemonic("What do you feel _like eating?")
        self.ai_craving = Gtk.Entry()
        self.ai_craving.set_placeholder_text("For example: something spicy and cheap")
        clab.set_mnemonic_widget(self.ai_craving)
        name_widget(self.ai_craving, "What do you feel like eating?",
                    "Type a few words, like spicy, healthy, sweet, cheap, fast, breakfast or sushi. Leave it empty to let Sona AI decide.")
        self.ai_craving.connect("activate", lambda _e: self.ai_suggest())
        crow.pack_start(clab, False, False, 0)
        crow.pack_start(self.ai_craving, True, True, 0)
        box.pack_start(crow, False, False, 0)
        self.ai_budget_combo, _ = self._combo(box, "Budget:", [b[1] for b in goals_story.BUDGETS],
                                              "The most the food itself may cost")
        self.ai_courier_combo, _ = self._combo(
            box, "Delivered by:", [f"{c['name']}" + (f", ${c['fee']:.2f} extra" if c["fee"] else "") for c in goals_story.AI_COURIERS],
            "A self-driving robot car, a faster delivery drone, or the fastest, an AI helicopter")
        self.ai_courier_combo.connect("changed", lambda _c: self._section_sound(
            goals_story.AI_COURIERS[max(0, self.ai_courier_combo.get_active())]["sound"]))
        self.ai_label = Gtk.Label(label="Sona AI is ready. Type what you feel like, then press Ask Sona AI.",
                                  xalign=0, wrap=True, selectable=True)
        box.pack_start(self.ai_label, False, False, 0)
        self._button_row(box, [
            ("Ask Sona _AI", "Sona AI picks a meal and tells you why", self.ai_suggest),
            ("Order what Sona AI picked", "Pay, and a robot car, drone or helicopter brings it", self.ai_order),
            ("Surprise me", "Sona AI picks and orders right away", lambda: self.ai_order(surprise=True)),
            ("Sona AI orders when I am very hungry: on or off", "Let Sona AI feed you by itself", self.ai_auto_toggle),
        ])
        self._heading(box, "Get a ride with Uber or Lyft:")
        self.ride_combo, _ = self._combo(box, "Ride:", [f"{r['name']}. {r['about']}" for r in rides_food.RIDE_OPTIONS],
                                         "Choose Uber or Lyft and the kind of car")
        self.ride_dest_combo, _ = self._combo(box, "Ride to:", [n for _k, n in daily_life.DESTINATIONS],
                                              "Where the driver takes you")
        self.ride_combo.connect("changed", lambda _c: (self.refresh_delivery(), self._section_sound("car_door_out")))
        self.ride_dest_combo.connect("changed", lambda _c: (self.refresh_delivery(), self._section_sound(
            daily_life.DESTINATION_SOUNDS.get(daily_life.DESTINATIONS[max(0, self.ride_dest_combo.get_active())][0]))))
        self.ride_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.ride_label, False, False, 0)
        self._button_row(box, [("_Book the ride", "A driver picks you up and drives you there", self.book_ride)])
        self._heading(box, "Optional job: drive for Uber or Lyft, or deliver food for Uber Eats. Your car drives itself:")
        self.gig_combo, _ = self._combo(box, "Work for:", [g["name"] for g in rides_food.GIGS],
                                        "Choose who to drive for. No interview needed")
        self.gig_combo.connect("changed", lambda _c: (self.refresh_delivery(), self._section_sound("phone_text")))
        self.gig_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.gig_label, False, False, 0)
        self._button_row(box, [
            ("_Take a trip", "Accept the next request and hear the whole drive", lambda: self.start_gig(False)),
            ("_Quick trip", "Accept the next request; you are there in a few seconds", lambda: self.start_gig(True)),
        ])
        return sc_win

    def refresh_delivery(self):
        if not hasattr(self, "food_list"):
            return
        rides_food.ensure(self.data)
        hunger = daily_life.hunger_words(self._daily()["hunger"])
        self.deliv_title.set_text(f"Food Delivery, Uber and Lyft  -  {money(self.data['money'])}")
        here = daily_life.place_name(self._daily()["commute"]["place"], self._employer())
        self.deliv_info.set_text(f"You feel {hunger}. You are at {here}. Everyone has a Driver's License, "
                                 "so you can also drive for Uber, Lyft or Uber Eats.")
        p = rides_food.FOOD_PLACES[max(0, self.food_place_combo.get_active())]
        rows = []
        for name, price, _h in p["items"]:
            total = rides_food.food_total(price)[4]
            rows.append(f"{name}: ${price:,.2f}. With delivery, fees and tip ${total:,.2f}.")
        self._fill_list(self.food_list, rows)
        r = rides_food.RIDE_OPTIONS[max(0, self.ride_combo.get_active())]
        dest, dname = daily_life.DESTINATIONS[max(0, self.ride_dest_combo.get_active())]
        km = daily_life.COMMUTE_KM.get(dest, 3.0)
        self.ride_label.set_text(f"{r['name']} to {daily_life.place_name(dest, self._employer())}, {km:.1f} km: "
                                 f"${rides_food.ride_price(r['id'], km):,.2f}.")
        self.gig_label.set_text(rides_food.gig_summary(self.data))

    def order_food(self):
        p = rides_food.FOOD_PLACES[max(0, self.food_place_combo.get_active())]
        row = self.food_list.get_selected_row()
        if row is None:
            return self.say("Choose something from the menu first.")
        ok, msg, order = rides_food.order_food(self.data, p["id"], row.get_index())
        if not ok:
            return self.say(msg)
        order["driver"] = random.choice(home_visits.DRIVERS)
        self.track("food_order")
        if self.snd():
            self.sound.effect_named("phone_dial", 0.5)
            self.sound.later(1500, lambda: self.sound.effect_named("notification", 0.6))
        self.save()
        self.refresh_all()
        self.say(msg)
        self._food_on_the_way(order, ai=False)
        return True

    FOOD_STEP_MS = 3500          # 2.33.0: time between "what is happening" lines while food is on the way

    def _food_on_the_way(self, order, ai):
        """2.33.0: tell the player each step, then ring the doorbell (or hand it over away from home)."""
        steps = home_visits.food_steps(order, ai=ai, driver=order.get("driver"))
        for i, line in enumerate(steps):
            def tell(line=line):
                if self.snd():
                    self.sound.effect_named("phone_text", 0.45)
                self.notify(line, None)
                self.say(line, urgent=False)
                return False
            GLib.timeout_add(self.FOOD_STEP_MS * (i + 1), tell)

        def arrive():
            text, sound, eaten = home_visits.food_arrives(self.data, order, self._at_home(), ai=ai)
            if self.snd():
                self.sound.effect_named(sound, 0.8)
                if eaten:
                    self.sound.later(1500, lambda: self.sound.effect_named("eat_meal", 0.6))
            self.notify(text, None)
            self.save()
            self.refresh_all()
            self.say(text)
            if ai:                      # 2.41.0: the food robot calls you, or hands over the bag
                self.bot_say(bots.voice(bots.courier(order), "work" if eaten else "hi"), text)
            return False
        GLib.timeout_add(self.FOOD_STEP_MS * (len(steps) + 1), arrive)

    # ---- 2.33.0: Sona AI food delivery ------------------------------------------
    def _ai_pick(self, craving=None):
        b = goals_story.BUDGETS[max(0, self.ai_budget_combo.get_active())][2]
        text = self.ai_craving.get_text() if craving is None else craving
        return goals_story.ai_pick(rides_food.FOOD_PLACES, text, b, self._daily()["hunger"],
                                   datetime.datetime.now().hour)

    def ai_suggest(self):
        p, i, why = self._ai_pick()
        if p is None:
            self.ai_pick = None
            self.ai_label.set_text(why)
            return self.say(why)
        courier = goals_story.AI_COURIERS[max(0, self.ai_courier_combo.get_active())]
        name, price, _f = p["items"][i]
        self.ai_pick = (p, i)
        text = (f"Sona AI suggests {name.lower()} from {p['name']}, ${goals_story.ai_total(price, courier['id']):,.2f} "
                f"by {courier['name'].lower()}. {why} Press Order what Sona AI picked to get it.")
        self.ai_label.set_text(text)
        if self.snd():
            self.sound.effect_named("computer_on", 0.4)
            self.sound.later(500, lambda: self.sound.effect_named("typing_fast", 0.4))
        return self.say(text)

    def ai_order(self, surprise=False, auto=False):
        if surprise or auto or getattr(self, "ai_pick", None) is None:
            p, i, why = self._ai_pick("" if (surprise or auto) else None)
        else:
            (p, i), why = self.ai_pick, ""
        courier = goals_story.AI_COURIERS[0 if auto else max(0, self.ai_courier_combo.get_active())]
        ok, msg, order = goals_story.ai_order(self.data, p, i, courier["id"])
        if not ok:
            return self.say(msg) if not auto else False
        self.ai_pick = None
        if auto:
            msg = "You are very hungry, so Sona AI ordered for you. " + msg
        elif why and surprise:
            msg += " " + why
        self.track("ai_food")
        if self.snd():
            self.sound.effect_named("computer_on", 0.4)
            self.sound.later(1200, lambda: self.sound.effect_named("notification", 0.6))
            self.sound.later(5000, lambda: self.sound.effect_named(courier["sound"], 0.55))
        self.ai_label.set_text(msg)
        self.save()
        self.refresh_all()
        self.notify(msg, None) if auto else self.say(msg)
        self._food_on_the_way(order, ai=True)
        return True

    def ai_auto_toggle(self):
        msg = goals_story.ai_toggle_auto(self.data)
        self.save()
        self.say(msg)

    def ai_auto_watch(self):
        """Every minute: Sona AI orders by itself when you are very hungry, if you turned that on."""
        try:
            busy = bool(self.trip) or getattr(self, "task", None) is not None or self._ai_busy_until > time.time()
            if goals_story.ai_should_auto(self.data, self._daily()["hunger"], busy):
                if self.ai_order(auto=True):
                    self._ai_busy_until = time.time() + 600
        except Exception as e:      # never let the watcher stop the game
            print("Sona AI auto order:", e, file=sys.stderr)
        return True

    def book_ride(self):
        r = rides_food.RIDE_OPTIONS[max(0, self.ride_combo.get_active())]
        dest = daily_life.DESTINATIONS[max(0, self.ride_dest_combo.get_active())][0]
        return self._ride(r, dest)

    def office_cab(self):
        """2.26.0: Take a cab to work, from the Home Office tab."""
        if not self.data["employment"].get("hired"):
            return self.say("You do not have a job yet. Apply for one below.")
        return self._ride(next(r for r in rides_food.RIDE_OPTIONS if r["id"] == "cab"), "work")

    def _ride(self, r, dest):
        if self.trip:
            return self.say("You are driving. End the drive first.")
        if not self.check_not_handcuffed():
            return False
        c = self._daily()["commute"]
        name = daily_life.place_name(dest, self._employer())
        if dest == c["place"]:
            return self.say(f"You are already at {name}.")
        if dest == "work" and not self.data["employment"].get("hired"):
            return self.say("You do not have a job yet. Get hired on the Jobs tab (Alt+J) first.")
        if c["place"] == "home" and c["stage"] == "inside" and not self.check_home_door():
            return False
        ok, msg = rides_food.take_ride(self.data, r["id"], dest, daily_life.COMMUTE_KM.get(dest, 3.0), name)
        if not ok:
            return self.say(msg)
        self.track("ride")
        if r["id"] == "cab":
            self._play_seq([("taxi_horn", 0), ("taxi_door", 1200), ("seat_belt", 2600)])
        else:
            self._play_seq([("car_door_out", 0), ("seat_belt", 1800)])
        if self.snd():
            self.sound.later(2600, lambda: self.sound.engine(45, 0.4, self.data["settings"]["engine"], "car"))
            self.sound.later(4500, lambda: self.sound.engine(60, 0.3, self.data["settings"]["engine"], "car"))
            self.sound.later(6500, lambda: self.sound.engine(0, 0, False, "car"))
        self.save()
        self.refresh_all()
        self.say(msg)

        def there():
            text = rides_food.ride_arrive(self.data, dest, name)
            self._play_seq([("car_door_in", 0), ("footstep", 900), ("footstep_2", 1350), ("door_open", 1900)])
            self.save()
            self.refresh_all()
            self.say(text)
            return False
        GLib.timeout_add(7000, there)
        return True

    def start_gig(self, quick):
        if self.trip:
            return self.say("You are already driving.")
        if not self.check_not_handcuffed():
            return False
        if self.data["fuel"] < 2:
            return self.say("Your tank is nearly empty. Press Buy fuel on the Drive tab first.")
        gig = rides_food.GIGS[max(0, self.gig_combo.get_active())]
        job = rides_food.make_gig(gig["id"])
        intro = rides_food.gig_intro(job)
        if self.snd():
            self.sound.effect_named("notification", 0.6)
        if quick:
            self.data["fuel"] = max(0, self.data["fuel"] - job["km"] * self.truck_stats()["lpk"] * 0.1)
            if self.snd():
                kind = self.active_sound_kind()
                self.sound.later(800, lambda: self.sound.engine(45, 0.5, self.data["settings"]["engine"], kind))
                self.sound.later(3500, lambda: self.sound.engine(70, 0.3, self.data["settings"]["engine"], kind))
                self.sound.later(6000, lambda: self.sound.engine(0, 0, False, kind))
            self.say(intro + " Quick trip: your car drives itself there.")

            def done():
                self.data["stats"]["km"] += job["km"]
                text = rides_food.finish_gig(self.data, job)
                self.track("gig")
                if self.snd():
                    self.sound.air_brake()
                    self.sound.later(700, self.sound.cash)
                self.save()
                self.refresh_all()
                self.say(text)
                return False
            GLib.timeout_add(6800, done)
            return True
        self.trip = Trip(job, self.truck_stats(), self.data["settings"], self.data["fuel"])
        self._leave_building()
        self.trip.rain = False if random.random() < 0.7 else self.trip.rain
        self.paused = False
        self.notebook.set_current_page(0)
        self.road.grab_focus()
        self.sound.hush()
        self.say(intro + " Your car drives itself there. Press 3 for the distance left, 6 for the next sign, or P to pause.")
        self.refresh_all()
        return True

    # ---- Garage page -----------------------------------------------------
    def build_garage(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.garage_title = Gtk.Label(xalign=0)
        self.garage_title.get_style_context().add_class("title")
        box.pack_start(self.garage_title, False, False, 0)
        self.garage_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.garage_info, False, False, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("_Repair vehicle", "Pay the garage to fix all body damage. For oil, tires and more, use the Mechanic tab (Alt+9)", self.repair),
                       False, False, 0)
        box.pack_start(row, False, False, 0)
        # 2.24.1: build the engine of the 1968 Corvette that comes with your home.
        self.corvette_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.corvette_label, False, False, 0)
        self.corvette_btn = big_button("Convert the _Corvette to electric: next step",
                                       "Do the next step of converting your 1968 Corvette to electric, or back to the V8",
                                       self.corvette_convert_step)
        self.corvette_btn.set_no_show_all(True)
        crow = Gtk.Box(spacing=8)
        crow.pack_start(self.corvette_btn, False, False, 0)
        box.pack_start(crow, False, False, 0)
        box.pack_start(Gtk.Label(label="Upgrades for your current vehicle:", xalign=0), False, False, 0)
        self.upgrade_box = Gtk.Box(spacing=8)
        box.pack_start(self.upgrade_box, False, False, 0)
        box.pack_start(Gtk.Label(label="Car dealer. Buy a vehicle, or switch to one you own:", xalign=0),
                       False, False, 0)
        self.dealer_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.pack_start(self.dealer_box, False, False, 0)
        return box

    def refresh_garage(self):
        t = self.truck_def()
        st = self.truck_stats()
        u = self.upgrades()
        self.garage_title.set_text(f"Garage  -  {money(self.data['money'])}")
        self.garage_info.set_text(
            f"Your vehicle: {t[0]}. {t[8]} Top speed {st['top']} km/h, "
            f"fuel tank {self.tank_size()} litres, uses {st['lpk']:.2f} litres per km. "
            f"Damage {self.data['damage']:.0f} percent. Upgrades: engine {u['engine']}, "
            f"tank {u['tank']}, eco {u['eco']} (of {MAX_UPGRADE} each).")
        for c in self.upgrade_box.get_children():
            self.upgrade_box.remove(c)
        for key, (title, desc, base) in UPGRADES.items():
            lvl = u[key]
            if lvl >= MAX_UPGRADE:
                label = f"{title}: maxed"
            else:
                label = f"{title} {lvl + 1}: {money(base * (lvl + 1))}"
            b = big_button(label, desc, self.buy_upgrade, key)
            b.set_sensitive(lvl < MAX_UPGRADE)
            self.upgrade_box.pack_start(b, False, False, 0)
        cv = rides_food.corvette_index(TRUCKS)
        has_cv = cv in self.data["owned"]
        self.corvette_label.set_text(rides_food.engine_status(self.data) if has_cv else
                                     "Buy a home and a navy blue 1968 Corvette comes with it. You can convert it to electric here.")
        self.corvette_btn.set_visible(has_cv)
        c68 = self.data.get("corvette68", {})
        to_ev = (c68.get("job") or ("to_v8" if c68.get("electric") else "to_ev")) == "to_ev"
        self.corvette_btn.set_label("Convert the _Corvette to electric: next step" if to_ev
                                    else "Put the _Corvette's V8 back in: next step")
        for c in self.dealer_box.get_children():
            self.dealer_box.remove(c)
        order = ([cv] if has_cv else []) + [i for i in range(len(TRUCKS)) if i != cv]   # the Corvette comes first
        for i in order:
            tr = TRUCKS[i]
            if not daily_life.for_sale(i, self.data["owned"]):
                continue
            if i == self.data["truck"]:
                label = f"{tr[0]} (driving now)"
            elif i == cv and self.data.get("corvette68", {}).get("job"):
                label = f"{tr[0]} (conversion under way: finish it above)"
            elif i in self.data["owned"]:
                label = f"Drive the {tr[0]}"
            else:
                label = f"Buy {tr[0]} for {money(tr[2])}"
            tip = (f"Class {tr[1]}, top speed {tr[3]} km/h, tank {tr[5]} litres, "
                   f"{tr[6]} litres per km. {tr[8]}")
            b = big_button(label, tip, self.buy_truck, i)
            b.set_halign(Gtk.Align.START)
            b.set_sensitive(i != self.data["truck"])
            self.dealer_box.pack_start(b, False, False, 0)
        self.upgrade_box.show_all()
        self.dealer_box.show_all()

    def repair(self):
        if self.trip:
            return self.say("Finish your drive before going to the garage.")
        d = self.data["damage"]
        if d < 0.5:
            return self.say("Your vehicle has no damage.")
        cost = d * REPAIR_PRICE
        if cost > self.data["money"]:
            return self.say(f"Repairs cost {money(cost)}. You do not have enough money.")
        self.data["money"] -= cost
        self.data["damage"] = 0
        self.save()
        self.refresh_all()
        self.say(f"Vehicle repaired for {money(cost)}. Good as new!")

    def buy_upgrade(self, key):
        if self.trip:
            return self.say("Finish your drive before going to the garage.")
        u = self.upgrades()
        title, _d, base = UPGRADES[key]
        if u[key] >= MAX_UPGRADE:
            return self.say(f"{title} is already at the top level.")
        cost = base * (u[key] + 1)
        if cost > self.data["money"]:
            return self.say(f"{title} costs {money(cost)}. You have {money(self.data['money'])}.")
        self.data["money"] -= cost
        u[key] += 1
        self.sound.cash()
        self.save()
        self.refresh_all()
        self.say(f"Installed {title} level {u[key]}. You have {money(self.data['money'])} left.")

    def _home_corvette_gift(self):
        if not rides_food.give_home_corvette(self.data, TRUCKS):
            return ""
        if self.snd():
            self.sound.later(2500, lambda: self.sound.effect_named("hood_close", 0.7))
        return ("A navy blue 1968 Chevy Corvette Stingray with a 427 V8 comes with your home! It is first in your "
                "Garage. You can convert it to electric there (Alt+G). ")

    def corvette_convert_step(self):
        if self.trip:
            return self.say("Finish your drive before working in the garage.")
        cv = rides_food.corvette_index(TRUCKS)
        if cv not in self.data["owned"]:
            return self.say("Buy a home first. A 1968 Corvette comes with it.")
        ok, msg, snd = rides_food.convert_step(self.data, in_use=self.data["truck"] == cv)
        if ok and snd and self.snd():
            self.sound.effect_named(snd, 0.8)
            if not self.data["corvette68"].get("job"):
                self.sound.later(7500, self.sound.fanfare)
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def buy_truck(self, i):
        if self.trip:
            return self.say("Finish your drive before going to the garage.")
        ok, why = rides_food.can_drive_vehicle(self.data, i, TRUCKS)
        if not ok:
            return self.say(why)
        tr = TRUCKS[i]
        if i not in self.data["owned"]:
            if tr[2] > self.data["money"]:
                return self.say(f"The {tr[0]} costs {money(tr[2])}. You have "
                                f"{money(self.data['money'])}. Keep delivering!")
            self.data["money"] -= tr[2]
            self.data["owned"].append(i)
            self.sound.cash()
            msg = f"You bought the {tr[0]}! "
        else:
            msg = ""
        self.data["truck"] = i
        self.data["stolen_vehicle"] = None
        self.data["fuel"] = min(self.data["fuel"], self.tank_size()) if msg == "" else self.tank_size()
        self.new_jobs()
        self.save()
        self.refresh_all()
        self.say(msg + f"You are now driving the {tr[0]}.")

    # ---- Plane page ------------------------------------------------------
    def build_plane(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.plane_title = Gtk.Label(xalign=0)
        self.plane_title.get_style_context().add_class("title")
        box.pack_start(self.plane_title, False, False, 0)
        self.plane_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.plane_info, False, False, 0)
        btn_row = Gtk.Box(spacing=8)
        btn_row.pack_start(big_button("Start Plane Engine", "Start your SkyRunner propeller engine", self.start_plane_engine), False, False, 0)
        btn_row.pack_start(big_button("Refuel Plane", "Fill aviation fuel tank to 100%", self.refuel_plane), False, False, 0)
        btn_row.pack_start(big_button("Fly to Selected Town", "Take off and fly immediately to the chosen town", self.fly_plane_selected), False, False, 0)
        box.pack_start(btn_row, False, False, 0)
        box.pack_start(Gtk.Label(label="Select a destination airport and fly anytime (your plane starts owned immediately):", xalign=0), False, False, 0)
        self.plane_list = Gtk.ListBox()
        name_widget(self.plane_list, "Plane destinations", "Select a town and press Enter or Fly to Selected Town")
        self.plane_list.connect("row-activated", lambda _l, _r: self.fly_plane_selected())
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(220)
        sc.add(self.plane_list)
        box.pack_start(sc, False, True, 0)
        return box

    def refresh_plane(self):
        p = self.data.setdefault("plane", {"owned": True, "name": "SkyRunner Prop Plane", "fuel": 100.0, "flights": 0, "air_km": 0.0})
        here = self.data["city"]
        self.plane_title.set_text(f"{p['name']} ({here} Airfield)  -  {money(self.data['money'])} cash")
        self.plane_info.set_text(
            f"Owned: Yes (ready from day 1). Current airfield: {here}. "
            f"Aviation fuel: {p['fuel']:.0f}%. Flights flown: {p['flights']}, Air distance: {p['air_km']:.1f} km.")
        texts = []   # 2.28.1: filled by _fill_list, which only changes what changed
        self._plane_dests = sorted((c for c in CITIES if c != here), key=lambda c: city_distance(here, c))
        for dest in self._plane_dests:
            km = city_distance(here, dest)
            fuel_need = max(4.0, round(km * 2.2, 1))
            cargo_pay = int(km * 150)
            text = f"Fly to {dest} ({km} km) - uses {fuel_need:.0f}% fuel, Air Cargo pay {money(cargo_pay)}"
            texts.append(text)
        self._fill_list(self.plane_list, texts)

    def start_plane_engine(self):
        if self.snd():
            self.sound.plane_start()
        self.say(f"You prime the throttle and start your {self.data['plane']['name']} propeller engine at {self.data['city']} Airfield.")

    def refuel_plane(self):
        p = self.data["plane"]
        need = max(0.0, 100.0 - float(p.get("fuel", 100.0)))
        if need < 0.5:
            return self.say("Your plane already has 100% aviation fuel.")
        cost = round(need * PLANE_DEF["fuel_price_per_pct"], 2)
        if cost > self.data["money"]:
            return self.say(f"Refueling costs {money(cost)}. You have {money(self.data['money'])}.")
        self.data["money"] -= cost
        p["fuel"] = 100.0
        if self.snd():
            self.sound.glug()
            self.sound.later(400, self.sound.cash)
        self.save()
        self.refresh_all()
        self.say(f"Plane refueled to 100% for {money(cost)}.")

    def fly_plane_selected(self):
        row = self.plane_list.get_selected_row()
        if row is None or not getattr(self, "_plane_dests", None):
            return self.say("Choose a destination airport first.")
        self.fly_plane_to(self._plane_dests[row.get_index()], cargo=False)

    def fly_plane_cargo(self):
        row = self.plane_list.get_selected_row()
        if row is None or not getattr(self, "_plane_dests", None):
            return self.say("Choose a destination airport first.")
        self.fly_plane_to(self._plane_dests[row.get_index()], cargo=True)

    def fly_plane_to(self, dest, cargo=False):
        if self.trip:
            return self.say("Finish your road delivery before taking off in your plane.")
        if not self.check_not_handcuffed():
            return False
        here = self.data["city"]
        if dest == here or dest not in CITIES:
            return self.say(f"You are already in {here}.")
        p = self.data["plane"]
        km = city_distance(here, dest)
        fuel_need = max(4.0, round(km * 2.2, 1))
        if p.get("fuel", 0.0) < fuel_need:
            return self.say(f"Not enough aviation fuel for {dest} ({fuel_need:.0f}% needed). Press Refuel Plane first.")
        p["fuel"] = round(p["fuel"] - fuel_need, 1)
        p["flights"] = p.get("flights", 0) + 1
        p["air_km"] = round(p.get("air_km", 0.0) + km, 1)
        self.data["city"] = dest
        if self.data["home"].get("inside") and self._active_home()["city"] != dest:
            self.data["home"]["inside"] = False
            self.data["home"]["room"] = 0
        pay_msg = ""
        if cargo:
            pay = int(km * 150)
            self.data["money"] += pay
            self.data["stats"]["earned"] += pay
            pay_msg = f" Air Cargo delivered for {money(pay)}!"
        self.new_jobs()
        if self.snd():
            self.sound.hush()
            self.sound.plane_takeoff()
            self.sound.later(1800, self.sound.plane_cruise)
            self.sound.later(3400, self.sound.plane_land)
            if cargo:
                self.sound.later(4200, self.sound.cash)
            self.sound.later(5000, lambda d=dest: self.sound.scene(PLACE_SOUNDS.get(d, "outdoors")))
        self.save()
        self.refresh_all()
        self.say(f"Cleared for takeoff! Flew {km} km from {here} to {dest} in your {p['name']}.{pay_msg} Fuel left: {p['fuel']:.0f}%.")
        return True

    # ---- Home, Store, Friends pages --------------------------------------
    def _active_home(self):
        hid = self.data["home"].get("active", "apt")
        return next((h for h in all_homes(self.data) if h["id"] == hid), HOMES[0])

    def build_home(self):
        sc_win = Gtk.ScrolledWindow()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        sc_win.add(box)
        self.home_title = Gtk.Label(xalign=0)
        self.home_title.get_style_context().add_class("title")
        box.pack_start(self.home_title, False, False, 0)
        self.home_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.home_info, False, False, 0)
        door_row = Gtk.Box(spacing=8)
        self.rent_apt_btn = big_button("_Rent Apartment ($350)", "Sign lease on Starter Apartment for $350", self.rent_apartment)
        self.home_lock_btn = big_button("Scan _Fingerprint to Unlock", "Scan your biometric fingerprint to lock or unlock the front door", self.toggle_home_lock)
        self.home_fp_btn = big_button("Check Fin_gerprint Lock", "Verify or re-enroll your biometric fingerprint on this door", self.check_fingerprint_lock)
        self.home_door_btn = big_button("Step _outside or enter", "Go out of or into your apartment or house", self.toggle_home_inside)
        door_row.pack_start(self.rent_apt_btn, False, False, 0)
        door_row.pack_start(self.home_lock_btn, False, False, 0)
        door_row.pack_start(self.home_fp_btn, False, False, 0)
        door_row.pack_start(self.home_door_btn, False, False, 0)
        door_row.pack_start(big_button("_Walk rooms", "Walk between rooms inside your home", self.walk_home_room), False, False, 0)
        box.pack_start(door_row, False, False, 0)
        # 2.41.0: how clean the home is, and the cleaner bots
        self.home_clean_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.home_clean_label, False, False, 0)
        self.home_clean_btn = big_button("Have a cleaner bot clean now", "Your cleaner bot cleans this home right away",
                                         self.home_clean_now)
        self.home_clean_btn.set_halign(Gtk.Align.START)
        box.pack_start(self.home_clean_btn, False, False, 0)
        # 2.40.0: visitors at your door
        self.door_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.door_label, False, False, 0)
        visit_row = Gtk.Box(spacing=8)
        self.door_answer_btn = big_button("Answer the door", "Open the door and hear what the visitor offers", self.door_answer)
        self.door_yes_btn = big_button("Take the offer", "Say yes to what the visitor at your door offers", self.door_accept)
        self.door_no_btn = big_button("Say no thanks", "Politely send the visitor away", self.door_decline)
        for b in (self.door_answer_btn, self.door_yes_btn, self.door_no_btn):
            visit_row.pack_start(b, False, False, 0)
        box.pack_start(visit_row, False, False, 0)
        # 2.40.0: the elevator in apartment buildings and the mansion
        self.elev_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.elev_label, False, False, 0)
        self.elev_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.pack_start(self.elev_box, False, False, 0)
        item_row = Gtk.Box(spacing=8)
        self.couch_btn = big_button("Sit on Cou_ch", "Relax on your couch", lambda: self.use_furniture("couch"))
        self.tv_btn = big_button("Watch T_V", "Turn on your 4K Smart TV", lambda: self.use_furniture("tv"))
        self.pc_btn = big_button("Use Com_puter", "Use your home computer", lambda: self.use_furniture("computer"))
        self.smoke_btn = big_button("Have a Smo_ke", "Light a cigarette (K)", self.do_smoke)
        self.drink_btn = big_button("Have a Drin_k", "Open and drink a cold beverage (B)", self.do_drink)
        for b in (self.couch_btn, self.tv_btn, self.pc_btn, self.smoke_btn, self.drink_btn):
            item_row.pack_start(b, False, False, 0)
        box.pack_start(item_row, False, False, 0)
        kitchen_row = Gtk.Box(spacing=8)
        self.coffee_btn = big_button("Brew Co_ffee (Coffee Pot)", "Brew fresh coffee in your full-size kitchen Coffee Pot", self.brew_coffee)
        self.fridge_btn = big_button("Open Fri_dge & Eat Meal", "Open your full-size Fridge and cook a fresh meal from groceries", self.use_fridge)
        self.kitchen_check_btn = big_button("Chec_k Fridge & Kitchen", "Check Coffee Pot and Fridge inventory in your full-size kitchen", self.check_kitchen)
        for b in (self.coffee_btn, self.fridge_btn, self.kitchen_check_btn):
            kitchen_row.pack_start(b, False, False, 0)
        box.pack_start(kitchen_row, False, False, 0)
        self.routine_label = Gtk.Label(xalign=0, wrap=True)
        box.pack_start(self.routine_label, False, False, 0)
        routine_row = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=6, column_spacing=8)
        for r in DAILY_ROUTINE:
            routine_row.add(big_button(r["name"], r["text"], self.do_routine, r["id"]))
        box.pack_start(routine_row, False, False, 0)
        box.pack_start(Gtk.Label(label="Street vehicles parked outside (unlock front door, step outside, break in, then hotwire):", xalign=0), False, False, 0)
        self.street_list = Gtk.ListBox()
        name_widget(self.street_list, "Street vehicles", "Select a parked vehicle outside to break into or hotwire and steal")
        for sv in STREET_VEHICLES:
            row = Gtk.ListBoxRow()
            lab = Gtk.Label(label=f"{sv['name']} (top {sv['top']} km/h) - {sv['desc']}", xalign=0, margin=5, wrap=True)
            row.add(lab)
            name_widget(row, sv["name"])
            self.street_list.add(row)
        first_sv = self.street_list.get_row_at_index(0)
        if first_sv:
            self.street_list.select_row(first_sv)
        box.pack_start(self.street_list, False, False, 0)
        theft_row = Gtk.Box(spacing=8)
        theft_row.pack_start(big_button("_Break into vehicle", "Pry open the selected parked vehicle", self.breakin_selected), False, False, 0)
        theft_row.pack_start(big_button("Hot_wire and steal", "Hotwire the broken-in vehicle and steal it", self.hotwire_selected), False, False, 0)
        box.pack_start(theft_row, False, False, 0)
        box.pack_start(Gtk.Label(label="Real estate: Starter Apartment and 14 houses (every home includes a Full-Size Kitchen with Coffee Pot and Fridge):", xalign=0), False, False, 0)
        self.houses_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.pack_start(self.houses_box, False, False, 0)
        return sc_win

    def refresh_home(self):
        h = self.data["home"]
        inv = self.data["inventory"]
        cur = self._active_home()
        if home_buying.apartment_owned(self.data):
            lease_txt = "You own the Starter Apartment, no rent to pay"
        else:
            lease_txt = "Apartment lease active" if h.get("apt_rented") else "NO APARTMENT RENTED YET ($350 lease)"
        lock_txt = "Locked (Biometric Fingerprint)" if h.get("locked") else "Unlocked (Fingerprint Verified)"
        fp_txt = "Enrolled" if h.get("fingerprint_enrolled") else "Not enrolled yet"
        where = f"Inside ({self._room()['name']})" if h.get("inside") else "Outside in hallway / porch"
        furn = [it["name"] for it in STORE_ITEMS if it["kind"] == "furniture" and it["id"] in h.get("furniture", [])]
        furn_txt = ", ".join(furn) if furn else "none yet (visit Store)"
        mall_owned = [it["name"] for it in MALL_ITEMS if it["id"] in inv.get("mall_items", [])]
        mall_txt = f" Mall gear: {', '.join(mall_owned)}." if mall_owned else ""
        spouse_txt = f" Married to {self.data['spouse']}." if self.data.get("spouse") else ""
        self.home_title.set_text(f"Home: {cur['name']} ({cur['city']})  -  {money(self.data['money'])} cash")
        self.home_info.set_text(
            f"Lease: {lease_txt}. Location: {where}. Front door: {lock_txt}, Fingerprint ID: {fp_txt}. "
            f"Full-Size Kitchen: Coffee Pot ({inv.get('coffee', 0)} coffee left) and Full-Size Fridge ({inv.get('groceries', 0)} groceries, {inv.get('drinks', 0)} cold drinks). "
            f"Furniture: {furn_txt}. " + (f"Vape: {vape_shop.device_name(self.data)}, {self.data['vape_shop']['puffs']} puffs left."
                                           if vape_shop.vaping(self.data) else f"Smokes left: {inv.get('smokes', 0)}.")
            + f"{mall_txt}{spouse_txt}" + (" " + home_buying.summary(self.data) if home_buying.summary(self.data) else ""))
        if vape_shop.vaping(self.data):
            self.smoke_btn.set_label("Have a Va_pe")
            self.smoke_btn.set_tooltip_text("Take a vape hit (K)")
        else:
            self.smoke_btn.set_label("Have a Smo_ke")
            self.smoke_btn.set_tooltip_text("Light a cigarette (K)")
        if hasattr(self, "rent_apt_btn"):
            self.rent_apt_btn.set_sensitive(not h.get("apt_rented") and not home_buying.apartment_owned(self.data))
        self.home_lock_btn.set_label("Scan _Fingerprint to Unlock" if h.get("locked") else "_Lock Door (Fingerprint)")
        r = self._routine_today()
        left = [x["name"].lower() for x in DAILY_ROUTINE if x["id"] not in r["done"]]
        self.routine_label.set_text(f"Daily routine: {len(r['done'])} of {len(DAILY_ROUTINE)} done today."
                                    + (f" Still to do: {', '.join(left)}." if left else " All done. Great day!"))
        self.home_door_btn.set_label("Step _outside" if h.get("inside") else "Enter _home")
        self.refresh_elevator()
        self.refresh_door()
        self.refresh_home_clean()
        for c in self.houses_box.get_children():
            self.houses_box.remove(c)
        def add(lab, tip, cb, *args, sensitive=True):
            b = big_button(lab, tip, cb, *args)
            b.set_halign(Gtk.Align.START)
            b.set_sensitive(sensitive)
            self.houses_box.pack_start(b, False, False, 0)
        plans = home_buying.plans(self.data)
        for hs in all_homes(self.data):
            plan_txt = f" (payment plan: {money(plans[hs['id']]['owed'])} owed)" if hs["id"] in plans else ""
            if hs["id"] == "apt":
                # 2.39.0: rent it, buy it outright, or buy it with a payment plan
                apt_price = money(home_buying.APARTMENT_PRICE)
                if home_buying.apartment_owned(self.data):
                    lab = ("Starter Apartment in Maple Ridge (current home, you own it)" if cur["id"] == "apt"
                           else "Move to Starter Apartment in Maple Ridge (you own it)") + plan_txt
                    add(lab, hs["desc"], self.buy_or_switch_home, "apt", sensitive=cur["id"] != "apt")
                    continue
                if h.get("apt_rented"):
                    add("Starter Apartment in Maple Ridge (rented - current lease)", hs["desc"], self.buy_or_switch_home, "apt",
                        sensitive=cur["id"] != "apt")
                else:
                    add("Rent Starter Apartment in Maple Ridge ($350/mo)", hs["desc"], lambda _id=None: self.rent_apartment())
                add(f"Buy Starter Apartment in Maple Ridge for {apt_price}", "Buy your apartment outright: no more rent",
                    self.buy_apartment, False)
                add(f"Buy Starter Apartment with a payment plan: {home_buying.terms_text(home_buying.APARTMENT_PRICE)}",
                    "Pay part now and move in, then the rest monthly", self.buy_apartment, True)
                continue
            owned = hs["id"] in h.get("owned", [])
            active = hs["id"] == cur["id"]
            if active:
                lab = f"{hs['name']} in {hs['city']} (current home)" + plan_txt
            elif owned:
                lab = f"Move to {hs['name']} in {hs['city']}" + (" (you built it)" if hs.get("built") else "") + plan_txt
            else:
                lab = f"Buy {hs['name']} in {hs['city']} for {money(hs['price'])}"
            add(lab, hs["desc"], self.buy_or_switch_home, hs["id"], sensitive=not active)
            if not owned and hs.get("price", 0) > 0 and not hs.get("built"):
                add(f"Buy {hs['name']} with a payment plan: {home_buying.terms_text(hs['price'])}",
                    "Pay part now and move in, then the rest monthly", self.buy_home_with_plan, hs["id"])
        for hid, pl in plans.items():
            add(f"Make a payment on {pl['name']}: {money(pl['payment'])}, {pl['payments_left']} left, next due {pl['next_due']}",
                "Pay the next monthly payment now from checking or cash", self.home_plan_pay, hid)
            add(f"Pay off {pl['name']}: {money(pl['owed'])}", "Pay everything still owed at once", self.home_plan_pay_off, hid)
        self.houses_box.show_all()

    def rent_apartment(self):
        if not self.check_not_handcuffed():
            return False
        h = self.data["home"]
        if home_buying.apartment_owned(self.data):
            self.say("You own the Starter Apartment, so there is no rent to pay.")
            return False
        if h.get("apt_rented"):
            self.say("Your Starter Apartment lease is already active in Maple Ridge.")
            return False
        rent = int(h.get("rent_due", 350))
        if self.data["money"] < rent:
            self.say(f"Renting Starter Apartment costs {money(rent)}, and you have {money(self.data['money'])}.")
            return False
        self.data["money"] -= rent
        h["apt_rented"] = True
        if "apt" not in h["owned"]:
            h["owned"].append("apt")
        h["active"] = "apt"
        h["inside"] = True
        h.setdefault("elev_floor", {})["apt"] = elevators.building("apt")["home"]   # 2.40.0
        h["locked"] = True
        h["fingerprint_enrolled"] = True
        h["room"] = 0
        if self.snd():
            self.sound.lease_sign()
            self.room_sound(1200)
        self.save()
        self.refresh_all()
        self.say(f"Signed apartment lease for {money(rent)} and enrolled your Biometric Fingerprint Smart Lock! You are inside Starter Apartment with the door locked.")
        return True

    # ---- 2.39.0: buying the apartment, and payment plans -------------------------
    def _move_in(self, hid):
        h = self.data["home"]
        if elevators.has_elevator(hid):
            h.setdefault("elev_floor", {})[hid] = elevators.building(hid)["home"]
        hs = next(x for x in all_homes(self.data) if x["id"] == hid)
        h["active"] = hid
        h["inside"] = True
        h["locked"] = True
        h["fingerprint_enrolled"] = True
        h["room"] = 0
        if self.data.get("city") != hs["city"]:
            self.data["city"] = hs["city"]
            self.new_jobs()
        self.room_sound(1200)
        return hs

    def buy_apartment(self, with_plan):
        if self.trip:
            return self.say("Finish your drive before buying a home.")
        if not self.check_not_handcuffed():
            return False
        if home_buying.apartment_owned(self.data):
            return self.say("You already own the Starter Apartment.")
        price = home_buying.APARTMENT_PRICE
        pay_now = home_buying.terms(price)["down"] if with_plan else price
        what = "the down payment on the Starter Apartment" if with_plan else "the Starter Apartment"
        if not self._checkout(pay_now, what):
            return False
        if with_plan:
            home_buying.open_plan(self.data, "apt", "Starter Apartment", price, today_str())
        else:
            home_buying.own(self.data, "apt")
        self._move_in("apt")
        if self.snd():
            self.sound.lease_sign()
            self.sound.later(900, lambda: self.sound.effect_named("keys_jingle", 0.6))
        self.save()
        self.refresh_all()
        if with_plan:
            p = home_buying.plans(self.data).get("apt")
            self.say(f"The Starter Apartment is yours! You paid {money(pay_now)} down. "
                     f"{p['payments_left']} monthly payments of {money(p['payment'])} come out by themselves, the first on {p['next_due']}. "
                     "No more rent. You are inside with the fingerprint door locked." + self._paid_note())
        else:
            self.say(f"You bought the Starter Apartment for {money(price)}! No more rent. "
                     "You are inside with the fingerprint door locked." + self._paid_note())
        return True

    def buy_home_with_plan(self, hid):
        if self.trip:
            return self.say("Finish your drive before buying a home.")
        if not self.check_not_handcuffed():
            return False
        hs = next(x for x in all_homes(self.data) if x["id"] == hid)
        if hid in self.data["home"].get("owned", []):
            return self.say(f"You already own {hs['name']}.")
        t = home_buying.terms(hs["price"])
        if not self._checkout(t["down"], f"the down payment on {hs['name']}"):
            return False
        home_buying.open_plan(self.data, hid, hs["name"], hs["price"], today_str())
        gift = self._home_corvette_gift()
        self._move_in(hid)
        if self.snd():
            self.sound.cash()
        self.save()
        self.refresh_all()
        p = home_buying.plans(self.data).get(hid)
        self.say(f"Congratulations! {hs['name']} in {hs['city']} is yours with a payment plan. You paid {money(t['down'])} down. "
                 f"{p['payments_left']} monthly payments of {money(p['payment'])} come out by themselves, the first on {p['next_due']}. "
                 + gift + f"You are now inside {hs['name']} with the fingerprint door locked." + self._paid_note())
        return True

    def home_plan_pay(self, hid=None):
        ps = home_buying.plans(self.data)
        if hid is None:
            hid = self.data["home"].get("active") if self.data["home"].get("active") in ps else next(iter(ps), None)
        if hid is None:
            return self.say("You have no payment plans. Buy a home with a payment plan on the Home tab (Alt+O).")
        ok, msg = home_buying.pay(self.data, hid)
        if ok and self.snd():
            self.sound.bank_atm()
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def home_plan_pay_off(self, hid):
        ok, msg = home_buying.pay_off(self.data, hid)
        if ok and self.snd():
            self.sound.cash()
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def toggle_home_lock(self):
        h = self.data["home"]
        if h.get("active") == "apt" and not h.get("apt_rented") and not h.get("owned"):
            if self.snd():
                self.sound.fingerprint_denied()
            return self.say("Rent the Starter Apartment ($350) first to enroll your front door fingerprint lock.")
        h["fingerprint_enrolled"] = True
        h["locked"] = not h.get("locked", True)
        if self.snd():
            self.sound.door_lock() if h["locked"] else self.sound.door_unlock()
        self.save()
        self.refresh_home()
        if h["locked"]:
            self.say("Fingerprint confirmed! Front door smart lock engaged." + (" Ready to head out and drive!" if not h.get("inside") else ""))
        else:
            self.say("Fingerprint verified! Smart lock unlocked." + (" You can now step outside." if h.get("inside") else ""))
        return True

    def check_fingerprint_lock(self):
        h = self.data["home"]
        if h.get("active") == "apt" and not h.get("apt_rented") and not h.get("owned"):
            if self.snd():
                self.sound.fingerprint_denied()
            return self.say("Rent the Starter Apartment ($350) or buy a house first to use the front door fingerprint lock.")
        h["fingerprint_enrolled"] = True
        if self.snd():
            self.sound.fingerprint_scan()
        self.save()
        self.refresh_home()
        driver = self.data.get("driver") or "Owner"
        state_txt = "locked" if h.get("locked") else "unlocked"
        self.say(f"Fingerprint verified for {driver}! Biometric smart lock active on {self._active_home()['name']} front door (currently {state_txt}).")
        return True

    def toggle_home_inside(self):
        h = self.data["home"]
        if h.get("active") == "apt" and not h.get("apt_rented") and not h.get("owned"):
            return self.say("Rent the Starter Apartment ($350) first before moving in!")
        if h.get("locked", True):
            if self.snd():
                self.sound.fingerprint_denied()
            return self.say("Access denied! Front door fingerprint lock is engaged. Scan your fingerprint to unlock first.")
        hid = h.get("active", "apt")
        ride_secs, ride_msg = (elevators.ride_home(self.data, hid) if not h.get("inside", True)
                               else (0, ""))                          # 2.40.0: up in the elevator first
        h["inside"] = not h.get("inside", True)
        h["room"] = 0
        if ride_secs:
            self.play_elevator(ride_secs)
        if self.snd() and not ride_secs:
            self.room_sound(1700)
            self.sound.door_open()
            self.sound.later(700, self.sound.indoor_step if h["inside"] else self.sound.footstep)
            self.sound.later(1150, self.sound.door_close)
            if h["inside"]:
                self.sound.later(1700, lambda: self.sound.effect_named("light_switch", 0.6))
            else:
                self.sound.later(1600, lambda: self.sound.effect_named("keys_jingle", 0.65))
        self.save()
        self.refresh_home()
        if h["inside"]:
            h["room"] = 0
            self.say((ride_msg + " " if ride_msg else "") + f"You step inside {self._active_home()['name']} and close the door.")
        elif elevators.has_elevator(hid) and not elevators.building(hid).get("private"):
            b = elevators.building(hid)
            self.say(f"You step out into the hallway of {b['name']}, on your floor. Lock your fingerprint smart door, "
                     "then take the elevator down to the lobby on the Home tab, or just go: the elevator takes you down.")
        else:
            self.say("You step outside onto the porch. Lock your fingerprint smart door before leaving to drive!")
        return True

    # ---- 2.40.0: elevators ----------------------------------------------------------------
    def _leave_building(self):
        """Driving away: you are down in the lobby (or the street) when you come back."""
        hid = self.data["home"].get("active", "apt")
        b = elevators.building(hid)
        if b and not b.get("private") and not self.data["home"].get("inside"):
            self.data["home"].setdefault("elev_floor", {})[hid] = b["lobby"]

    def play_elevator(self, secs):
        """The elevator: doors close, the ride, the ding and the doors opening, then your door."""
        if not self.snd():
            return
        ms = int(secs * 1000)
        self.sound.hush()
        self.sound.effect_named("elevator_doors", 0.7)
        self.sound.later(1500, lambda: self.sound.effect_named("elevator_ride_short" if secs < 5 else "elevator_ride", 0.6))
        self.sound.later(1500 + ms, lambda: self.sound.effect_named("ding", 0.6))
        self.sound.later(1700 + ms, lambda: self.sound.effect_named("elevator_arrive", 0.55))
        if self.data["home"].get("inside"):
            self.sound.later(3200 + ms, self.sound.door_open)
            self.sound.later(4100 + ms, self.sound.door_close)
            self.room_sound(4600 + ms)

    def ride_elevator(self, floor):
        h = self.data["home"]
        hid = h.get("active", "apt")
        b = elevators.building(hid)
        if not b:
            return self.say("Your home has no elevator.")
        if self.trip:
            return self.say("Finish your drive first.")
        if h.get("inside") and not b.get("private"):
            return self.say("Step outside your front door first, then take the elevator.")
        secs, msg = elevators.ride(self.data, hid, floor)
        if not secs:
            return self.say(msg)
        self.play_elevator(secs)
        self.save()
        self.refresh_home()
        self.say(msg)
        return True

    def refresh_elevator(self):
        if not hasattr(self, "elev_box"):
            return
        for c in self.elev_box.get_children():
            self.elev_box.remove(c)
        hid = self.data["home"].get("active", "apt")
        b = elevators.building(hid)
        if not b:
            self.elev_label.set_text("Elevator: your home has no elevator. Apartments, the loft, the penthouse and the mansion have one.")
            return
        here = elevators.where(self.data, hid)
        self.elev_label.set_text(f"Elevator in {b['name']}: you are at {elevators.stop_name(hid, here)}. Choose a floor:")
        for f, name in elevators.stops(hid):
            btn = big_button(f"Ride the elevator to {name}", f"Take the elevator to {name}", self.ride_elevator, f)
            btn.set_halign(Gtk.Align.START)
            btn.set_sensitive(f != here)
            self.elev_box.pack_start(btn, False, False, 0)
        self.elev_box.show_all()

    # ---- 2.40.0: visitors at your door --------------------------------------------------------
    def _at_home_now(self):
        h = self.data["home"]
        return bool(h.get("inside")) and not self.trip and bool(h.get("apt_rented") or h.get("owned"))

    def check_door_visitors(self):
        hid = self.data["home"].get("active", "apt")
        is_house = not elevators.has_elevator(hid) or bool((elevators.building(hid) or {}).get("private"))
        v = door_visitors.maybe_arrive(self.data, self._at_home_now(), is_house=is_house,
                                       has_pets=bool(self.data.get("pets")))
        if v:
            if self.snd():
                self.sound.effect_named(v["sound"], 0.75)
            self.notify(door_visitors.arrival_words(v), sound=None)
            self.refresh_door()

    def refresh_door(self):
        if not hasattr(self, "door_label"):
            return
        v = door_visitors.current(self.data)
        st = door_visitors.state(self.data)
        if not v:
            self.door_label.set_text("Your door: nobody is there right now. Neighbors and people from town come by "
                                     "now and then while you are home, offering food, jobs and services.")
        elif st.get("answered"):
            self.door_label.set_text(f"At your door: {v['who']}, offering {v['offer']}. Take the offer or say no thanks.")
        else:
            self.door_label.set_text(f"Someone is at your door: {v['who']}. Answer the door to hear what they offer.")
        for b in (self.door_answer_btn, self.door_yes_btn, self.door_no_btn):
            b.set_sensitive(bool(v))

    def door_answer(self):
        v, msg = door_visitors.answer(self.data)
        if v and self.snd():
            self.sound.door_open()
        self.save()
        self.refresh_door()
        return self.say(msg)

    def _door_hire(self, data):
        roles = [r for r in EMPLOYMENT_ROLES if not r.get("degree")]
        if not roles:
            return False, "There is no job to offer right now."
        role = random.choice(roles)
        ok, msg = hire_career_role(data, role)
        return ok, f"Alex says: \"I'd like to offer you a job as {role['title']} at {role['employer']}.\" " + msg

    def door_accept(self):
        if not door_visitors.current(self.data):
            return self.say("Nobody is at the door anymore.")
        if not door_visitors.state(self.data).get("answered"):
            self.door_answer()
        ok, msg = door_visitors.accept(self.data, hire=self._door_hire)
        if ok and self.snd():
            self.sound.cash()
        if ok and self.snd():
            self.sound.later(900, self.sound.door_close)
        self.save()
        self.refresh_all()
        self.say(msg)
        return ok

    def door_decline(self):
        msg = door_visitors.decline(self.data)
        if self.snd():
            self.sound.door_close()
        self.save()
        self.refresh_door()
        return self.say(msg)

    def room_sound(self, delay):
        """Start the constant looping soundscape of where you are: a home room or town natural scape."""
        h = self.data["home"]
        start = (h.get("inside"), h.get("room", 0))
        self.sound.hush()

        def play():
            if not self.snd() or self.trip or start != (h.get("inside"), h.get("room", 0)):
                return
            rooms = self._rooms()
            self.sound.scene(rooms[start[1] % len(rooms)]["sound"] if start[0]
                             else PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.36, loop=True)
        self.sound.later(delay, play)

    def walk_home_room(self):
        h = self.data["home"]
        if not h.get("inside"):
            return self.say("Unlock and enter your home first to walk through the rooms.")
        return self.go_to_room((h.get("room", 0) + 1) % len(self._rooms()))

    # ---- 2.33.0: rooms, the front door and friends who visit -------------------
    def _rooms(self):
        return home_visits.rooms_for(self._active_home()["id"])

    def _room(self):
        rooms = self._rooms()
        return rooms[self.data["home"].get("room", 0) % len(rooms)]

    def _at_home(self):
        return self._daily()["commute"]["place"] == "home"

    def go_to_room(self, idx):
        h = self.data["home"]
        if not h.get("inside") and not (self._at_home() and self._daily()["commute"]["stage"] == "inside"):
            return self.say("Unlock and enter your home first to walk through the rooms.")
        rooms = self._rooms()
        h["inside"] = True
        h["room"] = idx % len(rooms)
        room = rooms[h["room"]]
        if self.snd():
            self.room_sound(700)
            # Soft carpet in the living room and bedrooms, wooden floor or tile in the others.
            self.sound.two_steps("carpet_step" if room["kind"] in ("living", "bedroom") else "indoor_step")
        self.save()
        self.refresh_home()
        self.refresh_rooms()
        g = home_visits.guest(self.data)
        extra = f" {g['name']} is visiting." if g else ""
        acts = [a[1].lower() for a in home_visits.ROOM_ACTIONS.get(room["kind"], [])]
        return self.say(f"Walked into the {room['name']}." + (f" You can {', or '.join(acts)}." if acts else "") + extra)

    def use_furniture(self, fid):
        h = self.data["home"]
        if not h.get("inside"):
            return self.say("Go inside your apartment or house first.")
        if fid not in h.get("furniture", []):
            name = next(x["name"] for x in STORE_ITEMS if x["id"] == fid)
            return self.say(f"You do not own a {name} yet. Buy one at the Store (Alt+E)!")
        if fid == "couch":
            if self.snd():
                self.sound.couch_sit()
            self.data["inventory"]["buzz"] = 0
            self.save()
            return self.say("You sit down on your Leather Couch and relax. Feeling refreshed!")
        if fid == "tv":
            if self.snd():
                self.sound.tv_on()
            return self.say("You switch on your 4K Smart TV and watch the Open World news and weather.")
        if fid == "computer":
            if self.snd():
                self.sound.scene("computer_on", 0.68, loop=False)
            return self.say(f"You sit at your Home Computer, check jobs in {self.data['city']}, and message friends.")

    def brew_coffee(self):
        h = self.data["home"]
        inv = self.data["inventory"]
        if not h.get("inside"):
            return self.say("Go inside your apartment or house first to use the Full-Size Kitchen Coffee Pot.")
        h["room"] = 3
        if inv.get("coffee", 0) <= 0:
            return self.say("Your Coffee Pot is out of coffee! Buy more ground coffee at the Mall (Alt+A).")
        inv["coffee"] -= 1
        inv["buzz"] = 0
        c = self.data.setdefault("combat", {"hp": 100, "max_hp": 100, "stamina": 100, "level": 1, "xp": 0,
                                            "wins": 0, "losses": 0, "ko_count": 0, "combo": 0, "gear": [],
                                            "champion": False, "active": None})
        c["stamina"] = min(100, c.get("stamina", 100) + 35)
        if self.snd():
            self.sound.coffee_brew()
            self.sound.later(1200, self.sound.coffee_pour)
            self.room_sound(2800)
        self.save()
        self.refresh_all()
        if "espresso_kit" in inv.get("mall_items", []):
            msg = (f"You brew a rich gourmet espresso in your Full-Size Kitchen Coffee Pot and pour a hot mug! "
                   f"Combat stamina {c['stamina']}%. {inv['coffee']} coffee left.")
        else:
            msg = (f"You brew a fresh pot in your Full-Size Kitchen Coffee Pot and pour a hot mug! "
                   f"Combat stamina {c['stamina']}%. {inv['coffee']} coffee left.")
        self.say(msg)
        return True

    def use_fridge(self):
        h = self.data["home"]
        inv = self.data["inventory"]
        if not h.get("inside"):
            return self.say("Go inside your apartment or house first to open your Full-Size Fridge.")
        h["room"] = 3
        if inv.get("groceries", 0) <= 0:
            if self.snd():
                self.sound.fridge_open()
                self.sound.later(800, self.sound.fridge_close)
            return self.say("You open your Full-Size Fridge, and the shelves are empty! Go to the Mall (Alt+A) to buy groceries.")
        inv["groceries"] -= 1
        inv["buzz"] = 0
        c = self.data.setdefault("combat", {"hp": 100, "max_hp": 100, "stamina": 100, "level": 1, "xp": 0,
                                            "wins": 0, "losses": 0, "ko_count": 0, "combo": 0, "gear": [],
                                            "champion": False, "active": None})
        c["hp"] = min(c.get("max_hp", 100), c.get("hp", 100) + 40)
        c["stamina"] = min(100, c.get("stamina", 100) + 25)
        if self.snd():
            self.sound.fridge_open()
            self.sound.later(750, self.sound.eat_meal)
            self.sound.later(1600, self.sound.fridge_close)
            self.room_sound(2400)
        self.save()
        self.refresh_all()
        self.say(
            f"You open your Full-Size Fridge, grab fresh groceries, and enjoy a hearty home-cooked meal! "
            f"Combat HP {c['hp']}/{c['max_hp']}, stamina {c['stamina']}%. {inv['groceries']} grocery meals left.")
        return True

    def check_kitchen(self):
        h = self.data["home"]
        inv = self.data["inventory"]
        if h.get("inside"):
            h["room"] = 3
        if self.snd():
            self.sound.fridge_open()
            self.sound.later(900, self.sound.fridge_close)
        espresso = " Gourmet Espresso Kit installed." if "espresso_kit" in inv.get("mall_items", []) else ""
        self.say(
            f"{self._active_home()['name']} Full-Size Kitchen: Coffee Pot has {inv.get('coffee', 0)} coffee left, "
            f"and Full-Size Fridge holds {inv.get('groceries', 0)} grocery meals and {inv.get('drinks', 0)} cold drinks.{espresso}")

    def buy_or_switch_home(self, hid):
        if self.trip:
            return self.say("Finish your drive before moving houses.")
        if not self.check_not_handcuffed():
            return
        hs = next(x for x in all_homes(self.data) if x["id"] == hid)
        h = self.data["home"]
        if hid not in h["owned"]:
            if hs["price"] > self.data["money"]:
                return self.say(f"{hs['name']} costs {money(hs['price'])}. You have {money(self.data['money'])}.")
            self.data["money"] -= hs["price"]
            h["owned"].append(hid)
            if self.snd():
                self.sound.cash()
            msg = f"Congratulations! You bought {hs['name']} in {hs['city']}! " + self._home_corvette_gift()
        else:
            msg = ""
        h["active"] = hid
        h["inside"] = True
        if elevators.has_elevator(hid):                       # 2.40.0: you arrive on your own floor
            h.setdefault("elev_floor", {})[hid] = elevators.building(hid)["home"]
        h["locked"] = True
        h["fingerprint_enrolled"] = True
        h["room"] = 0
        self.data["city"] = hs["city"]
        self.new_jobs()
        self.room_sound(1200)
        self.save()
        self.refresh_all()
        self.say(msg + f"You are now inside {hs['name']} with the fingerprint door locked.")

    def do_smoke(self):
        if self.trip and not self.trip.outside and self.trip.speed >= 1.0:
            return self.say("Stop and step out of the cab before smoking.")
        if vape_shop.vaping(self.data):          # 2.27.0: a vape replaces smoking once you buy one
            return self.do_vape()
        inv = self.data["inventory"]
        if inv.get("smokes", 0) <= 0:
            return self.say("Out of cigarettes. Buy another pack at the Store (Alt+E).")
        inv["smokes"] -= 1
        if self.snd():
            self.sound.smoke()
        self.save()
        self.refresh_home()
        self.say(f"You flick your lighter and have a smoke. {inv['smokes']} left.")

    def do_drink(self):
        if self.trip and not self.trip.outside and self.trip.speed >= 1.0:
            return self.say("Stop and step outside before having a drink.")
        inv = self.data["inventory"]
        if inv.get("drinks", 0) <= 0:
            return self.say("No drinks left. Buy a six-pack at the Store (Alt+E).")
        inv["drinks"] -= 1
        inv["buzz"] = inv.get("buzz", 0) + 1
        if self.snd():
            self.sound.drink()
        self.save()
        self.refresh_home()
        warn = " Take a rest on your couch before driving!" if inv["buzz"] >= 2 else ""
        self.say(f"You pop open a cold drink and take a sip. {inv['drinks']} left.{warn}")

    # ---- Store page ------------------------------------------------------
    def build_store(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.store_title = Gtk.Label(xalign=0)
        self.store_title.get_style_context().add_class("title")
        box.pack_start(self.store_title, False, False, 0)
        box.pack_start(Gtk.Label(label="Buy furniture for your house, a marriage license, smokes, and drinks.", xalign=0, wrap=True), False, False, 0)
        self.store_list = Gtk.ListBox()
        name_widget(self.store_list, "Open World Store", "Select an item and press Enter or Buy selected")
        self.store_list.connect("row-activated", lambda _l, _r: self.buy_store_selected())
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(220)
        sc.add(self.store_list)
        box.pack_start(sc, False, True, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("_Buy selected", "Purchase the selected item", self.buy_store_selected), False, False, 0)
        box.pack_start(row, False, False, 0)
        self._shop_section(box, city_life.TOWN_SHOPS, "store",
                           "Main Street shops in Maple Ridge: hardware, pharmacy, garden, appliances, auto parts and more:")
        self._build_livestock(box)
        outer = Gtk.ScrolledWindow()
        outer.add(box)
        box.set_focus_vadjustment(outer.get_vadjustment())
        return outer

    def refresh_store(self):
        h = self.data["home"]
        inv = self.data["inventory"]
        self.store_title.set_text(f"Open World Store  -  {money(self.data['money'])} cash")
        texts = []   # 2.28.1: filled by _fill_list, which only changes what changed
        for it in STORE_ITEMS:
            owned_txt = ""
            if it["kind"] == "furniture" and it["id"] in h.get("furniture", []):
                owned_txt = " (Owned)"
            elif it["kind"] == "license" and inv.get("marriage_license"):
                owned_txt = " (Owned)"
            elif it["kind"] == "phone":
                ph = self.data["phone"]
                if ph.get("model") == it["id"]:
                    owned_txt = f" (Your active phone: {ph['number']})"
                elif ph.get("tier", 0) > it["tier"]:
                    owned_txt = " (Lower tier than yours)"
            elif it["kind"] == "smoke":
                owned_txt = f" (You have {inv.get('smokes', 0)})"
            elif it["kind"] == "drink":
                owned_txt = f" (You have {inv.get('drinks', 0)})"
            text = f"{it['name']} - {money(it['price'])}{owned_txt}. {it['desc']}"
            texts.append(text)
        self._fill_list(self.store_list, texts)

    def _purchase_phone(self, it):
        ph = self.data["phone"]
        if ph.get("model") == it["id"]:
            self.say(f"You already own the {it['name']} ({ph['number']}).")
            return False
        if it["price"] > self.data["money"]:
            self.say(f"{it['name']} costs {money(it['price'])}. You have {money(self.data['money'])}.")
            return False
        self.data["money"] -= it["price"]
        ph["model"] = it["id"]
        ph["model_name"] = it["name"]
        ph["tier"] = it["tier"]
        if not ph.get("number"):
            ph["number"] = f"555-{random.randint(1000, 9999)}"
        ph.setdefault("messages", []).insert(0, f"Carrier: Activated {it['name']} on number {ph['number']}.")
        ph["messages"] = ph["messages"][:15]
        if self.snd():
            self.sound.cash()
            self.sound.later(350, self.sound.phone_text)
        self.save()
        self.refresh_all()
        self.say(f"Bought {it['name']}! Your phone number is {ph['number']}. Use Bank & Phone (Alt+B) to call and text.")
        return True

    def buy_store_selected(self):
        row = self.store_list.get_selected_row()
        if row is None:
            return self.say("Choose a store item first.")
        it = STORE_ITEMS[row.get_index()]
        if it["kind"] == "phone":
            return self._purchase_phone(it)
        h = self.data["home"]
        inv = self.data["inventory"]
        if it["kind"] == "furniture" and it["id"] in h["furniture"]:
            return self.say(f"You already own the {it['name']} in your home.")
        if it["kind"] == "license" and inv.get("marriage_license"):
            return self.say("You already have your Marriage License!")
        if it["price"] > self.data["money"]:
            return self.say(f"{it['name']} costs {money(it['price'])}. You have {money(self.data['money'])}.")
        self.data["money"] -= it["price"]
        self.track("buy")
        if it["kind"] == "furniture":
            h["furniture"].append(it["id"])
        elif it["kind"] == "license":
            inv["marriage_license"] = True
        elif it["kind"] == "smoke":
            inv["smokes"] = inv.get("smokes", 0) + it["qty"]
        elif it["kind"] == "drink":
            inv["drinks"] = inv.get("drinks", 0) + it["qty"]
        if it["kind"] in ("smoke", "drink", "license"):
            home_life.add_to_bags(self.data, it["name"], {"smoke": "dollar", "drink": "grocery", "license": "office"}[it["kind"]])
        if self.snd():
            self.sound.cash()
        self.save()
        self.refresh_all()
        self.say(f"Bought {it['name']} for {money(it['price'])}. You have {money(self.data['money'])} cash left.")

    # ---- Mall & Groceries page -------------------------------------------
    def build_mall(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.mall_title = Gtk.Label(xalign=0)
        self.mall_title.get_style_context().add_class("title")
        box.pack_start(self.mall_title, False, False, 0)
        self.mall_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.mall_info, False, False, 0)
        top_row = Gtk.Box(spacing=8)
        top_row.pack_start(big_button("_Walk Mall Area", "Walk to the next area of the Mall (Atrium, Grocery Store, Shops, Food Court)", self.walk_mall_area), False, False, 0)
        top_row.pack_start(big_button("_Quick Grocery Run ($55)", "Stock up on 12 grocery meals, 6 cold drinks, and 10 coffee pots", self.quick_grocery_run), False, False, 0)
        top_row.pack_start(big_button("_Buy Selected at Mall", "Buy the selected grocery or mall item", self.buy_mall_selected), False, False, 0)
        box.pack_start(top_row, False, False, 0)
        self._christmas_section(box)
        self.mall_list = Gtk.ListBox()
        name_widget(self.mall_list, "Open World Mall & Grocery Market", "Select a grocery or mall item and press Enter or Buy Selected")
        self.mall_list.connect("row-activated", lambda _l, _r: self.buy_mall_selected())
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(220)
        sc.add(self.mall_list)
        box.pack_start(sc, False, True, 0)
        self._shop_section(box, city_life.MALL_STORES, "mall",
                           f"Mall stores ({len(city_life.MALL_STORES)} shops): furniture, clothing, shoes, sports, technology, jewelry, "
                           "books, lingerie, bath and body, toys, baby clothes and more:")
        outer = Gtk.ScrolledWindow()
        outer.add(box)
        box.set_focus_vadjustment(outer.get_vadjustment())
        return outer

    # ---- 2.22.0: Christmas at the mall and everyday mall sounds -------------------------
    def mall_holiday(self):
        """2.22.0: the holiday the mall is dressed for now (an id in holidays.HOLIDAYS), or None."""
        return holidays.current(self.data["settings"].get("mall_holiday", "auto"))

    def christmas_on(self):
        return self.mall_holiday() == "christmas"

    def _christmas_section(self, box):
        """2.22.0: choose the holiday, hear its decorations and music, and do its activity."""
        xs = [c[0] for c in holidays.SETTING_CHOICES]
        self.mall_holiday_combo, _ = self._combo(box, "Holiday at the mall:", [c[1] for c in holidays.SETTING_CHOICES],
                                                 "Choose which holiday the mall is decorated for, or Automatic by the calendar")
        cur = self.data["settings"].get("mall_holiday", "auto")
        self.mall_holiday_combo.set_active(xs.index(cur) if cur in xs else 0)
        self.mall_holiday_combo.connect("changed", lambda c: self._holiday_chosen(c, xs))
        self.xmas_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.xmas_label, False, False, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("Walk ar_ound the mall", "Hear the usual sounds of the mall, one at a time",
                                  self.mall_walk_sound), False, False, 0)
        self.hol_deco_btn = big_button("Look at the decorations", "Hear about the next holiday decoration in the mall",
                                       self.xmas_decoration)
        self.hol_act_btn = big_button("Holiday activity", "Do this holiday's activity", self.holiday_activity)
        self.hol_song_btn = big_button("Which song is _playing?", "Say the name of the holiday song that is playing",
                                       self.xmas_which_carol)
        self.xmas_buttons = [
            big_button(f"Visit Santa (${christmas.SANTA_PHOTO})", "Tell Santa your wish and get a photo", self.xmas_santa),
            big_button("Give to the bell ringer ($5)", "Drop five dollars in the red kettle", lambda: self.xmas_give(5)),
            big_button(f"Gift wrap (${christmas.GIFT_WRAP})", "Have a gift wrapped for a small donation", self.xmas_wrap),
        ]
        for b in [self.hol_deco_btn, self.hol_act_btn] + self.xmas_buttons + [self.hol_song_btn]:
            row.pack_start(b, False, False, 0)
        box.pack_start(row, False, False, 0)
        self._xmas_refresh()

    def _holiday_chosen(self, combo, xs):
        v = xs[max(0, combo.get_active())]
        if v != self.data["settings"].get("mall_holiday", "auto"):
            self.set_setting("mall_holiday", v)
            hol = self.mall_holiday()
            if combo.has_focus() or combo.get_property("popup-shown"):
                self.say(f"The mall is now decorated for {holidays.name(hol)}." if hol else "No holiday decorations at the mall.")

    def _xmas_refresh(self):
        if not hasattr(self, "xmas_label"):
            return
        hol = self.mall_holiday()
        self.xmas_label.set_text(holidays.greeting(hol))
        act = holidays.HOLIDAYS.get(hol, {}).get("activity") if hol else None
        show = [(self.hol_deco_btn, bool(hol)), (self.hol_song_btn, bool(hol)), (self.hol_act_btn, bool(act))]
        show += [(b, hol == "christmas") for b in self.xmas_buttons]
        for b, on in show:
            b.set_visible(on)
            b.set_no_show_all(not on)
        if act:
            self.hol_act_btn.set_label(act[0])
            name_widget(self.hol_act_btn, act[0], f"{holidays.name(hol)} activity")
        xs = [c[0] for c in holidays.SETTING_CHOICES]
        cur = self.data["settings"].get("mall_holiday", "auto")
        for c in (getattr(self, "mall_holiday_combo", None), getattr(self, "xmas_setting_combo", None)):
            if c is not None and cur in xs and c.get_active() != xs.index(cur):
                c.set_active(xs.index(cur))

    def holiday_activity(self):
        hol = self.mall_holiday()
        ok, msg, snd = holidays.do_activity(self.data, hol)
        if ok and snd and self.snd():
            self.sound.effect_named(snd, 0.65)
        self.say(msg)
        if ok:
            self.save()
            self.refresh_all()

    def mall_walk_sound(self):
        step = self.data.setdefault("christmas", {}).get("walk", 0)
        self.data["christmas"]["walk"] = step + 1
        text, snd = christmas.mall_walk(step, self.christmas_on())
        if self.snd():
            self.sound.effect_named(snd, 0.6)
        self.say(text)

    def xmas_decoration(self):
        hol = self.mall_holiday() or "christmas"
        i = self.data.setdefault("christmas", {}).get(f"deco_{hol}", 0)
        self.data["christmas"][f"deco_{hol}"] = i + 1
        text, snd = holidays.decoration(hol, i)
        if self.snd():
            self.sound.effect_named(snd, 0.55)
        self.say(text)

    def xmas_santa(self):
        ok, msg = christmas.visit_santa(self.data)
        if ok and self.snd():
            self.sound.effect_named("xmas_santa", 0.7)
        self.say(msg)
        if ok:
            self.save()
            self.refresh_all()

    def xmas_give(self, amount):
        ok, msg = christmas.give_to_bell_ringer(self.data, amount)
        if ok and self.snd():
            self.sound.effect_named("xmas_bell_ringer", 0.6)
        self.say(msg)
        if ok:
            self.save()
            self.refresh_all()

    def xmas_wrap(self):
        ok, msg = christmas.wrap_gift(self.data)
        if ok and self.snd():
            self.sound.effect_named("xmas_gift_open", 0.6)
        self.say(msg)
        if ok:
            self.save()
            self.refresh_all()

    def xmas_which_carol(self):
        m = getattr(self, "music", None)
        hol = self.mall_holiday()
        if m is not None and m.playing and hol and m.slug in holidays.HOLIDAYS[hol]["music"]:
            self.say(f"Now playing: {holidays.song_title(m.slug)}. Music by Kevin MacLeod.")
        elif not self.data["settings"].get("music", True):
            self.say("Music is off. Press Control M to turn it on and hear the holiday music.")
        else:
            self.say("No holiday song is playing right now.")

    def refresh_mall(self):
        self._xmas_refresh()
        inv = self.data["inventory"]
        area_idx = self.data.get("mall_area", 0) % len(MALL_AREAS)
        area = MALL_AREAS[area_idx]
        self.mall_title.set_text(f"Open World Mall ({self.data['city']})  -  {money(self.data['money'])} cash")
        owned_gear = [it["name"] for it in MALL_ITEMS if it["id"] in inv.get("mall_items", [])]
        gear_txt = ", ".join(owned_gear) if owned_gear else "none yet"
        self.mall_info.set_text(
            f"Area: {area}. Fridge groceries: {inv.get('groceries', 0)} meals. Coffee Pot supply: {inv.get('coffee', 0)} pots. "
            f"Gifts: {inv.get('gifts', 0)}. Mall items owned: {gear_txt}.")
        texts = []   # 2.28.1: filled by _fill_list, which only changes what changed
        for it in MALL_ITEMS:
            own = ""
            if it["kind"] == "mall_gear" and it["id"] in inv.get("mall_items", []):
                own = " (Owned)"
            elif it["kind"] == "grocery":
                own = f" (Fridge has {inv.get('groceries', 0)})"
            elif it["kind"] == "coffee":
                own = f" (Coffee Pot has {inv.get('coffee', 0)})"
            elif it["kind"] == "mall_gift":
                own = f" (You have {inv.get('gifts', 0)})"
            text = f"{it['name']} - {money(it['price'])}{own}. {it['desc']}"
            texts.append(text)
        self._fill_list(self.mall_list, texts)

    def walk_mall_area(self):
        area_idx = (self.data.get("mall_area", 0) + 1) % len(MALL_AREAS)
        self.data["mall_area"] = area_idx
        area = MALL_AREAS[area_idx]
        if self.snd():
            self.sound.two_steps("indoor_step")
            scene_name = "mall_food_court" if area == "Food Court" else "page_mall"
            self.sound.later(650, lambda sn=scene_name: self.sound.scene(sn, 0.36, loop=True))
        self.save()
        self.refresh_mall()
        self.say(f"Walked into the Mall {area}.")

    def quick_grocery_run(self):
        it = next(x for x in MALL_ITEMS if x["id"] == "fridge_restock")
        return self._buy_mall_item(it)

    def buy_mall_selected(self):
        row = self.mall_list.get_selected_row()
        if row is None:
            return self.say("Choose a Mall or grocery item first.")
        return self._buy_mall_item(MALL_ITEMS[row.get_index()])

    def _buy_mall_item(self, it):
        if not self.check_not_handcuffed():
            return False
        inv = self.data["inventory"]
        if it["kind"] == "mall_gear" and it["id"] in inv.get("mall_items", []):
            return self.say(f"You already bought {it['name']} at the Mall.")
        if it["price"] > self.data["money"]:
            return self.say(f"{it['name']} costs {money(it['price'])}. You have {money(self.data['money'])}.")
        self.data["money"] -= it["price"]
        self.track("buy")
        if it["kind"] in ("grocery", "coffee", "grocery_bundle"):
            home_life.add_to_bags(self.data, it["name"], "grocery")
        if it["kind"] == "grocery":
            inv["groceries"] = inv.get("groceries", 0) + it["qty"]
            msg = f"Scanned {it['name']} and stocked your Fridge ({inv['groceries']} meals total)."
            if self.snd():
                self.sound.grocery_scan()
        elif it["kind"] == "coffee":
            inv["coffee"] = inv.get("coffee", 0) + it["qty"]
            msg = f"Bought {it['name']} for your Coffee Pot ({inv['coffee']} coffee left)."
            if self.snd():
                self.sound.grocery_scan()
        elif it["kind"] == "grocery_bundle":
            inv["groceries"] = inv.get("groceries", 0) + it["groceries"]
            inv["drinks"] = inv.get("drinks", 0) + it["drinks"]
            inv["coffee"] = inv.get("coffee", 0) + it["coffee"]
            msg = (f"Checked out a full weekly grocery run! Fridge now has {inv['groceries']} meals, "
                   f"{inv['drinks']} drinks, and {inv['coffee']} coffee pots.")
            if self.snd():
                self.sound.grocery_scan()
        elif it["kind"] == "mall_meal":
            inv["buzz"] = 0
            c = self.data.setdefault("combat", {"hp": 100, "max_hp": 100, "stamina": 100, "level": 1, "xp": 0,
                                                "wins": 0, "losses": 0, "ko_count": 0, "combo": 0, "gear": [],
                                                "champion": False, "active": None})
            c["hp"] = min(c.get("max_hp", 100), c.get("hp", 100) + 25)
            c["stamina"] = min(100, c.get("stamina", 100) + 25)
            msg = f"Enjoyed a hot Mall Food Court Meal! Combat HP {c['hp']}/{c['max_hp']}, stamina {c['stamina']}%."
            if self.snd():
                self.sound.cash()
                self.sound.later(300, self.sound.eat_meal)
        elif it["kind"] == "mall_gift":
            inv["gifts"] = inv.get("gifts", 0) + it["qty"]
            home_life.add_to_bags(self.data, it["name"], "mall")
            msg = f"Picked up a {it['name']} ({inv['gifts']} in bag)."
            if self.snd():
                self.sound.shopping_bag()
        else:
            inv.setdefault("mall_items", []).append(it["id"])
            home_life.add_to_bags(self.data, it["name"], "mall")
            msg = f"Bought {it['name']} at the Mall! It is in your shopping bag."
            if self.snd():
                self.sound.shopping_bag()
        self.save()
        self.refresh_all()
        self.say(f"{msg} {money(self.data['money'])} cash left.")
        return True

    # ---- Fighting & Combat Arena page ------------------------------------
    def _combat_state(self):
        return self.data.setdefault("combat", {
            "hp": 100, "max_hp": 100, "stamina": 100, "level": 1, "xp": 0,
            "wins": 0, "losses": 0, "ko_count": 0, "combo": 0, "gear": [],
            "champion": False, "active": None,
        })

    def _fight_punch(self):
        """2.25.1: real punch recordings; with Brass Knuckles on, the punch rings with metal."""
        if "brass_knuckles" in self._combat_state().get("gear", []):
            self.sound.effect_named("brass_punch", 0.85)
        else:
            self.sound.punch()

    def _combat_bonuses(self):
        c = self._combat_state()
        gear = c.get("gear", [])
        belt = 8 if "mma_belt" in gear else 0
        return {
            "punch": belt + (4 if "boxing_gloves" in gear else 0) + (6 if "brass_knuckles" in gear else 0),
            "kick": belt + (5 if "shin_guards" in gear else 0),
            "all": belt,
            "block_mult": 0.15 if "shin_guards" in gear else 0.25,
        }

    def build_combat(self):
        sc_win = Gtk.ScrolledWindow()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        sc_win.add(box)
        self.combat_title = Gtk.Label(xalign=0)
        self.combat_title.get_style_context().add_class("title")
        box.pack_start(self.combat_title, False, False, 0)
        self.combat_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.combat_info.set_can_focus(True)
        box.pack_start(self.combat_info, False, False, 0)

        move_row = Gtk.Box(spacing=8)
        self.jab_btn = big_button("_Jab / Punch", "Fast punch (-10 stamina), builds combo", lambda: self.combat_move("jab"))
        self.kick_btn = big_button("Heavy _Kick", "Power kick (-22 stamina), breaks guard", lambda: self.combat_move("kick"))
        self.finisher_btn = big_button("Combo _Finisher", "Massive strike at Combo 2+ (-25 stamina)", lambda: self.combat_move("finisher"))
        self.block_btn = big_button("_Block & Recover", "Guard incoming hit and recover +25 stamina", lambda: self.combat_move("block"))
        self.dodge_btn = big_button("_Dodge & Counter", "Evade attack and counter (-15 stamina)", lambda: self.combat_move("dodge"))
        for b in (self.jab_btn, self.kick_btn, self.finisher_btn, self.block_btn, self.dodge_btn):
            move_row.pack_start(b, False, False, 0)
        box.pack_start(move_row, False, False, 0)

        util_row = Gtk.Box(spacing=8)
        self.start_fight_btn = big_button("Start Selected _Fight", "Challenge the selected opponent", self.start_fight_selected)
        self.train_gym_btn = big_button("Train & S_par at Gym", "Safe training workout for +20 XP (-15 stamina)", self.train_gym)
        self.rest_combat_btn = big_button("_Rest & Heal", "Restore full HP & stamina (or forfeit active bout)", self.rest_combat)
        self.buy_gear_btn = big_button("Buy Selected _Gear", "Buy selected boxing gloves, shin guards, or belt", self.buy_combat_gear_selected)
        for b in (self.start_fight_btn, self.train_gym_btn, self.rest_combat_btn, self.buy_gear_btn):
            util_row.pack_start(b, False, False, 0)
        box.pack_start(util_row, False, False, 0)

        box.pack_start(Gtk.Label(label="Fight Card - Select an Opponent and press Enter or Start Selected Fight:", xalign=0), False, False, 0)
        self.combat_fighters_list = Gtk.ListBox()
        name_widget(self.combat_fighters_list, "Combat Arena Fight Card", "Select an opponent and press Enter to fight")
        self.combat_fighters_list.connect("row-activated", lambda _l, _r: self.start_fight_selected())
        box.pack_start(self.combat_fighters_list, False, False, 0)

        box.pack_start(Gtk.Label(label="Combat Gear Shop:", xalign=0), False, False, 0)
        self.combat_gear_list = Gtk.ListBox()
        name_widget(self.combat_gear_list, "Combat Gear Shop", "Select gear and press Enter to buy")
        self.combat_gear_list.connect("row-activated", lambda _l, _r: self.buy_combat_gear_selected())
        box.pack_start(self.combat_gear_list, False, False, 0)
        return sc_win

    def refresh_combat(self):
        c = self._combat_state()
        gear_names = [g["name"] for g in COMBAT_GEAR if g["id"] in c.get("gear", [])]
        champ_txt = "  [CHAMPION]" if c.get("champion") else ""
        self.combat_title.set_text(
            f"Combat Arena & Gym (Level {c['level']}{champ_txt})  -  "
            f"HP {c['hp']}/{c['max_hp']}  |  Stamina {c['stamina']}%  |  {money(self.data['money'])} cash")
        active = c.get("active")
        if active:
            tele = {"jab": "Quick Punch", "heavy": "Heavy Haymaker (GOOD TIME TO DODGE OR BLOCK!)", "guard": "High Guard (THROW HEAVY KICK!)"}
            t_txt = tele.get(active.get("intent", "jab"), "Ready")
            self.combat_info.set_text(
                f"ACTIVE BOUT Round {active.get('round', 1)} vs {active['name']} ({active['hp']}/{active['max_hp']} HP). "
                f"Your Combo: {c.get('combo', 0)}. Enemy next stance: {t_txt}. "
                f"Record: {c['wins']}W-{c['losses']}L ({c['ko_count']} KOs).")
        else:
            need_xp = c["level"] * 100
            self.combat_info.set_text(
                f"No active fight. Record: {c['wins']} wins, {c['losses']} losses, {c['ko_count']} KOs. "
                f"XP: {c['xp']}/{need_xp}. Gear: {', '.join(gear_names) if gear_names else 'none yet'}. "
                "Select an opponent below or Train at Gym.")
        for b in (self.jab_btn, self.kick_btn, self.block_btn, self.dodge_btn):
            b.set_sensitive(bool(active))
        self.finisher_btn.set_sensitive(bool(active and c.get("combo", 0) >= 2))
        self.start_fight_btn.set_sensitive(not active)
        self.train_gym_btn.set_sensitive(not active)
        self.rest_combat_btn.set_label("Forfeit & _Heal" if active else "_Rest & Heal")

        texts = []
        for f in FIGHTERS:
            kind = "Sanctioned" if f["legal"] else "Street"
            txt = f"{f['name']} ({kind}, {f['hp']} HP, {f['atk']} ATK, pays {money(f['reward'])}, +{f['xp']} XP). {f['desc']}"
            texts.append(txt)
        self._fill_list(self.combat_fighters_list, texts)

        texts = []
        for g in COMBAT_GEAR:
            own = " (Owned)" if g["id"] in c.get("gear", []) else ""
            txt = f"{g['name']} - {money(g['price'])}{own}. {g['desc']}"
            texts.append(txt)
        self._fill_list(self.combat_gear_list, texts)

    def start_fight_selected(self):
        row = self.combat_fighters_list.get_selected_row()
        if row is None:
            return self.say("Choose an opponent from the Fight Card first.")
        return self.start_fight(FIGHTERS[row.get_index()])

    def start_fight(self, fighter):
        if not self.check_not_handcuffed():
            return False
        c = self._combat_state()
        if c.get("active"):
            return self.say(f"Finish your current fight with {c['active']['name']} first!")
        if c["hp"] < 20:
            return self.say("Your HP is too low! Press Rest & Heal or eat from your Kitchen Fridge first.")
        c["combo"] = 0
        c["active"] = {
            "id": fighter["id"], "name": fighter["name"],
            "hp": fighter["hp"], "max_hp": fighter["hp"],
            "atk": fighter["atk"], "reward": fighter["reward"],
            "xp": fighter["xp"], "legal": fighter["legal"],
            "intent": "jab", "round": 1,
        }
        if self.snd():
            self.sound.fight_bell()
        self.save()
        self.refresh_all()
        self.say(
            f"Ding ding! Round 1 against {fighter['name']} ({fighter['hp']} HP). "
            f"You have {c['hp']} HP and {c['stamina']}% stamina. Enemy prepares a Quick Punch!")
        return True

    def _apply_combat_xp(self, amount):
        c = self._combat_state()
        c["xp"] += amount
        leveled = False
        while c["xp"] >= c["level"] * 100:
            c["xp"] -= c["level"] * 100
            c["level"] += 1
            c["max_hp"] += 10
            c["hp"] = c["max_hp"]
            c["stamina"] = 100
            leveled = True
        return leveled

    def combat_move(self, move):
        c = self._combat_state()
        act = c.get("active")
        if not act:
            return self.say("No active bout right now. Select an opponent to start a fight!")
        b = self._combat_bonuses()
        lvl = c.get("level", 1)
        intent = act.get("intent", "jab")
        notes = []

        if move == "jab":
            if c["stamina"] < 10:
                return self.say(f"Not enough stamina for Jab! {life_world.energy_meter(c['stamina'], 'Stamina')} Press Block & Recover.")
            c["stamina"] -= 10
            dmg = 12 + 3 * (lvl - 1) + b["punch"]
            if intent == "guard":
                dmg = max(5, dmg // 2)
                notes.append(f"Your jab hits {act['name']}'s guard for {dmg} damage.")
            else:
                notes.append(f"Clean jab! Dealt {dmg} damage.")
            act["hp"] -= dmg
            c["combo"] = c.get("combo", 0) + 1
            if self.snd():
                self.sound.whoosh()
                self.sound.later(80, self._fight_punch)
        elif move == "kick":
            if c["stamina"] < 22:
                return self.say(f"Not enough stamina for Heavy Kick! {life_world.energy_meter(c['stamina'], 'Stamina')} Press Block & Recover.")
            c["stamina"] -= 22
            dmg = 22 + 4 * (lvl - 1) + b["kick"]
            if intent == "guard":
                dmg += 8
                notes.append(f"Heavy kick shatters their guard for {dmg} damage!")
            else:
                notes.append(f"Heavy kick lands for {dmg} damage!")
            act["hp"] -= dmg
            c["combo"] = c.get("combo", 0) + 1
            if self.snd():
                self.sound.whoosh()
                self.sound.later(100, self.sound.kick)
        elif move == "finisher":
            if c.get("combo", 0) < 2:
                return self.say("Build Combo 2 or higher with Jabs or Kicks before using Combo Finisher!")
            if c["stamina"] < 25:
                return self.say(f"Need 25% stamina for Combo Finisher! {life_world.energy_meter(c['stamina'], 'Stamina')} Block & Recover first.")
            c["stamina"] -= 25
            c["combo"] = 0
            dmg = 38 + 6 * (lvl - 1) + b["all"]
            act["hp"] -= dmg
            notes.append(f"Devastating Combo Finisher crashes in for {dmg} damage!")
            if self.snd():
                self.sound.whoosh()
                self.sound.later(90, self.sound.heavy_hit)
                self.sound.later(700, lambda: self.sound.effect_named("arena_cheer", 0.35))   # 2.25.1: the crowd reacts
        elif move == "block":
            c["stamina"] = min(100, c["stamina"] + 25)
            notes.append(f"You raise a tight guard and recover stamina to {c['stamina']}%.")
            if self.snd():
                self.sound.block()
        elif move == "dodge":
            if c["stamina"] < 15:
                return self.say(f"Not enough stamina to Dodge! {life_world.energy_meter(c['stamina'], 'Stamina')} Press Block & Recover.")
            c["stamina"] -= 15
            if intent in ("heavy", "jab"):
                counter = 16 + 3 * (lvl - 1) + b["punch"]
                act["hp"] -= counter
                c["combo"] = c.get("combo", 0) + 1
                notes.append(f"Slick dodge! You evade completely and counter for {counter} damage!")
                if self.snd():
                    self.sound.whoosh()
                    self.sound.later(120, self._fight_punch)
            else:
                c["stamina"] = min(100, c["stamina"] + 10)
                notes.append("You slip back while the opponent guards, catching your breath.")
                if self.snd():
                    self.sound.whoosh()
        else:
            return False

        # Check knockout victory
        if act["hp"] <= 0:
            self.data["money"] += act["reward"]
            self.data["stats"]["earned"] += act["reward"]
            c["wins"] += 1
            c["ko_count"] += 1
            leveled = self._apply_combat_xp(act["xp"])
            if act["id"] == "world_champ":
                c["champion"] = True
            law_note = ""
            if not act["legal"]:
                self.data["law"]["wanted"] = min(2, self.data["law"].get("wanted", 0) + 1)
                law_note = f" Street brawl drew police notice (wanted level {self.data['law']['wanted']})."
            won_name = act["name"]
            won_cash = act["reward"]
            c["active"] = None
            c["combo"] = 0
            if self.snd():
                self.sound.later(140, self.sound.ko_hit)
                self.sound.later(550, self.sound.arena_cheer)
                self.sound.later(900, self.sound.cash)
                self.sound.later(1200, self.sound.fight_bell)
                if leveled:
                    self.sound.later(1600, self.sound.fanfare)
            self.save()
            self.refresh_all()
            lvl_msg = f" LEVEL UP to Fighter Level {c['level']}!" if leveled else ""
            self.say(
                f"{' '.join(notes)} KNOCKOUT! You defeated {won_name} and won {money(won_cash)} prize cash!{lvl_msg}{law_note}")
            return True

        # Opponent turn
        if move == "dodge" and intent in ("heavy", "jab"):
            taken = 0
        elif intent == "guard":
            heal = min(5, act["max_hp"] - act["hp"])
            act["hp"] += heal
            taken = 0
            notes.append(f"{act['name']} holds a high guard and recovers {heal} HP.")
        else:
            raw = round(act["atk"] * 1.55) if intent == "heavy" else act["atk"]
            taken = max(1, round(raw * b["block_mult"])) if move == "block" else raw
            c["hp"] = max(0, c["hp"] - taken)
            notes.append(f"{act['name']} lands a {intent} strike for {taken} damage!")
            if move != "block" and self.snd():
                self.sound.later(260, self.sound.hurt)

        if c["hp"] <= 0:
            c["losses"] += 1
            lost_name = act["name"]
            c["active"] = None
            c["combo"] = 0
            c["hp"] = max(25, c["max_hp"] // 2)
            c["stamina"] = 100
            if self.snd():
                self.sound.later(180, self.sound.ko_hit)
                self.sound.later(700, self.sound.fight_bell)
            self.save()
            self.refresh_all()
            self.say(
                f"{' '.join(notes)} Knocked down by {lost_name}! The referee stops the bout. "
                f"Recovered to {c['hp']} HP and 100% stamina.")
            return True

        act["round"] = act.get("round", 1) + 1
        cycle = ("jab", "heavy", "guard")
        next_intent = cycle[(act["round"] + len(notes)) % 3]
        act["intent"] = next_intent
        tele_msg = {
            "jab": "Next stance: winding up a Quick Punch.",
            "heavy": "Next stance: telegraphing a Heavy Haymaker - Dodge or Block!",
            "guard": "Next stance: tight High Guard - break it with Heavy Kick!",
        }[next_intent]
        self.save()
        self.refresh_all()
        self.say(
            f"{' '.join(notes)} You: {c['hp']}/{c['max_hp']} HP, {c['stamina']}% stamina, Combo {c['combo']}. "
            f"{act['name']}: {act['hp']}/{act['max_hp']} HP. {tele_msg}")
        return True

    def train_gym(self):
        c = self._combat_state()
        if c.get("active"):
            return self.say("Finish your active fight first.")
        if c["stamina"] < 15:
            return self.say(f"Too tired to spar! {life_world.energy_meter(c['stamina'], 'Stamina')} Brew coffee or Rest & Heal first.")
        c["stamina"] -= 15
        leveled = self._apply_combat_xp(20)
        if self.snd():
            self.sound.whoosh()
            self.sound.later(100, self._fight_punch)
            if leveled:
                self.sound.later(350, self.sound.fanfare)
        self.save()
        self.refresh_all()
        msg = f"Great gym workout! +20 XP (XP {c['xp']}/{c['level'] * 100}, stamina {c['stamina']}%)."
        if leveled:
            msg = f"Workout paid off! LEVEL UP to Fighter Level {c['level']} ({c['max_hp']} max HP)!"
        self.say(msg)
        return True

    def rest_combat(self):
        c = self._combat_state()
        if c.get("active"):
            name = c["active"]["name"]
            c["active"] = None
            c["combo"] = 0
            c["losses"] += 1
            c["hp"] = c["max_hp"]
            c["stamina"] = 100
            if self.snd():
                self.sound.fight_bell()
            self.save()
            self.refresh_all()
            return self.say(f"Threw in the towel against {name} and rested back to full {c['hp']} HP and 100% stamina.")
        c["hp"] = c["max_hp"]
        c["stamina"] = 100
        if self.snd():
            self.sound.chime()
        self.save()
        self.refresh_all()
        self.say(f"Rested and stretched! Full {c['hp']}/{c['max_hp']} HP and 100% stamina ready.")
        return True

    def buy_combat_gear_selected(self):
        row = self.combat_gear_list.get_selected_row()
        if row is None:
            return self.say("Select a piece of Combat Gear first.")
        return self.buy_combat_gear(COMBAT_GEAR[row.get_index()])

    def buy_combat_gear(self, item):
        if not self.check_not_handcuffed():
            return False
        c = self._combat_state()
        if item["id"] in c.get("gear", []):
            return self.say(f"You already own {item['name']}.")
        if item["price"] > self.data["money"]:
            return self.say(f"{item['name']} costs {money(item['price'])}. You have {money(self.data['money'])}.")
        self.data["money"] -= item["price"]
        c.setdefault("gear", []).append(item["id"])
        if item["id"] == "mma_belt":
            c["max_hp"] += 25
            c["hp"] = min(c["max_hp"], c["hp"] + 25)
        if self.snd():
            self.sound.cash()
            if item["id"] == "brass_knuckles":
                self.sound.later(500, lambda: self.sound.effect_named("brass_on", 0.8))
                self.sound.later(1300, lambda: self.sound.effect_named("brass_punch", 0.8))
            else:
                self.sound.later(250, self.sound.chime)
        self.save()
        self.refresh_all()
        self.say(f"Equipped {item['name']} for {money(item['price'])}! {money(self.data['money'])} cash left.")
        return True

    # ---- Friends & Marriage page -----------------------------------------
    def build_friends(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.friends_title = Gtk.Label(xalign=0)
        self.friends_title.get_style_context().add_class("title")
        box.pack_start(self.friends_title, False, False, 0)
        self.friends_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.friends_info, False, False, 0)
        srow = Gtk.Box(spacing=8)
        slab = Gtk.Label.new_with_mnemonic("Search _players:")
        self.player_search = Gtk.SearchEntry()
        self.player_search.set_placeholder_text("Type a name or a city")
        slab.set_mnemonic_widget(self.player_search)
        name_widget(self.player_search, "Search players", "Type a player's name or city to find them. The lists below update as you type.")
        self.player_search.connect("search-changed", lambda _e: self.refresh_friends(announce=True))
        self.player_search.connect("activate", lambda _e: self.friends_list.grab_focus())
        srow.pack_start(slab, False, False, 0)
        srow.pack_start(self.player_search, True, True, 0)
        box.pack_start(srow, False, False, 0)
        self.online_title = Gtk.Label(xalign=0)
        self.online_title.get_style_context().add_class("hud")
        box.pack_start(self.online_title, False, False, 4)
        self.online_list = Gtk.ListBox()
        name_widget(self.online_list, "Players online now", "Players who are in Open World right now")
        osc = Gtk.ScrolledWindow()
        osc.set_min_content_height(120)
        osc.add(self.online_list)
        box.pack_start(osc, False, True, 0)
        self.build_all_players(box)
        self.friends_list = Gtk.ListBox()
        name_widget(self.friends_list, "Open World players", "Select a player to add as a friend, wave, or marry")
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.add(self.friends_list)
        box.pack_start(sc, True, True, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("Send friend _request", "Send a friend request to the selected player", self.send_friend_request), False, False, 0)
        row.pack_start(big_button("Accept request", "Accept the selected player's friend request", self.accept_friend_request), False, False, 0)
        row.pack_start(big_button("Decline request", "Decline the selected player's friend request", self.decline_friend_request), False, False, 0)
        row.pack_start(big_button("_Wave / Chat", "Say hello to the selected player", self.chat_friend_selected), False, False, 0)
        row.pack_start(big_button("_Marry player", "Propose marriage (needs Marriage License and friendship)", self.marry_selected), False, False, 0)
        box.pack_start(row, False, False, 0)
        self.joined_title = Gtk.Label(xalign=0)
        self.joined_title.get_style_context().add_class("hud")
        box.pack_start(self.joined_title, False, False, 4)
        self.joined_list = Gtk.ListBox()
        name_widget(self.joined_list, "Everyone who joined Open World", "Every player who has joined, oldest first")
        jsc = Gtk.ScrolledWindow()
        jsc.set_min_content_height(160)
        jsc.add(self.joined_list)
        box.pack_start(jsc, False, True, 0)
        return box

    def _roster(self):
        return load_players(self.data.get("driver", ""), self.data.get("city", "Maple Ridge"), self.truck_def()[0])

    def refresh_friends(self, announce=False):
        friends = self.data.get("friends", [])
        spouse = self.data.get("spouse")
        lic = self.data["inventory"].get("marriage_license", False)
        self.friends_title.set_text(f"Friends ({len(friends)})  -  " + (f"Married to {spouse}" if spouse else "Single"))
        self.friends_info.set_text(
            f"Other people playing Open World. Marriage License: {'Owned' if lic else 'Not owned ($75 at Store)'}.")
        query = self.player_search.get_text() if hasattr(self, "player_search") else ""
        roster = life_world.search_players(self._roster(), query)
        self._shown_roster = roster
        me = self.data.get("driver", "")
        now_ts = time.time()
        everyone = life_world.search_players(everyone_joined(me), query)
        online = [p for p in everyone if life_world.online_status(p, now_ts, me)]
        self.online_title.set_text(f"Players online now ({len(online)})" + (f", matching \"{query}\"" if query else "") + ":")
        self._fill_list(self.online_list, [
            f"{p['name']}{' (you)' if p['name'] == me else ''} - online, in {p.get('city', 'Open World')}. {p.get('status', '')}"
            for p in online] or ["Nobody online matches your search."])
        if announce:
            self.say(f"{len(roster)} players match \"{query}\", {len(online)} online." if query else "Showing all players.", urgent=False)
        texts = []   # 2.28.1: filled by _fill_list, which only changes what changed
        for p in roster:
            name = p["name"]
            fr = self.data.get("friend_requests", {})
            rel = "Spouse" if name == spouse else ("Friend" if name in friends else
                  ("Sent you a friend request" if name in fr.get("received", []) else
                   ("Friend request sent" if name in fr.get("sent", []) else "Online player")))
            on = "online" if life_world.online_status(p, now_ts, me) else "offline"
            text = f"{name} ({rel}, {on}) - in {p['city']}, driving {p['vehicle']}. {p['status']}."
            texts.append(text)
        joined = everyone
        if query and not roster:
            texts.append(f"No players match \"{query}\".")
        self._fill_list(self.friends_list, texts)
        self.joined_title.set_text(f"Everyone who joined Open World ({len(joined)}" + (" matching your search" if query else "") + "):")
        self._fill_list(self.joined_list, [
            f"{p['name']}{' (you)' if p['name'] == me else ''} - "
            + (f"joined {nice_date(p['joined'])}" if p.get("joined") else "one of the first players")
            + f", from {p.get('city', 'Open World')}" for p in joined])
        self.refresh_all_players()

    def _selected_player(self):
        row = self.friends_list.get_selected_row()
        if row is None:
            return None
        roster = getattr(self, "_shown_roster", None) or self._roster()
        idx = row.get_index()
        return roster[idx] if 0 <= idx < len(roster) else None

    def add_friend_selected(self):
        p = self._selected_player()
        if not p:
            return self.say("Select a player first.")
        if p["name"] in self.data["friends"]:
            return self.say(f"You and {p['name']} are already friends!")
        self.data["friends"].append(p["name"])
        self.track("friend")
        if self.snd():
            self.sound.chime()
        self.save()
        self.refresh_friends()
        self.say(f"You and {p['name']} are now Open World friends!")

    def chat_friend_selected(self):
        p = self._selected_player()
        if not p:
            return self.say("Select a player first.")
        if self.snd():
            self.sound.ding()
        self.say(f"{p['name']} waves from {p['city']} in their {p['vehicle']}: 'See you on the open road!'")

    def marry_selected(self):
        p = self._selected_player()
        if not p:
            return self.say("Select a player first.")
        if self.data.get("spouse"):
            return self.say(f"You are already married to {self.data['spouse']}.")
        if p["name"] not in self.data["friends"]:
            return self.say(f"Become friends with {p['name']} first before proposing!")
        if not self.data["inventory"].get("marriage_license"):
            return self.say("You need a Marriage License first! Buy one for $75 in the Store (Alt+E).")
        self.data["spouse"] = p["name"]
        if self.snd():
            self.sound.wedding_bells()
            self.sound.later(1200, self.sound.fanfare)
            self.sound.later(2600, lambda: self.sound.effect_named("applause"))
        self.save()
        self.refresh_all()
        self.say(f"Congratulations! You and {p['name']} are now married in Open World!")

    # ---- Vehicle Theft, Police, Handcuffs, Jail & Courthouse -------------
    def _street_target(self, sv=None):
        if sv is not None:
            return sv
        if hasattr(self, "street_list"):
            row = self.street_list.get_selected_row()
            if row is not None:
                idx = row.get_index()
                if 0 <= idx < len(STREET_VEHICLES):
                    return STREET_VEHICLES[idx]
        return STREET_VEHICLES[self.roadside_idx % len(STREET_VEHICLES)]

    def _clear_custody(self):
        law = self.data["law"]
        law["in_jail"] = False
        law["handcuffed"] = False
        law["jail_seconds"] = 0
        law["bail"] = 0
        law["charges"] = []
        law["wanted"] = 0

    def arrest_player(self, reason, charge_name, fine, jail_sec):
        if self.trip:
            self.trip = None
            self.sound.silence()
        self.data["stolen_vehicle"] = None
        law = self.data["law"]
        law["charges"].append({"charge": charge_name, "fine": int(fine), "jail": int(jail_sec)})
        law["handcuffed"] = True
        law["in_jail"] = True
        law["wanted"] = min(3, max(1, law.get("wanted", 0)))
        law["jail_seconds"] = int(law.get("jail_seconds", 0)) + int(jail_sec)
        law["bail"] = int(law.get("bail", 0)) + int(fine)
        law["arrests"] = int(law.get("arrests", 0)) + 1
        if self.snd():
            self.sound.siren()
            self.sound.later(450, self.sound.handcuffs)
            self.sound.later(950, self.sound.jail_door)
        self.save()
        self.refresh_all()
        if "jail" in self.pages:
            self.notebook.set_current_page(self.notebook.page_num(self.pages["jail"]))
        self.say(
            f"You are under arrest for {reason}! Officers snapped handcuffs on your wrists "
            f"and locked you in Jail. Sentence {law['jail_seconds']} seconds, bail {money(law['bail'])}."
        )

    def raise_heat(self, stars, reason, charge_name, fine, jail_sec, arrest_now=False):
        law = self.data["law"]
        law["wanted"] = min(3, int(law.get("wanted", 0)) + int(stars))
        law["tickets"] = int(law.get("tickets", 0)) + int(fine)
        if self.snd():
            self.sound.siren()
        if arrest_now or law["wanted"] >= 3:
            self.arrest_player(reason, charge_name, fine, jail_sec)
            return True
        self.save()
        self.refresh_all()
        return False

    def breakin_selected(self):
        return self.breakin_vehicle(None)

    def breakin_vehicle(self, sv=None, rng_val=None):
        if not self.check_not_handcuffed():
            return False
        if self.trip and not self.trip.outside:
            self.say("Stop and step out of your cab (press O) before breaking into another vehicle.")
            return False
        if not self.trip and self.data["home"].get("inside"):
            self.say("Unlock your front door and step outside first to reach parked street vehicles.")
            return False
        target = self._street_target(sv)
        if self.snd():
            self.sound.car_breakin()
            self.sound.later(1300, lambda: self.sound.effect_named("dog_bark"))
        self.broken_in_targets.add(target["id"])
        roll = random.random() if rng_val is None else rng_val
        if roll < target["alarm_risk"]:
            if self.snd():
                self.sound.later(250, self.sound.car_alarm)
            arrested = self.raise_heat(
                1, f"breaking into {target['name']}",
                f"Breaking and Entering ({target['name']})", 350, 20
            )
            if arrested:
                return False
            self.say(
                f"Door pried open on the {target['name']}, but the car alarm went off! "
                f"Wanted level {self.data['law']['wanted']} of 3. Hotwire it quickly before police catch you!"
            )
            return True
        self.save()
        self.refresh_all()
        self.say(f"Clean break-in! You jimmied the door open on the {target['name']}. Press Hotwire to bypass the ignition.")
        return True

    def hotwire_selected(self):
        return self.hotwire_and_steal(None)

    def hotwire_and_steal(self, sv=None, rng_val=None):
        if not self.check_not_handcuffed():
            return False
        if self.trip and not self.trip.outside:
            self.say("Stop and step out of the cab first.")
            return False
        if not self.trip and self.data["home"].get("inside"):
            self.say("Unlock your front door and step outside first.")
            return False
        target = self._street_target(sv)
        if target["id"] not in self.broken_in_targets:
            if self.snd():
                self.sound.door_lock()
            self.say(f"The {target['name']} is locked! Break into the vehicle first before hotwiring.")
            return False
        if self.snd():
            self.sound.hotwire()
        self.broken_in_targets.discard(target["id"])
        law = self.data["law"]
        roll = random.random() if rng_val is None else rng_val
        bust_chance = 0.25 + 0.35 * law.get("wanted", 0)
        if roll < bust_chance:
            self.arrest_player(
                f"hotwiring and stealing {target['name']}",
                f"Grand Theft Auto ({target['name']})", 900, 35
            )
            return False
        law["stolen"] = int(law.get("stolen", 0)) + 1
        law["wanted"] = min(2, int(law.get("wanted", 0)) + 1)
        self.data["stolen_vehicle"] = dict(target)
        self.data["fuel"] = target["tank"]
        if self.snd():
            self.sound.later(600, lambda s=target["sound"]: self.sound.engine_start(s))
        if self.trip:
            self.trip.outside = False
            self.trip.stats = self.truck_stats()
            self.trip.fuel = float(target["tank"])
        self.new_jobs()
        self.save()
        self.refresh_all()
        self.say(
            f"Sparks jumped and the {target['name']} roared to life! You hotwired and stole it. "
            f"Wanted level {law['wanted']} of 3. Watch out for police!"
        )
        return True

    def build_jail(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.jail_title = Gtk.Label(xalign=0)
        self.jail_title.get_style_context().add_class("title")
        box.pack_start(self.jail_title, False, False, 0)
        self.jail_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.jail_info.set_can_focus(True)
        box.pack_start(self.jail_info, False, False, 0)
        self.jail_list = Gtk.ListBox()
        name_widget(self.jail_list, "Pending charges and jail status")
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.add(self.jail_list)
        box.pack_start(sc, True, True, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("_Serve 10s in cell", "Wait out 10 seconds of your jail sentence", self.serve_jail_step), False, False, 0)
        row.pack_start(big_button("Pay _bail", "Pay bail to leave jail and unlock handcuffs", self.pay_bail), False, False, 0)
        row.pack_start(big_button("Escort to _Courthouse", "Walk in handcuffs to Courthouse for trial (Alt+U)", self.escort_to_court), False, False, 0)
        box.pack_start(row, False, False, 0)
        return box

    def refresh_jail(self):
        if not hasattr(self, "jail_title"):
            return
        law = self.data["law"]
        cuff_txt = "HANDCUFFS LOCKED" if law.get("handcuffed") else "No handcuffs"
        state_txt = "LOCKED IN JAIL" if law.get("in_jail") else "Free"
        self.jail_title.set_text(
            f"City Jail  -  {state_txt}  -  {cuff_txt}  -  Cash {money(self.data['money'])}"
        )
        self.jail_info.set_text(
            f"Wanted stars: {law.get('wanted', 0)} of 3. Jail time left: {law.get('jail_seconds', 0)} seconds. "
            f"Bail amount: {money(law.get('bail', 0))}. Unpaid tickets: {money(law.get('tickets', 0))}. "
            f"Total arrests: {law.get('arrests', 0)}."
        )
        charges = law.get("charges", [])
        texts = [] if charges else ["No active charges on file. Stay out of trouble!"]
        if charges:
            for ch in charges:
                txt = f"{ch['charge']}  -  Fine {money(ch['fine'])}, Sentence {ch['jail']}s"
                texts.append(txt)
        self._fill_list(self.jail_list, texts)

    def serve_jail_step(self, seconds=10):
        law = self.data["law"]
        if not law.get("in_jail"):
            return self.say("You are not in a jail cell right now.")
        law["jail_seconds"] = max(0, int(law.get("jail_seconds", 0)) - int(seconds))
        if law["jail_seconds"] <= 0:
            self._clear_custody()
            if self.snd():
                self.sound.handcuff_unlock()
                self.sound.later(350, self.sound.jail_door)
            self.save()
            self.refresh_all()
            self.say("Time served! The guard opened your jail cell door and unlocked your handcuffs. You are free.")
            return True
        if self.snd():
            self.sound.jail_door()
        self.save()
        self.refresh_jail()
        self.say(f"Served {seconds} seconds in your cell. {law['jail_seconds']} seconds left, or go to Courthouse (Alt+U).")
        return False

    def pay_bail(self):
        law = self.data["law"]
        if not law.get("in_jail") and not law.get("handcuffed"):
            return self.say("You do not owe any bail right now.")
        bail = int(law.get("bail", 0))
        if self.data["money"] < bail:
            return self.say(f"Bail costs {money(bail)}, and you only have {money(self.data['money'])}. Serve time or go to Courthouse!")
        self.data["money"] -= bail
        self._clear_custody()
        if self.snd():
            self.sound.cash()
            self.sound.later(300, self.sound.handcuff_unlock)
            self.sound.later(700, self.sound.jail_door)
        self.save()
        self.refresh_all()
        self.say(f"Paid {money(bail)} bail! Handcuffs unlocked and you walked out of Jail.")

    def escort_to_court(self):
        if self.snd():
            self.sound.handcuffs()
        self.notebook.set_current_page(self.notebook.page_num(self.pages["court"]))
        if self.data["law"].get("handcuffed"):
            self.say("Officers escorted you in handcuffs to the Courthouse. Plead guilty or contest your charges.")
        else:
            self.say("Entered the Courthouse.")

    def build_court(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        self.court_title = Gtk.Label(xalign=0)
        self.court_title.get_style_context().add_class("title")
        box.pack_start(self.court_title, False, False, 0)
        self.court_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.court_info.set_can_focus(True)
        box.pack_start(self.court_info, False, False, 0)
        self.court_list = Gtk.ListBox()
        name_widget(self.court_list, "Courthouse docket")
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.add(self.court_list)
        box.pack_start(sc, True, True, 0)
        row1 = Gtk.Box(spacing=8)
        row1.pack_start(big_button("Plead _Guilty (25% off fine)", "Admit guilt for a reduced fine and release", self.plead_guilty), False, False, 0)
        row1.pack_start(big_button("Co_ntest Charges (Trial)", "Let the judge decide your verdict", lambda: self.contest_charges()), False, False, 0)
        row1.pack_start(big_button("Pay _Tickets", "Pay unpaid traffic and heat tickets", self.pay_court_tickets), False, False, 0)
        box.pack_start(row1, False, False, 0)
        row2 = Gtk.Box(spacing=8)
        row2.pack_start(big_button("Buy Marriage _License ($75)", "Issue official marriage license at Courthouse", self.court_buy_license), False, False, 0)
        box.pack_start(row2, False, False, 0)
        return box

    def refresh_court(self):
        if not hasattr(self, "court_title"):
            return
        law = self.data["law"]
        cuff_txt = "Handcuffs LOCKED" if law.get("handcuffed") else "Free"
        self.court_title.set_text(
            f"Municipal Courthouse  -  {cuff_txt}  -  Cash {money(self.data['money'])}"
        )
        lic = "Issued" if self.data["inventory"].get("marriage_license") else "Not issued ($75)"
        sp = self.data.get("spouse") or "Single"
        self.court_info.set_text(
            f"Pending charges: {len(law.get('charges', []))}. Total bail/fines: {money(law.get('bail', 0))}. "
            f"Unpaid tickets: {money(law.get('tickets', 0))}. Arrests: {law.get('arrests', 0)}, "
            f"Vehicles stolen: {law.get('stolen', 0)}, Vehicles passed: {law.get('passed', 0)}. "
            f"Marriage license: {lic}. Spouse: {sp}."
        )
        charges = law.get("charges", [])
        texts = [] if charges else ["Court docket clear. No active criminal charges."]
        if charges:
            for ch in charges:
                txt = f"Docket: {ch['charge']} (Statutory fine {money(ch['fine'])})"
                texts.append(txt)
        self._fill_list(self.court_list, texts)

    def plead_guilty(self):
        law = self.data["law"]
        if not law.get("charges") and not law.get("handcuffed"):
            return self.say("Your docket is empty. No charges to plead on.")
        reduced = int(sum(ch["fine"] for ch in law.get("charges", [])) * 0.75)
        paid = min(self.data["money"], reduced)
        self.data["money"] -= paid
        self._clear_custody()
        if self.snd():
            self.sound.gavel()
            self.sound.later(450, self.sound.handcuff_unlock)
        self.save()
        self.refresh_all()
        if paid < reduced:
            self.say(
                f"Judge bangs the gavel: Guilty plea accepted! Paid {money(paid)} toward {money(reduced)} reduced fine "
                f"(balance waived for time served). Handcuffs unlocked!"
            )
        else:
            self.say(
                f"Judge bangs the gavel: Guilty plea accepted with a 25% discount! Paid {money(paid)}. "
                f"Bailiff unlocked your handcuffs."
            )

    def contest_charges(self, rng_val=None):
        law = self.data["law"]
        if not law.get("charges") and not law.get("handcuffed"):
            return self.say("No pending criminal charges to contest.")
        if self.snd():
            self.sound.gavel()
        chance = 0.50 if law.get("arrests", 0) <= 2 else 0.35
        roll = random.random() if rng_val is None else rng_val
        if roll < chance:
            self._clear_custody()
            if self.snd():
                self.sound.later(420, self.sound.handcuff_unlock)
                self.sound.later(820, self.sound.fanfare)
            self.save()
            self.refresh_all()
            self.say("Not guilty! The judge dismissed all charges and ordered your handcuffs unlocked!")
            return True
        full_fine = int(sum(ch["fine"] for ch in law.get("charges", [])))
        paid = min(self.data["money"], full_fine)
        self.data["money"] -= paid
        self._clear_custody()
        if self.snd():
            self.sound.later(420, self.sound.handcuff_unlock)
        self.save()
        self.refresh_all()
        self.say(f"Found guilty at trial! Fined {money(full_fine)} (paid {money(paid)}). Bailiff unlocked your handcuffs.")
        return False

    def pay_court_tickets(self):
        law = self.data["law"]
        due = int(law.get("tickets", 0))
        if due <= 0:
            return self.say("You have no unpaid traffic tickets.")
        if self.data["money"] < due:
            return self.say(f"Tickets cost {money(due)}. You have {money(self.data['money'])}.")
        self.data["money"] -= due
        law["tickets"] = 0
        law["wanted"] = 0
        if self.snd():
            self.sound.gavel()
            self.sound.later(350, self.sound.cash)
        self.save()
        self.refresh_all()
        self.say(f"Paid {money(due)} in tickets. Wanted level cleared!")

    def court_buy_license(self):
        inv = self.data["inventory"]
        if inv.get("marriage_license"):
            return self.say("You already hold a valid Marriage License.")
        if self.data["money"] < 75:
            return self.say(f"A Marriage License costs $75. You have {money(self.data['money'])}.")
        self.data["money"] -= 75
        inv["marriage_license"] = True
        if self.snd():
            self.sound.gavel()
            self.sound.later(350, self.sound.cash)
        self.save()
        self.refresh_all()
        self.say("Courthouse clerk issued your Marriage License for $75! Visit Friends (Alt+F) to get married.")

    # ---- Bank & In-Game Phones page --------------------------------------
    def has_residence(self):
        h = self.data["home"]
        return bool(h.get("apt_rented") or h.get("owned"))

    def has_job(self):
        return bool(self.data["employment"].get("hired"))

    def build_bank_phone(self):
        sc_win = Gtk.ScrolledWindow()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        sc_win.add(box)
        self.bank_title = Gtk.Label(xalign=0)
        self.bank_title.get_style_context().add_class("title")
        box.pack_start(self.bank_title, False, False, 0)
        self.bank_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.bank_info.set_can_focus(True)
        box.pack_start(self.bank_info, False, False, 0)
        b_row = Gtk.Box(spacing=8)
        b_row.pack_start(big_button("_Open Bank Account", "Requires apartment rental and a job", self.open_bank_account), False, False, 0)
        b_row.pack_start(big_button("_Deposit $100", "Deposit $100 cash into checking", lambda: self.bank_deposit(100)), False, False, 0)
        b_row.pack_start(big_button("Wit_hdraw $100", "Withdraw $100 cash from checking", lambda: self.bank_withdraw(100)), False, False, 0)
        b_row.pack_start(big_button("Save $100", "Transfer $100 checking to savings", lambda: self.bank_to_savings(100)), False, False, 0)
        b_row.pack_start(big_button("Pay _Rent ($350)", "Pay monthly apartment rent", self.bank_pay_rent), False, False, 0)
        b_row.pack_start(big_button("Make a Home Payment", "Pay the next payment on a home payment plan", self.home_plan_pay), False, False, 0)
        box.pack_start(b_row, False, False, 0)

        box.pack_start(Gtk.Label(label="In-Game Phone Shop & Smartphone Dialer:", xalign=0), False, False, 4)
        self.phone_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.phone_info, False, False, 0)
        shop_row = Gtk.Box(spacing=8)
        for it in STORE_ITEMS:
            if it["kind"] == "phone":
                shop_row.pack_start(big_button(f"Buy {it['name']} ({money(it['price'])})", it["desc"], self.buy_phone_by_id, it["id"]), False, False, 0)
        box.pack_start(shop_row, False, False, 0)

        self.phone_contacts = Gtk.ListBox()
        name_widget(self.phone_contacts, "Phone contacts", "Select a contact to call or text")
        for ct in PHONE_CONTACTS:
            r = Gtk.ListBoxRow()
            txt = f"{ct['name']} ({ct['number']})"
            r.add(Gtk.Label(label=txt, xalign=0, margin=5))
            name_widget(r, txt)
            self.phone_contacts.add(r)
        first_c = self.phone_contacts.get_row_at_index(0)
        if first_c:
            self.phone_contacts.select_row(first_c)
        box.pack_start(self.phone_contacts, False, False, 0)

        p_row = Gtk.Box(spacing=8)
        p_row.pack_start(big_button("_Call Contact", "Dial and call the selected contact", self.phone_call_selected), False, False, 0)
        p_row.pack_start(big_button("Send Te_xt", "Send an SMS text message", self.phone_text_selected), False, False, 0)
        p_row.pack_start(big_button("Read _Inbox", "Read recent text messages", self.phone_read_texts), False, False, 0)
        p_row.pack_start(big_button("Mobile Ban_k App", "Check bank account from smartphone", self.phone_mobile_bank), False, False, 0)
        p_row.pack_start(big_button("Hang _Up", "End active phone call", self.phone_hang_up), False, False, 0)
        box.pack_start(p_row, False, False, 0)
        self._build_bank_extras(box)
        return sc_win

    def refresh_bank_phone(self):
        if not hasattr(self, "bank_title"):
            return
        bank = self.data["bank"]
        ph = self.data["phone"]
        apt_ok = "YES" if self.has_residence() else "NO (rent Starter Apartment in Home, Alt+O)"
        job_ok = "YES" if self.has_job() else "NO (apply & get hired on Jobs, Alt+J)"
        if bank.get("opened"):
            self.bank_title.set_text(
                f"Municipal Bank #{bank['account_no']}  -  Checking {money(bank['checking'])}, Savings {money(bank['savings'])}, Cash {money(self.data['money'])}"
            )
            hist = bank["history"][0] if bank.get("history") else "No recent transactions."
            self.bank_info.set_text(
                f"Requirements: Apartment/Residence {apt_ok} | Job {job_ok}. Direct deposit: {'On' if bank.get('direct_deposit') else 'Off'}. Latest: {hist}"
            )
        else:
            self.bank_title.set_text(f"Municipal Bank (Account Closed)  -  Cash {money(self.data['money'])}")
            self.bank_info.set_text(
                f"Rule: You must rent an apartment AND get a job before opening a bank account. "
                f"Apartment rented: {apt_ok} | Job hired: {job_ok}."
            )
        if ph.get("model"):
            latest = ph["messages"][0] if ph.get("messages") else "No texts yet."
            self.phone_info.set_text(f"Active Phone: {ph['model_name']} (#{ph['number']}, tier {ph['tier']}). Latest SMS: {latest}")
        else:
            self.phone_info.set_text("No in-game phone owned yet. Buy a Flip Phone ($95), Smartphone ($380), or Flagship Pro ($890) below or in Store (Alt+E).")
        self._refresh_bank_extras()

    def open_bank_account(self):
        bank = self.data["bank"]
        if bank.get("opened"):
            self.say(f"Your Municipal Bank account #{bank['account_no']} is already open.")
            return False
        res = self.has_residence()
        job = self.has_job()
        if not res or not job:
            if self.snd():
                self.sound.bank_denied()
            if not res and not job:
                self.say("Bank application denied! You must rent an apartment first for proof of address AND get a job before opening a bank account.")
            elif not res:
                self.say("Bank application denied! Your job is verified, but you must rent an apartment in Home (Alt+O) before opening a bank account.")
            else:
                self.say("Bank application denied! Your apartment lease is verified, but you must get a job on Jobs (Alt+J) before opening a bank account.")
            return False
        bank["opened"] = True
        bank["account_no"] = f"OW-{random.randint(100000, 999999)}"
        bank["checking"] += 25
        bank["history"].insert(0, "Account opened (+$25 welcome bonus)")
        if self.snd():
            self.sound.bank_open()
        self.save()
        self.refresh_all()
        self.say(f"Congratulations! Bank account #{bank['account_no']} is open with a $25 checking welcome bonus!")
        return True

    def bank_deposit(self, amt):
        bank = self.data["bank"]
        if not bank.get("opened"):
            if self.snd():
                self.sound.bank_denied()
            return self.say("Open your bank account first (requires an apartment lease and a job).")
        if self.data["money"] < amt:
            return self.say(f"Need {money(amt)} cash to deposit; you have {money(self.data['money'])}.")
        self.data["money"] -= amt
        bank["checking"] += amt
        bank["history"].insert(0, f"ATM Deposit +{money(amt)}")
        bank["history"] = bank["history"][:15]
        if self.snd():
            self.sound.bank_atm()
        self.save()
        self.refresh_all()
        self.say(f"Deposited {money(amt)}. Checking balance now {money(bank['checking'])}.")

    def bank_withdraw(self, amt):
        bank = self.data["bank"]
        if not bank.get("opened"):
            if self.snd():
                self.sound.bank_denied()
            return self.say("Open your bank account first.")
        if bank["checking"] < amt:
            return self.say(f"Checking balance is only {money(bank['checking'])}.")
        bank["checking"] -= amt
        self.data["money"] += amt
        bank["history"].insert(0, f"ATM Withdrawal -{money(amt)}")
        bank["history"] = bank["history"][:15]
        if self.snd():
            self.sound.bank_atm()
        self.save()
        self.refresh_all()
        self.say(f"Withdrew {money(amt)} cash. Cash now {money(self.data['money'])}, checking {money(bank['checking'])}.")

    def bank_to_savings(self, amt):
        bank = self.data["bank"]
        if not bank.get("opened"):
            return self.say("Open your bank account first.")
        if bank["checking"] < amt:
            return self.say(f"Need {money(amt)} in checking to transfer.")
        bank["checking"] -= amt
        bank["savings"] += amt
        bank["history"].insert(0, f"Savings transfer +{money(amt)}")
        bank["history"] = bank["history"][:15]
        if self.snd():
            self.sound.bank_atm()
        self.save()
        self.refresh_all()
        self.say(f"Transferred {money(amt)} to savings. Savings balance now {money(bank['savings'])}.")

    def bank_pay_rent(self):
        h = self.data["home"]
        if home_buying.apartment_owned(self.data):
            return self.say("You own the Starter Apartment, so there is no rent to pay.")
        if not h.get("apt_rented"):
            return self.rent_apartment()
        rent = int(h.get("rent_due", 350))
        bank = self.data["bank"]
        if bank.get("opened") and bank["checking"] >= rent:
            bank["checking"] -= rent
            bank["history"].insert(0, f"Rent paid (-{money(rent)})")
            if self.snd():
                self.sound.bank_atm()
            via = f"checking ({money(bank['checking'])} left)"
        elif self.data["money"] >= rent:
            self.data["money"] -= rent
            if self.snd():
                self.sound.cash()
            via = f"cash ({money(self.data['money'])} left)"
        else:
            return self.say(f"Rent is {money(rent)}, not enough in cash or checking.")
        self.save()
        self.refresh_all()
        self.say(f"Paid {money(rent)} monthly apartment rent from {via}. Landlord confirmed!")

    def buy_phone_by_id(self, pid):
        it = next(x for x in STORE_ITEMS if x["id"] == pid)
        return self._purchase_phone(it)

    def _selected_contact(self):
        if hasattr(self, "phone_contacts"):
            r = self.phone_contacts.get_selected_row()
            if r is not None:
                return PHONE_CONTACTS[r.get_index()]
        return PHONE_CONTACTS[0]

    def phone_call_selected(self):
        ph = self.data["phone"]
        if not ph.get("model"):
            self.say("You do not own a phone yet! Buy one first.")
            return False
        ct = self._selected_contact()
        if self.snd():
            self.sound.phone_dial()
            self.sound.later(450, self.sound.phone_ring)
        self.say(f"Calling {ct['name']} on your {ph['model_name']}... {ct['call']}")
        return True

    def phone_text_selected(self):
        ph = self.data["phone"]
        if not ph.get("model"):
            self.say("You do not own a phone yet! Buy one first.")
            return False
        ct = self._selected_contact()
        ph.setdefault("messages", []).insert(0, ct["sms"])
        ph["messages"] = ph["messages"][:15]
        if self.snd():
            self.sound.phone_text()
        self.save()
        self.refresh_bank_phone()
        self.say(f"Sent text to {ct['name']}. Reply received: {ct['sms']}")
        return True

    def phone_read_texts(self):
        ph = self.data["phone"]
        if not ph.get("model"):
            return self.say("Buy a phone first to read messages.")
        if self.snd():
            self.sound.phone_text()
        msgs = ph.get("messages", [])
        if not msgs:
            return self.say("Your phone inbox is empty.")
        self.say("Recent texts: " + " | ".join(msgs[:3]))

    def phone_mobile_bank(self):
        ph = self.data["phone"]
        if not ph.get("model"):
            return self.say("You need a phone first.")
        if ph.get("tier", 0) < 2:
            return self.say("Your Budget Flip Phone does not support the Mobile Banking App. Upgrade to Smartphone or Flagship Pro!")
        bank = self.data["bank"]
        if not bank.get("opened"):
            if self.snd():
                self.sound.bank_denied()
            return self.say("Mobile Banking App: No bank account yet. Rent an apartment, get a job, and open your account first.")
        if self.snd():
            self.sound.bank_atm()
        self.say(f"Mobile Banking App on {ph['model_name']}: Checking {money(bank['checking'])}, Savings {money(bank['savings'])}, Account #{bank['account_no']}.")

    def phone_hang_up(self):
        if self.snd():
            self.sound.phone_hangup()
        self.say("Call ended.")

    # ---- Map, stats, settings, help --------------------------------------
    def build_map(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        t = Gtk.Label(label="Towns and distances", xalign=0)
        t.get_style_context().add_class("title")
        box.pack_start(t, False, False, 0)
        self.map_area = Gtk.DrawingArea()
        self.map_area.set_size_request(400, 320)
        self.map_area.connect("draw", self.draw_map)
        name_widget(self.map_area, "Map picture. The list below says the same thing in words.")
        box.pack_start(self.map_area, True, True, 0)
        self.map_text = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.map_text.set_can_focus(True)
        box.pack_start(self.map_text, False, False, 0)
        self._build_map_places(box)
        outer = Gtk.ScrolledWindow()
        outer.add(box)
        box.set_focus_vadjustment(outer.get_vadjustment())
        return outer

    def draw_map(self, w, cr):
        W, H = w.get_allocated_width(), w.get_allocated_height()
        cr.set_source_rgb(0.85, 0.92, 0.8)
        cr.paint()
        xs = [p[0] for p in CITIES.values()]
        ys = [p[1] for p in CITIES.values()]

        def pt(c):
            x, y = CITIES[c]
            return (40 + (x - min(xs)) / (max(xs) - min(xs)) * (W - 160),
                    30 + (max(ys) - y) / (max(ys) - min(ys)) * (H - 60))
        here = self.data["city"]
        cr.set_source_rgba(0.4, 0.4, 0.4, 0.5)
        cr.set_line_width(2)
        for c in CITIES:
            if c != here:
                cr.move_to(*pt(here))
                cr.line_to(*pt(c))
        cr.stroke()
        if self.trip:
            cr.set_source_rgb(0.9, 0.5, 0)
            cr.set_line_width(5)
            cr.move_to(*pt(here))
            cr.line_to(*pt(self.trip.job["to"]))
            cr.stroke()
        for c in CITIES:
            x, y = pt(c)
            cr.set_source_rgb(0.8, 0.1, 0.1) if c == here else cr.set_source_rgb(0.1, 0.2, 0.5)
            cr.arc(x, y, 8 if c == here else 6, 0, 2 * math.pi)
            cr.fill()
            RoadView.label(cr, c, x + 10, y + 5, 14, (0, 0, 0))

    def refresh_map(self):
        here = self.data["city"]
        parts = [f"You are in {here}."]
        for c in sorted(CITIES, key=lambda c: city_distance(here, c)):
            if c != here:
                parts.append(f"{c}: {city_distance(here, c)} km.")
        self.map_text.set_text(" ".join(parts))
        self.map_area.queue_draw()
        self.refresh_map_places()

    def build_stats(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        t = Gtk.Label(label="Your trucking career", xalign=0)
        t.get_style_context().add_class("title")
        box.pack_start(t, False, False, 0)
        self.stats_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.stats_label.set_can_focus(True)
        box.pack_start(self.stats_label, False, False, 0)
        box.pack_start(big_button("_Read aloud", "Speak your stats", lambda: self.say(
            self.stats_label.get_text())), False, False, 0)
        return box

    def refresh_stats(self):
        s = self.data["stats"]
        law = self.data["law"]
        p = self.data.get("plane", {})
        c = self.data.get("combat", {})
        rank = ["Rookie", "Driver", "Road Pro", "Highway Legend", "Trucking Tycoon"][
            min(4, s["deliveries"] // 8)]
        champ = " Open World Champion." if c.get("champion") else ""
        self.stats_label.set_text(
            f"Driver {self.data['driver']}, rank {rank}. Money {money(self.data['money'])}. "
            f"Deliveries {s['deliveries']}, on time {s['on_time']}. "
            f"Distance driven {s['km']:.1f} km. Plane flights {p.get('flights', 0)} ({p.get('air_km', 0.0):.1f} km). "
            f"Combat level {c.get('level', 1)} ({c.get('wins', 0)} wins, {c.get('losses', 0)} losses, "
            f"HP {c.get('hp', 100)}/{c.get('max_hp', 100)}).{champ} Total earned {money(s['earned'])}. "
            f"Speeding fines {money(s['fines'])}. Crashes {s['crashes']}. "
            f"Vehicles passed {law.get('passed', 0)}, stolen {law.get('stolen', 0)}, arrests {law.get('arrests', 0)}. "
            f"Handcuffs: {'LOCKED' if law.get('handcuffed') else 'off'}. "
            f"Trucks owned: {', '.join(TRUCKS[i][0] for i in self.data['owned'])}. "
            f"Archery classes passed {self.data['archery'].get('passed', 0)}, best end {self.data['archery'].get('best', 0)}. "
            f"College credits {self.data['college'].get('credits', 0)}, degrees: "
            f"{', '.join(self.data['college'].get('degrees', [])) or 'none yet'}.")

    def build_settings(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        s = self.data["settings"]

        def check(label, key, tip):
            cb = Gtk.CheckButton.new_with_mnemonic(label)
            cb.set_active(s[key])
            name_widget(cb, label.replace("_", ""), tip)
            cb.connect("toggled", lambda b: self.set_setting(key, b.get_active()))
            box.pack_start(cb, False, False, 0)
            self.setting_checks[key] = cb

        self.setting_checks = {}
        snd_head = Gtk.Label(label="Sound and music (both are on to start):", xalign=0)
        snd_head.get_style_context().add_class("hud")
        box.pack_start(snd_head, False, False, 0)
        check("_Sound effects: on or off", "sounds",
              "Every sound effect, background sound and traffic beep. Uncheck to turn them all off")
        check("Greetings when you walk into a tab", "greetings",
              "A short, funny welcome a moment after you open a tab. Uncheck to turn greetings off")
        check("Visitors at your door", "door_visitors",
              "Neighbors and people from town knock or ring while you are home, offering food, jobs and services")
        self.music_check = Gtk.CheckButton.new_with_label("Music: on or off (Ctrl+M)")
        self.music_check.set_active(s.get("music", True))
        name_widget(self.music_check, "Music: on or off (Ctrl+M)",
                    "Music in every tab and at concerts. Uncheck to turn all music off")
        self.music_check.connect("toggled", lambda b: self.set_setting("music", b.get_active()))
        box.pack_start(self.music_check, False, False, 0)
        voice_head = Gtk.Label(label="Speech and touchscreen:", xalign=0)          # 2.41.0
        voice_head.get_style_context().add_class("hud")
        box.pack_start(voice_head, False, False, 0)
        check("Self-_voicing: on or off (F7)", "self_voice",
              "The game reads everything you move to, and its messages, with its own voice. No screen reader is needed")
        check("Screen _reader speech: on or off", "reader_messages",
              "Give the game's messages to your screen reader, such as Orca or Linda. Off: it only reads what you move to")
        check("Speak game messages when self-voicing is off", "speech",
              "The game's own voice reads its messages only. Good for driving, also with a screen reader")
        check("Robots talk with their own voices", "bot_voices",
              "Worker bots, cleaner bots and the food robots each say something in their own voice")
        check("Touch reading for blind players: on or off", "touch_reading",
              "On a touchscreen: slide a finger to hear what is there, double tap to press it. Tap with three fingers to switch")
        check("_Engine sound", "engine", "A hum that rises with your speed")
        check("Speak road _signs and stops", "chatty", "Announce signs, cameras and fuel stations ahead")
        check("_Large text", "large", "Make all text bigger")
        check("_High contrast", "contrast", "Yellow on black colours")
        check("Everyday neighborhood sounds", "everyday",
              "Church bells, kids at the playground, dogs, traffic and more, now and then when you are not driving")
        xs = [c[0] for c in holidays.SETTING_CHOICES]
        xcombo, _ = self._combo(box, "Holiday at the mall:", [c[1] for c in holidays.SETTING_CHOICES],
                                "Which holiday the mall is decorated for, with its music, or Automatic by the calendar")
        cur = self.data["settings"].get("mall_holiday", "auto")
        xcombo.set_active(xs.index(cur) if cur in xs else 0)
        xcombo.connect("changed", lambda c: c.get_active() >= 0 and xs[c.get_active()] != self.data["settings"].get("mall_holiday", "auto")
                       and self.set_setting("mall_holiday", xs[c.get_active()]))
        self.xmas_setting_combo = xcombo
        check("Show _captions of recent messages (for sighted players)", "captions",
              "Show the last 8 messages on screen under the status line")
        check("Tell me when a player comes online", "online_alerts",
              "Play a sound and say the name when another player comes online")

        clock = Gtk.Box(spacing=8)
        clock.pack_start(Gtk.Label(label="Game clock:", xalign=0), False, False, 0)
        self.clock_real = Gtk.RadioButton.new_with_label(None, "Real time")
        self.clock_custom = Gtk.RadioButton.new_with_label_from_widget(self.clock_real, "Custom time")
        name_widget(self.clock_real, "Game clock follows real time")
        name_widget(self.clock_custom, "Game clock uses a time you choose")
        self.clock_custom.set_active(self._daily()["clock"]["mode"] == "custom")
        now = daily_life.game_now(self.data)
        self.clock_hour = Gtk.SpinButton.new_with_range(0, 23, 1)
        self.clock_hour.set_value(now.hour)
        self.clock_min = Gtk.SpinButton.new_with_range(0, 59, 1)
        self.clock_min.set_value(now.minute)
        name_widget(self.clock_hour, "Hour, 0 to 23")
        name_widget(self.clock_min, "Minutes")
        for w in (self.clock_real, self.clock_custom):
            clock.pack_start(w, False, False, 0)
        clock.pack_start(Gtk.Label(label="Hour:"), False, False, 0)
        clock.pack_start(self.clock_hour, False, False, 0)
        clock.pack_start(Gtk.Label(label="Minutes:"), False, False, 0)
        clock.pack_start(self.clock_min, False, False, 0)
        clock.pack_start(big_button("Set clock", "Use the clock choice above", self.set_clock), False, False, 0)
        box.pack_start(clock, False, False, 0)

        box.pack_start(app_voices.voice_row(before=self.speaker.stop, get_rate=lambda: self.speaker.rate),
                       False, False, 0)
        for label, key, lo, hi, step, tip in (
            ("Speech _rate", "rate", 100, 320, 10, "Words per minute for the built-in voice"),
            ("_Traffic amount", "traffic", 1, 3, 1, "1 light, 2 normal, 3 heavy"),
            ("Music volume", "music_volume", 0, 100, 5, "How loud the background music is, 0 to 100")):
            row = Gtk.Box(spacing=8)
            lab = Gtk.Label.new_with_mnemonic(label)
            spin = Gtk.SpinButton.new_with_range(lo, hi, step)
            spin.set_value(s.get(key, 30))
            lab.set_mnemonic_widget(spin)
            name_widget(spin, label.replace("_", ""), tip)
            spin.connect("value-changed", lambda b, k=key: self.set_setting(k, int(b.get_value())))
            row.pack_start(lab, False, False, 0)
            row.pack_start(spin, False, False, 0)
            box.pack_start(row, False, False, 0)
        box.pack_start(big_button("Start a _new game", "Erase your progress and start over",
                                  self.reset_game), False, False, 12)
        if not self.speaker.exe:
            box.pack_start(Gtk.Label(label="Note: espeak-ng was not found, so the built-in voice is off.",
                                     xalign=0, wrap=True), False, False, 0)
        if not self.sound.ok:
            box.pack_start(Gtk.Label(label="Note: GStreamer sound is not available, so beeps are off.",
                                     xalign=0, wrap=True), False, False, 0)
        return box

    def set_setting(self, key, value):
        self.data["settings"][key] = value
        if key == "rate":
            self.speaker.rate = value
        if key in ("self_voice", "speech", "reader_messages", "touch_reading"):
            self._voice_setting_changed(key, value)
        if key == "captions":
            self.apply_captions()
        if key == "greetings" and not value:
            self.stop_greeting()
        if key in ("large", "contrast"):
            self.apply_style()
            self.road.queue_draw()
        if key in ("music", "music_volume"):
            self._music_setting_changed(key, value)
        if key == "mall_holiday":
            self._xmas_refresh()
            if self._tab_key() == "mall":
                self.update_music("mall")
        if key in ("engine", "sounds") and not value:
            self.sound.silence()
        elif key == "sounds" and value and not self.trip:
            self.on_switch_page(self.notebook, self.notebook.get_nth_page(self.notebook.get_current_page()),
                                self.notebook.get_current_page())
        self.save()

    def set_clock(self):
        if self.clock_custom.get_active():
            ok, msg = daily_life.set_custom_time(self.data, int(self.clock_hour.get_value()), int(self.clock_min.get_value()))
        else:
            ok, msg = daily_life.set_real_time(self.data)
        if ok and self.snd():
            self.sound.effect_named("alarm_clock", 0.4)
        self.save()
        self.refresh_all()
        self.say(msg)

    def reset_game(self):
        dlg = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.YES_NO,
                                text="Erase all progress and start a new game?")
        ok = dlg.run() == Gtk.ResponseType.YES
        dlg.destroy()
        if ok:
            settings = self.data["settings"]
            self.trip = None
            self.data = new_save()
            self.data["settings"] = settings
            self.new_jobs()
            self.save()
            self.refresh_all()
            GLib.idle_add(self.first_run)

    def build_help(self):
        sc = Gtk.ScrolledWindow()
        lab = Gtk.Label(label=HELP_TEXT, xalign=0, yalign=0, wrap=True, selectable=True, margin=12)
        lab.set_can_focus(True)
        sc.add(lab)
        return sc

    def refresh_all(self):
        self.refresh_topbar()
        self.refresh_commute()
        self.refresh_mechanic()
        self.refresh_gym()
        self.refresh_kitchen()
        self.refresh_office()
        self.refresh_cleaning()
        self.refresh_bots()
        self.refresh_aigarage()
        self.refresh_journal()
        self.refresh_family()
        self.refresh_children()
        self.refresh_workday()
        self.refresh_closet()
        self.refresh_putaway()
        self.refresh_nursery()
        self.refresh_playroom()
        self.refresh_dealership()
        self.refresh_playground()
        self.refresh_daycare()
        self.refresh_blindschool()
        self.refresh_church()
        self.refresh_town()
        self.refresh_jobs()
        self.refresh_garage()
        self.refresh_plane()
        self.refresh_delivery()
        self.refresh_market()
        self.refresh_gas()
        self.refresh_vape()
        self.refresh_coffee()
        self.refresh_fleamarket()
        self.refresh_cafe()
        self.refresh_home()
        self.refresh_store()
        self.refresh_mall()
        self.refresh_combat()
        self.refresh_friends()
        self.refresh_jail()
        self.refresh_court()
        self.refresh_bank_phone()
        self.refresh_notifications()
        self.refresh_streak()
        self.refresh_goals()
        self.refresh_rooms()
        self.refresh_crafts()
        self.refresh_bowling()
        self.refresh_pregnancy()
        self.refresh_build()
        self.refresh_pets()
        self.refresh_classes()
        self.refresh_restaurants()
        self.refresh_travel()
        self.refresh_fun()
        self.refresh_livestock()
        self.refresh_library()
        self.refresh_marina()
        self.refresh_arcade()
        self.refresh_map()
        self.refresh_stats()
        self.update_hud_labels()
        self.road.queue_draw()

    # ---- shared helpers for the 2.8.0 pages ---------------------------------
    def _page_box(self, title_attr, info_attr=None):
        sc_win = Gtk.ScrolledWindow()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=10)
        sc_win.add(box)
        box.set_focus_vadjustment(sc_win.get_vadjustment())
        title = Gtk.Label(xalign=0, wrap=True)
        title.get_style_context().add_class("title")
        setattr(self, title_attr, title)
        box.pack_start(title, False, False, 0)
        if info_attr:
            info = Gtk.Label(xalign=0, wrap=True, selectable=True)
            setattr(self, info_attr, info)
            box.pack_start(info, False, False, 0)
        return sc_win, box

    def _heading(self, box, text):
        lab = Gtk.Label(label=text, xalign=0, wrap=True)
        lab.get_style_context().add_class("hud")
        box.pack_start(lab, False, False, 4)
        return lab

    def _list(self, box, name, tip, height=150, on_activate=None):
        lst = Gtk.ListBox()
        name_widget(lst, name, tip)
        if on_activate:
            lst.connect("row-activated", lambda _l, _r: on_activate())
        sc = Gtk.ScrolledWindow()
        sc.set_min_content_height(height)
        sc.add(lst)
        box.pack_start(sc, False, True, 0)
        return lst

    @staticmethod
    def _fill_list(lst, texts, keep_index=True):
        """Show texts as the rows of a list.

        2.28.1: refresh_all fills every list in the window after almost every action. Rebuilding
        all 1,100+ rows each time took half a second and sent thousands of messages to the screen
        reader, which could freeze the game. Now an unchanged list is left alone, and a list with
        the same number of rows only gets its changed lines updated in place."""
        texts = list(texts)
        rows = lst.get_children()
        if rows and getattr(lst, "_ow_rows", None) == rows:
            old_texts = lst._ow_texts
            if len(old_texts) == len(texts):
                for row, was, text in zip(rows, old_texts, texts):
                    if was != text:
                        row.get_child().set_text(text)
                        name_widget(row, text)
                lst._ow_texts = texts
                if not keep_index and lst.get_selected_row() is not rows[0]:
                    lst.select_row(rows[0])
                return
        old = lst.get_selected_row()
        idx = old.get_index() if (old is not None and keep_index) else 0
        for c in lst.get_children():
            lst.remove(c)
        for text in texts:
            row = Gtk.ListBoxRow()
            row.add(Gtk.Label(label=text, xalign=0, wrap=True, margin=6))
            name_widget(row, text)
            lst.add(row)
        lst.show_all()
        row = lst.get_row_at_index(min(idx, max(0, len(texts) - 1)))
        if row is not None:
            lst.select_row(row)
        lst._ow_rows = lst.get_children()
        lst._ow_texts = texts

    def _combo(self, box, label, items, tip):
        row = Gtk.Box(spacing=8)
        lab = Gtk.Label.new_with_mnemonic(label)
        combo = Gtk.ComboBoxText()
        for it in items:
            combo.append_text(it)
        combo.set_active(0)
        lab.set_mnemonic_widget(combo)
        name_widget(combo, label.replace("_", ""), tip)
        row.pack_start(lab, False, False, 0)
        row.pack_start(combo, False, False, 0)
        box.pack_start(row, False, False, 0)
        return combo, row

    def _button_row(self, box, buttons):
        row = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=8)
        for label, tip, cb in buttons:
            row.add(big_button(label, tip, cb))
        box.pack_start(row, False, False, 0)
        return row

    def _pay(self, price, what):
        return self._checkout(price, what)

    def _ask_text(self, title, question, default=""):
        dlg = Gtk.Dialog(title=title, transient_for=self, modal=True)
        dlg.add_button("_Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("_OK", Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)
        lab = Gtk.Label(label=question, wrap=True, xalign=0)
        entry = Gtk.Entry(activates_default=True)
        entry.set_text(default)
        name_widget(entry, question)
        lab.set_mnemonic_widget(entry)
        box.pack_start(lab, False, False, 0)
        box.pack_start(entry, False, False, 0)
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.show_all()
        self.say(question)
        ok = dlg.run() == Gtk.ResponseType.OK
        text = entry.get_text().strip()
        dlg.destroy()
        return text if ok else None

    # ---- Notifications page -------------------------------------------------
    def notify(self, text, sound="notification"):
        """Add to the Notifications tab and play the notification chime."""
        add_notification(self.data, text)
        self.journal_record(text, kind="notification", always=True)
        if sound and self.snd():
            self.sound.effect_named(sound, 0.7)
        if hasattr(self, "notif_list"):
            self.refresh_notifications()

    def build_notifications(self):
        sc_win, box = self._page_box("notif_title", "notif_info")
        self.notif_list = self._list(box, "Notifications", "Newest first. Press Enter to hear one and mark it read.",
                                     360, self.read_notification_selected)
        self._button_row(box, [
            ("Read selected", "Hear the selected notification and mark it read", self.read_notification_selected),
            ("Read all unread", "Hear every unread notification", self.read_all_notifications),
            ("Mark all as read", "Mark every notification as read", self.mark_notifications_read),
            ("Clear all", "Remove all notifications", self.clear_notifications),
        ])
        return sc_win

    def refresh_notifications(self):
        notes = self.data.get("notifications", [])
        unread = unread_count(self.data)
        self.notif_title.set_text(f"Notifications: {unread} unread of {len(notes)}")
        self.notif_info.set_text("Friend requests, new players, your daily streak, pregnancy updates, "
                                 "building progress, and your pets all show up here.")
        texts = [("NEW: " if not n.get("read") else "") + f"{n['text']} ({n['when']})" for n in notes]
        self._fill_list(self.notif_list, texts or ["No notifications yet."])
        if hasattr(self, "notif_tab_label"):
            self.notif_tab_label.set_text_with_mnemonic(f"_Notifications ({unread})" if unread else "_Notifications")

    def read_notification_selected(self):
        notes = self.data.get("notifications", [])
        row = self.notif_list.get_selected_row()
        if row is None or not notes:
            return self.say("No notifications yet.")
        n = notes[min(row.get_index(), len(notes) - 1)]
        n["read"] = True
        self.save()
        self.refresh_notifications()
        self.say(n["text"])

    def read_all_notifications(self):
        unread = [n for n in self.data.get("notifications", []) if not n.get("read")]
        if not unread:
            return self.say("You have no unread notifications.")
        for n in unread:
            n["read"] = True
        self.save()
        self.refresh_notifications()
        self.say(f"{len(unread)} unread. " + " ".join(n["text"] for n in reversed(unread)))

    def mark_notifications_read(self):
        for n in self.data.get("notifications", []):
            n["read"] = True
        self.save()
        self.refresh_notifications()
        self.say("All notifications marked as read.")

    def clear_notifications(self):
        self.data["notifications"] = []
        self.save()
        self.refresh_notifications()
        self.say("Notifications cleared.")

    # ---- Daily Streak page --------------------------------------------------
    def check_daily_streak(self, announce=True):
        got = claim_daily_streak(self.data)
        if not got:
            return ""
        if got["count"] > 1:
            msg = (f"Daily streak: day {got['count']} in a row! You got {money(got['reward'])} "
                   f"for joining today.")
        else:
            msg = f"Daily streak started: day 1! You got {money(got['reward'])} for joining today."
        self.notify(msg, "streak_reward")
        self.track("streak")
        if self.snd():
            self.sound.later(700, self.sound.cash)
        self.save()
        if hasattr(self, "streak_title"):
            self.refresh_streak()
        if announce:
            self.say(msg)
        return msg + " "

    def build_streak(self):
        sc_win, box = self._page_box("streak_title", "streak_info")
        self._button_row(box, [
            ("Collect today's reward", "Get $40,000 if you have not been paid today", self.collect_streak_button),
        ])
        self._heading(box, "Days you joined (newest first):")
        self.streak_list = self._list(box, "Days you joined", "Every day you played and got $40,000", 300)
        return sc_win

    def refresh_streak(self):
        s = self.data["streak"]
        self.streak_title.set_text(f"Daily Streak: {s.get('count', 0)} day{'s' if s.get('count', 0) != 1 else ''} in a row")
        claimed = s.get("last_day") == today_str()
        self.streak_info.set_text(
            f"Each day you join Open World on your account you get {money(DAILY_STREAK_REWARD)}. "
            f"Today's reward: {'collected' if claimed else 'ready to collect'}. "
            f"Best streak: {s.get('best', 0)} days. Days joined: {s.get('days', 0)}. "
            f"Total earned from streaks: {money(s.get('total', 0))}. "
            "Come back tomorrow to keep your streak going. If you miss a day the streak starts over, "
            "but you still get the money.")
        self._fill_list(self.streak_list, [nice_date(d) for d in s.get("history", [])] or ["No days yet."])

    def collect_streak_button(self):
        if not self.check_daily_streak():
            self.say(f"You already got today's {money(DAILY_STREAK_REWARD)}. Your streak is "
                     f"{self.data['streak'].get('count', 0)} days. Come back tomorrow for more!")

    # ---- 2.34.0: the Craft Center ------------------------------------------------
    def build_crafts(self):
        sc_win, box = self._page_box("crafts_title", "crafts_info")
        self._heading(box, "Crafts you can learn (each has three classes):")
        self.crafts_list = self._list(box, "Crafts", "Choose a craft, then press Enter or Take the next class", 220,
                                      self.craft_class)
        self.crafts_list.connect("row-selected", self._craft_selected)
        self._button_row(box, [("Take the _next class", "Pay for the next class of the chosen craft and learn it step by step",
                                self.craft_class)])
        self._task_area(box, "crafts", "Craft class or project in progress")
        self._heading(box, "Make something with a craft you learned:")
        self.craft_projects = self._list(box, "Projects you can make", "Choose a project, then press Enter or Make it", 90,
                                         self.craft_make)
        self._button_row(box, [("_Make it", "Buy the materials and make the chosen project step by step", self.craft_make)])
        self._heading(box, "Your craft shelf:")
        self.craft_shelf = self._list(box, "Craft shelf", "Everything you made", 110)
        self._button_row(box, [("Sell everything at the craft _fair", "Sell all your crafts at the craft fair", self.craft_sell)])
        return sc_win

    def _craft_selected(self, _l, _r):
        # Filling the list selects a row too; only react to the player choosing another craft.
        if getattr(self, "_crafts_filling", False):
            return
        self._refresh_craft_projects()
        self._section_sound("class_book")

    def _craft(self):
        row = self.crafts_list.get_selected_row()
        return crafts.CRAFTS[row.get_index() if row is not None else 0]

    def refresh_crafts(self):
        if not hasattr(self, "crafts_title"):
            return
        self.crafts_title.set_text(f"Craft Center  -  {money(self.data['money'])}")
        self.crafts_info.set_text("Take classes with real teachers, make things, and sell them at the craft fair. "
                                  + crafts.summary(self.data))
        self._crafts_filling = True
        try:
            self._fill_list(self.crafts_list, crafts.craft_rows(self.data))
        finally:
            self._crafts_filling = False
        self._refresh_craft_projects()
        self._fill_list(self.craft_shelf, crafts.shelf_rows(self.data))

    def _refresh_craft_projects(self):
        c = self._craft()
        projects = crafts.project_choices(self.data, c["id"])
        self._fill_list(self.craft_projects,
                        [f"{name}: materials ${crafts.MATERIALS[lv]}, sells for ${crafts.SELL_VALUES[lv]}." for lv, name in projects]
                        or [f"Pass the Beginner {c['name']} class to make your first project."])

    def craft_class(self):
        if getattr(self, "task", None) is not None:
            return self.say("Finish what you are doing first, or press Escape to stop it.")
        c = self._craft()
        ok, msg, title, steps = crafts.start_class(self.data, c["id"])
        if not ok:
            return self.say(msg)
        if self.snd():
            self.sound.effect_named("class_bell", 0.5)
            self.sound.scene("page_college", 0.2, loop=True)

        def done(_t, cid=c["id"]):
            text = crafts.finish_class(self.data, cid)
            self.track("craft")
            if self.snd():
                self.sound.later(400, self.sound.fanfare)
            return text
        self.save()
        self.refresh_crafts()
        self._start_task("crafts", daily_life.new_task("crafts", c["id"], title, steps), done, intro=msg)
        return True

    def craft_make(self):
        if getattr(self, "task", None) is not None:
            return self.say("Finish what you are doing first, or press Escape to stop it.")
        c = self._craft()
        projects = crafts.project_choices(self.data, c["id"])
        row = self.craft_projects.get_selected_row()
        if not projects:
            return self.say(f"Take the Beginner {c['name']} class first.")
        lv = projects[row.get_index() if row is not None and row.get_index() < len(projects) else 0][0]
        ok, msg, title, steps = crafts.start_project(self.data, c["id"], lv)
        if not ok:
            return self.say(msg)

        def done(_t, cid=c["id"], lv=lv):
            text = crafts.finish_project(self.data, cid, lv)
            self.track("craft")
            if self.snd():
                self.sound.later(400, lambda: self.sound.effect_named("chime", 0.6))
            return text
        self.save()
        self.refresh_crafts()
        self._start_task("crafts", daily_life.new_task("crafts", c["id"], title, steps), done, intro=msg)
        return True

    def craft_sell(self):
        ok, msg = crafts.sell_all(self.data)
        if ok:
            if self.snd():
                self.sound.effect_named("mall_crowd", 0.4)
                self.sound.later(1200, self.sound.cash)
            self.save()
            self.refresh_all()
        return self.say(msg)

    # ---- 2.33.0: Rooms, Front Door and Visitors -------------------------------
    def build_rooms(self):
        sc_win, box = self._page_box("rooms_title", "rooms_info")
        self._heading(box, "Front door:")
        self.door_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.door_label, False, False, 0)
        self.answer_btn = big_button("_Answer the door (Ctrl+R)", "Open the front door for whoever rang or knocked", self.answer_door)
        drow = Gtk.Box(spacing=8)
        drow.pack_start(self.answer_btn, False, False, 0)
        box.pack_start(drow, False, False, 0)
        self._heading(box, "Rooms in your home (Enter walks there):")
        self.rooms_list = self._list(box, "Rooms", "Every room in your home. Press Enter to walk there", 180,
                                     lambda: self.go_to_room(self.rooms_list.get_selected_row().get_index()))
        self.room_here = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.room_here, False, False, 0)
        self.room_actions = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=8)
        box.pack_start(self.room_actions, False, False, 0)
        self._heading(box, "Invite a friend over:")
        self.visit_friends = self._list(box, "Your friends", "Choose a friend, then press Enter or Invite over", 110, self.invite_friend)
        self._button_row(box, [("_Invite over", "Text the chosen friend to come to your home", self.invite_friend)])
        self._heading(box, "While a friend is over:")
        self.guest_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.guest_label, False, False, 0)
        self._button_row(box, [(a[1], "Do this with the friend who is visiting", lambda a=a: self.guest_do(a[0]))
                               for a in home_visits.GUEST_ACTIVITIES] +
                         [("Say _goodbye", "Walk your friend to the door", self.guest_goodbye)])
        return sc_win

    def refresh_rooms(self):
        if not hasattr(self, "rooms_title"):
            return
        h = self.data["home"]
        home = self._active_home()
        rooms = self._rooms()
        self.rooms_title.set_text(f"Rooms, Front Door and Visitors  -  {home['name']}")
        where = f"You are in the {self._room()['name']}." if h.get("inside") else "You are not inside your home."
        self.rooms_info.set_text(f"{home['name']} has {home_visits.layout_words(home['id'])}. {where}")
        self.door_label.set_text(home_visits.door_status(self.data))
        cur = h.get("room", 0) % len(rooms)
        self._fill_list(self.rooms_list, [r["name"] + (", you are here" if h.get("inside") and i == cur else "")
                                          for i, r in enumerate(rooms)])
        room = self._room()
        acts = home_visits.ROOM_ACTIONS.get(room["kind"], [])
        self.room_here.set_text(f"Things to do in the {room['name']}:" if acts and h.get("inside") else
                                "Walk into a bedroom, bathroom or special room to see what you can do there.")
        want = [a[1] for a in acts] if h.get("inside") else []
        have = [c.get_child().get_label() for c in self.room_actions.get_children()]
        if want != have:
            for c in self.room_actions.get_children():
                self.room_actions.remove(c)
            for a in (acts if h.get("inside") else []):
                self.room_actions.add(big_button(a[1], a[2].split(".")[0], lambda a=a: self.room_do(a[0])))
            self.room_actions.show_all()
        self._fill_list(self.visit_friends, list(self.data.get("friends", [])) or ["No friends yet. Make friends on the Friends tab."])
        g = home_visits.guest(self.data)
        self.guest_label.set_text(f"{g['name']} is visiting you. Choose something to do together." if g else
                                  "Nobody is visiting right now.")

    def room_do(self, action_id):
        ok, msg, sound = home_visits.room_action(self.data, self._room(), action_id)
        if ok:
            if sound and self.snd():
                self.sound.effect_named(sound, 0.7)
            self.save()
            self.refresh_all()
        return self.say(msg)

    def answer_door(self):
        first = (home_visits.at_door(self.data) or [{}])[0]
        ok, msg, sounds, what = home_visits.answer_door(self.data, self._at_home())
        if ok:
            self._play_seq([(n, i * 1200) for i, n in enumerate(sounds)])
            if what == "friend":
                self.track("visit")
            self.notify(msg, None)
            self.save()
            self.refresh_all()
            if first.get("ai"):         # 2.41.0: the robot that brought the food talks too
                self.say(msg)
                return self.bot_say(bots.voice(bots.courier(first["order"]), "work"), msg)
        return self.say(msg)

    def invite_friend(self):
        row = self.visit_friends.get_selected_row()
        friends = self.data.get("friends", [])
        name = friends[row.get_index()] if (row is not None and row.get_index() < len(friends)) else ""
        ok, msg = home_visits.can_invite(self.data, name, self._at_home())
        if not ok:
            return self.say(msg)
        home_visits.ensure(self.data)["coming"] = name
        steps = home_visits.invite_steps(name)
        self.save()
        self.refresh_rooms()
        if self.snd():
            self.sound.effect_named("phone_text", 0.5)
        self.say(steps[0])
        for i, line in enumerate(steps[1:]):
            def tell(line=line, i=i):
                if self.snd():
                    self.sound.effect_named(["phone_text", "phone_text", "car_door_out"][i], 0.5)
                self.notify(line, None)
                self.say(line, urgent=False)
                return False
            GLib.timeout_add(self.FOOD_STEP_MS * (i + 1), tell)
        GLib.timeout_add(self.FOOD_STEP_MS * len(steps), lambda: self._friend_at_door(name, False))
        return True

    def _friend_at_door(self, name, surprise):
        text, sound = home_visits.friend_knocks(self.data, name, surprise)
        if self.snd():
            self.sound.effect_named(sound, 0.8)
        self.notify(text, None)
        self.save()
        self.refresh_all()
        self.say(text)
        return False

    def visit_watch(self):
        """Every minute: now and then a friend drops by when you are at home."""
        try:
            if not self.trip:
                name = home_visits.maybe_surprise(self.data, self._at_home())
                if name:
                    self._friend_at_door(name, True)
        except Exception as e:      # never let the watcher stop the game
            print("Friend visit:", e, file=sys.stderr)
        return True

    def guest_do(self, act_id):
        ok, msg, sound = home_visits.guest_activity(self.data, act_id, self._at_home(), self._rooms())
        if ok:
            if sound and self.snd():
                self.sound.effect_named(sound, 0.6)
            self.save()
            self.refresh_all()
        return self.say(msg)

    def guest_goodbye(self):
        ok, msg = home_visits.say_goodbye(self.data)
        if ok:
            self._play_seq([("door_open", 0), ("car_door_out", 1500), ("door_close", 2600)])
            self.save()
            self.refresh_all()
        return self.say(msg)

    # ---- 2.33.0: Goals, Missions and Story ----------------------------------
    def track(self, event, n=1):
        """Count something you did for daily goals, missions, achievements and the story."""
        self._tell_goals(goals_story.record(self.data, event, n))

    def _tell_goals(self, msgs):
        """Say what was finished or unlocked, one message at a time."""
        if not msgs:
            return
        self.save()

        def tell(i=0):
            text, sound = msgs[i]
            self.notify(text, sound)
            self.say(text, urgent=False)
            if i + 1 < len(msgs):
                GLib.timeout_add(2500, lambda: tell(i + 1))
            if hasattr(self, "goals_title"):
                self.refresh_goals()
                self.refresh_topbar()
            return False
        GLib.timeout_add(1800, tell)

    def build_goals(self):
        sc_win, box = self._page_box("goals_title", "goals_info")
        self._heading(box, "Today's goals (three new ones every day; also on the Daily Goals tab, Ctrl+Shift+G):")
        self.goals_daily = self._list(box, "Today's goals", "Three goals for today and how far along you are", 90)
        self._heading(box, "Missions (one at a time):")
        self.goals_mission_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.goals_mission_label, False, False, 0)
        self.goals_missions = self._list(box, "Missions", "Select a mission and press Enter or Start mission", 150,
                                         self.goals_start_mission)
        self._button_row(box, [("Start mission", "Start the selected mission", self.goals_start_mission)])
        self._heading(box, "Story line: follow a story, or write your own:")
        self.goals_story_label = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.goals_story_label, False, False, 0)
        self.goals_choices_box = Gtk.Box(spacing=8)
        box.pack_start(self.goals_choices_box, False, False, 0)
        self.goals_stories = self._list(box, "Stories", "Built-in stories, then the ones you wrote. Enter follows the selected story", 130,
                                        self.goals_follow)
        self._button_row(box, [
            ("Follow this story", "Start the selected story from chapter 1", self.goals_follow),
            ("Where am I in the story?", "Hear the chapter you are on and its goal", lambda: self.say(goals_story.story_status(self.data))),
            ("Stop the story", "Put the story down", self.goals_stop_story),
        ])
        self._heading(box, "Write your own story:")
        self._button_row(box, [
            ("New story", "Give a new story a name", self.goals_new_story),
            ("Add a chapter", "Add a chapter to the selected story you wrote", self.goals_add_chapter),
            ("Read the story", "Hear every chapter of the selected story you wrote", self.goals_read_story),
            ("Remove last chapter", "Take the last chapter off the selected story you wrote", self.goals_remove_chapter),
            ("Delete story", "Delete the selected story you wrote", self.goals_delete_story),
        ])
        self._heading(box, "Achievement board:")
        self.goals_ach = self._list(box, "Achievement board", "Every achievement, unlocked or locked, with its reward", 220)
        return sc_win

    # ---- 2.37.0: the Bowling Alley ---------------------------------------------------
    BOWL_SOUNDS = {"strike": "bowl_strike", "many": "bowl_hit_many", "few": "bowl_hit_few", "gutter": "bowl_gutter"}
    BOWL_ROLL_MS = 2300          # the ball reaches the pins about here in the sounds

    def build_bowling(self):
        sc_win, box = self._page_box("bowl_title", "bowl_info")
        self._heading(box, "Bowling lanes:")
        self.bowl_rival_combo, _ = self._combo(box, "Bowl a_gainst:", ["By myself"] + [n for n, _s in bowling.rivals(self.data)],
                                               "Bowl by yourself, or against a friend or one of the regulars")
        self._button_row(box, [
            ("Bowl a game (N)", f"Pay ${bowling.LANE_FEE} for a lane and start ten frames", self.bowl_start),
            ("Quit game", "Stop bowling this game", self.bowl_quit),
            ("Hear the score (R)", "Hear the frame, the pins standing and the score", lambda: self.say(bowling.game_status(self.data)))])
        self.bowl_status = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.bowl_status.get_style_context().add_class("hud")
        name_widget(self.bowl_status, "Your lane", "The frame, the pins standing and the score")
        box.pack_start(self.bowl_status, False, False, 0)
        self._heading(box, "Where to aim (keys 1 to 6):")
        self._button_row(box, [(f"{i + 1}: {words}", "Aim here", lambda i=i: self.bowl_aim(i))
                               for i, (words, _x) in enumerate(bowling.AIMS)])
        self._heading(box, "Roll the ball:")
        self._button_row(box, [("Soft roll (S)", "Roll gently: it goes where you aim, but hits softly", lambda: self.bowl_roll(0)),
                               ("Medium roll (M)", "A normal roll", lambda: self.bowl_roll(1)),
                               ("Hard roll (H)", "Throw hard: more pins fly, but it wanders more", lambda: self.bowl_roll(2))])
        self.bowl_sheet = self._list(box, "Score sheet", "Every frame you bowled and your total", 150)
        self._heading(box, "Pro shop:")
        self._button_row(box, [
            (f"Buy bowling shoes (${bowling.OWN_SHOES_PRICE})", "Your own shoes: no more rental fee", lambda: self.bowl_shop("shoes")),
            (f"Buy your own ball (${bowling.OWN_BALL_PRICE})", "A ball drilled for your hand goes where you aim more often",
             lambda: self.bowl_shop("ball"))])
        self._heading(box, "Pinball machine (Left and Right arrows flip, Down arrow flips both):")
        self._button_row(box, [(f"Play pinball (${bowling.PINBALL_PRICE})", "Three balls. Flip the flipper the ball comes to", self.pinball_start),
                               ("Left flipper", "Flip the left flipper", lambda: self.pinball_flip(0)),
                               ("Right flipper", "Flip the right flipper", lambda: self.pinball_flip(1)),
                               ("Both flippers", "Flip both flippers", lambda: self.pinball_flip(2))])
        self._heading(box, "Laser tag arena (Left arrow, Up arrow and Right arrow fire):")
        self._button_row(box, [(f"Play laser tag (${bowling.LASER_PRICE})", "Ten rounds in the dark. Listen and fire that way", self.laser_start),
                               ("Fire left", "Fire your blaster to the left", lambda: self.laser_fire(0)),
                               ("Fire ahead", "Fire straight ahead", lambda: self.laser_fire(1)),
                               ("Fire right", "Fire to the right", lambda: self.laser_fire(2))])
        self._heading(box, "Karaoke night:")
        self.karaoke_combo, _ = self._combo(box, "S_ong:", [f"{n} ({k})" for n, k in bowling.SONGS], "Choose a song to sing")
        self._button_row(box, [(f"Sing karaoke (${bowling.KARAOKE_PRICE})", "Take the stage and sing the song step by step",
                                self.karaoke_start)])
        self._task_area(box, "bowling", "Karaoke in progress")
        self._heading(box, "Snack bar:")
        self.snack_list = self._list(box, "Snack bar", "Choose a snack, then press Enter or Buy", 150, self.snack_buy)
        self._button_row(box, [("Buy", "Buy the chosen snack", self.snack_buy)])
        self.connect("key-press-event", self._bowl_key)
        return sc_win

    def refresh_bowling(self):
        if not hasattr(self, "bowl_title"):
            return
        b = bowling.ensure(self.data)
        self.bowl_title.set_text(f"Bowling Alley  -  {money(self.data['money'])}")
        self.bowl_info.set_text("Twelve lanes, a pinball machine, a laser tag arena, karaoke on the little stage and a snack bar. "
                                + bowling.summary(self.data)
                                + f" Pinball high score: {b['pinball_best']:,}. Laser tag best: {b['laser_best']} tags.")
        self.bowl_status.set_text(bowling.game_status(self.data) + f" Aiming at {getattr(self, '_bowl_aim', bowling.POCKET) + 1}.")
        self._fill_list(self.bowl_sheet, bowling.score_rows(self.data) or ["No game yet."])
        self._fill_list(self.snack_list, bowling.snack_rows())
        names = ["By myself"] + [n for n, _s in bowling.rivals(self.data)]
        model = self.bowl_rival_combo.get_model()
        if model is not None and len(model) != len(names):
            act = max(0, self.bowl_rival_combo.get_active())
            self.bowl_rival_combo.remove_all()
            for n in names:
                self.bowl_rival_combo.append_text(n)
            self.bowl_rival_combo.set_active(min(act, len(names) - 1))

    def _on_bowling_tab(self):
        return self.notebook.get_current_page() == self.notebook.page_num(self.pages["bowling"])

    def _bowl_key(self, _w, ev):
        if not self._on_bowling_tab() or ev.state & (Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.CONTROL_MASK):
            return False
        if self._task_owns_keys() or isinstance(self.get_focus(), Gtk.Entry):
            return False
        k = Gdk.keyval_to_lower(ev.keyval)
        b = bowling.ensure(self.data)
        if b["pinball"] and k in (Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Down):
            self.pinball_flip({Gdk.KEY_Left: 0, Gdk.KEY_Right: 1, Gdk.KEY_Down: 2}[k])
            return True
        if b["laser"] and k in (Gdk.KEY_Left, Gdk.KEY_Up, Gdk.KEY_Right):
            self.laser_fire({Gdk.KEY_Left: 0, Gdk.KEY_Up: 1, Gdk.KEY_Right: 2}[k])
            return True
        digits = {getattr(Gdk, f"KEY_{n}"): n - 1 for n in range(1, 7)}
        digits.update({getattr(Gdk, f"KEY_KP_{n}"): n - 1 for n in range(1, 7)})
        if b["game"] and k in digits:
            self.bowl_aim(digits[k])
            return True
        if b["game"] and k in (Gdk.KEY_s, Gdk.KEY_m, Gdk.KEY_h):
            self.bowl_roll({Gdk.KEY_s: 0, Gdk.KEY_m: 1, Gdk.KEY_h: 2}[k])
            return True
        if k == Gdk.KEY_n and not b["game"]:
            self.bowl_start()
            return True
        if k == Gdk.KEY_r and b["game"]:
            self.say(bowling.game_status(self.data))
            return True
        return False

    def bowl_start(self):
        i = self.bowl_rival_combo.get_active()
        rivals = bowling.rivals(self.data)
        rival = rivals[i - 1] if 0 < i <= len(rivals) else None
        ok, msg = bowling.start_game(self.data, rival)
        if ok:
            self._bowl_aim = bowling.POCKET
            self._bowl_busy = False
            if self.snd():
                self.sound.effect_named("register_beep", 0.5)
            self.save()
            self.refresh_bowling()
            self.refresh_topbar()
        return self.say(msg)

    def bowl_quit(self):
        ok, msg = bowling.quit_game(self.data)
        if ok:
            self.save()
            self.refresh_bowling()
        return self.say(msg)

    def bowl_aim(self, i):
        self._bowl_aim = i
        if self.snd():
            self.sound.effect_named("menu_click", 0.4, pan=max(-1.0, min(1.0, bowling.AIMS[i][1] / 1.5)))
        self.refresh_bowling()
        return self.say(f"Aim {i + 1}: {bowling.AIMS[i][0]}.")

    def bowl_roll(self, power):
        if getattr(self, "_bowl_busy", False):
            return self.say("The ball is still rolling.")
        if not bowling.ensure(self.data)["game"]:
            return self.say("Start a game first: press Bowl a game.")
        aim = getattr(self, "_bowl_aim", bowling.POCKET)
        ok, msg, info = bowling.roll(self.data, aim, power)
        if not ok:
            return self.say(msg)
        self._bowl_busy = True
        self.save()
        if self.snd():
            self.sound.effect_named(self.BOWL_SOUNDS[info["sound"]], 0.8,
                                    pan=max(-1.0, min(1.0, bowling.AIMS[aim][1] / 2)))
            if info["cheer"]:
                self.sound.later(self.BOWL_ROLL_MS + 700, lambda: self.sound.effect_named("bowl_cheer", 0.5))
        self.say(f"You roll the ball {bowling.POWERS[power][0].lower()}ly toward {bowling.AIMS[aim][0].lower()}.", urgent=False)

        def land():
            self._bowl_busy = False
            if info.get("over"):
                self.track("bowl")
            st = bowling.ensure(self.data)["game"]
            if st:
                self._bowl_aim = bowling.best_aim(st["standing"], len(st["standing"]) == 10)
            self.refresh_bowling()
            self.refresh_topbar()
            self.say(msg)
        self._later(self.BOWL_ROLL_MS if self.snd() else 50, land)
        return True

    def bowl_shop(self, what):
        ok, msg = bowling.buy_pro_shop(self.data, what)
        if ok:
            if self.snd():
                self.sound.effect_named("shopping_bag", 0.6)
            self.save()
            self.refresh_bowling()
            self.refresh_topbar()
        return self.say(msg)

    def _bowl_scene(self):
        if self.snd() and self._on_bowling_tab():
            self.sound.scene("page_bowling", 0.24, loop=True)

    def pinball_start(self):
        if bowling.ensure(self.data)["laser"]:
            return self.say("Finish your laser tag game first.")
        ok, msg = bowling.start_pinball(self.data)
        if ok:
            if self.snd():
                self.sound.effect_named("arcade_coin", 0.6)
                self.sound.scene("pinball_play", 0.3, loop=True)
            self.save()
            self.refresh_bowling()
        return self.say(msg)

    def pinball_flip(self, choice):
        ok, msg, info = bowling.flip(self.data, choice)
        if not ok:
            return self.say(msg)
        if self.snd():
            self.sound.effect_named("arcade_hit" if info.get("hit") else "arcade_miss", 0.6, pan=(-0.6, 0.6, 0.0)[choice])
            if info.get("replay"):
                self.sound.later(500, lambda: self.sound.effect_named("pinball_freegame", 0.8))
        if info.get("over"):
            self._bowl_scene()
        self.save()
        self.refresh_bowling()
        return self.say(msg)

    def laser_start(self):
        if bowling.ensure(self.data)["pinball"]:
            return self.say("Finish your pinball game first.")
        ok, msg = bowling.start_laser(self.data)
        if ok:
            self.save()
            self.refresh_bowling()
            self._laser_cue()
        return self.say(msg)

    def _laser_cue(self):
        lz = bowling.ensure(self.data)["laser"]
        if lz and self.snd():
            pan = (-0.9, 0.0, 0.9)[lz["spot"]]
            self.sound.later(400, lambda: self.sound.effect_named("footstep_3", 0.7, pan=pan))
            self.sound.later(800, lambda: self.sound.effect_named("footstep_4", 0.7, pan=pan))

    def laser_fire(self, choice):
        ok, msg, info = bowling.fire(self.data, choice)
        if not ok:
            return self.say(msg)
        if self.snd():
            pan = (-0.8, 0.0, 0.8)[choice]
            self.sound.effect_named("laser_blast", 0.7, pan=pan)
            if info.get("tag"):
                self.sound.later(350, lambda: self.sound.effect_named("arcade_hit", 0.6, pan=pan))
            if info.get("hit"):
                self.sound.later(450, lambda: self.sound.effect_named("laser_blast_2", 0.7))
            if info.get("won"):
                self.sound.later(900, self.sound.fanfare)
        self.save()
        self.refresh_bowling()
        self.say(msg)
        self._laser_cue()
        return True

    def karaoke_start(self):
        if getattr(self, "task", None) is not None:
            return self.say("Finish what you are doing first, or press Escape to stop it.")
        idx = max(0, self.karaoke_combo.get_active())
        ok, msg, title, steps = bowling.start_karaoke(self.data, idx)
        if not ok:
            return self.say(msg)
        if self.snd():
            self.sound.effect_named("bar_crowd", 0.4)

        def done(_t, idx=idx):
            text = bowling.finish_karaoke(self.data, idx)
            self.refresh_bowling()
            return text
        self.save()
        self.refresh_bowling()
        self._start_task("bowling", daily_life.new_task("bowling", "karaoke", title, steps), done, intro=msg)
        return True

    def snack_buy(self):
        row = self.snack_list.get_selected_row()
        if row is None:
            return self.say("Choose something from the snack bar first.")
        ok, msg, sound = bowling.buy_snack(self.data, row.get_index(), self._daily())
        if ok:
            if self.snd() and sound:
                self.sound.effect_named(sound, 0.6)
            self.save()
            self.refresh_bowling()
            self.refresh_topbar()
        return self.say(msg)

    # ---- 2.36.0: Daily Goals, Daily Missions and Daily Achievements tabs ---------
    def build_daily_goals(self):
        sc_win, box = self._page_box("dgoals_title", "dgoals_info")
        self._heading(box, "Today's goals:")
        self.dgoals_list = self._list(box, "Today's goals", "Three goals for today and how far along you are", 90)
        self._button_row(box, [("Hear today's goals", "Read every goal for today out loud",
                                lambda: self.say(" ".join(t for t, _d in goals_story.daily_rows(self.data))))])
        self._heading(box, "The last 7 days:")
        self.dgoals_hist = self._list(box, "The last 7 days", "Goals, daily missions and daily achievements done each day", 150)
        return sc_win

    def build_must_do(self):
        """2.38.0: Must Do Today, the everyday things you must do each day."""
        sc_win, box = self._page_box("must_title", "must_info")
        self._heading(box, "Things you must do today (the same list every day):")
        self.must_list = self._list(box, "Must Do Today", "Everyday things you must do today and which are done", 150)
        self._button_row(box, [("Hear what is left", "Say what you still have to do today",
                                lambda: self.say(goals_story.must_left_words(self.data))),
                               ("Hear the whole list", "Read every thing on today's Must Do list out loud",
                                lambda: self.say(" ".join(goals_story.must_rows(self.data))))])
        return sc_win

    def build_daily_missions(self):
        sc_win, box = self._page_box("dmissions_title", "dmissions_info")
        self._heading(box, "Today's missions (all three run at once):")
        self.dmissions_list = self._list(box, "Today's missions", "Three missions for today and how far along you are", 120)
        self._button_row(box, [("Hear today's missions", "Read every mission for today out loud",
                                lambda: self.say(" ".join(goals_story.daily_mission_rows(self.data))))])
        return sc_win

    def build_daily_ach(self):
        sc_win, box = self._page_box("dach_title", "dach_info")
        self._heading(box, "Today's achievements:")
        self.dach_list = self._list(box, "Today's achievements", "Four achievements to earn today", 120)
        self._button_row(box, [("Hear today's achievements", "Read every achievement for today out loud",
                                lambda: self.say(" ".join(goals_story.daily_ach_rows(self.data))))])
        return sc_win

    def refresh_daily_tabs(self):
        if not hasattr(self, "dach_title"):
            return
        cash = money(self.data["money"])
        self.dgoals_title.set_text(f"Daily Goals  -  {cash}")
        self.dgoals_info.set_text(goals_story.daily_goals_info(self.data))
        self._fill_list(self.dgoals_list, [t for t, _d in goals_story.daily_rows(self.data)])
        self._fill_list(self.dgoals_hist, goals_story.history_rows(self.data))
        if hasattr(self, "must_title"):
            self.must_title.set_text(f"Must Do Today  -  {cash}")
            self.must_info.set_text(goals_story.must_info(self.data))
            self._fill_list(self.must_list, goals_story.must_rows(self.data))
        self.dmissions_title.set_text(f"Daily Missions  -  {cash}")
        self.dmissions_info.set_text(goals_story.daily_missions_info(self.data))
        self._fill_list(self.dmissions_list, goals_story.daily_mission_rows(self.data))
        self.dach_title.set_text(f"Daily Achievements  -  {cash}")
        self.dach_info.set_text(goals_story.daily_ach_info(self.data))
        self._fill_list(self.dach_list, goals_story.daily_ach_rows(self.data))

    def refresh_goals(self):
        self.refresh_daily_tabs()
        if not hasattr(self, "goals_title"):
            return
        goals_story.check_achievements(self.data)
        g = goals_story.ensure(self.data)
        self.goals_title.set_text(f"Goals, Missions and Story  -  {money(self.data['money'])}")
        self.goals_info.set_text(goals_story.summary(self.data))
        self._fill_list(self.goals_daily, [t for t, _d in goals_story.daily_rows(self.data)])
        self.goals_mission_label.set_text(goals_story.mission_status(self.data))
        self._fill_list(self.goals_missions, goals_story.mission_rows(self.data))
        self.goals_story_label.set_text(goals_story.story_status(self.data))
        self._story_rows = goals_story.story_list(self.data)
        self._fill_list(self.goals_stories, [t for _k, _i, t in self._story_rows])
        self._fill_list(self.goals_ach, goals_story.achievement_rows(self.data))
        choices = goals_story.story_choices(self.data)
        if [b.get_label() for b in self.goals_choices_box.get_children()] != choices:
            for c in self.goals_choices_box.get_children():
                self.goals_choices_box.remove(c)
            for i, words in enumerate(choices):
                self.goals_choices_box.pack_start(
                    big_button(words, "Choose what happens next in the story", lambda i=i: self.goals_choose(i)), False, False, 0)
            self.goals_choices_box.show_all()
        _ = g

    def _goals_done(self, ok, msg, sound="page_turn"):
        if ok:
            self.save()
            if self.snd() and sound:
                self.sound.effect_named(sound, 0.6)
        self.refresh_goals()
        return self.say(msg)

    def goals_start_mission(self):
        row = self.goals_missions.get_selected_row()
        if row is None:
            return self.say("Choose a mission first.")
        ok, msg = goals_story.start_mission(self.data, row.get_index())
        return self._goals_done(ok, msg, "notification")

    def _selected_story(self):
        row = self.goals_stories.get_selected_row()
        rows = getattr(self, "_story_rows", [])
        if row is None or row.get_index() >= len(rows):
            return None
        return rows[row.get_index()]

    def _selected_own_story(self):
        s = self._selected_story()
        if s is None or s[0] != "own":
            self.say("Select one of your own stories in the Stories list first. Your stories are after the built-in ones.")
            return None
        return s[1]

    def goals_follow(self):
        s = self._selected_story()
        if s is None:
            return self.say("Choose a story first.")
        ok, msg = goals_story.start_story(self.data, s[0], s[1])
        return self._goals_done(ok, msg)

    def goals_choose(self, i):
        ok, msg = goals_story.choose(self.data, i)
        return self._goals_done(ok, msg)

    def goals_stop_story(self):
        ok, msg = goals_story.stop_story(self.data)
        return self._goals_done(ok, msg, None)

    def goals_new_story(self):
        name = self._ask_text("New story", "What is the name of your story?")
        if name is None:
            return False
        ok, msg, s = goals_story.new_story(self.data, name)
        self._goals_done(ok, msg, "class_writing")
        if ok:
            idx = next(n for n, r in enumerate(self._story_rows) if r[1] == s["id"])
            self.goals_stories.select_row(self.goals_stories.get_row_at_index(idx))
            self.goals_add_chapter()
        return ok

    def goals_add_chapter(self):
        sid = self._selected_own_story()
        if sid is None:
            return False
        dlg = Gtk.Dialog(title="Add a chapter", transient_for=self, modal=True)
        dlg.add_button("_Cancel", Gtk.ResponseType.CANCEL)
        dlg.add_button("_Add chapter", Gtk.ResponseType.OK)
        area = dlg.get_content_area()
        area.set_spacing(8)
        area.set_border_width(12)

        def field(label, widget):
            lab = Gtk.Label.new_with_mnemonic(label)
            lab.set_xalign(0)
            lab.set_mnemonic_widget(widget)
            name_widget(widget, label.replace("_", ""))
            area.pack_start(lab, False, False, 0)
            area.pack_start(widget, False, False, 0)
        title = Gtk.Entry(activates_default=False)
        field("Chapter _title:", title)
        text = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD, accepts_tab=False)
        text.set_size_request(420, 120)
        field("_What happens in this chapter:", text)
        goal = Gtk.ComboBoxText()
        for e in goals_story.STORY_GOAL_EVENTS:
            goal.append_text(goals_story.EVENT_BY_ID[e][1])
        goal.set_active(0)
        field("_Goal to finish the chapter:", goal)
        count = Gtk.SpinButton.new_with_range(1, 20, 1)
        field("_How many times:", count)
        dlg.show_all()
        title.grab_focus()
        self.say("Add a chapter. Type the chapter title, then Tab to what happens, the goal and how many times.")
        ok = dlg.run() == Gtk.ResponseType.OK
        buf = text.get_buffer()
        vals = (title.get_text(), buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False),
                goals_story.STORY_GOAL_EVENTS[max(0, goal.get_active())], count.get_value_as_int())
        dlg.destroy()
        if not ok:
            return False
        ok, msg = goals_story.add_chapter(self.data, sid, *vals)
        return self._goals_done(ok, msg, "class_writing")

    def goals_read_story(self):
        sid = self._selected_own_story()
        if sid is None:
            return False
        return self.say(goals_story.own_story_text(self.data, sid))

    def goals_remove_chapter(self):
        sid = self._selected_own_story()
        if sid is None:
            return False
        ok, msg = goals_story.remove_last_chapter(self.data, sid)
        return self._goals_done(ok, msg, None)

    def goals_delete_story(self):
        sid = self._selected_own_story()
        if sid is None:
            return False
        name = next(s["name"] for s in self.data["goals"]["my_stories"] if s["id"] == sid)
        if self._ask_text("Delete story", f"Type yes to delete your story {name} for good.") != "yes":
            return self.say("Nothing deleted.")
        ok, msg = goals_story.delete_story(self.data, sid)
        return self._goals_done(ok, msg, None)

    # ---- Friends: requests and everyone who joined --------------------------
    def check_new_players(self):
        roster = self._roster()
        seen = set(self.data.get("seen_players", []))
        names = [p["name"] for p in roster]
        if not self.data.get("seen_init"):
            self.data["seen_players"] = names
            self.data["seen_init"] = True
            return
        fr = self.data["friend_requests"]
        for p in roster:
            if p["name"] in seen:
                continue
            self.data["seen_players"].append(p["name"])
            self.notify(f"{p['name']} joined Open World in {p['city']}!", "notification")
            if self.is_server_player(p["name"]):
                continue        # 2.30.0: a real player on your server sends their own friend requests
            if p["name"] not in self.data["friends"] and p["name"] not in fr["received"]:
                fr["received"].append(p["name"])
                self.notify(f"{p['name']} sent you a friend request. Accept it on the Friends tab (Alt+F).",
                            "friend_request")

    def finish_pending_requests(self):
        """Requests you sent before closing the game were answered while you were away."""
        for name in list(self.data["friend_requests"].get("sent", [])):
            if not self.is_server_player(name):     # 2.30.0: real players answer for themselves
                self.accept_sent_request(name, quiet=True)

    def send_friend_request(self):
        p = self._selected_player()
        if not p:
            return self.say("Select a player first.")
        fr = self.data["friend_requests"]
        name = p["name"]
        if name in self.data["friends"]:
            return self.say(f"You and {name} are already friends!")
        if name in fr["received"]:
            return self.accept_friend_request()
        if name in fr["sent"]:
            return self.say(f"You already sent {name} a friend request. Waiting for an answer.")
        fr["sent"].append(name)
        self.notify(f"You sent a friend request to {name}.", "friend_request")
        self.save()
        self.refresh_friends()
        self.say(f"Friend request sent to {name}. You will get a notification when they answer.")
        if self.is_server_player(name):
            return self.server_friend(name, "request")
        GLib.timeout_add(4000 + random.randint(0, 3000), lambda: self.accept_sent_request(name) and False)

    def accept_sent_request(self, name, quiet=False):
        fr = self.data["friend_requests"]
        if name not in fr["sent"]:
            return False
        fr["sent"].remove(name)
        if name not in self.data["friends"]:
            self.data["friends"].append(name)
            self.track("friend")
        self.notify(f"{name} accepted your friend request! You are now friends.", None if quiet else "friend_accept")
        self.save()
        self.refresh_friends()
        if not quiet:
            self.say(f"{name} accepted your friend request!", urgent=False)
        return False

    def accept_friend_request(self):
        p = self._selected_player()
        fr = self.data["friend_requests"]
        if p is None or p["name"] not in fr["received"]:
            if fr["received"]:
                return self.say("Friend requests waiting for you: " + ", ".join(fr["received"]) +
                                ". Select one of them in the list, then press Accept.")
            return self.say("Nobody has sent you a friend request right now.")
        fr["received"].remove(p["name"])
        if p["name"] not in self.data["friends"]:
            self.data["friends"].append(p["name"])
            self.track("friend")
        if self.is_server_player(p["name"]):
            self.server_friend(p["name"], "accept")
        if self.snd():
            self.sound.effect_named("friend_accept", 0.7)
        add_notification(self.data, f"You accepted {p['name']}'s friend request.")
        self.save()
        self.refresh_friends()
        self.refresh_notifications()
        self.say(f"You and {p['name']} are now Open World friends!")

    def decline_friend_request(self):
        p = self._selected_player()
        fr = self.data["friend_requests"]
        if p is None or p["name"] not in fr["received"]:
            return self.say("Select a player who sent you a friend request first.")
        fr["received"].remove(p["name"])
        if self.is_server_player(p["name"]):
            self.server_friend(p["name"], "decline")
        self.save()
        self.refresh_friends()
        self.say(f"You declined {p['name']}'s friend request.")

    # ---- Pregnancy page -----------------------------------------------------
    def build_pregnancy(self):
        sc_win, box = self._page_box("preg_title", "preg_info")
        self.babies_combo, _ = self._combo(box, "How many babies:", [b[1] for b in BABY_COUNTS],
                                           "One baby, twins, triplets or quadruplets")
        self.preg_start_row = self._button_row(box, [
            ("Start a family: traditional 9 months", "40 weeks in real days, like real life",
             lambda: self.start_pregnancy("months")),
            ("Start a family: quick 9 days", "Each day is one month, so each trimester lasts 3 days",
             lambda: self.start_pregnancy("days")),
        ])
        self._heading(box, "Pregnancy tracker:")
        self.preg_tracker = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.preg_tracker, False, False, 0)
        self.preg_actions = self._button_row(box, [
            ("Go to next doctor appointment", "Attend the next appointment that is due", self.attend_appointment),
            ("Satisfy today's craving", f"Buy the food you are craving for {money(CRAVING_PRICE)}", self.satisfy_craving),
            ("Feel the baby kick", "Count the baby's kicks (from week 18)", self.feel_kick),
            ("Talk about baby names", "Discuss baby names with your spouse", self.talk_baby_names),
            ("Suggest a baby name", "Type a name you like and hear what your spouse thinks", self.suggest_baby_name),
            ("Pregnancy tip", "Hear a healthy pregnancy tip", self.pregnancy_tip),
            ("Have the baby", "Go to the hospital when the due date comes", self.have_baby),
        ])
        self._heading(box, "Doctor appointments:")
        self.preg_appt_list = self._list(box, "Doctor appointments", "Done, due now, or upcoming", 200)
        self._heading(box, "Baby names you both like:")
        self.preg_names_list = self._list(box, "Baby name shortlist", "Names you and your spouse talked about", 110)
        self._heading(box, "Get ready for baby (nursery and hospital bag):")
        self.preg_nursery_list = self._list(box, "Nursery shopping", "Press Enter to buy the selected item",
                                            150, self.buy_nursery_selected)
        self._button_row(box, [("Buy selected baby item", "Buy the selected nursery item", self.buy_nursery_selected)])
        self._heading(box, "Your children:")
        self.preg_kids = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.preg_kids, False, False, 0)
        return sc_win

    def refresh_pregnancy(self):
        p = self.data["pregnancy"]
        spouse = self.data.get("spouse")
        kids = self.data.get("children", [])
        self.preg_kids.set_text("; ".join(f"{k['name']}, a baby {k['sex']}, born {nice_date(k['born'])}"
                                          for k in kids) or "No children yet.")
        self.preg_start_row.set_visible(not p.get("active"))
        self.preg_actions.set_visible(bool(p.get("active")))
        for lst in (self.preg_appt_list, self.preg_names_list, self.preg_nursery_list):
            lst.get_parent().get_parent().set_visible(bool(p.get("active")))
        if not p.get("active"):
            self.preg_title.set_text("Pregnancy: not expecting right now")
            if spouse:
                self.preg_info.set_text(
                    f"You are married to {spouse}. When you both are ready to start a family, choose how long "
                    "the pregnancy lasts: the traditional 9 months (40 weeks in real days), or quick 9 days "
                    "where each day is one month and each trimester lasts 3 days.")
            else:
                self.preg_info.set_text("You need to be married to start a family. Buy a Marriage License in the "
                                        "Store (Alt+E) and marry a friend on the Friends tab (Alt+F).")
            self.preg_tracker.set_text("")
            return
        prog = pregnancy_progress(p)
        craving = todays_craving(p)
        mode = PREGNANCY_MODES[p["mode"]]["name"]
        sexes = p.get("sexes") or [p["sex"]]
        sex = ((f" It's a {p['sex']}!" if len(sexes) == 1 else " They are: " + ", ".join(sexes) + "!")
               if p.get("sex_known") else "")
        self.preg_title.set_text(f"Pregnancy: week {prog['week']} of 40, month {prog['month']}, "
                                 f"trimester {prog['trimester']}")
        self.preg_info.set_text(f"You and {p['partner']} are expecting {babies_word(p.get('babies', 1))}!{sex} Length: {mode}.")
        left = "The baby is ready to be born! Press Have the baby." if prog["ready"] else \
            f"{prog['days_left']} day{'s' if prog['days_left'] != 1 else ''} until the due date"
        self.preg_tracker.set_text(
            f"{prog['percent']} percent of the way. {left} (due {nice_date(prog['due'])}). "
            f"The baby is about the size of {baby_size(prog['week'])}. "
            f"{TRIMESTER_SYMPTOMS[prog['trimester']]} "
            f"Today's craving: {craving}{' (satisfied)' if p.get('craving_fed') else ''}. "
            f"Cravings satisfied: {p.get('cravings_satisfied', 0)}. Kicks counted: {p.get('kicks', 0)}.")
        labels = {"done": "Done", "due": "DUE NOW", "upcoming": "Upcoming"}
        self._fill_list(self.preg_appt_list, [f"Week {a['week']}: {a['name']} - {labels[st]}"
                                              + (f" ({money(a['cost'])} copay)" if st != "done" else "")
                                              for a, st in appointment_status(p, prog)])
        self._fill_list(self.preg_names_list, p.get("names") or ["No names yet. Press Talk about baby names."])
        self._fill_list(self.preg_nursery_list, [
            f"{it['name']} - " + ("Ready" if it["id"] in p.get("nursery", []) else
                                  ("free" if not it["price"] else money(it["price"])))
            for it in NURSERY_ITEMS])

    def check_pregnancy_updates(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return
        prog = pregnancy_progress(p)
        note = p.setdefault("notified", [])
        key = f"tri{prog['trimester']}"
        if key not in note:
            note.append(key)
            if prog["trimester"] > 1:
                self.notify(f"You are now in trimester {prog['trimester']}! "
                            f"{TRIMESTER_SYMPTOMS[prog['trimester']]}")
        for a, st in appointment_status(p, prog):
            if st == "due" and ("appt_" + a["id"]) not in note:
                note.append("appt_" + a["id"])
                self.notify(f"Doctor appointment due: {a['name']}. Go to the Pregnancy tab (Alt+Y).")
        if prog["ready"] and "ready" not in note:
            note.append("ready")
            self.notify("It's time! The baby is ready to be born. Go to the Pregnancy tab (Alt+Y).")

    def start_pregnancy(self, mode):
        spouse = self.data.get("spouse")
        if not spouse:
            return self.say("You need to be married first. Marry a friend on the Friends tab (Alt+F).")
        p = new_pregnancy()
        n = BABY_COUNTS[max(0, self.babies_combo.get_active())][0] if hasattr(self, "babies_combo") else 1
        sexes = [random.choice(["girl", "boy"]) for _ in range(n)]
        p.update({"active": True, "mode": mode, "start": today_str(), "partner": spouse,
                  "sex": sexes[0], "babies": n, "sexes": sexes})
        self.data["pregnancy"] = p
        if self.snd():
            self.sound.effect_named("baby_heartbeat", 0.8)
            self.sound.later(2300, self.sound.fanfare)
        prog = pregnancy_progress(p)
        self.notify(f"Positive pregnancy test! You and {spouse} are expecting. Due {nice_date(prog['due'])}.", None)
        self.check_pregnancy_updates()
        self.save()
        self.refresh_pregnancy()
        self.say(f"The test is positive! You and {spouse} are having {babies_word(n)}"
                 + (f": the ultrasound shows {n} heartbeats! " if n > 1 else ". ") +
                 f"{PREGNANCY_MODES[mode]['name']}. The due date is {nice_date(prog['due'])}. "
                 "Your first doctor appointment is at week 8.")

    def attend_appointment(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        prog = pregnancy_progress(p)
        due = [a for a, st in appointment_status(p, prog) if st == "due"]
        if not due:
            nxt = next((a for a, st in appointment_status(p, prog) if st == "upcoming"), None)
            return self.say(f"No appointment is due right now. Next: {nxt['name']} at week {nxt['week']}."
                            if nxt else "All your doctor appointments are done.")
        a = due[0]
        if not self._pay(a["cost"], f"The {a['name']} copay"):
            return
        p["done_appts"].append(a["id"])
        extra = ""
        if a["hear"] and self.snd():
            self.sound.effect_named("baby_heartbeat", 0.85)
        if a["hear"]:
            extra += f" You hear the baby's heartbeat, strong and fast at about {random.randint(135, 160)} beats a minute."
        if a["id"] == "anatomy":
            p["sex_known"] = True
            extra += f" The ultrasound tech smiles: it's a {p['sex']}!"
        if a["id"] == "glucose":
            extra += " You drink the sweet orange drink and wait an hour. The results are normal."
        if a["id"] == "nipt":
            extra += " The blood test comes back low risk."
        self.notify(f"Appointment done: {a['name']}.", None)
        self.save()
        self.refresh_pregnancy()
        self.say(f"The doctor sees you for: {a['name']}. You paid {money(a['cost'])}. "
                 f"Mom and baby look healthy.{extra}")

    def satisfy_craving(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        craving = todays_craving(p)
        if p.get("craving_fed"):
            return self.say(f"You already had your {craving} today. A new craving comes tomorrow.")
        if not self._pay(CRAVING_PRICE, craving.capitalize()):
            return
        p["craving_fed"] = True
        p["cravings_satisfied"] = p.get("cravings_satisfied", 0) + 1
        if self.snd():
            self.sound.eat_meal()
        self.save()
        self.refresh_pregnancy()
        self.say(f"{p['partner']} ran out and got {craving}. It hits the spot! You paid {money(CRAVING_PRICE)}.")

    def feel_kick(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        week = pregnancy_progress(p)["week"]
        if week < 18:
            return self.say(f"It's week {week}. Most people feel the first flutters around week 18 to 20.")
        p["kicks"] = p.get("kicks", 0) + 1
        if self.snd():
            self.sound.tone(85, 110, -0.2, 0.35)
            self.sound.later(260, lambda: self.sound.tone(70, 90, 0.2, 0.3))
        self.save()
        self.refresh_pregnancy()
        self.say(random.choice(["A big kick!", "A little flutter.", "The baby rolls over.", "Hiccups! Tap tap tap.",
                                "A kick right under the ribs!"]) +
                 f" {p['partner']} puts a hand on the bump and feels it too. Kicks counted: {p['kicks']}.")

    def _name_ideas(self):
        p = self.data["pregnancy"]
        if p.get("sex_known"):
            return BABY_NAME_IDEAS[p["sex"]]
        return BABY_NAME_IDEAS["girl"] + BABY_NAME_IDEAS["boy"]

    def talk_baby_names(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        ideas = [n for n in self._name_ideas() if n not in p["names"]] or self._name_ideas()
        name = random.choice(ideas)
        p["talks"] = p.get("talks", 0) + 1
        if name not in p["names"]:
            p["names"].append(name)
        fav = f" Your shortlist so far: {', '.join(p['names'])}." if len(p["names"]) > 1 else ""
        if self.snd():
            self.sound.couch_sit()
        self.save()
        self.refresh_pregnancy()
        self.say(f"You sit on the couch with {p['partner']} and talk about names. {p['partner']} says: "
                 f"'What about {name}? {random.choice(NAME_OPINIONS)}'{fav}")

    def suggest_baby_name(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        name = self._ask_text("Suggest a baby name", f"What name would you like to suggest to {p['partner']}?")
        if not name:
            return self.say("No name suggested.")
        name = name[:30].title()
        if name not in p["names"]:
            p["names"].append(name)
        p["talks"] = p.get("talks", 0) + 1
        self.save()
        self.refresh_pregnancy()
        self.say(f"{p['partner']} says: '{name}? {random.choice(NAME_OPINIONS)}'")

    def pregnancy_tip(self):
        self.say("Tip: " + random.choice(PREGNANCY_TIPS))

    def buy_nursery_selected(self):
        p = self.data["pregnancy"]
        row = self.preg_nursery_list.get_selected_row()
        if not p.get("active") or row is None:
            return self.say("Select a baby item first.")
        it = NURSERY_ITEMS[row.get_index()]
        if it["id"] in p["nursery"]:
            return self.say(f"{it['name']} is already ready for the baby.")
        if not self._pay(it["price"], it["name"]):
            return
        p["nursery"].append(it["id"])
        if self.snd():
            self.sound.shopping_bag()
        self.save()
        self.refresh_pregnancy()
        ready = len(p["nursery"])
        self.say(f"{it['name']} is ready. {ready} of {len(NURSERY_ITEMS)} baby things done.")

    def have_baby(self):
        p = self.data["pregnancy"]
        if not p.get("active"):
            return self.say("You are not expecting right now.")
        prog = pregnancy_progress(p)
        if not prog["ready"]:
            return self.say(f"It's not time yet. {prog['days_left']} days until the due date.")
        sexes = p.get("sexes") or [p["sex"]]
        names = []
        for i, sex in enumerate(sexes):
            ideas = [x for x in BABY_NAME_IDEAS[sex] if x not in names] or BABY_NAME_IDEAS[sex]
            default = p["names"][i] if len(p.get("names", [])) > i else random.choice(ideas)
            which = "" if len(sexes) == 1 else f" Baby number {i + 1} of {len(sexes)}:"
            name = self._ask_text("Your baby is here!" if len(sexes) == 1 else "Your babies are here!",
                                  f"{which} It's a {sex}! What is the baby's name?".strip(), default)
            name = (name or default)[:30].title()
            names.append(name)
            self.data.setdefault("children", []).append({"name": name, "sex": sex, "born": today_str(),
                                                         "parents": [self.data["driver"], p["partner"]]})
        name = " and ".join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else names[0]
        self.data["pregnancy"] = new_pregnancy()
        if self.snd():
            self.sound.effect_named("baby_heartbeat", 0.8)
            self.sound.later(2300, self.sound.fanfare)
            self.sound.later(3600, lambda: self.sound.effect_named("applause"))
        many = len(names) > 1
        self.notify(f"Welcome to the world, {name}! " + (f"Your {babies_word(len(names))} were born today." if many
                    else f"Your baby {p['sex']} was born today."), None)
        self.save()
        self.refresh_all()
        self.say(f"After a long labor at the hospital, {'your ' + babies_word(len(names)) + ' ' if many else 'baby '}{name} "
                 f"{'are' if many else 'is'} born, healthy and beautiful! Congratulations to you and {p['partner']}!")

    # ---- 2.11.0: Daily Journal and Life (Alt+Q) ------------------------------
    def money_total(self):
        bank = self.data.get("bank", {})
        return round(self.data.get("money", 0) + bank.get("checking", 0) + bank.get("savings", 0), 2)

    def journal_record(self, text, kind="event", always=False):
        """Keep track of the day: everything that happens off the road goes in today's journal."""
        data = getattr(self, "data", None)
        if not data or not data.get("driver") or "journal" not in data:
            return
        if getattr(self, "trip", None) and not always:
            return
        if not always and len(str(text)) < 25:
            return
        life_world.journal_money(data["journal"], self.money_total())
        if life_world.journal_add(data["journal"], text, kind=kind) and hasattr(self, "journal_list"):
            if self.notebook.get_current_page() == self.notebook.page_num(self.pages.get("journal")):
                self.refresh_journal()

    def build_journal(self):
        sc_win, box = self._page_box("journal_title", "journal_info")
        self._heading(box, "Today's journal (newest at the bottom):")
        self.journal_day_combo, _ = self._combo(box, "_Day:", ["Today"], "Choose which day of your journal to read")
        self.journal_day_combo.connect("changed", lambda _c: self.refresh_journal_entries())
        self.journal_list = self._list(box, "Journal entries", "Everything you did that day, with the time", 260)
        self._button_row(box, [
            ("Write a journal _note", "Write your own note in today's journal", self.journal_write_note),
            ("Read today's summary", "Hear how much you earned and spent today and how you feel", self.journal_summary),
        ])
        self._build_journal_questions(box)
        self._heading(box, "How you are doing (from LifePulse Atlas):")
        self.life_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.life_info, False, False, 0)
        self._button_row(box, [
            ("Take a nap", "Get back energy", lambda: self.life_rest("nap")),
            ("Self-care time", "Feel calmer and happier", lambda: self.life_rest("selfcare")),
            ("Go for a walk", "Fresh air for body and mind", lambda: self.life_rest("walk")),
            ("Care for my children", "Feed, bathe, read to and play with your children", self.life_care_children),
            ("Move joint account money to the bank", "Move your joint household account into your bank checking", self.life_joint_to_bank),
        ])
        self._heading(box, "End of day check-in:")
        self.mood_combo, _ = self._combo(box, "How did today _feel?", life_world.MOODS, "Your mood today")
        self.focus_combo, _ = self._combo(box, "Tomorrow's f_ocus:", life_world.FOCUSES, "What you will focus on tomorrow")
        self.goodnight_combo, _ = self._combo(box, "Goodnight _text to:", ["Nobody"], "Send a goodnight text to someone")
        self._button_row(box, [("_End my day", "Finish today with your check-in and start a new day", self.life_end_day)])
        return sc_win

    def refresh_journal(self):
        if not hasattr(self, "journal_list"):
            return
        j, life = self.data["journal"], self.data["life"]
        life_world.journal_money(j, self.money_total())
        day = life_world.today()
        self.journal_title.set_text(f"Daily Journal and Life  -  {nice_date(day) if 'nice_date' in globals() else day}")
        self.journal_info.set_text(
            f"Quote of the day: {life_world.quote_for(day)}  Earned today: {money(j['earned'].get(day, 0))}. "
            f"Spent today: {money(j['spent'].get(day, 0))}.")
        days = life_world.journal_days(j) or [day]
        if day not in days:
            days.insert(0, day)
        labels = ["Today" if d == day else d for d in days]
        if labels != getattr(self, "_journal_day_labels", None):   # 2.28.1: refill only when the days change
            current = self.journal_day_combo.get_active()
            self._journal_day_labels = labels
            self.journal_day_combo.remove_all()
            for t in labels:
                self.journal_day_combo.append_text(t)
            self.journal_day_combo.set_active(max(0, min(current, len(days) - 1)))
        self._journal_days = days
        self.refresh_journal_entries()
        kids = self.data.get("children", [])
        spouse = self.data.get("spouse")
        self.life_info.set_text(
            f"Energy {life['energy']} of 100. Health {life['health']} of 100. Mental health {life['mental']} of 100. "
            f"Credit score {life['credit']}. Monthly bills {money(life['bills'])}, paid every 30 days at the end of a day. "
            + (f"Married to {spouse}; joint household account {money(life['joint'])}. " if spouse else "Single. ")
            + (f"Children: " + "; ".join(f"{k['name']}, {life_world.child_stage(k).lower()}, care {k.get('care', 85)}"
                                         for k in kids) + "." if kids else "No children yet."))
        names = ["Nobody"] + ([spouse] if spouse else []) + [f for f in self.data.get("friends", []) if f != spouse]
        self.goodnight_combo.remove_all()
        for n in names:
            self.goodnight_combo.append_text(n)
        self.goodnight_combo.set_active(1 if spouse else 0)

    def refresh_journal_entries(self):
        days = getattr(self, "_journal_days", [])
        idx = self.journal_day_combo.get_active()
        if not days or idx < 0:
            return
        lines = life_world.journal_lines(self.data["journal"], days[min(idx, len(days) - 1)])
        self._fill_list(self.journal_list, lines or ["Nothing written yet. Play, work, shop, or write a note, and it shows up here."], keep_index=False)
        last = self.journal_list.get_row_at_index(max(0, len(lines) - 1))
        if last is not None:
            self.journal_list.select_row(last)
        self.refresh_journal_answers()

    def journal_write_note(self):
        text = self._ask_text("Journal note", "Write a note for today's journal:")
        if not text:
            return
        life_world.journal_add(self.data["journal"], "My note: " + text, kind="note")
        self.save()
        self.refresh_journal()
        self.say("Your note is in today's journal.")

    def journal_summary(self):
        j, life, day = self.data["journal"], self.data["life"], life_world.today()
        n = len(j["days"].get(day, []))
        self.say(f"Today you earned {money(j['earned'].get(day, 0))} and spent {money(j['spent'].get(day, 0))}. "
                 f"Your journal has {n} entries today. Energy {life['energy']}, mental health {life['mental']}.")

    def life_rest(self, kind):
        msg = life_world.rest(self.data["life"], kind)
        if self.snd():
            self.sound.effect_named({"nap": "couch_sit", "selfcare": "shower", "walk": "grass_step"}[kind], 0.6)
        self.save()
        self.refresh_journal()
        self.say(msg)

    def life_care_children(self):
        msg = life_world.care_for_children(self.data.get("children", []), self.data["life"])
        self.save()
        self.refresh_journal()
        self.refresh_family()
        self.say(msg)

    def life_joint_to_bank(self):
        life, bank = self.data["life"], self.data["bank"]
        amount = round(life.get("joint", 0), 2)
        if amount <= 0:
            return self.say("Your joint household account is empty. When you are married, your spouse adds money every night.")
        if not bank.get("opened"):
            return self.say("Open a bank account on the Bank and Phone tab (Alt+B) first.")
        life["joint"] = 0
        bank["checking"] += amount
        bank["history"].insert(0, f"Joint household transfer: +{money(amount)}")
        self.save()
        self.refresh_journal()
        self.refresh_family()
        self.say(f"Moved {money(amount)} from your joint household account into checking.")

    def build_family(self):
        sc_win, box = self._page_box("family_title", "family_info")
        self._heading(box, "Family and Joint Banking")
        self.family_details = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.family_details, False, False, 0)
        self._button_row(box, [
            ("Care for my children", "Feed, bathe, read to and play with your children", self.life_care_children),
            ("Move joint account money to checking", "Transfer your household funds into bank checking", self.life_joint_to_bank),
        ])
        return sc_win

    def refresh_family(self):
        if not hasattr(self, "family_details"):
            return
        life = self.data["life"]
        spouse = self.data.get("spouse")
        children = self.data.get("children", [])
        family = f"Spouse: {spouse}. " if spouse else "No spouse yet. "
        family += ("Children: " + "; ".join(
            f"{k['name']}, {life_world.child_stage(k).lower()}, care {k.get('care', 85)} of 100" for k in children) + "."
            if children else "No children yet.")
        joint = f" Joint household account: {money(life.get('joint', 0))}."
        next_step = (" Your spouse contributes to the joint account at the end of the day."
                     if spouse else " Meet friends and marry to start a household account; a marriage license is available at the Store or Courthouse.")
        self.family_details.set_text(family + joint + next_step)

    def build_church(self):
        sc_win, box = self._page_box("church_title", "church_info")
        self._heading(box, "Church")
        self.church_details = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.church_details, False, False, 0)
        self._button_row(box, [("Go to church and worship the Lord", "Worship, pray and hear the church bells", self.worship_at_church)])
        return sc_win

    def refresh_church(self):
        if hasattr(self, "church_details"):
            count = self.data["life"].get("worships", 0)
            self.church_details.set_text(f"Church in {self.data['city']}. You have worshipped {count} "
                                         f"{'time' if count == 1 else 'times'}.")

    def worship_at_church(self):
        life = self.data["life"]
        life["worships"] = life.get("worships", 0) + 1
        life["mental"] = life_world.clamp(life["mental"] + 8)
        life["energy"] = life_world.clamp(life["energy"] - 3)
        if self.snd():
            self.sound.effect_named("life_church_bells", 0.7)
        self.journal_record(f"Went to church in {self.data['city']} to worship and pray.", kind="life")
        self.save()
        self.refresh_church()
        self.say(f"You worship the Lord at the church in {self.data['city']}. You take a quiet moment to pray. "
                 f"Mental health {life['mental']} of 100.")

    def life_end_day(self):
        life = self.data["life"]

        def pay_bills(amount, reason):
            bank = self.data["bank"]
            if bank.get("opened") and bank.get("checking", 0) >= amount:
                bank["checking"] -= amount
                bank["history"].insert(0, f"{reason}: -{money(amount)}")
                return True
            if self.data["money"] >= amount:
                self.data["money"] = round(self.data["money"] - amount, 2)
                return True
            return False
        mood = life_world.MOODS[max(0, self.mood_combo.get_active())]
        focus = life_world.FOCUSES[max(0, self.focus_combo.get_active())]
        goodnight = self.goodnight_combo.get_active_text() or "Nobody"
        msg = life_world.end_of_day(life, self.data["journal"], mood, focus, goodnight, self.data.get("spouse"),
                                    self.data.get("children", []), pay_bills)
        if self.snd():
            self.sound.effect_named("alarm_clock", 0.5)
        self.save()
        self.refresh_journal()
        self.refresh_family()
        self.say(msg)

    # ---- 2.11.0: Town Plaza, schools and hospital (Alt+Z) -------------------
    def build_town(self):
        sc_win, box = self._page_box("town_title", "town_info")
        self._heading(box, f"{life_world.HOSPITAL['name']}:")
        self.hospital_combo, _ = self._combo(box, "_Hospital service:", [f"{s['name']} - {money(s['price'])}"
                                                                         for s in life_world.HOSPITAL["services"]],
                                             "Choose a hospital service")
        self._button_row(box, [("Visit the _hospital", "Pay for and get the chosen hospital service", self.town_hospital)])
        self._heading(box, "Schools for your children:")
        self.school_list = self._list(box, "Schools", "Every school in Open World and who can go there", 130)
        self._button_row(box, [("_Enroll my children", "Enroll each child in the right school for their age", self.town_enroll),
                               ("Go to a school event", "Visit your children's school for a show or a parent meeting", self.town_school_event)])
        self._heading(box, "Adult education center:")
        self.adult_combo, _ = self._combo(box, "C_lass:", [f"{c['name']} - {'free' if not c['price'] else money(c['price'])}"
                                                           for c in life_world.ADULT_CLASSES], "Choose a class for grown-ups")
        self._button_row(box, [("Take the class", "Pay for and take the chosen class", self.town_adult_class)])
        return sc_win

    def refresh_town(self):
        if not hasattr(self, "school_list"):
            return
        life, kids = self.data["life"], self.data.get("children", [])
        self.town_title.set_text("Town Plaza: Schools and Hospital")
        self.town_info.set_text(f"Health {life['health']} of 100, mental health {life['mental']} of 100. "
                                f"Combat health {self.data['combat']['hp']} of {self.data['combat']['max_hp']}. "
                                f"Hospital visits: {life.get('visits', 0)}. Classes taken: {len(life.get('classes_taken', []))}.")
        rows = []
        for s in life_world.SCHOOLS:
            pupils = [k["name"] for k in kids if life["school"].get(k["name"]) == s["id"]]
            rows.append(f"{s['name']} in {s['city']}, ages {s['min_age']} to {s['max_age'] - 1}. "
                        + (f"Your children here: {', '.join(pupils)}." if pupils else "None of your children go here."))
        self._fill_list(self.school_list, rows)

    def town_hospital(self):
        s = life_world.HOSPITAL["services"][max(0, self.hospital_combo.get_active())]
        kids = self.data.get("children", [])
        if s.get("children") and not kids:
            return self.say("You do not have any children yet.")
        if not self._pay(s["price"], s["name"]):
            return
        life = self.data["life"]
        life["health"] = life_world.clamp(life["health"] + s["health"])
        life["mental"] = life_world.clamp(life["mental"] + s["mental"])
        life["visits"] = life.get("visits", 0) + 1
        if s["id"] == "er":
            self.data["combat"]["hp"] = self.data["combat"]["max_hp"]
        if s.get("children"):
            for k in kids:
                k["care"] = life_world.clamp(int(k.get("care", 85)) + 10, 20, 100)
        if self.snd():
            self.sound.effect_named("siren" if s["id"] == "er" else "vitamins", 0.6)
        self.save()
        self.refresh_town()
        self.say(f"{s['name']} at {life_world.HOSPITAL['name']}. {s['result']}")

    def town_enroll(self):
        kids = self.data.get("children", [])
        if not kids:
            return self.say("You do not have any children to enroll yet.")
        life, done = self.data["life"], []
        for k in kids:
            school = life_world.school_for(k)
            if school:
                life["school"][k["name"]] = school["id"]
                done.append(f"{k['name']} is enrolled at {school['name']}")
            else:
                done.append(f"{k['name']} is {life_world.child_stage(k).lower()}, so not in school yet")
        if self.snd():
            self.sound.effect_named("class_bell", 0.6)
        self.save()
        self.refresh_town()
        self.say(". ".join(done) + ".")

    def town_school_event(self):
        life = self.data["life"]
        if not any(life["school"].get(k["name"]) for k in self.data.get("children", [])):
            return self.say("Enroll your children in school first.")
        life["mental"] = life_world.clamp(life["mental"] + 6)
        for k in self.data.get("children", []):
            k["care"] = life_world.clamp(int(k.get("care", 85)) + 8, 20, 100)
        if self.snd():
            self.sound.effect_named("applause", 0.6)
        self.save()
        self.refresh_town()
        self.say(random.choice(["You watched the school concert and clapped the loudest.",
                                "You met the teacher, who said your child is kind and works hard.",
                                "You helped at the school bake sale and cheered at field day."]))

    def town_adult_class(self):
        c = life_world.ADULT_CLASSES[max(0, self.adult_combo.get_active())]
        if c["price"] and not self._pay(c["price"], c["name"]):
            return
        life = self.data["life"]
        life["mental"] = life_world.clamp(life["mental"] + c["mental"])
        if c["id"] not in life["classes_taken"]:
            life["classes_taken"].append(c["id"])
        if c["id"] == "budgeting":
            life["credit"] = life_world.clamp(life["credit"] + 10, life_world.CREDIT_MIN, life_world.CREDIT_MAX)
        if self.snd():
            self.sound.effect_named("class_writing", 0.6)
        self.save()
        self.refresh_town()
        self.say(f"You took {c['name']} at the adult education center. You learned: {c['learn']}")

    # ---- Build your own home or farm page -------------------------------------
    def build_build(self):
        sc_win, box = self._page_box("build_title", "build_info")
        self._heading(box, "1. Buy land and start building:")
        self.build_lot_combo, _ = self._combo(box, "_Land lot:", [f"{l['name']} ({l['city']}) - {money(l['price'])}"
                                                                  for l in BUILD_LOTS], "Where to build")
        self.build_size_combo, _ = self._combo(box, "Si_ze:", [s["name"] for s in BUILD_SIZES],
                                               "Bigger costs more; a bigger farm has more fields")
        self._button_row(box, [
            ("Build a home here", "Buy the lot and plan your own home", lambda: self.start_build("home")),
            ("Build a farm here", "Buy the lot and plan your own farm", lambda: self.start_build("farm")),
        ])
        self._heading(box, "2. Your building projects:")
        self.build_list = self._list(box, "Your homes and farms", "Select one, then work on it or move in", 140)
        self._button_row(box, [
            ("Work on next stage", "Pay for and build the next stage", self.work_build_stage),
            ("Move in", "Live in the selected finished home or farm", self.move_into_build),
        ])
        self._heading(box, "3. Farm work (on a finished farm):")
        self.crop_combo, _ = self._combo(box, "C_rop:", [f"{c['name']}: seeds {money(c['seed'])} a field, sells "
                                                          f"{money(c['sell'])}, ready in {c['minutes']} min"
                                                          for c in CROPS], "What to plant")
        self._button_row(box, [
            ("Plant crops", "Plant the chosen crop in every empty field", self.plant_crops),
            ("Harvest and sell", "Harvest ripe fields and sell the crop", self.harvest_crops),
        ])
        self._heading(box, "4. Farm Animal Market (for a finished farm; or start a farm at the Livestock Market on the Store tab):")
        self.animal_combo, _ = self._combo(box, "Farm _animal:", [f"{a['name']} - {money(a['price'])}, gives "
                                                                   f"{a['product']} worth {money(a['value'])}"
                                                                   for a in FARM_ANIMALS],
                                           "Animal to buy")
        self.animal_about = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.animal_about, False, False, 0)
        self.animal_combo.connect("changed", lambda c: self.animal_about.set_text(
            FARM_ANIMALS[max(0, c.get_active())].get("about", "")))
        self.animal_about.set_text(FARM_ANIMALS[0].get("about", ""))
        self.herd_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.herd_info, False, False, 0)
        self._button_row(box, [
            ("Buy farm animal", "Buy the chosen animal for your farm", self.buy_farm_animal),
            ("Collect and sell farm goods", "Collect and sell what your animals made", self.collect_farm_goods),
        ])
        return sc_win

    def _selected_build(self):
        row = self.build_list.get_selected_row()
        builds = self.data.get("builds", [])
        if row is None or not builds:
            return None
        return builds[min(row.get_index(), len(builds) - 1)]

    def refresh_build(self):
        builds = self.data.get("builds", [])
        done = sum(1 for b in builds if b.get("done"))
        self.build_title.set_text(f"Build Your Own Home or Farm  -  {money(self.data['money'])} cash")
        self.build_info.set_text(f"Buy a lot, then build your own place one stage at a time. Finished homes and "
                                 f"farms show up on the Home tab too. You have {len(builds)} project"
                                 f"{'s' if len(builds) != 1 else ''}, {done} finished.")
        texts = []
        now = time.time()
        for b in builds:
            stages = BUILD_STAGES[b["kind"]]
            if b.get("done"):
                status = "Finished"
                if b["kind"] == "farm":
                    ripe = sum(1 for f in b["fields"] if farm_crop_ready(f, now))
                    planted = sum(1 for f in b["fields"] if f)
                    names = {a["id"]: a["name"] for a in FARM_ANIMALS}
                    animals = ", ".join(f"{n} {names.get(k, k)}" for k, n in b["animals"].items() if n) or "no animals"
                    status += f". Fields: {planted} of {len(b['fields'])} planted, {ripe} ready. Animals: {animals}"
            else:
                nxt = stages[b["stage"]]
                status = (f"Stage {b['stage'] + 1} of {len(stages)} next: {nxt[0]} "
                          f"({money(build_stage_cost(b, b['stage']))})")
            here = " (you live here)" if self.data["home"].get("active") == b["id"] else ""
            texts.append(f"{b['name']}: {b['size']} {b['kind']} in {b['city']}{here}. {status}.")
        self._fill_list(self.build_list, texts or ["No projects yet. Choose a lot above."])
        farms = [b for b in builds if b["kind"] == "farm" and b.get("done")]
        if hasattr(self, "herd_info"):
            if not farms:
                self.herd_info.set_text("Build and finish a farm above to buy animals at the Farm Animal Market.")
            else:
                names = {a["id"]: a["name"] for a in FARM_ANIMALS}
                self.herd_info.set_text("Your animals: " + "; ".join(
                    f"{b['name']}: " + (", ".join(f"{n} {names.get(k, k)}" for k, n in b["animals"].items() if n) or "none yet")
                    for b in farms) + ".")

    def start_build(self, kind):
        if self.trip:
            return self.say("Finish your drive first.")
        lot = BUILD_LOTS[max(0, self.build_lot_combo.get_active())]
        size = BUILD_SIZES[max(0, self.build_size_combo.get_active())]
        default = f"{self.data['driver'] or 'My'}'s {'Farm' if kind == 'farm' else 'Home'}".replace("My's", "My")
        name = self._ask_text("Name your place", f"What do you want to call your new {kind} in {lot['city']}?",
                              default)
        if name is None:
            return self.say("Building cancelled.")
        if not self._pay(lot["price"], lot["name"]):
            return
        n = len(self.data["builds"]) + 1
        b = {"id": f"built_{n}_{int(time.time())}", "kind": kind, "name": (name or default)[:40],
             "city": lot["city"], "size": size["id"], "stage": 0, "done": False,
             "fields": [None] * size["fields"] if kind == "farm" else [],
             "animals": {a["id"]: 0 for a in FARM_ANIMALS} if kind == "farm" else {}, "collected": time.time()}
        self.data["builds"].append(b)
        if self.snd():
            self.sound.lease_sign()
            self.sound.later(800, lambda: self.sound.scene("page_build", 0.25, loop=True))
        self.notify(f"You bought {lot['name']} to build {b['name']}.", None)
        self.save()
        self.refresh_build()
        self.build_list.select_row(self.build_list.get_row_at_index(len(self.data["builds"]) - 1))
        self.say(f"You bought the {lot['name']} for {money(lot['price'])}. Now press Work on next stage to "
                 f"start building {b['name']}.")

    def work_build_stage(self):
        b = self._selected_build()
        if b is None:
            return self.say("Start a project first, then select it.")
        if b.get("done"):
            return self.say(f"{b['name']} is already finished.")
        stage_name, _ = BUILD_STAGES[b["kind"]][b["stage"]]
        cost = build_stage_cost(b, b["stage"])
        if not self._pay(cost, stage_name):
            return
        if self.snd():
            for i in range(4):
                self.sound.later(i * 380, lambda: self.sound.effect_named("build_hammer", 0.75))
            self.sound.later(1600, lambda: self.sound.effect_named("build_saw", 0.65))
        b["stage"] += 1
        msg = f"Done: {stage_name} at {b['name']} for {money(cost)}."
        if b["stage"] >= len(BUILD_STAGES[b["kind"]]):
            b["done"] = True
            b["collected"] = time.time()
            self.data["home"].setdefault("owned", []).append(b["id"])
            msg += f" {b['name']} is finished! Press Move in to live there. " + self._home_corvette_gift()
            self.notify(f"{b['name']} in {b['city']} is finished!", None)
            if self.snd():
                self.sound.later(4000, self.sound.fanfare)
        self.save()
        self.refresh_build()
        self.refresh_home()
        self.say(msg)

    def move_into_build(self):
        b = self._selected_build()
        if b is None or not b.get("done"):
            return self.say("Select a finished home or farm first.")
        self.buy_or_switch_home(b["id"])

    def _selected_farm(self):
        b = self._selected_build()
        if b is None or b["kind"] != "farm" or not b.get("done"):
            self.say("Select a finished farm in the list first.")
            return None
        return b

    def plant_crops(self):
        b = self._selected_farm()
        if not b:
            return
        crop = CROPS[max(0, self.crop_combo.get_active())]
        empty = [i for i, f in enumerate(b["fields"]) if not f]
        if not empty:
            return self.say("Every field is already planted. Harvest first.")
        if not self._pay(crop["seed"] * len(empty), f"Seeds for {len(empty)} fields"):
            return
        for i in empty:
            b["fields"][i] = {"crop": crop["id"], "ready_at": time.time() + crop["minutes"] * 60}
        if self.snd():
            self.sound.two_steps("grass_step")
        self.save()
        self.refresh_build()
        self.say(f"You planted {crop['name']} in {len(empty)} field{'s' if len(empty) != 1 else ''}. "
                 f"They will be ready in {crop['minutes']} minutes.")

    def harvest_crops(self):
        b = self._selected_farm()
        if not b:
            return
        now = time.time()
        total, count = 0, 0
        for i, f in enumerate(b["fields"]):
            if farm_crop_ready(f, now):
                total += next(c["sell"] for c in CROPS if c["id"] == f["crop"])
                count += 1
                b["fields"][i] = None
        if not count:
            waiting = [f for f in b["fields"] if f]
            if waiting:
                mins = max(1, round((min(f["ready_at"] for f in waiting) - now) / 60))
                return self.say(f"Nothing is ripe yet. The first field is ready in about {mins} minute{'s' if mins != 1 else ''}.")
            return self.say("Nothing is planted. Choose a crop and press Plant crops.")
        self.data["money"] = round(self.data["money"] + total, 2)
        if self.snd():
            self.sound.cash()
        self.save()
        self.refresh_build()
        self.say(f"You harvested {count} field{'s' if count != 1 else ''} and sold the crop for {money(total)}.")

    def buy_farm_animal(self):
        b = self._selected_farm()
        if not b:
            return
        a = FARM_ANIMALS[max(0, self.animal_combo.get_active())]
        if not self._pay(a["price"], a["name"]):
            return
        b["animals"][a["id"]] = b["animals"].get(a["id"], 0) + 1
        if self.snd():
            self.sound.effect_named(a["sound"], 0.75)
        self.save()
        self.refresh_build()
        self.say(f"You bought a {a['name']} for {b['name']}. It will give you {a['product']}.")

    def collect_farm_goods(self):
        b = self._selected_farm()
        if not b:
            return
        herd = [(a, b["animals"].get(a["id"], 0)) for a in FARM_ANIMALS if b["animals"].get(a["id"], 0)]
        if not herd:
            return self.say("You have no farm animals yet. Buy some at the Farm Animal Market on this tab first.")
        wait = FARM_COLLECT_SECONDS - (time.time() - b.get("collected", 0))
        if wait > 0:
            return self.say(f"The animals need more time. Come back in about {max(1, round(wait / 60))} minutes.")
        b["collected"] = time.time()
        total = sum(a["value"] * n for a, n in herd)
        self.data["money"] = round(self.data["money"] + total, 2)
        if self.snd():
            for i, (a, _n) in enumerate(herd):
                self.sound.later(i * 1300, lambda a=a: self.sound.effect_named(a["sound"], 0.75))
            self.sound.later(len(herd) * 1300, self.sound.cash)
        self.save()
        self.refresh_build()
        self.say("You collected " + ", ".join(f"{a['product']} from {n} {a['name'].lower()}{'s' if n > 1 else ''}"
                                               for a, n in herd) + f" and sold it all for {money(total)}.")

    # ---- Pets: shelter, groomer, vet and pet store ----------------------------
    # ---- Classes page: archery range and college (2.9.0) --------------------
    def build_classes(self):
        sc_win, box = self._page_box("classes_title", "classes_info")
        self._heading(box, "Archery range:")
        self.archery_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.archery_info, False, False, 0)
        self.archery_list = self._list(box, "Archery classes", "Press Enter to take the selected class", 150,
                                       self.take_archery_class)
        self._button_row(box, [
            ("Take selected class", "Pay for the selected archery class and shoot an end of 6 arrows", self.take_archery_class),
            ("Practice end", f"Shoot 6 practice arrows for {money(ARCHERY_PRACTICE_FEE)}", self.archery_practice),
        ])
        self._heading(box, "Shoot:")
        self._button_row(box, [
            ("Shoot aiming left", "Aim a little left, for wind that pushes arrows right", lambda: self.archery_fire(-1)),
            ("Shoot at center", "Aim at the center, for calm air", lambda: self.archery_fire(0)),
            ("Shoot aiming right", "Aim a little right, for wind that pushes arrows left", lambda: self.archery_fire(1)),
            ("Listen to the wind", "Hear the wind and your score again", self.archery_listen),
            ("Stop this end", "Stop shooting this end. The fee is not given back.", self.archery_stop),
        ])
        self._heading(box, "College:")
        self.college_info = Gtk.Label(xalign=0, wrap=True, selectable=True)
        box.pack_start(self.college_info, False, False, 0)
        self.college_list = self._list(box, "College majors", "Press Enter to enroll in the selected major", 150,
                                       self.enroll_college)
        self._button_row(box, [
            ("Enroll in selected major", "Choose this major. Enrolling is free.", self.enroll_college),
            ("Pay tuition", f"Pay {money(COLLEGE_TUITION)} to start your next course", self.pay_college),
            ("Attend lecture", "Go to the next lecture and hear the lesson", self.attend_lecture),
            ("Review notes", "Hear your notes from this course's lectures", self.review_notes),
            ("Take final exam", "Start the final exam for this course", self.take_exam),
        ])
        self.exam_label = self._heading(box, "Final exam: not started.")
        self.exam_list = self._list(box, "Exam answers", "Press Enter to choose the selected answer", 110,
                                    self.answer_exam)
        self._button_row(box, [("Submit answer", "Choose the selected answer", self.answer_exam)])
        return sc_win

    def refresh_classes(self):
        a, c = self.data["archery"], self.data["college"]
        self.classes_title.set_text(f"Classes: Archery Range and College  -  {money(self.data['money'])} cash")
        degrees = c.get("degrees", [])
        self.classes_info.set_text(
            "Take archery classes with a coach, and college courses that lead to a degree. "
            f"Each degree unlocks specialized career jobs on the Jobs board and makes every job shift pay {int(DEGREE_PAY_BONUS * 100)} percent more. "
            + (f"Your degrees: {', '.join(degrees)}." if degrees else "No degrees yet."))
        end = a.get("end")
        if end:
            shot = (f"Shooting now: arrow {len(end['scores']) + 1} of {ARCHERY_ARROWS} at {end['distance']} meters, "
                    f"total {sum(end['scores'])}. {wind_text(end['drift'])}")
        else:
            shot = "Not shooting. Take a class or a practice end."
        self.archery_info.set_text(
            f"Classes passed: {a.get('passed', 0)} of {len(ARCHERY_CLASSES)}. Arrows shot {a.get('arrows', 0)}, "
            f"bullseyes {a.get('bullseyes', 0)}, best end {a.get('best', 0)} out of {ARCHERY_ARROWS * 10}. {shot}")
        words = {"passed": "Passed", "next": "Next class", "locked": "Locked"}
        self._fill_list(self.archery_list, [
            f"{words[archery_class_status(a, i)]}: {k['name']} with {k['coach']}, {k['distance']} meters, "
            f"{money(k['price'])}. Pass with {k['pass']} of {ARCHERY_ARROWS * 10}."
            for i, k in enumerate(ARCHERY_CLASSES)])
        self.college_info.set_text(f"{college_status(self.data)} Credits {c.get('credits', 0)}."
                                   + (f" Grades: {'; '.join(c['grades'][-3:])}." if c.get("grades") else ""))
        rows = []
        for m in COLLEGE_MAJORS:
            if m["degree"] in degrees:
                tag = "Graduated"
            elif m["id"] == c.get("major"):
                tag = "Your major"
            else:
                tag = "Major"
            unlocks = ", ".join(r["title"] for r in degree_jobs_for(m["degree"]))
            unlock_txt = f" Unlocks jobs: {unlocks}." if unlocks else ""
            rows.append(f"{tag}: {m['name']}, leads to a {m['degree']}. {len(m['courses'])} courses: "
                        + ", ".join(k["name"] for k in m["courses"]) + "." + unlock_txt)
        self._fill_list(self.college_list, rows)
        qa = exam_question(self.data)
        if qa:
            self.exam_label.set_text(f"Final exam, question {c['exam']['q'] + 1}: {qa[0]}")
            self._fill_list(self.exam_list, [f"{i + 1}: {t}" for i, t in enumerate(qa[1])], keep_index=False)
        else:
            self.exam_label.set_text("Final exam: not started.")
            self._fill_list(self.exam_list, ["No exam right now."])

    def _classes_done(self, msg):
        self.save()
        self.refresh_classes()
        self.say(msg)

    def take_archery_class(self):
        row = self.archery_list.get_selected_row()
        idx = row.get_index() if row is not None else self.data["archery"].get("passed", 0)
        idx = min(idx, len(ARCHERY_CLASSES) - 1)
        ok, msg = archery_begin(self.data, idx)
        if ok and self.snd():
            self.sound.cash()
            self.sound.later(500, lambda: self.sound.effect_named("chime", 0.5))
        self._classes_done(msg)

    def archery_practice(self):
        ok, msg = archery_begin(self.data, None)
        if ok and self.snd():
            self.sound.cash()
        self._classes_done(msg)

    def archery_fire(self, aim):
        res = archery_shoot(self.data, aim)
        if res["ok"] and self.snd():
            pan = max(-0.8, min(0.8, res["off"] * 0.45))
            self.sound.effect_named("archery_draw", 0.6)
            self.sound.later(1100, lambda: self.sound.effect_named("pass_whoosh", 0.55, pan))
            if res["ring"] > 0:
                self.sound.later(1500, lambda: self.sound.effect_named("archery_hit", 0.8, pan))
            else:
                self.sound.later(1600, lambda: self.sound.effect_named("grass_step", 0.6, pan))
            if res["ring"] == 10:
                self.sound.later(2000, lambda: self.sound.effect_named("ding", 0.6))
            if res["passed_class"]:
                self.sound.later(2300, lambda: self.sound.effect_named("applause", 0.6))
                self.sound.later(2500, lambda: self.sound.effect_named("fanfare", 0.6))
        if res.get("passed_class"):
            self.notify(f"You passed {ARCHERY_CLASSES[self.data['archery']['passed'] - 1]['name']} at the archery range!", None)
        self._classes_done(res["msg"])

    def archery_listen(self):
        end = self.data["archery"].get("end")
        if not end:
            return self.say("You are not shooting right now. Take a class or a practice end.")
        self.say(f"Arrow {len(end['scores']) + 1} of {ARCHERY_ARROWS}, total so far {sum(end['scores'])}. "
                 f"{wind_text(end['drift'])}")

    def archery_stop(self):
        if not self.data["archery"].get("end"):
            return self.say("You are not shooting an end right now.")
        self.data["archery"]["end"] = None
        self._classes_done("You put your bow away and stopped this end.")

    def enroll_college(self):
        row = self.college_list.get_selected_row()
        if row is None:
            return self.say("Choose a major in the list first.")
        ok, msg = college_enroll(self.data, COLLEGE_MAJORS[row.get_index()]["id"])
        if ok and self.snd():
            self.sound.effect_named("page_turn", 0.6)
        self._classes_done(msg)

    def pay_college(self):
        ok, msg = college_pay(self.data)
        if ok and self.snd():
            self.sound.cash()
            self.sound.later(700, lambda: self.sound.effect_named("class_book", 0.7))
        self._classes_done(msg)

    def attend_lecture(self):
        ok, msg = college_lecture(self.data)
        if ok and self.snd():
            self.sound.effect_named("class_bell", 0.5)
            self.sound.later(3200, lambda: self.sound.effect_named("class_writing", 0.55))
        self._classes_done(msg)

    def review_notes(self):
        if self.snd():
            self.sound.effect_named("page_turn", 0.6)
        self.say(college_notes(self.data))

    def take_exam(self):
        ok, msg = college_start_exam(self.data)
        if ok and self.snd():
            self.sound.effect_named("class_book", 0.6)
            self.sound.later(600, lambda: self.sound.effect_named("class_writing", 0.4))
        self._classes_done(msg)
        if ok:
            self.exam_list.grab_focus()

    def answer_exam(self):
        row = self.exam_list.get_selected_row()
        if not self.data["college"].get("exam") or row is None:
            return self.say("There is no exam right now. Attend all the lectures, then press Take final exam.")
        res = college_answer(self.data, min(row.get_index(), 2))
        if self.snd():
            self.sound.effect_named("chime" if res.get("correct") else "warning", 0.6)
            if res.get("graduated"):
                self.sound.later(700, lambda: self.sound.effect_named("fanfare", 0.7))
                self.sound.later(1200, lambda: self.sound.effect_named("applause", 0.7))
            elif res.get("passed"):
                self.sound.later(700, lambda: self.sound.effect_named("class_bell", 0.45))
        if res.get("graduated"):
            deg = self.data["college"]["degrees"][-1]
            unlocked = ", ".join(r["title"] for r in degree_jobs_for(deg))
            jobs_note = f" Unlocked jobs on the Jobs board: {unlocked}." if unlocked else ""
            self.notify(f"You graduated from Open World College with a {deg}!{jobs_note}", None)
            self.refresh_jobs()
        elif res.get("passed"):
            self.notify(self.data["college"]["grades"][-1].replace(":", " passed, grade") + ".", None)
        self._classes_done(res["msg"])

    def build_pets(self):
        sc_win, box = self._page_box("pets_title", "pets_info")
        self._heading(box, "Your pets:")
        self.pets_list = self._list(box, "Your pets", "Select a pet to care for it", 140)
        self._button_row(box, [
            ("Feed", f"Feed your pet (earn {money(PET_CARE_REWARD)})", lambda: self.care_pet("feed")),
            ("Play", f"Play with your pet (earn {money(PET_CARE_REWARD)})", lambda: self.care_pet("play")),
            ("Walk or brush", f"Walk a dog or brush a cat (earn {money(PET_CARE_REWARD)})", lambda: self.care_pet("walk")),
            ("Give a treat", f"Give a treat (earn {money(PET_CARE_REWARD)})", lambda: self.care_pet("treat")),
            ("Cuddle", f"Cuddle your pet (earn {money(PET_CARE_REWARD)})", lambda: self.care_pet("cuddle")),
            ("Check on pet", "Hear how your pet is doing", self.check_pet),
        ])
        self._heading(box, "Animal shelter: adopt a pet")
        self.shelter_list = self._list(box, "Animal shelter", "Press Enter to adopt the selected animal",
                                       180, self.adopt_selected)
        self._button_row(box, [("Adopt selected animal", "Pay the adoption fee and take them home", self.adopt_selected)])
        self._heading(box, "Groomer:")
        self.groom_combo, _ = self._combo(box, "_Grooming:", [f"{g['name']} - {money(g['price'])}"
                                                               for g in GROOMER_SERVICES], "Grooming service")
        self._button_row(box, [("Book groomer", f"Groom your selected pet (earn {money(PET_CARE_REWARD)})", self.groom_pet)])
        self._heading(box, "Vet:")
        self.vet_combo, _ = self._combo(box, "V_et visit:", [f"{v['name']} - {money(v['price'])}"
                                                              for v in VET_SERVICES], "Vet service")
        self._button_row(box, [("See the vet", f"Take your selected pet to the vet (earn {money(PET_CARE_REWARD)})", self.vet_pet)])
        self._heading(box, "Pet store:")
        self.petstore_combo, _ = self._combo(box, "Pet _store:", [f"{it['name']} - {money(it['price'])}"
                                                                   for it in PET_STORE_ITEMS], "What to buy")
        self._button_row(box, [("Buy at pet store", "Buy the chosen pet supply", self.buy_pet_supply)])
        return sc_win

    def _selected_pet(self):
        pets = self.data.get("pets", [])
        row = self.pets_list.get_selected_row()
        if not pets or row is None:
            self.say("Adopt a pet from the shelter first, then select it.")
            return None
        return pets[min(row.get_index(), len(pets) - 1)]

    def _shelter_animals(self):
        return [a for a in SHELTER_ANIMALS if a["name"] not in self.data.get("adopted_names", [])]

    def _pet_voice(self, pet, delay=0):
        name = {"dog": "dog_bark", "cat": "cat_meow"}.get(pet["species"], "pet_eat")
        if self.snd():
            self.sound.later(delay, lambda: self.sound.effect_named(name, 0.7))

    def refresh_pets(self):
        pets = self.data.get("pets", [])
        sup = self.data["pet_supplies"]
        for pet in pets:
            decay_pet(pet)
        earned = self.data["stats"].get("pet_care_earned", 0)
        self.pets_title.set_text(f"Pets, Animal Shelter, Groomer and Vet  -  {money(self.data['money'])} cash")
        self.pets_info.set_text(
            f"Every time you care for a pet you earn {money(PET_CARE_REWARD)}. You have earned {money(earned)} "
            f"so far. Supplies: {sup.get('food', 0)} meals of pet food, {sup.get('treats', 0)} treats"
            + (", a squeaky toy" if sup.get("toy") else "") + (", a pet bed" if sup.get("bed") else "")
            + (", a leash" if sup.get("leash") else "") + (", a litter box" if sup.get("litter") else "") + ".")
        self._fill_list(self.pets_list, [
            f"{p['name']}, {p['breed']} {p['species']}: {pet_mood(p)}. Food {p['hunger']}, happy {p['happy']}, "
            f"clean {p['clean']}, health {p['health']}. Cared for {p.get('cared', 0)} times."
            for p in pets] or ["No pets yet. Adopt one from the shelter below."])
        self._fill_list(self.shelter_list, [
            f"{a['name']}, {a['age']} old {a['breed']} {a['species']}. {a['about']} Adoption fee {money(a['fee'])}."
            for a in self._shelter_animals()] or ["Every animal at the shelter has found a home. Thank you!"])

    def adopt_selected(self):
        animals = self._shelter_animals()
        row = self.shelter_list.get_selected_row()
        if not animals or row is None:
            return self.say("There are no animals waiting at the shelter right now.")
        a = animals[min(row.get_index(), len(animals) - 1)]
        if not self._pay(a["fee"], f"Adopting {a['name']}"):
            return
        self.data["pets"].append(new_pet(a))
        self.data["adopted_names"].append(a["name"])
        if self.snd():
            self.sound.effect_named("pet_adopt", 0.75)
        self._pet_voice(a, 1300)
        self.notify(f"You adopted {a['name']} the {a['breed']} from the animal shelter!", None)
        self.save()
        self.refresh_pets()
        self.say(f"You adopted {a['name']} for {money(a['fee'])}! {a['about']} Welcome home, {a['name']}.")

    def care_pet(self, action):
        pet = self._selected_pet()
        if not pet:
            return
        decay_pet(pet)
        sup = self.data["pet_supplies"]
        n = pet["name"]
        if action == "feed":
            if sup.get("food", 0) <= 0:
                return self.say("You are out of pet food. Buy a bag at the pet store below.")
            sup["food"] -= 1
            pet["hunger"] = min(100, pet["hunger"] + 35)
            text = f"You pour food in {n}'s bowl. {n} eats every bite."
            if self.snd():
                self.sound.effect_named("pet_bowl", 0.6)
                self.sound.later(900, lambda: self.sound.effect_named("pet_eat", 0.75))
        elif action == "treat":
            if sup.get("treats", 0) <= 0:
                return self.say("You are out of treats. Buy a box at the pet store below.")
            sup["treats"] -= 1
            pet["happy"] = min(100, pet["happy"] + 15)
            pet["hunger"] = min(100, pet["hunger"] + 5)
            text = f"{n} sits nicely and gobbles up the treat."
            if self.snd():
                self.sound.effect_named("pet_eat", 0.75)
        elif action == "play":
            pet["happy"] = min(100, pet["happy"] + (30 if sup.get("toy") else 20))
            text = (f"You squeak the toy and {n} goes wild!" if sup.get("toy")
                    else f"You play with {n}. A squeaky toy from the pet store would make it even more fun.")
            if self.snd():
                self.sound.effect_named("pet_toy", 0.7)
            self._pet_voice(pet, 1500)
        elif action == "walk":
            pet["happy"] = min(100, pet["happy"] + 20)
            pet["health"] = min(100, pet["health"] + 5)
            if pet["species"] == "dog":
                text = f"You clip on the leash and take {n} for a walk around the block."
                if self.snd():
                    for i in range(4):
                        self.sound.later(i * 420, lambda i=i: self.sound.footstep(-0.3 if i % 2 else 0.3))
                    self._pet_voice(pet, 1900)
            else:
                pet["clean"] = min(100, pet["clean"] + 10)
                text = f"You brush {n} gently. {n} leans into the brush."
                self._pet_voice(pet, 0)
        else:
            pet["happy"] = min(100, pet["happy"] + 15)
            text = f"You cuddle {n}. " + ("A happy purr." if pet["species"] == "cat" else f"{n} snuggles close.")
            self._pet_voice(pet, 0)
        paid = pet_care_pay(self.data, pet)
        if self.snd():
            self.sound.later(2200, self.sound.cash)
        self.save()
        self.refresh_pets()
        self.say(f"{text} You earned {money(paid)} for caring for {n}. {n} is {pet_mood(pet)}.")

    def check_pet(self):
        pet = self._selected_pet()
        if not pet:
            return
        decay_pet(pet)
        self._pet_voice(pet)
        self.say(f"{pet['name']} is {pet_mood(pet)}. Food {pet['hunger']}, happy {pet['happy']}, "
                 f"clean {pet['clean']}, health {pet['health']} out of 100.")

    def groom_pet(self):
        pet = self._selected_pet()
        if not pet:
            return
        g = GROOMER_SERVICES[max(0, self.groom_combo.get_active())]
        if not self._pay(g["price"], g["name"]):
            return
        pet["clean"] = min(100, pet["clean"] + g["clean"])
        pet["happy"] = min(100, pet["happy"] + g["happy"])
        if self.snd():
            self.sound.effect_named("groom_bath", 0.65)
            self.sound.later(3300, lambda: self.sound.effect_named("groom_dryer", 0.55))
        self._pet_voice(pet, 7600)
        paid = pet_care_pay(self.data, pet)
        if self.snd():
            self.sound.later(8600, self.sound.cash)
        self.save()
        self.refresh_pets()
        self.say(f"The groomer gives {pet['name']} a {g['name'].lower()} for {money(g['price'])}. "
                 f"{pet['name']} looks great! You earned {money(paid)} for caring for your pet.")

    def vet_pet(self):
        pet = self._selected_pet()
        if not pet:
            return
        v = VET_SERVICES[max(0, self.vet_combo.get_active())]
        if not self._pay(v["price"], v["name"]):
            return
        pet["health"] = min(100, pet["health"] + v["health"])
        if self.snd():
            self.sound.door_open()
            self.sound.later(700, lambda: self.sound.effect_named("baby_heartbeat", 0.5))
        self._pet_voice(pet, 2900)
        paid = pet_care_pay(self.data, pet)
        if self.snd():
            self.sound.later(3800, self.sound.cash)
        self.save()
        self.refresh_pets()
        self.say(f"The vet does {pet['name']}'s {v['name'].lower()} for {money(v['price'])}. "
                 f"The vet says {pet['name']} is in {'great' if pet['health'] >= 75 else 'better'} health. "
                 f"You earned {money(paid)} for caring for your pet.")

    def buy_pet_supply(self):
        it = PET_STORE_ITEMS[max(0, self.petstore_combo.get_active())]
        key, qty = it["adds"]
        sup = self.data["pet_supplies"]
        if qty == 1 and key not in ("food", "treats") and sup.get(key):
            return self.say(f"You already have the {it['name'].lower()}.")
        if not self._pay(it["price"], it["name"]):
            return
        sup[key] = sup.get(key, 0) + qty
        if self.snd():
            self.sound.cash()
            if key == "toy":
                self.sound.later(500, lambda: self.sound.effect_named("pet_toy", 0.7))
        self.save()
        self.refresh_pets()
        self.say(f"Bought {it['name']} for {money(it['price'])} at the pet store.")

    # ---- everyday life ----------------------------------------------------------
    def _routine_today(self):
        r = self.data.setdefault("routine", {"day": "", "done": []})
        if r.get("day") != today_str():
            r["day"] = today_str()
            r["done"] = []
        return r

    def do_routine(self, rid):
        if self.trip:
            return self.say("Finish your drive first.")
        h = self.data["home"]
        if not (h.get("apt_rented") or h.get("owned")):
            return self.say("You need a home first. Rent the Starter Apartment on the Home tab.")
        if not h.get("inside") and rid not in ("mail", "trash"):
            return self.say("Go inside your home first.")
        step = next(x for x in DAILY_ROUTINE if x["id"] == rid)
        inv = self.data["inventory"]
        if step.get("uses") == "groceries":
            if inv.get("groceries", 0) <= 0:
                return self.say("Your fridge is empty. Buy groceries at the Mall (Alt+A).")
            inv["groceries"] -= 1
        if self.snd():
            for name, delay in step["sounds"]:
                self.sound.later(delay, lambda n=name: self.sound.effect_named(n, 0.72))
        r = self._routine_today()
        first = rid not in r["done"]
        if first:
            r["done"].append(rid)
        extra = ""
        if first and len(r["done"]) == len(DAILY_ROUTINE):
            extra = " That's your whole daily routine done today!"
            self.notify("You finished your whole daily routine today. Nice job!", None)
        self.save()
        self.refresh_home()
        self.say(step["text"] + extra)

    def everyday_tick(self, dt):
        if (self.trip or not self.snd() or not self.data["settings"].get("everyday", True)
                or self.data["law"].get("in_jail")):
            return
        self.everyday_timer = getattr(self, "everyday_timer", 30.0) - dt
        if self.everyday_timer > 0:
            return
        self.everyday_timer = random.uniform(35, 90)
        name = everyday_life_sound(city=self.data.get("city", "Maple Ridge"))
        if name:
            quiet = 0.22 if self.data["home"].get("inside") else 0.38
            self.sound.effect_named(name, quiet, random.uniform(-0.7, 0.7))

    # ---- things to check when the game starts and once a minute --------------
    def life_checks(self, announce=False):
        self.finish_pending_requests()
        self.check_new_players()
        msg = self.check_daily_streak(announce=announce)
        for line in home_buying.autopay(self.data, today_str()):   # 2.39.0: payment plans
            self.notify(line)
        self.check_door_visitors()                                    # 2.40.0
        self.check_ai_missions()                                      # 2.42.0: before the hired bots leave
        voices = []
        for line in bots.update(self.data, self.my_homes(), voices=voices):   # 2.41.0: worker and cleaner bots
            self.notify(line)
        for line in voices[:2]:
            self.bot_say(line)
        self.refresh_bots()
        self.check_aigarage()
        self.check_pregnancy_updates()
        self.check_player_texts()
        sick = [p for p in self.data.get("pets", []) if (decay_pet(p) or True) and p["health"] < 40]
        for p in sick:
            key = f"sick_{p['name']}_{today_str()}"
            if key not in self.data.setdefault("pet_alerts", []):
                self.data["pet_alerts"] = (self.data["pet_alerts"] + [key])[-50:]
                self.notify(f"{p['name']} is not feeling well. Take {p['name']} to the vet (Alt+V).")
        self.save()
        return msg

    # ---- keyboard --------------------------------------------------------
    def on_switch_page(self, _nb, _page, num):
        tab = next((k for k, p in self.pages.items() if p is _page), "") if hasattr(self, "pages") else ""
        if hasattr(self, "data") and hasattr(self, "music"):
            self.update_music(tab)
        if hasattr(self, "data") and self.snd():
            arrive = music_world.TAB_ARRIVAL_SOUNDS.get(tab)
            if arrive:
                self.sound.effect_named(arrive, 0.5)
            else:
                self.sound.menu_click()
            key = tab.replace("bank_phone", "bank")
            if key in ("jobs", "store", "mall", "combat", "plane", "bank", "friends", "garage", "school", "jail", "court", "map"):
                scene_name = "mall_food_court" if (key == "mall" and self.data.get("mall_area", 0) % len(MALL_AREAS) == 3) else "page_" + key
                if scene_name == "page_mall" and self.mall_holiday():
                    scene_name = holidays.HOLIDAYS[self.mall_holiday()]["scene"]
                self.sound.scene(scene_name, 0.34, loop=True)
            elif key in ("pets", "build") and not self.trip:
                self.sound.scene("page_" + key, 0.3 if key == "pets" else 0.22, loop=True)
            elif key == "classes" and not self.trip:
                self.sound.scene("page_college", 0.2, loop=True)
            elif key == "library":
                bp = getattr(self, "book_player", None)
                if bp is not None and bp.playing:
                    self.sound.hush()          # the audiobook is the sound here
                else:
                    self.sound.scene("page_library", 0.28, loop=True)
            elif key in daily_life.TAB_SCENES and not self.trip:
                name, vol = daily_life.TAB_SCENES[key]
                self.sound.scene(name, vol, loop=True)
            elif key in CITY_SCENES and not self.trip:
                name, vol = CITY_SCENES[key]
                if key == "restaurants" and hasattr(self, "rest_combo"):
                    name = {"club": "club_music", "bar": "bar_crowd"}.get(self._venue()["kind"], "restaurant")
                elif key == "travel" and hasattr(self, "travel_combo"):
                    name = self._mode()["sounds"][0]
                self.sound.scene(name, vol, loop=True)
            elif key == "home" and not self.trip:
                self.room_sound(250)
            elif not self.trip:
                self.sound.scene(PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.26, loop=True)
            else:
                self.sound.hush()
        if self.trip and num != 0 and not self.paused:
            self.paused = True
            self.sound.silence()
            self.say("Paused while you look at another tab.", urgent=True)
        self.plan_greeting(tab)

    # ---------------------------------------------------------------- 2.21.0: tab greetings
    def plan_greeting(self, tab):
        """A light-hearted welcome a moment after walking into a tab (greetings.py)."""
        if self._greet_id:
            GLib.source_remove(self._greet_id)
            self._greet_id = 0
        if not tab or not hasattr(self, "greeter") or not hasattr(self, "data"):
            return
        if self.data["settings"].get("greetings", True) and self.greeter.due(tab):
            self._greet_id = GLib.timeout_add(greetings.DELAY_MS, self._greet, tab)

    def _greet(self, tab):
        self._greet_id = 0
        page = self.pages.get(tab)
        if (page is None or self.notebook.get_current_page() != self.notebook.page_num(page)
                or (self.trip and not self.paused) or not self.data["settings"].get("greetings", True)
                or not self.greeter.due(tab)):
            return False
        if self.speaker.busy():         # 2.41.0: self-voicing is still reading the tab
            self._greet_id = GLib.timeout_add(400, self._greet, tab)
            return False
        text, path = self.greeter.next(tab)
        if path and self.snd() and self.play_greeting(path):
            self.add_caption(text)      # the voice says it; the words are in Recent messages
        else:
            self.say(text, urgent=False)
        return False

    def play_greeting(self, path):
        self.stop_greeting()
        if Gst is None:
            return False
        pipe = Gst.ElementFactory.make("playbin", "greeting")
        if pipe is None:
            return False
        pipe.set_property("uri", "file://" + urllib.parse.quote(os.path.realpath(path)))
        pipe.set_property("volume", 0.9)
        bus = pipe.get_bus()
        bus.add_signal_watch()
        ref = weakref.ref(pipe)     # 2.29.5: holding the pipeline here kept it from ever being freed
        done = lambda *_a: GLib.idle_add(self.stop_greeting, ref()) if ref() is not None else None
        self._greet_hids = (bus.connect("message::eos", done), bus.connect("message::error", done))
        self.greet_pipe = pipe
        pipe.set_state(Gst.State.PLAYING)
        return True

    def stop_greeting(self, only=None):
        pipe = self.greet_pipe
        if pipe is not None and (only is None or only is pipe):
            self.greet_pipe = None
            bus = pipe.get_bus()
            for hid in getattr(self, "_greet_hids", ()):
                bus.disconnect(hid)
            self._greet_hids = ()
            bus.remove_signal_watch()
            pipe.set_state(Gst.State.NULL)
        return False

    def _task_owns_keys(self):
        """True while a step-by-step task is running on the tab you are looking at, and you are
        not typing in a text box. Then its keys go to the task, wherever the focus is on that tab."""
        t = getattr(self, "task", None)
        lab = getattr(self, f"task_label_{getattr(self, 'task_page', '')}", None)
        if t is None or lab is None:
            return False
        page = self.notebook.get_nth_page(self.notebook.get_current_page())
        if page is None or not lab.is_ancestor(page):
            return False
        return not isinstance(self.get_focus(), Gtk.Entry)

    def on_key(self, _w, ev):
        k = ev.keyval
        if k in (Gdk.KEY_Control_L, Gdk.KEY_Control_R):     # 2.41.0: Control alone stops the voice
            if self.speaker.busy():
                self.speaker.stop()
            return False
        if k == Gdk.KEY_F7:
            self.toggle_self_voice()
            return True
        if k == Gdk.KEY_F3:
            self._talk(self.voice.read_screen())
            return True
        if k == Gdk.KEY_F4:
            self._talk(getattr(self, "last_message", "") or "No message yet.")
            return True
        ctrl = bool(ev.state & Gdk.ModifierType.CONTROL_MASK)
        if not ctrl and not ev.state & Gdk.ModifierType.MOD1_MASK and self._task_owns_keys():
            if self._task_key(None, ev):
                return True
        if ev.state & Gdk.ModifierType.MOD1_MASK and k in (Gdk.KEY_p, Gdk.KEY_P):
            # 2.17.3: the plane moved to the Airport tab; Alt+P still takes you there.
            self.notebook.set_current_page(self.notebook.page_num(self.pages["travel"]))
            self.say("Airport, Plane, Train and Bus. Your own plane is at the bottom of this tab.")
            return True
        if k == Gdk.KEY_F2 or (ctrl and k in (Gdk.KEY_t, Gdk.KEY_T)):
            self.say_clock()
            return True
        shift = bool(ev.state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl and shift and k in (Gdk.KEY_g, Gdk.KEY_G, Gdk.KEY_m, Gdk.KEY_M, Gdk.KEY_a, Gdk.KEY_A, Gdk.KEY_b, Gdk.KEY_B,
                                    Gdk.KEY_d, Gdk.KEY_D, Gdk.KEY_h, Gdk.KEY_H):
            # 2.36.0: Ctrl+Shift+G Daily Goals, Ctrl+Shift+M Daily Missions, Ctrl+Shift+A Daily Achievements
            # 2.37.0: Ctrl+Shift+B Bowling Alley; 2.38.0: Ctrl+Shift+D Must Do Today
            if k in (Gdk.KEY_h, Gdk.KEY_H):
                self.open_ai_work("helis")
                return True
            tab = {"g": "dailygoals", "m": "dailymissions", "a": "dailyach",
                   "b": "bowling", "d": "mustdo"}[Gdk.keyval_name(Gdk.keyval_to_lower(k))]
            self.notebook.set_current_page(self.notebook.page_num(self.pages[tab]))
            return True
        if ctrl and k in (Gdk.KEY_o, Gdk.KEY_O):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["office"]))
            return True
        if ctrl and k in (Gdk.KEY_u, Gdk.KEY_U) and not isinstance(self.get_focus(), Gtk.Entry):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["cleaning"]))
            return True
        if ctrl and k in (Gdk.KEY_y, Gdk.KEY_Y):
            self.open_ai_work("workers")
            return True
        if ctrl and k in (Gdk.KEY_w, Gdk.KEY_W):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["workday"]))
            return True
        if ctrl and k in (Gdk.KEY_g, Gdk.KEY_G):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["gas"]))
            return True
        if ctrl and k in (Gdk.KEY_v, Gdk.KEY_V) and not isinstance(self.get_focus(), Gtk.Entry):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["vape"]))   # Ctrl+V still pastes in text boxes
            return True
        if ctrl and k in (Gdk.KEY_j, Gdk.KEY_J):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["coffee"]))
            return True
        if ctrl and k in (Gdk.KEY_b, Gdk.KEY_B):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["fleamarket"]))
            return True
        if ctrl and k in (Gdk.KEY_e, Gdk.KEY_E):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["market"]))
            return True
        if ctrl and k in (Gdk.KEY_k, Gdk.KEY_K):
            if not self.pages["children"].get_visible():
                self.say("The Children tab opens when you start your family: when a baby is on the way "
                         "or you have children.")
            else:
                self.notebook.set_current_page(self.notebook.page_num(self.pages["children"]))
            return True
        if ctrl and k in (Gdk.KEY_m, Gdk.KEY_M):
            self.toggle_music()
            return True
        if ctrl and k in (Gdk.KEY_l, Gdk.KEY_L):
            self.open_home_sub(1)
            return True
        if ctrl and k in (Gdk.KEY_p, Gdk.KEY_P):
            self.open_home_sub(2)
            return True
        if ctrl and k in (Gdk.KEY_h, Gdk.KEY_H):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["server"]))
            return True
        if ctrl and k in (Gdk.KEY_r, Gdk.KEY_R):
            # 2.33.0: Ctrl+R answers the door when someone is there, or opens Rooms and Visitors.
            if home_visits.at_door(self.data):
                self.answer_door()
            else:
                self.notebook.set_current_page(self.notebook.page_num(self.pages["rooms"]))
            return True
        if ctrl and k in (Gdk.KEY_i, Gdk.KEY_I) and not isinstance(self.get_focus(), Gtk.Entry):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["crafts"]))
            return True
        if ctrl and k in (Gdk.KEY_d, Gdk.KEY_D):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["goals"]))
            return True
        if ctrl and k in (Gdk.KEY_f, Gdk.KEY_F):
            self.notebook.set_current_page(self.notebook.page_num(self.pages["friends"]))
            self.player_search.grab_focus()
            self.say("Search players. Type a name or a city.")
            return True
        if k == Gdk.KEY_F1:
            self.notebook.set_current_page(self.notebook.page_num(self.pages["help"]))
            self.say(HELP_TEXT.split("\n\n")[0].replace("\n", " "))
            return True
        if k == Gdk.KEY_F6 and self.trip:
            self.notebook.set_current_page(0)
            self.road.grab_focus()
            self.say("Road focused. You can drive.")
            return True
        return False

    def on_road_key(self, _w, ev):
        t = self.trip
        k = ev.keyval
        if ev.state & (Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.CONTROL_MASK):
            return False
        if t is None:
            st = self._daily()["commute"]["stage"]
            keymap = {Gdk.KEY_w: "walk_in" if st == "at_vehicle" else "walk_out", Gdk.KEY_i: "get_in",
                      Gdk.KEY_n: "turn_off" if st == "running" else "start", Gdk.KEY_o: "get_out"}
            if k in keymap:
                self.commute_step(keymap[k])
                return True
            if k in (Gdk.KEY_d, Gdk.KEY_a):
                self.start_commute(k == Gdk.KEY_a)
                return True
            if k in (Gdk.KEY_k, Gdk.KEY_h):
                self.drive_all_steps("work" if k == Gdk.KEY_k else "home")
                return True
            if k in (Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_space):
                self.say("You are not driving yet. Press W to walk out to your vehicle, I to get in, N to start the engine, "
                         "then D to drive there or A for a quick drive. Your car drives itself. Choose where to go in Drive to.")
                return True
            return False
        if k in (Gdk.KEY_p, Gdk.KEY_P, Gdk.KEY_Escape):
            self.toggle_pause()
            return True
        if self.paused:
            if k in (Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_space):
                self.say("Paused. Press P to drive.")
                return True
            return False
        if k in (Gdk.KEY_o, Gdk.KEY_O):
            self.toggle_cab()
            return True
        if t.outside:
            walk_keys = {
                Gdk.KEY_Up: (0, -1), Gdk.KEY_w: (0, -1), Gdk.KEY_W: (0, -1),
                Gdk.KEY_Down: (0, 1), Gdk.KEY_s: (0, 1), Gdk.KEY_S: (0, 1),
                Gdk.KEY_Left: (-1, 0), Gdk.KEY_a: (-1, 0), Gdk.KEY_A: (-1, 0),
                Gdk.KEY_Right: (1, 0), Gdk.KEY_d: (1, 0), Gdk.KEY_D: (1, 0),
            }
            if k in walk_keys:
                dx, dy = walk_keys[k]
                moved, pan, msg = t.walk(dx, dy)
                if moved and self.snd():
                    # The passenger side is grass; everywhere else is tarmac.
                    self.sound.two_steps("grass_step" if self.trip.walk_x > 0 else "footstep", pan)
                self.say(msg)
                self.road.queue_draw()
                return True
            if k in (Gdk.KEY_g, Gdk.KEY_G):
                self.roadside_idx = int(t.pos // 150) % len(STREET_VEHICLES)
                self.breakin_vehicle(STREET_VEHICLES[self.roadside_idx])
                return True
            if k in (Gdk.KEY_t, Gdk.KEY_T):
                self.roadside_idx = int(t.pos // 150) % len(STREET_VEHICLES)
                self.hotwire_and_steal(STREET_VEHICLES[self.roadside_idx])
                return True
            if k in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down, Gdk.KEY_space, Gdk.KEY_h, Gdk.KEY_H):
                self.say("You are outside the vehicle. Arrow keys walk around, G breaks into a parked car, T hotwires it, or O gets back in.")
                return True
        if k in (Gdk.KEY_Up, Gdk.KEY_Page_Up, Gdk.KEY_Down, Gdk.KEY_Page_Down, Gdk.KEY_space,
                 Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_x, Gdk.KEY_X, Gdk.KEY_r, Gdk.KEY_R):
            # 2.23.0: no manual driving. The car drives itself.
            self.say("Your car drives itself to where you are going. Press 1 for speed, 3 for distance, 6 for the next sign, or P to pause.")
            return True
        if k in (Gdk.KEY_h, Gdk.KEY_H):
            if self.snd():
                vkind = "truck" if t.job.get("school") else self.active_sound_kind()
                self.sound.horn(vkind)
            if t.horn_cool <= 0:
                gap, c = t.gap_ahead()
                if c is not None and gap < 60 and c.lane != 0:
                    # the car ahead moves over if it can
                    for nl in (c.lane - 1, c.lane + 1):
                        if 0 <= nl < LANES and not t.lane_closed(nl, c.pos) and not any(
                                o.lane == nl and abs(o.pos - c.pos) < 25 for o in t.cars if o is not c) \
                                and not (nl == t.lane):
                            c.lane = nl
                            self.say(f"Honk! The {c.kind} moved over.", urgent=False)
                            if self.snd():
                                if c.kind != "lorry":
                                    self.sound.car_horn(-0.6 if nl < t.lane else 0.6)
                                self.sound.indicator(-1 if nl < t.lane else 1)
                            break
                t.horn_cool = 3
            return True
        if k in (Gdk.KEY_c, Gdk.KEY_C):
            self.say(self.info_law())
            return True
        if k in (Gdk.KEY_n, Gdk.KEY_N):
            self.phone_read_texts()
            return True
        if k in (Gdk.KEY_k, Gdk.KEY_K):
            self.do_smoke()
            return True
        if k in (Gdk.KEY_b, Gdk.KEY_B):
            self.do_drink()
            return True
        toggles = {Gdk.KEY_m: ("sounds", "Sound effects"), Gdk.KEY_e: ("engine", "Engine sound"),
                   Gdk.KEY_v: ("speech", "Spoken game messages")}
        if k in toggles or k in (Gdk.KEY_M, Gdk.KEY_E, Gdk.KEY_V):
            key, name = toggles[Gdk.keyval_to_lower(k)]
            self.switch_setting(key, not self.data["settings"][key])
            on = self.data["settings"][key]
            if key == "speech" and not self.voice_on():
                self.status.set_text(f"{name} off.")
            else:
                self.say(f"{name} {'on' if on else 'off'}.")
            return True
        if k in (Gdk.KEY_s, Gdk.KEY_S):
            self.save()
            self.say("Game saved.")
            return True
        if k in (Gdk.KEY_f, Gdk.KEY_F):
            j = t.job
            self.say(f"Taking {j['cargo']} from {self.data['city']} to {j['to']}, {j['km']} km. "
                     f"Pays {money(j['pay'])}.")
            return True
        if k == Gdk.KEY_8:
            self.say("Keys: your car drives itself. O get in or out of the cab when stopped, "
                     "Arrow keys outside walk, G break into car, T hotwire and steal, K smoke, B drink, "
                     "H horn, 1 speed, 2 fuel, 3 distance, 4 traffic, 5 time, 6 next sign, "
                     "7 damage and money, C wanted and handcuffs, F destination, M sounds, E engine, V voice, S save, P pause, F1 help.")
            return True
        info = {Gdk.KEY_1: self.info_speed, Gdk.KEY_2: self.info_fuel, Gdk.KEY_3: self.info_left,
                Gdk.KEY_4: self.info_traffic, Gdk.KEY_5: self.info_time, Gdk.KEY_6: self.info_next,
                Gdk.KEY_7: self.info_money}
        if k in info:
            self.say(info[k]())
            return True
        return False

    def snd(self):
        return self.data["settings"]["sounds"]

    def toggle_cab(self):
        t = self.trip
        if not t:
            return self.say("Start a job or driving lesson first.")
        if self.paused:
            return self.say("Paused. Press P first.")
        if not t.outside:
            if t.speed >= 1.0:
                return self.say("Wait until the car stops, at a red light or when you arrive, before you get out.")
            t.outside = True
            t.walk_x, t.walk_y = -1, 0
            if self.snd():
                self.sound.cab_open()
                self.sound.later(500, self.sound.footstep)
                self.sound.later(850, self.sound.cab_close)
            self.say("You open the cab door and step outside beside the driver door. "
                     "Use Arrow keys to walk around the truck, or press O to get back in.")
        else:
            t.outside = False
            if self.snd():
                self.sound.cab_open()
                self.sound.later(850, self.sound.cab_close)
                self.sound.later(1500, lambda: self.sound.effect_named("seat_belt"))
            self.say("You climb back into the cab and close the door. The car drives on by itself.")
        self.update_hud_labels()
        self.road.queue_draw()

    def toggle_pause(self):
        if not self.trip:
            return self.say("Nothing to pause.")
        self.paused = not self.paused
        if self.paused:
            self.sound.silence()
            if self.snd():
                self.sound.seq([660, 440], gap=120)
            self.say("Paused. Press P to carry on.")
        else:
            self.notebook.set_current_page(0)
            self.road.grab_focus()
            self.say("Driving again.")
        self.road.queue_draw()

    # ---- spoken info -----------------------------------------------------
    def info_speed(self):
        t = self.trip
        lim = t.limit_at(t.pos)
        return f"Speed {t.speed:.0f}, target {t.target:.0f}, limit {lim}, {t.zone_label(t.pos)}."

    def info_fuel(self):
        t = self.trip
        km = t.fuel / (t.stats["lpk"] * (0.6 + 0.8 * t.weight) * 0.85)
        st = [s - t.pos for s in t.stations if s > t.pos]
        extra = f" Next fuel station in {Trip.round_dist(st[0])}." if st else " No more fuel stations."
        return f"Fuel {t.fuel:.0f} litres, about {km:.1f} km of driving.{extra}"

    def info_left(self):
        t = self.trip
        return f"{Trip.round_dist(max(0, t.length - t.pos))} to {t.job['to']}. Stop there to arrive."

    def info_traffic(self):
        t = self.trip
        parts = [f"You are in the {SIDE_NAMES[t.lane]}."]
        gap, c = t.gap_ahead()
        if c is not None and gap < 250:
            parts.append(f"A {c.kind} ahead in {gap:.0f} metres going {c.speed:.0f}.")
        else:
            parts.append("Your lane is clear ahead.")
        for side, lane in (("left", t.lane - 1), ("right", t.lane + 1)):
            if 0 <= lane < LANES:
                if t.lane_closed(lane, t.pos + 30):
                    parts.append(f"The {side} lane is closed.")
                    continue
                b = t.beside(lane)
                if b:
                    parts.append(f"A {b.kind} is beside you on the {side}.")
                else:
                    ahead = t.car_ahead(lane, t.pos)
                    if ahead and ahead.pos - t.pos < 120:
                        parts.append(f"{side.capitalize()} lane: {ahead.kind} {ahead.pos - t.pos:.0f} metres ahead.")
                    else:
                        parts.append(f"{side.capitalize()} lane is clear.")
        return " ".join(parts)

    def info_time(self):
        t = self.trip
        if t.job.get("commute"):
            return f"You have been driving {self.fmt_time(t.elapsed)}. {daily_life.time_words(daily_life.game_now(self.data))}."
        rem = t.job["deadline"] - t.elapsed
        if rem >= 0:
            return f"{self.fmt_time(rem)} left."
        return f"You are {self.fmt_time(-rem)} over time."

    def info_next(self):
        t = self.trip
        nxt = [u for u in t.upcoming() if u[0] > 0][:2]
        if not nxt:
            return "Nothing ahead."
        return " Then ".join(f"{text} in {Trip.round_dist(d)}." for d, _k, text in nxt)

    def info_money(self):
        t = self.trip
        return (f"Vehicle damage {t.damage_truck + self.data['damage']:.0f} percent. Fines this trip {money(t.fines)}. "
                f"You have {money(self.data['money'])}.")

    def info_law(self):
        law = self.data["law"]
        cuff = "Handcuffs locked on wrists" if law.get("handcuffed") else "No handcuffs"
        return (
            f"Wanted level {law.get('wanted', 0)} of 3. {cuff}. "
            f"Tickets due {money(law.get('tickets', 0))}. "
            f"Vehicles passed {law.get('passed', 0)}, stolen {law.get('stolen', 0)}."
        )

    # ---- on the road -----------------------------------------------------
    def try_refuel(self):
        t = self.trip
        ok, msg = t.can_refuel()
        if not ok:
            return self.say(msg)
        need = self.tank_size() - t.fuel
        electric = self.is_electric_now() and not t.job.get("school")
        price = market.CHARGE_PRICE if electric else FUEL_PRICE
        litres = min(need, max(0, self.data["money"]) / price)
        if litres < 1:
            return self.say(("Your battery is full." if electric else "Your tank is full.") if need < 1
                            else ("You cannot afford to charge." if electric else "You cannot afford fuel."))
        cost = litres * price
        self.data["money"] -= cost
        t.fuel += litres
        t.fuel_cost += cost
        t.refuelling = 4.0
        if self.snd():
            self.sound.air_brake()
            if electric:
                self.sound.later(700, lambda: self.sound.effect_named("dealer_lock", 0.7))
            else:
                self.sound.later(700, self.sound.glug)
        t.target = 0
        t.speed = 0
        self.say(f"Pulling in at the charging station. Charging for {money(cost)}. Please wait." if electric
                 else f"Pulling in. Filling {litres:.0f} litres for {money(cost)}. Please wait.")

    def tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        self.speaker.pump()
        try:
            self.voice.tick(now)
            self._bot_tick()
        except Exception as e:          # speech must never stop the game's clock
            if str(e) != getattr(self, "_voice_error", None):
                self._voice_error = str(e)
                print("self-voicing:", repr(e), file=sys.stderr)
        self.life_timer = getattr(self, "life_timer", 0.0) + dt
        if self.life_timer >= 60 and self.data.get("driver"):
            self.life_timer = 0.0
            msg = self.life_checks(announce=False)
            if msg and not self.trip:
                self.say(msg, urgent=False)
            if not self.trip:
                self.refresh_pets()
                self.refresh_pregnancy()
                self.refresh_build()
        self.everyday_tick(dt)
        self.daily_tick(dt)
        law = self.data["law"]
        if law.get("in_jail") and law.get("jail_seconds", 0) > 0:
            self.jail_tick_acc += dt
            if self.jail_tick_acc >= 1.0:
                secs = int(self.jail_tick_acc)
                self.jail_tick_acc -= secs
                law["jail_seconds"] = max(0, int(law["jail_seconds"]) - secs)
                if law["jail_seconds"] == 0:
                    self._clear_custody()
                    if self.snd():
                        self.sound.handcuff_unlock()
                        self.sound.later(350, self.sound.jail_door)
                    self.save()
                    self.refresh_all()
                    self.say("Jail sentence completed! Guard unlocked your cell door and handcuffs.")
                else:
                    self.refresh_jail()
        t = self.trip
        if t is None or self.paused:
            return True
        events = []
        t.update(dt, events)
        self.handle_events(events)
        if self.trip is None:
            return True
        s = self.data["settings"]
        vkind = "truck" if t.job.get("school") else self.active_sound_kind()
        self.sound.engine(t.speed, getattr(t, "throttle", 0), s["engine"] and s["sounds"] and not t.outside, vkind)
        if s["sounds"]:
            self.traffic_sounds(dt)
            self.weather_sounds(dt)
        self.hud_timer += dt
        if self.hud_timer > 0.25:
            self.hud_timer = 0
            self.update_hud_labels()
        self.road.queue_draw()
        return True

    rain_timer = 0.0
    thunder_timer = 15.0
    last_zone = ""

    def weather_sounds(self, dt):
        """Maintain constant seamless weather, outdoor, and road natural scape soundscapes."""
        t = self.trip
        zone = t.zone_label(t.pos)
        self.last_zone = zone
        if t.rain:
            self.sound.scene("rain", 0.42 if t.outside else 0.22, loop=True)
            self.thunder_timer -= dt
            if self.thunder_timer <= 0:
                self.sound.effect_named("thunder", 0.4, random.uniform(-0.7, 0.7))
                self.thunder_timer = random.uniform(30, 70)
        elif t.outside:
            self.sound.scene("outdoors", 0.38, loop=True)
        else:
            if zone == "town":
                self.sound.scene("place_city", 0.22, loop=True)
            elif zone == "village":
                self.sound.scene("place_farm", 0.22, loop=True)
            else:
                self.sound.scene(PLACE_SOUNDS.get(self.data["city"], "outdoors"), 0.18, loop=True)

    def traffic_sounds(self, dt):
        t = self.trip
        self.beep_timer -= dt
        self.side_timer -= dt
        gap, c = t.gap_ahead()
        if c is not None and gap < 90 and (t.speed - c.speed > -3 or gap < 30):
            interval = max(0.09, min(0.9, gap / 90.0))
            if self.beep_timer <= 0:
                self.sound.tone(500 + (90 - gap) * 9, 55)
                self.beep_timer = interval
        if self.side_timer <= 0:
            self.side_timer = 0.8
            for d in (-1, 1):
                c = t.beside(t.lane + d)
                if c is not None:
                    self.sound.side_vehicle(d, c.kind)
                    break

    def handle_events(self, events):
        t = self.trip
        s = self.data["settings"]
        for kind, text in events:
            if kind == "crash":
                if s["sounds"]:
                    self.sound.crash()
                    self.sound.later(650, lambda: self.sound.tone(220, 300, 0, 0.3))
                self.say(text)
            elif kind == "gear":
                if s["sounds"] and s["engine"]:
                    self.sound.gear()
            elif kind == "lowfuel":
                if s["sounds"]:
                    self.sound.warning()
                self.say(text)
            elif kind == "fine":
                if s["sounds"]:
                    self.sound.flash()
                self.say(text)
                if t.speed > t.limit_at(t.pos) + 25:
                    if self.raise_heat(1, "excessive speeding", "Reckless Speeding", 300, 20):
                        return
            elif kind == "passed":
                pan, msg = text
                self.data["law"]["passed"] = int(self.data["law"].get("passed", 0)) + 1
                if s["sounds"]:
                    self.sound.pass_whoosh(pan)
                self.say(msg, urgent=False)
            elif kind == "pass_reckless":
                pan, msg = text
                self.data["law"]["passed"] = int(self.data["law"].get("passed", 0)) + 1
                if s["sounds"]:
                    self.sound.pass_whoosh(pan)
                self.say(msg, urgent=True)
                if self.raise_heat(1, "reckless passing", "Reckless Passing", 250, 15):
                    return
            elif kind == "light_warn":
                if s["sounds"]:
                    self.sound.warning()
                self.say(text, urgent=True)
            elif kind == "light_green":
                if s["sounds"]:
                    self.sound.chime()
                self.say(text, urgent=False)
            elif kind == "light_fine":
                if s["sounds"]:
                    self.sound.flash()
                self.say(text, urgent=True)
                if self.raise_heat(1, "running a red light", "Red Light Violation", 200, 15):
                    return
            elif kind == "camera_ok":
                if s["chatty"]:
                    self.say(text, urgent=False)
            elif kind in ("ahead", "limit", "fuelhere"):
                if s["chatty"] or kind != "ahead":
                    if s["sounds"]:
                        self.sound.ding()
                    self.say(text, urgent=kind != "ahead")
            elif kind == "missed":
                self.say(text)
            elif kind == "auto_refuel":
                self.try_refuel()
            elif kind == "refuelled":
                if s["sounds"]:
                    self.sound.chime()
                self.say(f"Tank full: {t.fuel:.0f} litres. Back on the road.")
            elif kind == "empty":
                self.out_of_fuel()
            elif kind == "arrived":
                self.finish_trip()
                return

    def out_of_fuel(self):
        t = self.trip
        cost = 300
        litres = min(self.tank_size() * 0.25, self.tank_size() - t.fuel)
        self.data["money"] -= cost + litres * FUEL_PRICE
        t.fuel += litres
        t.fuel_cost += cost + litres * FUEL_PRICE
        t.elapsed += 90
        t.towed = False
        self.say(f"Out of fuel! Roadside help brought {litres:.0f} litres for "
                 f"{money(cost + litres * FUEL_PRICE)} and you lost 90 seconds. Set your speed again.")

    def finish_trip(self):
        t = self.trip
        job = t.job
        if job.get("gig"):
            self.data["fuel"] = t.fuel
            self.data["damage"] = min(100, self.data["damage"] + t.damage_truck)
            self.data["stats"]["km"] += job["km"]
            self.data["stats"]["fines"] += t.fines
            self.data["money"] -= t.fines
            self.trip = None
            self.sound.silence()
            text = rides_food.finish_gig(self.data, job, t.fines)
            self.track("gig")
            if t.fines:
                text += f" Fines {money(t.fines)}."
            if self.data["settings"]["sounds"]:
                self.sound.air_brake()
                self.sound.later(800, self.sound.cash)
            self.save()
            self.refresh_all()
            self.say(text)
            return
        self.track("trip")
        if job.get("commute"):
            self.data["fuel"] = t.fuel
            self.data["damage"] = min(100, self.data["damage"] + t.damage_truck)
            self.trip = None
            self.sound.silence()
            if self.data["settings"]["sounds"]:
                kind = self.active_sound_kind()
                self.sound.engine(0, 0, self.data["settings"]["engine"], kind)
            return self._arrive(job, t.crashes, t.fines)
        if job.get("school"):
            sc = self.data["school"]
            item = job["school"]
            passed = (t.crashes == 0 and t.fines == 0)
            lines = [f"Finished {item['title']}."]
            if t.crashes:
                lines.append(f"You had {t.crashes} crash{'es' if t.crashes != 1 else ''}.")
            if t.fines:
                lines.append(f"You got {money(t.fines)} in speeding fines.")
            self.trip = None
            self.sound.silence()
            if passed:
                already = sc.get("cdl", False) if item["id"] == "cdl" else (item["id"] in sc.get("lessons", []))
                if item["id"] == "cdl":
                    sc["cdl"] = True
                    lines.append("You passed the CDL Road Test and earned your CDL Certificate!")
                else:
                    if item["id"] not in sc["lessons"]:
                        sc["lessons"].append(item["id"])
                    lines.append("Lesson passed!")
                if not already:
                    self.data["money"] += item["reward"]
                    lines.append(f"Earned {money(item['reward'])} training bonus.")
                if self.data["settings"]["sounds"]:
                    self.sound.air_brake()
                    self.sound.later(800, self.sound.fanfare)
                    self.sound.later(1800, self.sound.cash)
            else:
                lines.append("Finish with zero crashes and zero fines to pass. Try again from Driving School, Alt+L.")
                if self.data["settings"]["sounds"]:
                    self.sound.air_brake()
                    self.sound.later(800, self.sound.warning)
            self.save()
            self.refresh_all()
            return self.say(" ".join(lines))
        pay = job["pay"]
        lines = [f"Delivered {job['cargo']} to {job['to']}!"]
        late = t.elapsed - job["deadline"]
        bonus = 0
        if late <= 0:
            bonus = int(pay * 0.2)
            lines.append(f"On time bonus {money(bonus)}.")
            self.data["stats"]["on_time"] += 1
        else:
            cut = min(0.5, late / 10 * 0.02)
            lines.append(f"{self.fmt_time(late)} late, pay cut {cut * 100:.0f} percent.")
            pay = int(pay * (1 - cut))
        cargo_cut = int(pay * t.damage_cargo / 100)
        if cargo_cut:
            lines.append(f"Cargo damage costs {money(cargo_cut)}.")
        if t.fines:
            lines.append(f"Speeding fines {money(t.fines)}.")
        total = pay + bonus - cargo_cut - t.fines
        lines.append(f"You earned {money(total)}.")
        self.data["money"] += total
        self.data["city"] = job["to"]
        self.data["fuel"] = t.fuel
        self.data["damage"] = min(100, self.data["damage"] + t.damage_truck)
        st = self.data["stats"]
        st["deliveries"] += 1
        st["km"] += job["km"]
        st["earned"] += max(0, total)
        st["fines"] += t.fines
        st["crashes"] += t.crashes
        if self.data["damage"] > 40:
            lines.append(f"Your truck is {self.data['damage']:.0f} percent damaged. Visit the Garage.")
        nxt = [tr for i, tr in enumerate(TRUCKS) if i not in self.data["owned"]]
        if nxt and self.data["money"] >= nxt[0][2]:
            lines.append(f"You can afford the {nxt[0][0]} at the Garage!")
        lines.append(f"You now have {money(self.data['money'])}. Press Alt+J for new jobs.")
        self.trip = None
        self.sound.silence()
        if self.data["settings"]["sounds"]:
            self.sound.air_brake()
            self.sound.later(800, self.sound.fanfare)
            self.sound.later(1800, self.sound.cash)
            self.room_sound(3000)
        self.new_jobs()
        self.save()
        self.refresh_all()
        self.say(" ".join(lines))

    def on_destroy(self, *_):
        self.server_shutdown()
        if hasattr(self, "music"):
            self.music.stop()
        if hasattr(self, "greeter"):
            self.stop_greeting()
        if hasattr(self, "book_player"):
            self._library_save_place()
            self.book_player.stop()
        if self.trip:
            if not self.trip.job.get("school"):
                # keep the fuel you have
                self.data["fuel"] = self.trip.fuel
        write_save(self.data)
        self.speaker.stop()
        self.sound.shutdown()


class TruckApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.sonagroop.OpenWorld")

    def do_activate(self):
        win = self.get_active_window() or TruckWindow(self)
        win.present()


if __name__ == "__main__":
    sys.exit(TruckApp().run(sys.argv))
