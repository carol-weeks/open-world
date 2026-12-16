# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.22.0: holidays at the Open World Mall. Choose the holiday on the Mall tab or in Settings, or let the
calendar choose (Automatic). Each holiday has its own decorations, sounds, music and one activity.
Christmas keeps its own extras in christmas.py (Santa, the bell ringer, gift wrapping, 11 carols).

New holiday songs are uncompressed WAV in sounds/music (MUSIC_WAV); the others are the game's
own background songs. Music by Kevin MacLeod (incompetech.com), CC BY 4.0. No GTK here.
"""
import datetime

import christmas

# New holiday songs (slug: title). Uncompressed WAV.
MUSIC_WAV = {
    "hol_monster_promenade": "Monster Promenade", "hol_ghost_dance": "Ghost Dance",
    "hol_lone_harvest": "Lone Harvest", "hol_heartwarming": "Heartwarming", "hol_cupids_revenge": "Cupid's Revenge",
    "hol_achaidh_cheide": "Achaidh Cheide", "hol_celtic_impulse": "Celtic Impulse", "hol_fife_and_drum": "Fife and Drum",
    "hol_street_party": "Street Party", "hol_thaxted": "Thaxted, by Gustav Holst", "hol_spring_thaw": "Spring Thaw",
}


def _deco(*items):
    return [tuple(i) for i in items]


# id: name, music (slugs), mall scene, greeting, decorations [(where, what, sound)], activity (label, text, sound, cost)
HOLIDAYS = {
    "new_year": {
        "name": "New Year's", "scene": "page_mall_new_year",
        "music": ["hol_street_party", "happy_alley", "sunshine"],
        "greeting": "The mall is ready for New Year's! Party music is playing and there are party horns everywhere.",
        "decorations": _deco(
            ("Center court", "A giant glittering ball hangs from the skylight, ready to drop at midnight.", "chime"),
            ("The railings", "Silver and gold streamers and shiny 'Happy New Year' banners hang from every railing.", "hol_party_horn"),
            ("The stage", "A big countdown clock and a dance floor with colored lights.", "hol_cheers"),
            ("The food court", "Sparkling cider in plastic flutes and black-eyed peas for good luck.", "hol_champagne"),
            ("The store windows", "Clocks, confetti, party hats and noisemakers in every window.", "hol_party_horn"),
            ("The wishing wall", "A wall of sticky notes where shoppers write their New Year's wishes.", "chime")),
        "activity": ("Count down to the New Year", "10, 9, 8, 7, 6, 5, 4, 3, 2, 1... Happy New Year! Everyone cheers, "
                     "blows party horns and hugs. Confetti falls from the skylight.", "hol_party_horn", 0),
    },
    "valentines": {
        "name": "Valentine's Day", "scene": "page_mall_valentines",
        "music": ["hol_heartwarming", "hol_cupids_revenge", "in_your_arms"],
        "greeting": "The mall is decorated for Valentine's Day, with hearts, roses and love songs.",
        "decorations": _deco(
            ("Center court", "A big arch made of red and pink balloon hearts, where couples take pictures.", "hol_kisses"),
            ("The fountain", "Rose petals float in the fountain, and it glows pink.", "mall_fountain"),
            ("The railings", "Paper hearts and strings of little red lights.", "chime"),
            ("The flower cart", "Buckets of red roses, pink tulips and baby's breath.", "shop_door"),
            ("The candy store", "Heart-shaped boxes of chocolate stacked to the ceiling.", "mall_registers"),
            ("Cupid's corner", "A smiling Cupid statue with a bow, and a card table for writing valentines.", "page_turn")),
        "activity": ("Buy a red rose ($5)", "You buy a long-stemmed red rose. It smells sweet. Happy Valentine's Day!",
                     "hol_kisses", 5),
    },
    "st_patricks": {
        "name": "St. Patrick's Day", "scene": "page_mall_st_patricks",
        "music": ["hol_achaidh_cheide", "hol_celtic_impulse", "river_valley_breakdown"],
        "greeting": "The mall is green for St. Patrick's Day, with shamrocks and Irish music.",
        "decorations": _deco(
            ("Center court", "A rainbow arch with a pot of shiny gold coins at the end.", "chime"),
            ("The railings", "Green garland with paper shamrocks and four-leaf clovers.", "chime"),
            ("The fountain", "The fountain water is dyed bright green.", "mall_fountain"),
            ("The stage", "Irish step dancers tap and clap to fiddle music.", "hol_cheers"),
            ("The food court", "Green cupcakes, mint shakes and soda bread.", "mall_cafe"),
            ("The store windows", "Leprechaun hats, green scarves and gold glitter.", "shop_door")),
        "activity": ("Look for a four-leaf clover", "You search the shamrock garden by the stage... and you find a "
                     "four-leaf clover! Good luck is coming your way.", "chime", 0),
    },
    "easter": {
        "name": "Easter", "scene": "page_mall_easter",
        "music": ["hol_thaxted", "hol_spring_thaw", "amazing_grace", "with_regards"],
        "greeting": "The mall is decorated for Easter and spring, with flowers, birdsong and Easter eggs.",
        "decorations": _deco(
            ("Center court", "A spring garden with real tulips, daffodils and lilies, and birds singing.", "hol_birds"),
            ("The Easter Bunny's garden", "A white picket fence, a big chair for the Easter Bunny and baskets of plastic eggs.", "mall_kids_laugh"),
            ("The railings", "Pastel garland in pink, yellow, blue and lavender.", "chime"),
            ("The skylight", "Giant paper butterflies hang in the sunlight.", "chime"),
            ("The candy store", "Chocolate bunnies, jelly beans and marshmallow chicks.", "mall_registers"),
            ("A quiet corner", "A cross with white lilies, and a sign: He is risen.", "church_bell")),
        "activity": ("Join the Easter egg hunt", "You hunt around the spring garden and find 12 Easter eggs, "
                     "one with a golden ticket inside!", "mall_kids_laugh", 0),
    },
    "july4": {
        "name": "Fourth of July", "scene": "page_mall_july4",
        "music": ["hol_fife_and_drum", "fireflies_and_stardust", "wagon_wheel"],
        "greeting": "The mall is red, white and blue for the Fourth of July!",
        "decorations": _deco(
            ("Center court", "A giant American flag hangs from the skylight.", "chime"),
            ("The railings", "Red, white and blue bunting and stars on every railing.", "chime"),
            ("The stage", "A fife and drum band plays patriotic songs.", "hol_cheers"),
            ("The food court", "Hot dogs, apple pie and red, white and blue popsicles.", "mall_cafe"),
            ("The entrance", "Sparklers glow behind safety glass, and the parking lot has a fireworks show at dark.", "hol_fireworks"),
            ("The store windows", "Flags, star sunglasses and picnic baskets.", "shop_door")),
        "activity": ("Watch the fireworks", "You step out to the parking lot at dark. Boom! Red, white and blue fireworks "
                     "light up the sky, and the crowd says ooh and aah.", "hol_fireworks", 0),
    },
    "halloween": {
        "name": "Halloween", "scene": "page_mall_halloween",
        "music": ["hol_monster_promenade", "hol_ghost_dance", "thief_in_the_night"],
        "greeting": "The mall is decorated for Halloween! Spooky music, creaking doors and a witch's laugh.",
        "decorations": _deco(
            ("Center court", "A haunted house with a creaking door, cobwebs and glowing eyes in the windows.", "hol_creak_door"),
            ("The pumpkin patch", "Hundreds of carved jack-o'-lanterns grinning by candlelight.", "chime"),
            ("The railings", "Orange and purple lights, fake spider webs and dangling plastic spiders.", "hol_chains"),
            ("The fountain", "Fog rolls off the fountain, and a witch stirs a bubbling cauldron.", "hol_witch_laugh"),
            ("The candy store", "Bags of candy corn, caramel apples and chocolate eyeballs.", "mall_registers"),
            ("The costume store", "Capes, crowns, princess gowns, superheroes and friendly ghosts.", "shop_door")),
        "activity": ("Trick-or-treat at the stores", "You walk store to store in your costume. Every store gives you "
                     "candy. Your bag is full!", "mall_kids_laugh", 0),
    },
    "thanksgiving": {
        "name": "Thanksgiving", "scene": "page_mall_thanksgiving",
        "music": ["hol_lone_harvest", "morning", "fireflies_and_stardust"],
        "greeting": "The mall is decorated for Thanksgiving, warm and cozy, with autumn leaves and a crackling fireplace.",
        "decorations": _deco(
            ("Center court", "Hay bales, pumpkins, corn stalks and a big horn of plenty overflowing with fruit.", "hol_fireplace"),
            ("The railings", "Garland of red, orange and gold autumn leaves.", "chime"),
            ("The fireplace lounge", "A stone fireplace crackles beside cozy chairs and plaid blankets.", "hol_fireplace"),
            ("The thankful tree", "A tree where shoppers hang paper leaves saying what they are thankful for.", "page_turn"),
            ("The food court", "Pumpkin pie, apple cider, cranberry muffins and turkey sandwiches.", "mall_cafe"),
            ("The food drive", "Bins for canned food to help families have a Thanksgiving dinner.", "mall_registers")),
        "activity": ("Give to the food drive ($10)", "You give $10 of food to the food drive. A volunteer says: "
                     "Thank you! A family will have a warm Thanksgiving dinner.", "mall_registers", 10),
    },
    "christmas": {
        "name": "Christmas", "scene": "page_mall_xmas",
        "music": list(christmas.CAROL_ORDER),
        "greeting": "",
        "decorations": [tuple(d) for d in christmas.DECORATIONS],
        "activity": None,
    },
}
ORDER = ["new_year", "valentines", "st_patricks", "easter", "july4", "halloween", "thanksgiving", "christmas"]
SETTING_CHOICES = [("auto", "Automatic, by the calendar")] + [(h, HOLIDAYS[h]["name"]) for h in ORDER] + [("none", "No holiday")]


def _date(today):
    if today is None:
        return datetime.date.today()
    if isinstance(today, str):
        return datetime.date.fromisoformat(today[:10])
    return today


def easter_date(year):
    """Western Easter Sunday (the anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return datetime.date(year, month, day)


def thanksgiving_date(year):
    """Fourth Thursday of November."""
    first = datetime.date(year, 11, 1)
    return first + datetime.timedelta(days=(3 - first.weekday()) % 7 + 21)


def holiday_for_date(today=None):
    """The holiday the calendar picks, or None."""
    d = _date(today)
    y, m, day = d.year, d.month, d.day
    tg = thanksgiving_date(y)
    ea = easter_date(y)
    if (m == 12 and day >= 31) or (m == 1 and day <= 6):
        return "new_year"
    if m == 2 and day <= 14:
        return "valentines"
    if m == 3 and 10 <= day <= 17:
        return "st_patricks"
    if ea - datetime.timedelta(days=7) <= d <= ea + datetime.timedelta(days=1):
        return "easter"
    if (m == 6 and day >= 28) or (m == 7 and day <= 5):
        return "july4"
    if m == 10:
        return "halloween"
    if m == 11 and day <= tg.day:
        return "thanksgiving"
    if (m == 11 and day > tg.day) or m == 12:
        return "christmas"     # the day after Thanksgiving through December 30
    return None


def current(setting="auto", today=None):
    """The holiday the mall shows now: an id from HOLIDAYS, or None."""
    if setting in HOLIDAYS:
        return setting
    if setting == "none":
        return None
    return holiday_for_date(today)


def name(hid):
    return HOLIDAYS[hid]["name"] if hid in HOLIDAYS else "No holiday"


def greeting(hid, today=None):
    if hid == "christmas":
        return christmas.mall_greeting(today)
    if hid not in HOLIDAYS:
        return "Walk around the mall to hear shoppers, the escalator, the fountain and the stores."
    return HOLIDAYS[hid]["greeting"] + " Press Look at the decorations to hear about them."


def playlist(hid, start=0):
    songs = HOLIDAYS[hid]["music"]
    return [songs[(start + i) % len(songs)] for i in range(len(songs))]


def song_title(slug):
    if slug in christmas.CAROLS:
        return christmas.carol_title(slug)
    if slug in MUSIC_WAV:
        return MUSIC_WAV[slug]
    import music_world
    return music_world.TRACKS.get(slug, (slug,))[0]


def decoration(hid, index):
    decos = HOLIDAYS[hid]["decorations"]
    where, what, sound = decos[index % len(decos)]
    return f"{where}: {what} ({index % len(decos) + 1} of {len(decos)})", sound


def do_activity(data, hid):
    """The holiday's own activity (not Christmas, which has Santa and more). Returns (ok, message, sound)."""
    act = HOLIDAYS.get(hid, {}).get("activity")
    if not act:
        return False, "There is no activity for this holiday.", None
    label, text, sound, cost = act
    if cost and data.get("money", 0) < cost:
        return False, f"That costs ${cost}. You don't have enough cash.", None
    if cost:
        data["money"] = round(data["money"] - cost, 2)
    h = data.setdefault("holidays", {})
    h[hid] = h.get(hid, 0) + 1
    return True, text, sound


def all_sounds():
    names = {"page_mall"}
    for h in HOLIDAYS.values():
        names.add(h["scene"])
        names |= {d[2] for d in h["decorations"]}
        if h["activity"]:
            names.add(h["activity"][2])
    return sorted(names | set(christmas.all_sounds()))
