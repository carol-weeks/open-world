"""Open World 2.14.0: the Library (free LibriVox audiobooks), the Marina and Yacht Club, the Arcade,
written license tests (driver's license, CDL, boating, ship captain), a liquor store and a spa at the mall,
and fully stocked stores.

Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. AGPL-3.0.
No GTK here, so the rules can be tested and shared with the phone and Windows version.
"""

import random
import urllib.parse

VERSION = "2.14.0"

# ---------------------------------------------------------------------------
# Written license tests: 6 multiple-choice questions, 4 right to pass.
# Each question: [question, right answer, wrong, wrong, wrong].
# ---------------------------------------------------------------------------
TEST_QUESTIONS = 6
TEST_PASS = 4
LICENSE_TESTS = {
    "drivers": {"name": "Driver's License", "fee": 35, "questions": [
        ["What does a red octagon sign mean?", "Stop completely", "Slow down", "Yield to traffic", "No parking"],
        ["What should you do when a school bus has its red lights flashing and stop arm out?", "Stop and wait until it moves",
         "Pass on the left slowly", "Honk and pass", "Speed up"],
        ["What does a yellow traffic light mean?", "Prepare to stop; the light is about to turn red", "Speed up to beat it",
         "Go if no one is coming", "Turn right only"],
        ["When must you wear a seat belt?", "Every time you drive or ride", "Only on highways", "Only at night", "Only on long trips"],
        ["What is a safe following distance in good weather?", "At least three seconds behind the car ahead", "One car length",
         "Touching distance", "It does not matter"],
        ["Who has the right of way at a crosswalk?", "People walking in the crosswalk", "The fastest car", "Trucks", "Whoever honks first"],
        ["What should you do if an ambulance comes up behind you with lights and siren on?", "Pull to the right and stop",
         "Speed up", "Stop in the middle of the road", "Ignore it"],
        ["Is it legal to drive after drinking alcohol?", "No, never drink and drive", "Yes, after one drink", "Yes, if you drive slowly",
         "Yes, at night"],
        ["What does a solid yellow line on your side of the road mean?", "Do not pass", "Passing is allowed", "Parking is allowed",
         "Bike lane"],
        ["When may you use your phone to text while driving?", "Never; pull over and park first", "At red lights",
         "On empty roads", "When driving slowly"],
    ]},
    "cdl": {"name": "Commercial Driver's License (CDL)", "fee": 120, "questions": [
        ["Which lane and speed do you need to refuel at a highway fuel station?", "Right lane at 40 km/h or less, then press R",
         "Left lane at 80 km/h", "Middle lane at full speed", "Any lane at any speed"],
        ["When roadworks appear ahead, which lane is closed and what is the safe limit?", "Left lane closed, limit 60 km/h",
         "Right lane closed, limit 90 km/h", "All lanes open", "No limit"],
        ["Why brake gently with fragile cargo?", "Hard braking can damage fragile cargo", "It repairs the truck", "It doubles your pay",
         "It saves time"],
        ["What must a truck driver do before every trip?", "A pre-trip inspection of brakes, tires, lights and load",
         "Nothing", "Wash the truck", "Turn up the radio"],
        ["How should a heavy truck take a downhill grade?", "Slow down before the hill and use a lower gear", "Coast in neutral",
         "Speed up", "Ride the brakes the whole way"],
        ["What is a truck's blind spot called in front, behind and beside it?", "The no-zone", "The safe zone", "The fast lane",
         "The shoulder"],
        ["What do air brakes need before you drive?", "Full air pressure", "Empty tanks", "Hot tires", "A full fuel tank only"],
        ["What happens if you pass a speed camera above the limit?", "You get a speeding fine", "Nothing", "Extra time",
         "A bonus"],
        ["Hazardous cargo needs what on the truck?", "Placards that show the hazard", "Nothing special", "Bright paint",
         "A second driver"],
    ]},
    "boating": {"name": "Boating License", "fee": 50, "questions": [
        ["What must every person on a small boat have?", "A life jacket that fits", "A fishing rod", "Sunglasses", "A radio"],
        ["Which side of a boat is port?", "The left side when facing the front", "The right side", "The back", "The front"],
        ["What color light shows a boat's right, or starboard, side at night?", "Green", "Red", "Blue", "Yellow"],
        ["What does a no-wake zone mean?", "Go slowly so you make no waves", "Go fast", "No swimming", "No fishing"],
        ["Two boats are heading straight at each other. What should both do?", "Turn to the right, or starboard",
         "Both turn left", "Speed up", "Stop and drift"],
        ["Before going out on the water, you should:", "Check the weather and tell someone your plan", "Skip the weather",
         "Leave your phone at home", "Fill the boat with extra people"],
        ["Is it safe to run a boat after drinking alcohol?", "No, it is as dangerous and illegal as drunk driving",
         "Yes, on a lake", "Yes, if slow", "Yes, at night"],
        ["What is the front of a boat called?", "The bow", "The stern", "The keel", "The hull"],
    ]},
    "captain": {"name": "Ship Captain's License", "fee": 400, "questions": [
        ["What is the back of a ship called?", "The stern", "The bow", "The mast", "The deck"],
        ["What does one long blast of a ship's horn mean when leaving a dock?", "I am leaving the dock, watch out",
         "Hello friends", "Stop the engines", "Lunch time"],
        ["Which radio channel is used for distress calls on boats?", "VHF channel 16", "Channel 1", "Channel 99", "FM 101"],
        ["What should a captain check before every voyage?", "Weather, fuel, safety gear and the crew list",
         "Only the menu", "Nothing", "The music"],
        ["Mayday said three times means:", "A life-threatening emergency", "All is well", "Arriving at port", "Fish caught"],
        ["How many life jackets must a passenger ship carry?", "One for every person on board", "One for the captain",
         "Half the passengers", "None"],
        ["When should a captain sound the general alarm?", "In an emergency like fire or flooding", "At lunch",
         "When leaving port", "Never"],
        ["What is a ship's speed measured in?", "Knots", "Miles per gallon", "Kilowatts", "Feet"],
    ]},
}


def license_test(kind, rng=None):
    """Six questions for a license test, each with 4 shuffled options and the right answer's index."""
    rng = rng or random
    pool = list(LICENSE_TESTS[kind]["questions"])
    rng.shuffle(pool)
    out = []
    for q in pool[:TEST_QUESTIONS]:
        order = [0, 1, 2, 3]
        rng.shuffle(order)
        out.append({"q": q[0], "options": [q[1 + i] for i in order], "answer": order.index(0)})
    return out


def grade_test(questions, choices):
    right = sum(1 for q, c in zip(questions, choices) if c == q["answer"])
    return right, right >= TEST_PASS


def has_license(d, kind):
    if kind == "cdl":
        return bool(d.get("school", {}).get("cdl"))
    return bool(d.get("licenses", {}).get(kind))


def grant_license(d, kind):
    if kind == "cdl":
        d["school"]["cdl"] = True
        d["school"]["written"] = True
    else:
        d.setdefault("licenses", {})[kind] = True


# ---------------------------------------------------------------------------
# The Library: free public-domain audiobooks from LibriVox, kept by the Internet Archive.
# ---------------------------------------------------------------------------
LIBRARY_NAME = "Open World Public Library"
SHELF = [
    {"id": "pride_and_prejudice_librivox", "title": "Pride and Prejudice", "author": "Jane Austen", "genre": "classic"},
    {"id": "adventures_holmes", "title": "The Adventures of Sherlock Holmes", "author": "Sir Arthur Conan Doyle", "genre": "mystery"},
    {"id": "alice_in_wonderland_librivox", "title": "Alice's Adventures in Wonderland", "author": "Lewis Carroll", "genre": "children"},
    {"id": "treasure_island_ap_librivox", "title": "Treasure Island", "author": "Robert Louis Stevenson", "genre": "adventure"},
    {"id": "wizard_of_oz", "title": "The Wonderful Wizard of Oz", "author": "L. Frank Baum", "genre": "children"},
    {"id": "little_women_0711_librivox", "title": "Little Women", "author": "Louisa May Alcott", "genre": "classic"},
    {"id": "anne_greengables_librivox", "title": "Anne of Green Gables", "author": "Lucy Maud Montgomery", "genre": "classic"},
    {"id": "secret_garden_librivox", "title": "The Secret Garden", "author": "Frances Hodgson Burnett", "genre": "children"},
    {"id": "peter_pan_0707_librivox", "title": "Peter Pan", "author": "J. M. Barrie", "genre": "children"},
    {"id": "blackbeauty_librivox", "title": "Black Beauty: The Autobiography of a Horse", "author": "Anna Sewell", "genre": "children"},
    {"id": "tom_sawyer_librivox", "title": "The Adventures of Tom Sawyer", "author": "Mark Twain", "genre": "adventure"},
    {"id": "huck_finn_librivox", "title": "Adventures of Huckleberry Finn", "author": "Mark Twain", "genre": "adventure"},
    {"id": "moby_dick_librivox", "title": "Moby Dick, or the Whale", "author": "Herman Melville", "genre": "adventure"},
    {"id": "frankenstein_shelley", "title": "Frankenstein", "author": "Mary W. Shelley", "genre": "spooky"},
    {"id": "dracula_librivox", "title": "Dracula", "author": "Bram Stoker", "genre": "spooky"},
    {"id": "jane_eyre_ver03_0809_librivox", "title": "Jane Eyre", "author": "Charlotte Brontë", "genre": "classic"},
    {"id": "A_Christmas_Carol", "title": "A Christmas Carol", "author": "Charles Dickens", "genre": "classic"},
    {"id": "robinson_crusoe_librivox", "title": "Robinson Crusoe", "author": "Daniel Defoe", "genre": "adventure"},
    {"id": "around_the_world_in_eighty_days_0908_librivox", "title": "Around the World in Eighty Days", "author": "Jules Verne", "genre": "adventure"},
    {"id": "20000_leagues_under_the_seas_librivox", "title": "Twenty Thousand Leagues Under the Sea", "author": "Jules Verne", "genre": "adventure"},
    {"id": "jungle_book_mh_0808_librivox", "title": "The Jungle Book", "author": "Rudyard Kipling", "genre": "children"},
    {"id": "heidi_solo_librivox", "title": "Heidi", "author": "Johanna Spyri", "genre": "children"},
    {"id": "pollyanna-1_pc_librivox", "title": "Pollyanna", "author": "Eleanor H. Porter", "genre": "children"},
    {"id": "aesop_fables_volume_one_librivox", "title": "Aesop's Fables, Volume 1 (Fables 1-25)", "author": "Aesop", "genre": "children"},
    {"id": "call_of_the_wild", "title": "The Call of the Wild", "author": "Jack London", "genre": "adventure"},
    {"id": "great_expectations_mfs_0812_librivox", "title": "Great Expectations", "author": "Charles Dickens", "genre": "classic"},
    {"id": "timemachine_sjm_librivox", "title": "The Time Machine", "author": "H. G. Wells", "genre": "science fiction"},
    {"id": "war_worlds_solo_librivox", "title": "War of the Worlds", "author": "H.G. Wells", "genre": "science fiction"},
    {"id": "hound_baskervilles_librivox", "title": "The Hound of the Baskervilles", "author": "Sir Arthur Conan Doyle", "genre": "mystery"},
    {"id": "psalms_kjv_1202_librivox", "title": "The Book of Psalms", "author": "King James Version", "genre": "faith"},
    {"id": "pilgrims_progress_librivox", "title": "The Pilgrim's Progress", "author": "John Bunyan", "genre": "faith"},
    {"id": "wind_in_the_willows_collab_librivox", "title": "The Wind in the Willows", "author": "Kenneth Grahame", "genre": "children"},
    {"id": "swiss_family_robinson_librivox", "title": "The Swiss Family Robinson", "author": "Johann David Wyss", "genre": "adventure"}
]
SEARCH_URL = "https://archive.org/advancedsearch.php"
META_URL = "https://archive.org/metadata/"
AUDIO_FORMATS = ["VBR MP3", "128Kbps MP3", "64Kbps MP3"]  # best quality first


def search_url(query, rows=25):
    q = " ".join(str(query).split())
    words = " ".join(w for w in q.replace('"', " ").split())
    params = [("q", f"collection:librivoxaudio AND (title:({words}) OR creator:({words}))"),
              ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "creator"), ("sort[]", "downloads desc"),
              ("rows", str(rows)), ("output", "json")]
    return SEARCH_URL + "?" + urllib.parse.urlencode(params)


def parse_search(result):
    books = []
    for d in result.get("response", {}).get("docs", []):
        cr = d.get("creator", "Unknown author")
        cr = cr[0] if isinstance(cr, list) and cr else cr
        title = d.get("title", "")
        title = title[0] if isinstance(title, list) and title else title
        if d.get("identifier") and title:
            books.append({"id": d["identifier"], "title": str(title), "author": str(cr), "genre": "search"})
    return books


def _secs(v):
    try:
        if ":" in str(v):
            parts = [float(p) for p in str(v).split(":")]
            s = 0.0
            for p in parts:
                s = s * 60 + p
            return int(s)
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def chapters(meta):
    """The book's chapters, in order, with the best-quality MP3 for each."""
    files = meta.get("files", [])
    server = meta.get("d1") or meta.get("server") or "archive.org"
    item = meta.get("metadata", {}).get("identifier") or meta.get("dir", "").rsplit("/", 1)[-1]
    for fmt in AUDIO_FORMATS:
        picked = [f for f in files if f.get("format") == fmt and f.get("name", "").lower().endswith(".mp3")]
        if picked:
            break
    else:
        return []

    def order(f):
        t = str(f.get("track", "")).split("/")[0]
        return (int(t) if t.isdigit() else 9999, f.get("name", ""))
    out = []
    for i, f in enumerate(sorted(picked, key=order)):
        name = f["name"]
        out.append({"title": f.get("title") or f"Chapter {i + 1}",
                    "url": f"https://archive.org/download/{item}/{urllib.parse.quote(name)}",
                    "seconds": _secs(f.get("length"))})
    return out


def time_text(seconds):
    seconds = int(max(0, seconds))
    h, m, s = seconds // 3600, seconds % 3600 // 60, seconds % 60
    return f"{h} hour{'s' if h != 1 else ''} {m} minute{'s' if m != 1 else ''}" if h else \
        f"{m} minute{'s' if m != 1 else ''} {s} second{'s' if s != 1 else ''}"


def new_library():
    return {"bookmarks": {}, "finished": [], "listened_seconds": 0, "last_book": "", "card": False}


def bookmark(lib, book, chapter, seconds):
    lib["bookmarks"][book["id"]] = {"title": book["title"], "author": book["author"], "chapter": int(chapter),
                                    "seconds": int(max(0, seconds))}
    lib["last_book"] = book["id"]


# ---------------------------------------------------------------------------
# The Marina and Yacht Club.
# ---------------------------------------------------------------------------
MARINA_NAME = "Harbor Point Marina and Yacht Club"
YACHT_CLUB_FEE = 5000
BOATS = [
    {"id": "kayak", "name": "Sea Kayak", "size": "small", "price": 900, "license": None, "fuel": 0, "work": 0,
     "about": "A two-seat kayak you paddle yourself. Quiet and close to the water."},
    {"id": "paddleboard", "name": "Stand-Up Paddleboard", "size": "small", "price": 600, "license": None, "fuel": 0, "work": 0,
     "about": "Stand and paddle across calm water. Great exercise."},
    {"id": "jetski", "name": "Jet Ski", "size": "small", "price": 9500, "license": "boating", "fuel": 25, "work": 0,
     "about": "A fast personal watercraft for two."},
    {"id": "fishing", "name": "Bass Fishing Boat", "size": "small", "price": 22000, "license": "boating", "fuel": 40, "work": 260,
     "about": "A low boat with rod holders and a live well. Catch fish to sell."},
    {"id": "pontoon", "name": "Pontoon Party Boat", "size": "medium", "price": 34000, "license": "boating", "fuel": 45, "work": 300,
     "about": "A flat, roomy boat for ten friends, with shade and a grill."},
    {"id": "sailboat", "name": "Cruising Sailboat", "size": "medium", "price": 48000, "license": "boating", "fuel": 10, "work": 340,
     "about": "A 30-foot sailboat with a small cabin. Listen to the wind fill the sails."},
    {"id": "speedboat", "name": "Speedboat", "size": "medium", "price": 65000, "license": "boating", "fuel": 70, "work": 380,
     "about": "A sleek speedboat for waterskiing and tubing."},
    {"id": "cruiser", "name": "Cabin Cruiser", "size": "large", "price": 140000, "license": "boating", "fuel": 110, "work": 600,
     "about": "A 40-foot boat with two cabins, a galley and a flybridge."},
    {"id": "yacht", "name": "Luxury Yacht", "size": "large", "price": 850000, "license": "captain", "fuel": 300, "work": 2200,
     "about": "A 70-foot yacht with a crew, a hot tub and guest cabins. Charter it out for big money."},
    {"id": "trawler", "name": "Commercial Fishing Trawler", "size": "ship", "price": 420000, "license": "captain", "fuel": 260, "work": 1800,
     "about": "A working ship that brings home tons of fish."},
    {"id": "tugboat", "name": "Harbor Tugboat", "size": "ship", "price": 520000, "license": "captain", "fuel": 220, "work": 1900,
     "about": "A powerful little ship that guides big ships into port."},
    {"id": "ferry", "name": "Passenger Ferry", "size": "ship", "price": 1200000, "license": "captain", "fuel": 380, "work": 3200,
     "about": "Carries 300 passengers and cars across the bay."},
    {"id": "cargo_ship", "name": "Cargo Ship", "size": "ship", "price": 4500000, "license": "captain", "fuel": 900, "work": 9000,
     "about": "A giant ship that carries containers to faraway ports."},
    {"id": "superyacht", "name": "Superyacht", "size": "ship", "price": 12000000, "license": "captain", "fuel": 1500, "work": 15000,
     "about": "A 200-foot floating palace with a helipad and a pool."},
]
FUN_TRIPS = [
    {"id": "sunset", "name": "Sunset cruise", "mental": 15, "energy": -5,
     "text": "The sun sank into the water in orange and pink while the waves rocked you gently."},
    {"id": "island", "name": "Picnic on Gull Island", "mental": 18, "energy": -8,
     "text": "You anchored at Gull Island, ate sandwiches on the sand and listened to the gulls."},
    {"id": "swim", "name": "Swim and float in the cove", "mental": 12, "energy": -10, "health": 6,
     "text": "You jumped into the cool, clear cove and floated on your back."},
    {"id": "fish_fun", "name": "Fishing for fun", "mental": 12, "energy": -6,
     "text": "You cast your line and reeled in a big striped bass, then let it go."},
    {"id": "dolphins", "name": "Dolphin watching", "mental": 20, "energy": -6,
     "text": "A pod of dolphins swam beside you, clicking and whistling."},
]
WORK_TRIPS = {
    "small": "You caught a cooler full of fish and sold them at the dock.",
    "medium": "You took paying guests on a harbor tour and they tipped well.",
    "large": "You ran a private charter for a family celebration.",
    "ship": "You finished a full working voyage across the bay and back.",
}
MARINA_ROLES = [
    {"id": "dock_hand", "title": "Marina Dock Hand", "employer": MARINA_NAME, "pay": 175, "category": "marina", "field": "boating",
     "sound": "marina", "desc": "Tie up boats, pump fuel and help boaters. $175 per shift. No degree needed.",
     "tasks": ["You tied up twelve boats and pumped fuel all afternoon.", "You helped a family launch their boat safely."]},
    {"id": "boat_mechanic", "title": "Boat Mechanic", "employer": MARINA_NAME, "pay": 260, "category": "marina", "field": "boating",
     "sound": "boat_engine", "desc": "Fix outboard motors and sails. $260 per shift. No degree needed.",
     "tasks": ["You rebuilt an outboard motor and it purred on the first try.", "You patched a torn sail and checked the rigging."]},
    {"id": "yacht_club_server", "title": "Yacht Club Server", "employer": MARINA_NAME, "pay": 165, "category": "marina", "field": "food",
     "sound": "silverware", "desc": "Serve dinner at the yacht club. $165 per shift. No degree needed.",
     "tasks": ["You served lobster dinners on the club terrace.", "You set the tables for the regatta banquet."]},
    {"id": "charter_captain", "title": "Charter Boat Captain", "employer": MARINA_NAME, "pay": 600, "category": "marina",
     "field": "boating", "sound": "ship_horn",
     "desc": "Captain charter cruises for guests. $600 per shift. No degree needed; pass the boating interview.",
     "tasks": ["You captained a sunset charter for twenty guests.", "You guided a fishing charter out past the lighthouse."]},
]
BOATING_INTERVIEW = [q for q in LICENSE_TESTS["boating"]["questions"][:6]]


def boat(bid):
    return next((b for b in BOATS if b["id"] == bid), None)


def can_take_out(d, b):
    need = b.get("license")
    if need and not has_license(d, need):
        return False, (f"You need a {LICENSE_TESTS[need]['name']} to take out the {b['name']}. "
                       "Take the written test at the marina office.")
    if b["size"] in ("large", "ship") and not d.get("marina", {}).get("club"):
        return False, f"Large boats and ships dock at the yacht club. Join the yacht club first ({YACHT_CLUB_FEE:,} dollars)."
    return True, ""


def new_marina():
    return {"boats": [], "club": False, "trips": 0, "earned": 0}


# ---------------------------------------------------------------------------
# The Arcade. Games are played by sound and by sight; the screen shows what you hear.
# ---------------------------------------------------------------------------
ARCADE_NAME = "Starlight Arcade"
TOKEN_PRICE = 1
ARCADE_GAMES = [
    {"id": "whack", "name": "Sound Whack", "tokens": 2, "rounds": 10,
     "how": "A mole pops up on the left, in the middle or on the right. Listen, then press Left, Middle or Right before it hides."},
    {"id": "simon", "name": "Tone Memory", "tokens": 2, "rounds": 8,
     "how": "Listen to a pattern of low, middle and high tones. Play it back in the same order. Each round adds one tone."},
    {"id": "stop", "name": "Stop the Climb", "tokens": 2, "rounds": 5,
     "how": "Beeps climb from 1 to 10. Press Stop right on 10 for the jackpot. Too early or too late scores less."},
    {"id": "skee", "name": "Skee-Ball Lanes", "tokens": 1, "rounds": 9,
     "how": "Each ball, choose a soft, medium or hard roll. The announcer tells you where it landed: 10, 20, 30, 40 or 50."},
]
PRIZES = [
    {"name": "Sticker sheet", "tickets": 20}, {"name": "Glow bracelet", "tickets": 40}, {"name": "Bouncy ball", "tickets": 60},
    {"name": "Kazoo", "tickets": 80}, {"name": "Stuffed puppy", "tickets": 250}, {"name": "Remote control car", "tickets": 600},
    {"name": "Giant teddy bear", "tickets": 1200}, {"name": "Wireless headphones", "tickets": 2500},
]
SKEE_HOLES = {0: [10, 10, 20, 20, 30], 1: [20, 30, 30, 40, 40], 2: [10, 30, 40, 50, 50]}


def new_arcade():
    return {"tokens": 0, "tickets": 0, "plays": 0, "best": {}, "prizes": []}


def whack_sequence(rounds, rng=None):
    rng = rng or random
    return [rng.choice([0, 1, 2]) for _ in range(rounds)]


def simon_sequence(length, rng=None):
    rng = rng or random
    return [rng.choice([0, 1, 2]) for _ in range(length)]


def stop_score(stopped_at):
    """Stop the Climb: points for where you stopped, 10 is the jackpot."""
    return {10: 50, 9: 25, 8: 15, 7: 8}.get(stopped_at, 0 if stopped_at > 10 or stopped_at < 1 else 3)


def skee_roll(power, rng=None):
    rng = rng or random
    return rng.choice(SKEE_HOLES[power])


def tickets_for(game_id, score):
    """Tickets a game pays: whack and memory pay per hit, the others pay by points."""
    if game_id == "whack":
        return score * 3 + (15 if score >= 10 else 0)
    if game_id == "simon":
        return score * 5 + (20 if score >= 8 else 0)
    if game_id == "stop":
        return score // 2
    return score // 10


# ---------------------------------------------------------------------------
# The liquor store and the spa at the mall, and more stock for every store.
# ---------------------------------------------------------------------------
def _i(name, price, desc, **effects):
    it = {"name": name, "price": price, "desc": desc}
    it.update(effects)
    return it


NEW_MALL_STORES = [
    {"id": "liquor", "name": "Spirits and Vines Liquor Store", "kind": "Liquor (21 and over)", "sound": "glass_clink", "items": [
        _i("Bottle of Red Wine", 18, "A smooth Cabernet for dinner at home.", drinks=4, mental=2),
        _i("Bottle of White Wine", 16, "A crisp Chardonnay.", drinks=4, mental=2),
        _i("Champagne", 45, "Bubbly for a celebration.", drinks=5, mental=4, gift=True),
        _i("Six-Pack of Craft Beer", 14, "A local IPA.", drinks=6),
        _i("Case of Light Beer", 24, "Twenty-four cold cans.", drinks=24),
        _i("Kentucky Bourbon", 38, "Aged in oak barrels.", drinks=8, mental=2),
        _i("Silver Tequila", 32, "For margaritas.", drinks=8),
        _i("Spiced Rum", 22, "Great with cola.", drinks=8),
        _i("Vodka", 25, "Smooth and clear.", drinks=8),
        _i("Hard Seltzer Variety Pack", 18, "Twelve fruity seltzers.", drinks=12),
        _i("Sparkling Cider (no alcohol)", 6, "A fizzy treat for everyone.", drinks=4, mental=1),
        _i("Cocktail Mixers and Limes", 9, "Margarita mix, tonic and fresh limes.", drinks=2),
    ]},
    {"id": "spa", "name": "Serenity Day Spa", "kind": "Spa", "sound": "spa", "items": [
        _i("Swedish Massage, 60 minutes", 95, "Long, gentle strokes melt your stress away.", mental=20, health=4, energy=10),
        _i("Deep Tissue Massage, 60 minutes", 120, "Firm pressure for sore working muscles.", mental=15, health=8, energy=8),
        _i("Hot Stone Massage", 140, "Warm smooth stones along your back.", mental=22, health=4, energy=10),
        _i("Facial", 85, "Cleanse, steam and a cool mask.", mental=12, health=3),
        _i("Manicure and Pedicure", 65, "Soak, shape and polish.", mental=10),
        _i("Sauna and Steam Room Pass", 30, "Sweat out the week.", mental=8, health=5, energy=5),
        _i("Couples Massage", 220, "Side by side with someone you love.", mental=25, health=4, energy=10),
        _i("Aromatherapy Soak", 55, "A warm tub with lavender and eucalyptus.", mental=15, energy=8),
        _i("Spa Day Package", 299, "Massage, facial, lunch and the sauna.", mental=35, health=8, energy=20),
        _i("Spa Gift Card", 100, "Give someone a day of calm.", gift=True, mental=2),
    ]},
]

EXTRA_STOCK = {
    "furniture": [_i("Sectional Sofa", 1400, "Seats the whole family.", furniture=True, mental=5),
                  _i("Coffee Table", 220, "Solid wood.", furniture=True), _i("Nightstands, Pair", 260, "With drawers.", furniture=True),
                  _i("Office Desk and Chair", 450, "For homework and work from home.", furniture=True, mental=2),
                  _i("Patio Table and Chairs", 600, "Eat outside on nice days.", furniture=True, mental=4),
                  _i("Area Rug", 180, "Soft under your feet.", furniture=True, mental=2)],
    "clothing": [_i("T-Shirt Three Pack", 30, "Soft cotton tees.", mental=1), _i("Hoodie", 45, "Warm and cozy.", mental=2),
                 _i("Khaki Pants", 50, "Work-ready.", mental=1), _i("Leggings", 35, "Stretchy and comfy.", mental=2),
                 _i("Swimsuit", 40, "For the pool and the lake.", mental=2), _i("Evening Gown", 280, "For a special night.", mental=6),
                 _i("Tuxedo Rental", 150, "Looking sharp.", mental=5), _i("Socks, Ten Pack", 15, "Never lose a pair again.")],
    "shoes": [_i("Sandals", 35, "For summer days."), _i("Snow Boots", 110, "Warm and waterproof.", health=2),
              _i("High Heels", 90, "For a night out.", mental=2), _i("Hiking Boots", 140, "Tough trail boots.", health=3),
              _i("Kids' Sneakers", 45, "Light and bendy.", care=5)],
    "sports": [_i("Soccer Ball", 25, "Kick it around the park.", health=3), _i("Tennis Racket and Balls", 90, "Play a set.", health=4),
               _i("Golf Clubs", 650, "A full set.", health=4, mental=4), _i("Fishing Rod and Tackle Box", 120, "Catch dinner.", mental=5),
               _i("Treadmill", 900, "Run at home.", furniture=True, health=8), _i("Life Jackets, Four", 120, "For the boat.", health=2),
               _i("Skateboard and Helmet", 110, "Roll around town.", health=3), _i("Swim Goggles", 15, "See underwater.", health=1)],
    "tech": [_i("Smart TV, 65 Inch", 900, "Huge picture, voice control.", furniture=True, mental=5),
             _i("Desktop Computer", 1100, "Powerful and fast.", mental=4), _i("Wireless Printer", 150, "Print from your phone."),
             _i("Smart Watch", 280, "Talks the time and counts steps.", health=3),
             _i("Bluetooth Speaker", 80, "Music anywhere.", mental=3), _i("Digital Camera", 600, "Sharp photos.", mental=3),
             _i("Robot Vacuum", 300, "Cleans while you rest.", furniture=True, energy=4),
             _i("E-Reader with Text to Speech", 140, "Thousands of books that read aloud.", mental=4)],
    "jewelry": [_i("Diamond Stud Earrings", 900, "Sparkling studs.", gift=True, mental=4),
                _i("Gold Chain", 450, "Fourteen karat.", gift=True, mental=3), _i("Men's Watch", 350, "Steel and leather.", mental=3),
                _i("Birthstone Ring", 220, "Your birth month's stone.", gift=True, mental=3),
                _i("Anniversary Locket", 160, "Holds two tiny photos.", gift=True, mental=3)],
    "books": [_i("Large Print Romance", 16, "Easy on the eyes.", mental=4), _i("Children's Picture Book Box Set", 45, "Ten favorites.", care=8),
              _i("Bible, Large Print", 35, "King James Version.", mental=5), _i("Science Fiction Paperback", 12, "Rockets and robots.", mental=3),
              _i("History of Open World", 28, "Every town's story.", mental=3), _i("Crossword Puzzle Book", 9, "Keep sharp.", mental=3),
              _i("Coloring Book and Crayons", 10, "For kids and grownups.", care=4, mental=2)],
    "lingerie": [_i("Cotton Pajamas", 40, "Comfy for sleep.", energy=4), _i("Silk Sleep Mask", 20, "Darkness for better sleep.", energy=5),
                 _i("Body Mist Gift Set", 35, "Three scents.", gift=True, mental=2), _i("Sports Bra", 35, "Support for workouts.", health=1)],
    "bath": [_i("Bubble Bath", 14, "Mountains of bubbles.", mental=4), _i("Shower Steamers", 15, "Eucalyptus in the shower.", mental=3),
             _i("Lip Balm Trio", 10, "Soft lips.", mental=1), _i("Foot Cream", 14, "For tired feet.", health=1),
             _i("Sleep Lotion with Lavender", 16, "Calm before bed.", energy=4)],
    "toys": [_i("Puzzle, 500 Pieces", 20, "A family puzzle night.", care=6, mental=3), _i("Play Kitchen", 150, "Pretend cooking.", care=10),
             _i("Toy Train Set", 90, "Choo choo!", care=9), _i("Art Easel and Paints", 60, "Little artists.", care=8),
             _i("Kids' Tablet", 120, "Learning games.", care=7), _i("Plush Unicorn", 30, "Soft and sparkly.", care=8),
             _i("Water Guns, Two", 18, "Summer fun.", care=6)],
    "baby": [_i("Car Seat", 180, "Safe rides.", care=10, baby=True), _i("Baby Monitor with Sound", 90, "Hear your baby from any room.", care=8, baby=True),
             _i("Bottles and Bibs", 30, "Feeding time.", care=6, baby=True), _i("Baby Rocker", 120, "Gentle rocking.", care=8, baby=True),
             _i("Baby Blanket", 25, "Soft and warm.", care=6, baby=True), _i("Diapers and Wipes, Big Box", 45, "A month of changes.", care=7, baby=True)],
    "kids": [_i("Party Dress", 40, "Twirly.", care=5), _i("Kids' Jeans", 25, "Tough knees.", care=4),
             _i("Pajama Set with Feet", 25, "Warm all night.", care=5), _i("Kids' Swimsuit", 22, "Splash time.", care=4)],
    "beauty": [_i("Perfume", 70, "A signature scent.", mental=3, gift=True), _i("Cologne", 65, "Fresh and woodsy.", mental=3, gift=True),
               _i("Hair Straightener", 60, "Smooth hair.", mental=2), _i("Electric Shaver", 75, "Close shave.", mental=1),
               _i("Sunscreen", 12, "Protect your skin.", health=3)],
    "music": [_i("Violin", 220, "Beginner violin with case.", mental=5), _i("Harmonica", 25, "Blues in your pocket.", mental=3),
              _i("Microphone and Stand", 120, "Sing out loud.", mental=4), _i("Guitar Strings and Picks", 15, "Fresh strings."),
              _i("Music Lessons Gift Card", 100, "Four lessons.", mental=4, gift=True)],
    "games": [_i("Family Party Game", 40, "Up to eight players.", mental=5, care=4), _i("Sports Game", 60, "Play the season.", mental=4),
              _i("Puzzle Adventure Game", 30, "Accessible audio puzzles.", mental=4), _i("Gaming Headset", 90, "Hear every footstep.", mental=3)],
    "home": [_i("Dinner Plates, Set of Eight", 60, "For family dinners."), _i("Bed Sheets, Queen", 70, "Soft and cool.", energy=4),
             _i("Pillows, Pair", 40, "Better sleep.", energy=4), _i("Blender", 70, "Smoothies.", health=2),
             _i("Slow Cooker", 50, "Dinner ready when you get home.", health=2), _i("Shower Curtain and Mat", 35, "Fresh bathroom.")],
    "eyewear": [_i("Contact Lenses, Three Months", 90, "Clear sight.", health=2), _i("Blue Light Glasses", 40, "Rest your eyes.", health=1),
                _i("Kids' Glasses", 80, "Bendy frames.", care=5)],
    "candy": [_i("Jelly Beans, One Pound", 9, "Every flavor.", mental=2), _i("Lollipops, Twenty", 6, "For the kids.", care=3),
              _i("Fudge", 12, "Homemade chocolate fudge.", mental=3), _i("Sugar-Free Candy", 7, "Sweet without sugar.", mental=1),
              _i("Candy Bouquet", 30, "A bouquet made of candy.", gift=True, mental=3)],
    "party": [_i("Balloon Bouquet", 25, "Twelve helium balloons.", mental=3), _i("Halloween Costume", 40, "Spooky fun.", care=5),
              _i("Holiday Decorations", 50, "Lights and garland.", mental=4, furniture=True), _i("Paper Plates and Cups", 12, "Easy cleanup.")],
    "phones": [_i("Screen Protector", 15, "Stops scratches."), _i("Car Phone Mount", 25, "Hands-free directions.", health=1),
               _i("Smart Phone Wallet", 20, "Holds your bank card.", mental=1)],
    "hardware": [_i("Cordless Drill", 110, "Build and fix.", mental=2), _i("Ladder", 120, "Reach high places."),
                 _i("Light Bulbs, Eight", 20, "LED and bright."), _i("Lawn Mower", 350, "A tidy yard.", mental=2),
                 _i("Snow Shovel", 30, "Clear the driveway.", health=1), _i("Door Lock with Fingerprint Reader", 180, "Like your front door.", mental=2)],
    "pharmacy": [_i("Allergy Medicine", 14, "Breathe easy.", health=4), _i("Pain Reliever", 9, "For aches.", health=3),
                 _i("Bandages", 6, "All sizes.", health=2), _i("Blood Pressure Monitor, Talking", 60, "Speaks your reading.", health=3),
                 _i("Toothbrushes and Toothpaste", 12, "Clean teeth.", health=2), _i("Baby Medicine", 10, "For little ones.", care=6)],
    "garden": [_i("Flower Bulbs", 18, "Tulips in spring.", mental=3), _i("Herb Garden Kit", 25, "Basil, mint and thyme.", mental=3, health=1),
               _i("Bird Feeder", 30, "Listen to the birds.", mental=4), _i("Wind Chimes", 35, "Music on the breeze.", mental=4)],
    "appliances": [_i("Refrigerator", 1400, "Big, quiet and talking.", furniture=True, mental=3),
                   _i("Range and Oven", 1100, "Bake and cook.", furniture=True, health=2),
                   _i("Microwave Oven", 120, "Fast meals.", furniture=True), _i("Air Conditioner", 450, "Cool summers.", furniture=True, energy=4)],
    "auto": [_i("Car Battery", 160, "Starts every time."), _i("Tire Inflator", 50, "Keep your tires full."),
             _i("Car Wash Kit", 30, "Shiny ride.", mental=2), _i("Floor Mats", 40, "Keep it clean.")],
    "office": [_i("Notebook Ten Pack", 12, "For school."), _i("Braille Paper", 25, "For your braille writer.", mental=1),
               _i("Calculator, Talking", 25, "Speaks every number.", mental=1), _i("Filing Cabinet", 120, "Stay organized.", furniture=True)],
    "dollar": [_i("Party Hats", 2, "Fun for a birthday.", care=2), _i("Bubbles", 1, "Kids love them.", care=2),
               _i("Kitchen Sponges", 2, "Clean dishes."), _i("Hair Ties", 1, "A handful.")],
    "farm_supply": [_i("Horse Feed", 40, "Oats and hay pellets.", mental=1), _i("Duck and Goose Feed", 20, "For your pond birds."),
                    _i("Bee Suit and Smoker", 90, "Safe hive checks.", mental=1), _i("Sheep Shears", 45, "Spring shearing."),
                    _i("Fencing, 100 Feet", 120, "Keep animals safe.")],
}


def merge_into_game(game):
    """Add the liquor store and spa, more stock everywhere, and the marina jobs (only once)."""
    cl = game.city_life
    have = {s["id"] for s in cl.MALL_STORES}
    cl.MALL_STORES.extend(s for s in NEW_MALL_STORES if s["id"] not in have)
    for s in cl.MALL_STORES + cl.TOWN_SHOPS:
        names = {i["name"] for i in s["items"]}
        s["items"].extend(i for i in EXTRA_STOCK.get(s["id"], []) if i["name"] not in names)
    have = {r["id"] for r in game.EMPLOYMENT_ROLES}
    game.EMPLOYMENT_ROLES.extend(r for r in MARINA_ROLES if r["id"] not in have)
    if not any(c[0] == "marina" for c in cl.JOB_CATEGORIES):
        cl.JOB_CATEGORIES.append(("marina", "Marina and yacht club"))
    cl.INTERVIEW.setdefault("boating", BOATING_INTERVIEW)
