# Open World - Copyright Carol Weeks and Joshua Hildebrand - AGPL-3.0-or-later
"""2.22.0: the Open World Mall dressed up for Christmas, with Christmas carols in the background.

The decorations, Santa and the carols are there from November 20 to January 6 (or always, or never,
with the "Christmas at the mall" setting). Carols are uncompressed WAV files in sounds/music.
No GTK here, so it can be tested without a window.
"""
import datetime
import random

# slug: (title, style). Music by Kevin MacLeod (incompetech.com), CC BY 4.0, same credit as the other music.
CAROLS = {
    "xmas_jingle_bells": ("Jingle Bells", "bright and bouncy"),
    "xmas_we_wish_you": ("We Wish You a Merry Christmas", "bright"),
    "xmas_deck_the_halls": ("Deck the Halls", "bouncy"),
    "xmas_christmas_tree": ("Oh, Christmas Tree", "bouncy"),
    "xmas_up_on_the_housetop": ("Up on the Housetop", "bouncy"),
    "xmas_silent_night": ("Silent Night", "calm"),
    "xmas_angels_we_have_heard": ("Angels We Have Heard on High", "slow and mellow"),
    "xmas_bethlehem": ("O Little Town of Bethlehem", "warm"),
    "xmas_holy_night": ("O Holy Night", "calm"),
    "xmas_adeste_fideles": ("O Come, All Ye Faithful (Adeste Fideles)", "relaxed"),
    "xmas_sugar_plum": ("Dance of the Sugar Plum Fairies, by Tchaikovsky", "playful"),
}
CAROL_ORDER = list(CAROLS)

SETTING_CHOICES = [("auto", "From November 20 to January 6"), ("on", "Always"), ("off", "Never")]

# (where, what you hear and what it looks like)
DECORATIONS = [
    ("Center court", "A 30 foot Christmas tree reaches up toward the skylight. It is covered in white and gold lights, "
                     "red velvet bows and glass ornaments, with a shining star on top.", "xmas_sleigh_bells"),
    ("Around the tree", "A toy train chugs in a circle around the tree on a little track, past wrapped presents "
                        "with big satin bows.", "train"),
    ("Santa's Workshop", "A cozy cottage with a red door, a big velvet chair for Santa, a mailbox for letters to the "
                         "North Pole and elves handing out candy canes.", "xmas_santa"),
    ("The railings", "Evergreen garland with tiny warm white lights runs along every railing on both floors. "
                     "It smells like pine.", "chime"),
    ("The escalators", "Red and white candy cane stripes wrap the escalator rails, and lighted snowflakes hang "
                       "above them.", "mall_escalator"),
    ("The skylights", "Giant red, green, gold and silver ornaments, as big as beach balls, hang from the ceiling.", "chime"),
    ("Every store front", "Each of the stores has a wreath on its door and lights in its windows. "
                          "Some windows have snowy scenes with moving reindeer.", "shop_door"),
    ("The fountain", "The fountain glows red and green at night, and poinsettias in gold pots ring the edge.", "mall_fountain"),
    ("Gingerbread Lane", "A gingerbread house big enough to walk through, with gumdrop trim and icing snow. "
                         "It smells like ginger and cinnamon.", "chime"),
    ("Candy Cane Forest", "A path of tall striped candy canes and white trees with blue lights, where children "
                          "take pictures.", "mall_kids_laugh"),
    ("Snow Village", "A tiny village on a table: lighted houses, an ice rink with skaters, a church and a bakery.", "chime"),
    ("The nativity", "A quiet corner with a manger scene: Mary, Joseph, baby Jesus, shepherds, the wise men and "
                     "the animals, under a bright star.", "church_bell"),
    ("The main entrance", "A bell ringer in a red apron rings a hand bell beside a red kettle for donations.",
                          "xmas_bell_ringer"),
    ("The food court", "Hot cocoa, peppermint lattes, gingerbread cookies and roasted chestnuts are on every menu.",
                       "mall_cafe"),
    ("The gift wrap table", "Volunteers wrap presents in shiny paper, with curly ribbons, for a small donation.",
                            "xmas_gift_open"),
    ("The stage", "Carolers in scarves and red coats sing near the tree in the evenings.", "xmas_sleigh_bells"),
]

SANTA_PHOTO = 15
GIFT_WRAP = 5
SANTA_LINES = [
    "Ho ho ho! Merry Christmas! Have you been good this year?",
    "Ho ho ho! What would you like for Christmas?",
    "Ho ho ho! Remember, the best gifts are kindness and love.",
    "Ho ho ho! The reindeer are resting up for the big night!",
    "Ho ho ho! I will check my list twice, I promise.",
]


def _date(today):
    if today is None:
        return datetime.date.today()
    if isinstance(today, str):
        return datetime.date.fromisoformat(today[:10])
    return today


def in_season(today=None, setting="auto"):
    """True when the mall is decorated for Christmas."""
    if setting == "on":
        return True
    if setting == "off":
        return False
    d = _date(today)
    return (d.month == 11 and d.day >= 20) or d.month == 12 or (d.month == 1 and d.day <= 6)


def days_until_christmas(today=None):
    d = _date(today)
    xmas = datetime.date(d.year, 12, 25)
    if d > xmas:
        xmas = datetime.date(d.year + 1, 12, 25)
    return (xmas - d).days


def carol_title(slug):
    t = CAROLS.get(slug)
    return t[0] if t else slug


def carol_playlist(start=0):
    """All the carols, starting with a different one each visit."""
    n = len(CAROL_ORDER)
    return [CAROL_ORDER[(start + i) % n] for i in range(n)]


def mall_greeting(today=None):
    n = days_until_christmas(today)
    if n == 0:
        when = "It is Christmas Day!"
    elif n == 1:
        when = "Tomorrow is Christmas!"
    elif n < 40:
        when = f"{n} days until Christmas."
    else:
        when = "Merry Christmas and Happy New Year!"
    return (f"The Open World Mall is decorated for Christmas. {when} Christmas carols are playing. "
            "Press Look at the decorations to hear about them.")


def decoration(index):
    """(text, sound) for one decoration, going around the mall in order."""
    where, what, sound = DECORATIONS[index % len(DECORATIONS)]
    return f"{where}: {what} ({index % len(DECORATIONS) + 1} of {len(DECORATIONS)})", sound


def visit_santa(data, rng=None):
    """Sit on Santa's lap and get a photo. Returns (ok, message)."""
    rng = rng or random
    if data.get("money", 0) < SANTA_PHOTO:
        return False, f"A photo with Santa costs ${SANTA_PHOTO}. You don't have enough cash."
    data["money"] = round(data["money"] - SANTA_PHOTO, 2)
    x = data.setdefault("christmas", {})
    x["santa_visits"] = x.get("santa_visits", 0) + 1
    data.setdefault("inventory", {}).setdefault("santa_photos", 0)
    data["inventory"]["santa_photos"] += 1
    return True, (f"{rng.choice(SANTA_LINES)} You tell Santa your Christmas wish and an elf takes your photo. "
                  f"${SANTA_PHOTO} paid. You have {data['inventory']['santa_photos']} photo"
                  f"{'' if data['inventory']['santa_photos'] == 1 else 's'} with Santa.")


def give_to_bell_ringer(data, amount):
    """Drop money in the red kettle. Returns (ok, message)."""
    amount = round(float(amount), 2)
    if amount <= 0:
        return False, "Choose an amount to give."
    if data.get("money", 0) < amount:
        return False, "You don't have that much cash."
    data["money"] = round(data["money"] - amount, 2)
    x = data.setdefault("christmas", {})
    x["given"] = round(x.get("given", 0) + amount, 2)
    return True, (f"You drop ${amount:,.2f} in the red kettle. The bell ringer says: Thank you, and Merry Christmas! "
                  f"You have given ${x['given']:,.2f} this season.")


def wrap_gift(data):
    if data.get("money", 0) < GIFT_WRAP:
        return False, f"Gift wrapping is a ${GIFT_WRAP} donation. You don't have enough cash."
    data["money"] = round(data["money"] - GIFT_WRAP, 2)
    x = data.setdefault("christmas", {})
    x["wrapped"] = x.get("wrapped", 0) + 1
    return True, (f"A volunteer wraps your gift in shiny red paper with a curly gold ribbon. ${GIFT_WRAP} donated. "
                  f"Gifts wrapped this season: {x['wrapped']}.")


# A walk around the mall: (what happens, sound). Usual mall sounds, all real recordings.
MALL_WALK = [
    ("You ride the escalator up to the second floor.", "mall_escalator"),
    ("You pass the fountain in center court. Coins shine on the bottom.", "mall_fountain"),
    ("Someone in high heels clicks past you on the shiny floor.", "mall_heels"),
    ("A family hurries by with shopping bags.", "mall_steps"),
    ("Cash registers beep at the department store checkout.", "mall_registers"),
    ("A child laughs on the carousel.", "mall_kids_laugh"),
    ("A baby giggles in a stroller.", "mall_baby_laugh"),
    ("The coffee shop is busy. Cups clink and people chat.", "mall_cafe"),
    ("The center court is crowded with shoppers talking.", "mall_crowd"),
    ("A store door chimes as you walk in.", "shop_door"),
    ("The supermarket checkout lines are long today.", "mall_checkout"),
]
MALL_WALK_XMAS = [
    ("Sleigh bells jingle by Santa's Workshop.", "xmas_sleigh_bells"),
    ("The bell ringer rings a hand bell by the red kettle.", "xmas_bell_ringer"),
    ("Santa laughs: Ho ho ho!", "xmas_santa_2"),
    ("Someone opens a present at the gift wrap table.", "xmas_gift_open"),
]


def mall_walk(step, christmas=False):
    items = MALL_WALK + (MALL_WALK_XMAS if christmas else [])
    return items[step % len(items)]


def all_sounds():
    names = {d[2] for d in DECORATIONS} | {w[1] for w in MALL_WALK + MALL_WALK_XMAS}
    return sorted(names | {"page_mall", "page_mall_xmas"})
