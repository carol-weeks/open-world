# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.18.0: music for every tab and every concert, and a sound effect for every tab and every category.

Music files are uncompressed 44.1 kHz 16-bit WAV in sounds/music (2.22.0; they were Ogg Vorbis before). Sound effects stay uncompressed
44.1 kHz 16-bit PCM WAV files in sounds/. No GTK here, so it can be tested without a window.
"""

MUSIC_DIR_NAME = "music"
CREDIT_LINE = ("Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: "
               "By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/")

# slug: (title as published, style)
TRACKS = {
    "sunshine": ("Sunshine", "pop"),
    "guts_and_bourbon": ("Guts and Bourbon", "country"),
    "river_valley_breakdown": ("River Valley Breakdown", "bluegrass country"),
    "in_your_arms": ("In Your Arms", "big band jazz"),
    "cool_vibes": ("Cool Vibes", "jazz"),
    "exhilarate": ("Exhilarate", "rock"),
    "amazing_grace": ("Amazing Grace 2011", "gospel hymn"),
    "mountain_king": ("Hall of the Mountain King", "classical, by Edvard Grieg"),
    "vicious": ("Vicious", "hip hop"),
    "arroz_con_pollo": ("Arroz Con Pollo", "salsa and Latin"),
    "fireflies_and_stardust": ("Fireflies and Stardust", "Americana"),
    "local_forecast": ("Local Forecast", "easy listening"),
    "daily_beetle": ("Daily Beetle", "cheerful"),
    "funky_chunk": ("Funky Chunk", "funk"),
    "carefree": ("Carefree", "cheerful"),
    "morning": ("Morning", "calm acoustic"),
    "wallpaper": ("Wallpaper", "calm"),
    "fluffing_a_duck": ("Fluffing a Duck", "playful"),
    "werq": ("Werq", "workout"),
    "easy_lemon": ("Easy Lemon", "light"),
    "lobby_time": ("Lobby Time", "lounge"),
    "hidden_agenda": ("Hidden Agenda", "suspense"),
    "happy_alley": ("Happy Alley", "upbeat"),
    "dreamy_flashback": ("Dreamy Flashback", "gentle harp"),
    "monkeys_spinning_monkeys": ("Monkeys Spinning Monkeys", "playful"),
    "cattails": ("Cattails", "country acoustic"),
    "wagon_wheel": ("Wagon Wheel", "ragtime piano"),
    "investigations": ("Investigations", "thinking"),
    "meditation_impromptu": ("Meditation Impromptu 01", "calm piano"),
    "evening": ("Evening", "calm acoustic"),
    "with_regards": ("With Regards", "hymn-like"),
    "merry_go": ("Merry Go", "piano"),
    "bossa_antigua": ("Bossa Antigua", "bossa nova"),
    "airport_lounge": ("Airport Lounge", "lounge"),
    "the_entertainer": ("The Entertainer", "ragtime, by Scott Joplin"),
    "gymnopedie": ("Gymnopedie No. 1", "classical piano, by Erik Satie"),
    "tiki_island": ("Secret of Tiki Island", "island"),
    "dungeon_level": ("8bit Dungeon Level", "arcade"),
    "thief_in_the_night": ("Thief in the Night", "blues"),
    "sneaky_snitch": ("Sneaky Snitch", "light suspense"),
    "mining_by_moonlight": ("Mining by Moonlight", "smooth"),
    "peaceful_desolation": ("Peaceful Desolation", "wide open"),
}

# Background music for every tab.
TAB_MUSIC = {
    "drive": "fireflies_and_stardust", "jobs": "local_forecast", "workday": "daily_beetle",
    "garage": "funky_chunk", "mechanic": "funky_chunk", "school": "carefree", "delivery": "bossa_antigua", "market": "funky_chunk", "gas": "easy_lemon", "vape": "lobby_time", "cleaning": "wallpaper", "bots": "funky_chunk", "aigarage": "carefree", "coffee": "cool_vibes", "fleamarket": "the_entertainer", "home": "morning",
    "office": "wallpaper", "kitchen": "fluffing_a_duck", "gym": "werq", "store": "easy_lemon",
    "mall": "lobby_time", "combat": "hidden_agenda", "friends": "happy_alley", "notifications": "easy_lemon",
    "streak": "happy_alley", "goals": "happy_alley", "dailygoals": "happy_alley", "mustdo": "carefree", "dailymissions": "carefree", "bowling": "funky_chunk", "dailyach": "happy_alley", "rooms": "morning", "crafts": "carefree", "pregnancy": "dreamy_flashback", "children": "monkeys_spinning_monkeys",
    "build": "wagon_wheel", "pets": "cattails", "classes": "investigations", "journal": "meditation_impromptu",
    "family": "evening", "church": "with_regards", "town": "merry_go", "restaurants": "bossa_antigua",
    "travel": "airport_lounge", "fun": "the_entertainer", "library": "gymnopedie", "marina": "tiki_island",
    "arcade": "dungeon_level", "jail": "thief_in_the_night", "court": "sneaky_snitch",
    "bank_phone": "mining_by_moonlight", "map": "peaceful_desolation", "stats": "wallpaper",
    "settings": "easy_lemon", "help": "easy_lemon",
    "dealership": "funky_chunk", "playground": "carefree", "daycare": "monkeys_spinning_monkeys",
    "blindschool": "investigations",
}

# Music for every kind of concert: country plays country, jazz plays jazz, and so on.
GENRE_MUSIC = {
    "pop": ["sunshine"],
    "country": ["guts_and_bourbon", "river_valley_breakdown"],
    "jazz": ["in_your_arms", "cool_vibes"],
    "rock": ["exhilarate"],
    "gospel": ["amazing_grace"],
    "classical": ["mountain_king"],
    "hip hop": ["vicious"],
    "salsa and Latin": ["arroz_con_pollo"],
}


def concert_music(concert):
    """The songs for a concert, chosen by its style."""
    return list(GENRE_MUSIC.get(concert.get("genre", ""), ["sunshine"]))


def music_for_tab(key):
    return TAB_MUSIC.get(key)


def track_title(slug):
    t = TRACKS.get(slug)
    return f"{t[0]} ({t[1]})" if t else slug


# ---------------------------------------------------------------------------
# Uncompressed sound effects: one when you open each tab ...
# ---------------------------------------------------------------------------
TAB_ARRIVAL_SOUNDS = {
    "drive": "keys_jingle", "jobs": "mail_open", "workday": "card_tap", "garage": "hood_close",
    "mechanic": "gear", "school": "class_book", "delivery": "notification", "market": "dealer_door", "gas": "shop_door", "vape": "shop_bell", "cleaning": "veh_workvan", "bots": "computer_on_2", "aigarage": "heli_land", "coffee": "coffee_pour", "fleamarket": "shop_bell_2", "home": "door_unlock", "office": "computer_on_3",
    "kitchen": "fridge_open", "gym": "whoosh_2", "store": "shop_bell", "mall": "shopping_bag",
    "combat": "fight_bell", "friends": "friend_request", "notifications": "notification",
    "streak": "streak_reward", "goals": "page_turn", "dailygoals": "chime", "mustdo": "chime", "dailymissions": "notification", "bowling": "bowl_strike", "dailyach": "arcade_win", "rooms": "door_unlock", "crafts": "class_book", "pregnancy": "chime", "children": "child_giggle", "build": "build_hammer",
    "pets": "dog_bark_4", "classes": "archery_hit", "journal": "page_turn_2", "family": "door_open",
    "church": "church_bell", "town": "ding", "restaurants": "silverware", "travel": "pass_whoosh",
    "fun": "popcorn", "library": "page_turn", "marina": "splash", "arcade": "arcade_coin",
    "jail": "jail_door", "court": "gavel", "bank_phone": "bank_open", "map": "mail_open",
    "stats": "mouse_click", "settings": "light_switch", "help": "chime",
    "dealership": "dealer_door", "playground": "playground_swing", "daycare": "child_giggle",
    "blindschool": "brailler_bell",
}

# ... and one for every category you choose inside a tab. Keyed by the chooser's name in the game.
# A list gives one sound per choice, in order (the last one repeats if the list is shorter).
COMBO_SOUNDS = {
    "snack_combo": ["menu_click", "popcorn", "eat_meal", "shopping_bag", "drink_open", "cook_bread", "drink"],
    "card_finger_combo": ["fingerprint_scan"],
    "text_to_combo": ["phone_text"],
    "place_combo": ["mail_open", "door_unlock", "typing_slow", "shop_bell", "silverware", "pass_whoosh",
                    "popcorn", "ecg_beep", "church_bell"],
    "boat_trip_combo": ["ship_horn", "splash"],
    "journal_day_combo": ["page_turn_2"],
    "mood_combo": ["class_writing"],
    "focus_combo": ["class_writing"],
    "goodnight_combo": ["phone_text"],
    "hospital_combo": ["ecg_beep", "ecg_beep", "vitamins", "glug", "light_switch", "couch_sit", "child_giggle"],
    "adult_combo": ["ecg_beep", "cook_chop_2", "cash", "child_laugh", "typing_slow"],
    "build_lot_combo": ["grass_step", "splash", "grass_step_2", "grass_step_3", "splash", "whoosh", "whoosh_2", "splash"],
    "build_size_combo": ["build_hammer_2", "build_saw", "build_hammer"],
    "crop_combo": ["grass_step", "grass_step_2", "cook_chop_2", "eat_meal", "heavy_hit"],
    "animal_combo": ["farm_chicken", "farm_goat", "farm_cow"],
    "groom_combo": ["groom_bath", "groom_dryer", "dog_bark", "groom_bath"],
    "vet_combo": ["ecg_beep", "vitamins", "pet_eat", "ecg_beep", "card_tap"],
    "petstore_combo": ["pet_bowl", "pet_eat", "pet_toy", "couch_sit", "keys_jingle", "trash_bin"],
    "child_combo": ["child_giggle"],
    "players_filter_combo": ["friend_request", "notification", "door_close"],
    "putaway_place_combo": ["cupboard"],
    "look_place_combo": ["drawer_open"],
    "dealer_cat_combo": ["dealer_door"],
    "dealer_color_combo": ["dealer_lock"],
    "bike_combo": ["bike_bell"],
    "bike_color_combo": ["bike_bell"],
    "nursery_color_combo": ["paint_brush"],
    "nursery_theme_combo": ["music_box"],
    "nursery_item_combo": ["drawer_open"],
    "playroom_item_combo": ["toy_squeak"],
    "bs_course_combo": ["brailler_bell"],
    "gd_combo": ["dog_bark_4"],
    "babies_combo": ["baby_heartbeat"],
}


def combo_sound(combo_name, index):
    sounds = COMBO_SOUNDS.get(combo_name)
    if not sounds or index < 0:
        return None
    return sounds[min(index, len(sounds) - 1)]


def all_effect_names():
    """Every effect name used above (for the tests)."""
    names = set(TAB_ARRIVAL_SOUNDS.values())
    for v in COMBO_SOUNDS.values():
        names.update(v)
    return names
