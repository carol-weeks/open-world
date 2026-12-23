"""Open World 2.37.0: the Bowling Alley. Bowl ten frames alone or against a friend, play pinball and laser tag,
sing karaoke, and eat at the snack bar.

How a roll works. You pick where to aim (six spots across the lane, keys 1 to 6) and how hard to throw
(soft, medium or hard). The ball goes where you aimed, give or take a little: the better you bowl, the less it
wanders, and a hard throw wanders more but hits harder. Every pin it passes falls, and falling pins knock down
the pins behind and beside them. The pocket, just right of the head pin, gives the most strikes. A ball that
drifts off the edge of the lane goes in the gutter. After the first ball the game tells you which pins are
still standing and where to aim for the spare.

Scoring is real ten-pin scoring: a strike scores 10 plus your next two balls, a spare 10 plus your next ball,
and the tenth frame gives bonus balls. A perfect game is 300.

Everything here is plain rules and data, so the phone game (www/bowling.js, data in www/goals_data.js made by
tools/export_goals.py) can follow exactly the same rules.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. Licensed under the GNU AGPL version 3 or later.
"""
import random

# ---------------------------------------------------------------------------
# The lane
# ---------------------------------------------------------------------------
# Where each pin stands: across the lane (x, the head pin is 0) and its row from the front (0 to 3).
PIN_X = {1: 0.0, 2: -0.5, 3: 0.5, 4: -1.0, 5: 0.0, 6: 1.0, 7: -1.5, 8: -0.5, 9: 0.5, 10: 1.5}
PIN_ROW = {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 7: 3, 8: 3, 9: 3, 10: 3}
ALL_PINS = list(range(1, 11))
# Where you can aim: (words, x on the lane)
AIMS = [("Far left", -1.35), ("Left", -0.75), ("The head pin, straight down the middle", 0.0),
        ("The pocket, just right of the head pin", 0.25), ("Right", 0.75), ("Far right", 1.35)]
POCKET = 3                       # index of the pocket in AIMS
POWERS = [("Soft", 0.7, -0.10), ("Medium", 1.0, 0.0), ("Hard", 1.35, 0.10)]   # (words, wander, pin action)
GUTTER_X = 1.9                   # past this the ball drops into the gutter
BALL_REACH = 0.55                # a pin this close to the ball's path is hit

LANE_FEE = 6                     # one game on a lane
SHOE_FEE = 4                     # rental shoes, unless you own a pair
OWN_SHOES_PRICE = 60
OWN_BALL_PRICE = 150
OWN_BALL_SKILL = 8               # your own drilled ball fits your hand: it wanders less
HIGH_GAME = 200                  # a game this good pays a bonus
HIGH_GAME_PRIZE = 500
PERFECT_PRIZE = 10000
WIN_PRIZE = 100                  # beating a friend

# Friends you can bowl against when you have no friends in the game yet: (name, skill 0 to 100)
RIVALS = [("Amy", 45), ("Kevin", 60), ("Chase", 70), ("Carol", 55), ("Josh", 65), ("Big Lou, the league champ", 85)]


def _tri(rng):
    """A random number from -1 to 1, most often near 0 (the phone uses the same sum)."""
    return (rng() + rng() + rng() - 1.5) / 1.5


def throw(standing, aim_x, power, skill, rng, first_ball):
    """Throw a ball at the standing pins. Returns (pins knocked down, where the ball went, gutter?)."""
    words, wander, action = POWERS[power]
    spread = max(0.15, 0.85 - skill * 0.0065) * wander
    x = aim_x + _tri(rng) * spread
    if abs(x) > GUTTER_X:
        return [], x, True
    down = [p for p in standing if abs(PIN_X[p] - x) <= BALL_REACH]
    if not down:
        return [], x, False
    pocket = max(0.0, 1.0 - abs(x - 0.25) / 0.5) if first_ball and len(standing) == 10 else 0.0
    chance = 0.22 + action + 0.38 * pocket + skill * 0.002
    fallen = list(down)
    i = 0
    while i < len(fallen):
        f = fallen[i]
        for q in standing:
            if q in fallen:
                continue
            dx, drow = abs(PIN_X[q] - PIN_X[f]), PIN_ROW[q] - PIN_ROW[f]
            if drow == 1 and dx <= 0.5:
                p = chance
            elif drow == 0 and dx <= 1.0:
                p = chance * 0.45
            elif drow == 2 and dx <= 0.0001:
                p = chance * 0.35       # straight back, like the 1 pin taking out the 5
            else:
                continue
            if rng() < min(0.97, p):
                fallen.append(q)
        i += 1
    return sorted(fallen), x, False


def pin_words(pins):
    pins = sorted(pins)
    if not pins:
        return "no pins"
    if len(pins) == 1:
        return f"the {pins[0]} pin"
    return "the " + ", ".join(str(p) for p in pins[:-1]) + f" and {pins[-1]} pins"


def is_split(standing):
    """Head pin down and the pins left stand in groups with a gap between them."""
    if 1 in standing or len(standing) < 2:
        return False
    xs = sorted(set(PIN_X[p] for p in standing))
    return any(b - a > 0.6 for a, b in zip(xs, xs[1:]))


def best_aim(standing, first_ball):
    """Which aim (index into AIMS) is best for these pins."""
    if first_ball and len(standing) == 10:
        return POCKET
    if not standing:
        return POCKET
    mid = sum(PIN_X[p] for p in standing) / len(standing)
    return min(range(len(AIMS)), key=lambda i: abs(AIMS[i][1] - mid))


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def frame_scores(frames):
    """Running totals for each frame that can already be scored (None for frames still waiting for bonus balls)."""
    rolls = [r for f in frames for r in f]
    out, total, i = [], 0, 0
    for n, f in enumerate(frames):
        if n == 9:
            if len(f) == 3 or (len(f) == 2 and sum(f) < 10):
                total += sum(f)
                out.append(total)
            else:
                out.append(None)
            break
        if not f:
            break
        if f[0] == 10:
            bonus = rolls[i + 1:i + 3]
            if len(bonus) < 2:
                out.append(None)
            else:
                total += 10 + sum(bonus)
                out.append(total)
            i += 1
        elif len(f) == 2:
            if sum(f) == 10:
                bonus = rolls[i + 2:i + 3]
                if not bonus:
                    out.append(None)
                else:
                    total += 10 + bonus[0]
                    out.append(total)
            else:
                total += sum(f)
                out.append(total)
            i += 2
        else:
            out.append(None)
            break
    return out


def total_score(frames):
    """The score so far, counting only frames that are complete."""
    done = [s for s in frame_scores(frames) if s is not None]
    return done[-1] if done else 0


def frame_text(f, tenth=False):
    """How a frame looks on the score sheet, in words: strike, spare, or the pins."""
    parts = []
    for i, r in enumerate(f):
        prev = f[i - 1] if i else None
        if r == 10 and (i == 0 or (tenth and (prev == 10 or (i == 2 and f[0] + f[1] == 10)))):
            parts.append("strike")
        elif i and prev is not None and prev != 10 and prev + r == 10 and not (tenth and i == 2 and f[0] + f[1] == 10):
            parts.append("spare")
        else:
            parts.append("gutter" if r == 0 else str(r))
    return ", ".join(parts)


def frame_done(frames):
    """Is the frame being bowled finished?"""
    n = len(frames) - 1
    f = frames[-1]
    if n < 9:
        return (f and f[0] == 10) or len(f) == 2
    if len(f) == 3:
        return True
    return len(f) == 2 and sum(f) < 10


# ---------------------------------------------------------------------------
# Save data
# ---------------------------------------------------------------------------
def ensure(d):
    b = d.setdefault("bowling", {})
    for k, v in (("games", 0), ("best", 0), ("strikes", 0), ("spares", 0), ("skill", 10), ("own_shoes", False),
                 ("own_ball", False), ("wins", 0), ("game", None), ("pinball_best", 0), ("pinball_games", 0),
                 ("laser_best", 0), ("laser_games", 0), ("laser_wins", 0), ("songs", 0), ("snacks", 0),
                 ("pinball", None), ("laser", None)):
        b.setdefault(k, v)
    return b


def _skill(b):
    return min(100, b["skill"] + (OWN_BALL_SKILL if b["own_ball"] else 0))


def rivals(d):
    """Who you can bowl against: your friends first, then the regulars at the alley."""
    names = [n for n, _s in RIVALS]
    out = [(f, 40 + (sum(ord(c) for c in f) % 41)) for f in d.get("friends", []) if f not in names]
    return out + RIVALS


def summary(d):
    b = ensure(d)
    return (f"Games bowled: {b['games']}. Best game: {b['best']}. Strikes: {b['strikes']}. Spares: {b['spares']}. "
            f"Wins against friends: {b['wins']}. Your bowling skill: {b['skill']} of 100. "
            f"{'You own your shoes. ' if b['own_shoes'] else ''}{'You bowl with your own ball. ' if b['own_ball'] else ''}")


# ---------------------------------------------------------------------------
# A game
# ---------------------------------------------------------------------------
def start_game(d, rival=None):
    """Pay for a lane (and shoes) and start ten frames. rival: (name, skill) or None to bowl alone."""
    b = ensure(d)
    if b["game"]:
        return False, "You are already bowling. Finish your game first, or press Quit game."
    cost = LANE_FEE + (0 if b["own_shoes"] else SHOE_FEE)
    if d.get("money", 0) < cost:
        return False, f"A game costs ${cost}. You do not have enough cash."
    d["money"] -= cost
    b["game"] = {"frames": [[]], "standing": list(ALL_PINS), "rival": rival[0] if rival else None,
                 "rival_skill": rival[1] if rival else 0, "rival_frames": [[]], "streak": 0}
    shoes = "You put on your own bowling shoes." if b["own_shoes"] else f"You rent a pair of shoes for ${SHOE_FEE}."
    vs = f" You are bowling against {rival[0]}." if rival else " You are bowling by yourself."
    return True, (f"You pay ${LANE_FEE} for lane 7. {shoes}{vs} Frame 1. All ten pins are standing. "
                  "Choose where to aim with 1 to 6, the pocket is 4, then choose soft, medium or hard to roll.")


def _bowl_frame_for(frames, standing, rng, skill, aim=None, power=1):
    """One ball for a computer bowler or for the player. Changes frames and standing, returns (pins down, gutter)."""
    f = frames[-1]
    first = len(standing) == 10
    if aim is None:
        aim = best_aim(standing, first)
        power = 2 if first and len(standing) == 10 else 1
    down, _x, gutter = throw(standing, AIMS[aim][1], power, skill, rng, first)
    for p in down:
        standing.remove(p)
    f.append(len(down))
    return down, gutter


def _new_rack_needed(frames):
    """In the tenth frame a strike or spare sets up a full rack for the bonus balls."""
    f = frames[-1]
    if len(frames) < 10:
        return False
    if len(f) == 1 and f[0] == 10:
        return True
    if len(f) == 2 and (f[1] == 10 and f[0] == 10 or (f[0] != 10 and sum(f) == 10)):
        return True
    return False


def _rival_frame(g, rng):
    """The friend bowls a whole frame. Returns words for it."""
    frames = g["rival_frames"]
    standing = list(ALL_PINS)
    while True:
        _bowl_frame_for(frames, standing, rng, g["rival_skill"])
        if frame_done(frames):
            break
        if _new_rack_needed(frames) or not standing:
            standing = list(ALL_PINS)
    words = frame_text(frames[-1], len(frames) == 10)
    if len(frames) < 10:
        frames.append([])
    return f"{g['rival']} bowls: {words}. {g['rival']} has {total_score(frames)}."


def roll(d, aim, power, rng=None):
    """Roll one ball. aim: 0 to 5 (AIMS), power: 0 to 2 (POWERS).
    Returns (ok, message, info). info: {"down", "sound" ("strike", "many", "few", "gutter"), "cheer", "over"}."""
    rng = rng or random.random
    b = ensure(d)
    g = b["game"]
    if not g:
        return False, "Start a game first: press Bowl a game.", {}
    if not (0 <= aim < len(AIMS) and 0 <= power < len(POWERS)):
        return False, "Choose where to aim and how hard.", {}
    frames, standing = g["frames"], g["standing"]
    n = len(frames)
    full = first = len(standing) == 10
    down, gutter = _bowl_frame_for(frames, standing, rng, _skill(b), aim, power)
    cnt = len(down)
    lines = []
    cheer = False
    if gutter:
        lines.append("Oh no, the ball rolls into the gutter.")
    if cnt == 10 and first:
        lines.append("Strike!")
        b["strikes"] += 1
        g["streak"] += 1
        cheer = True
        if g["streak"] == 3:
            lines.append("Three strikes in a row. That's a turkey!")
        elif g["streak"] > 3:
            lines.append(f"{g['streak']} strikes in a row!")
    elif not standing and not first:
        lines.append("Spare!")
        b["spares"] += 1
        g["streak"] = 0
        cheer = True
    else:
        g["streak"] = 0 if not first or cnt < 10 else g["streak"]
        if cnt == 0 and not gutter:
            lines.append("The ball slips past without touching a pin.")
        elif cnt:
            lines.append(f"{cnt} pin{'s' if cnt != 1 else ''} down.")
    sound = "strike" if cnt == 10 and full else ("gutter" if gutter or cnt == 0 else ("many" if cnt >= 5 else "few"))
    info = {"down": cnt, "sound": sound, "cheer": cheer, "over": False}
    # what happens next
    if frame_done(frames):
        lines.append(f"Frame {n}: {frame_text(frames[-1], n == 10)}.")
        if g["rival"]:
            lines.append(_rival_frame(g, rng))
        if n == 10:
            return True, " ".join(lines + [_finish(d, b, g)]), dict(info, over=True)
        frames.append([])
        g["standing"] = list(ALL_PINS)
        lines.append(f"Your score: {total_score(frames)}. Frame {n + 1}. All ten pins are standing. Aim for the pocket, 4.")
    else:
        if _new_rack_needed(frames) or not standing:
            g["standing"] = list(ALL_PINS)
            lines.append("Bonus ball! A fresh rack of ten pins.")
        else:
            words = pin_words(standing)
            split = " That's a split." if is_split(standing) else ""
            aim_i = best_aim(standing, False)
            lines.append(f"Pins left: {words}.{split} For the spare, aim {aim_i + 1}: {AIMS[aim_i][0].lower()}.")
    return True, " ".join(lines), info


def _finish(d, b, g):
    score = total_score(g["frames"])
    b["games"] += 1
    best = score > b["best"]
    b["best"] = max(b["best"], score)
    b["skill"] = min(100, b["skill"] + (3 if score >= 150 else 2))
    b["game"] = None
    words = [f"Game over. Your final score is {score}."]
    if best:
        words.append("That's your best game ever!")
    if score == 300:
        d["money"] = d.get("money", 0) + PERFECT_PRIZE
        words.append(f"A perfect game! Twelve strikes in a row. The alley gives you ${PERFECT_PRIZE:,} and your name goes on the wall.")
    elif score >= HIGH_GAME:
        d["money"] = d.get("money", 0) + HIGH_GAME_PRIZE
        words.append(f"Over {HIGH_GAME}! The alley pays you a ${HIGH_GAME_PRIZE} high game prize.")
    if g["rival"]:
        theirs = total_score(g["rival_frames"])
        if score > theirs:
            b["wins"] += 1
            d["money"] = d.get("money", 0) + WIN_PRIZE
            words.append(f"You beat {g['rival']}, {score} to {theirs}! {g['rival']} buys the next round: ${WIN_PRIZE}.")
        elif score < theirs:
            words.append(f"{g['rival']} wins this time, {theirs} to {score}. Ask for a rematch!")
        else:
            words.append(f"A tie with {g['rival']}, {score} to {score}!")
    return " ".join(words)


def quit_game(d):
    b = ensure(d)
    if not b["game"]:
        return False, "You are not bowling right now."
    b["game"] = None
    return True, "You stop bowling and return your shoes. No refunds for the lane."


def game_status(d):
    b = ensure(d)
    g = b["game"]
    if not g:
        return "No game running. Choose who to bowl against and press Bowl a game."
    frames = g["frames"]
    n = len(frames)
    standing = g["standing"]
    ball = len(frames[-1]) + 1
    txt = f"Frame {n}, ball {ball}. Score {total_score(frames)}."
    if len(standing) == 10:
        txt += " All ten pins are standing."
    else:
        txt += f" Pins left: {pin_words(standing)}."
    if g["rival"]:
        txt += f" {g['rival']} has {total_score(g['rival_frames'])}."
    return txt


def score_rows(d):
    """The score sheet, one line per frame."""
    b = ensure(d)
    g = b["game"]
    if not g:
        return []
    frames = g["frames"]
    scores = frame_scores(frames)
    rows = []
    for i, f in enumerate(frames):
        if not f:
            continue
        s = scores[i] if i < len(scores) else None
        rows.append(f"Frame {i + 1}: {frame_text(f, i == 9)}. " + (f"Total {s}." if s is not None else "Waiting for bonus balls."))
    return rows


def buy_pro_shop(d, what):
    b = ensure(d)
    if what == "shoes":
        if b["own_shoes"]:
            return False, "You already own bowling shoes."
        if d.get("money", 0) < OWN_SHOES_PRICE:
            return False, f"Bowling shoes cost ${OWN_SHOES_PRICE}. You do not have enough cash."
        d["money"] -= OWN_SHOES_PRICE
        b["own_shoes"] = True
        return True, f"You buy your own bowling shoes for ${OWN_SHOES_PRICE}. No more rental shoes!"
    if b["own_ball"]:
        return False, "You already have your own ball."
    if d.get("money", 0) < OWN_BALL_PRICE:
        return False, f"A ball drilled for your hand costs ${OWN_BALL_PRICE}. You do not have enough cash."
    d["money"] -= OWN_BALL_PRICE
    b["own_ball"] = True
    return True, (f"The pro shop drills a shiny ball to fit your hand for ${OWN_BALL_PRICE}. "
                  "It goes where you aim more often.")


# ---------------------------------------------------------------------------
# Pinball: three balls. The game tells you which flipper the ball comes to; flip the right one.
# ---------------------------------------------------------------------------
PINBALL_PRICE = 1
PINBALL_REPLAY = 150000          # score this much for a free game
PINBALL_SIDES = [("left", "The ball rolls down toward your left flipper."),
                 ("right", "The ball comes down the right side, toward your right flipper."),
                 ("both", "The ball drops straight down the middle. Flip both!")]
PINBALL_SHOTS = ["You send it up the ramp", "It smacks the bumpers, ding ding ding", "It lights up a target",
                 "It loops around the orbit", "It hits the spinner, whirr", "It drops into the bonus hole"]
PINBALL_SLIP = 0.12              # even a good flip sometimes lets the ball slip down the middle


def start_pinball(d, rng=None):
    rng = rng or random.random
    b = ensure(d)
    if b["pinball"]:
        return False, "You are already playing pinball."
    if d.get("money", 0) < PINBALL_PRICE:
        return False, f"Pinball costs ${PINBALL_PRICE}. You do not have enough cash."
    d["money"] -= PINBALL_PRICE
    side = int(rng() * 3)
    b["pinball"] = {"ball": 1, "score": 0, "side": side, "flips": 0}
    return True, f"You drop in a dollar and pull the plunger. Ball 1 of 3. {PINBALL_SIDES[side][1]}"


def flip(d, choice, rng=None):
    """choice: 0 left, 1 right, 2 both. Returns (ok, message, info {"hit", "drain", "over", "replay"})."""
    rng = rng or random.random
    b = ensure(d)
    p = b["pinball"]
    if not p:
        return False, "Start a pinball game first.", {}
    right = choice == p["side"] or (choice == 2 and p["side"] == 2)
    slip = rng() < PINBALL_SLIP + min(0.2, p["flips"] * 0.01)
    if right and not slip:
        pts = (1 + int(rng() * 5)) * 1000 * (1 + p["flips"] // 5)
        p["score"] += pts
        p["flips"] += 1
        p["side"] = int(rng() * 3)
        shot = PINBALL_SHOTS[int(rng() * len(PINBALL_SHOTS))]
        return True, f"{shot}. {pts:,} points. Score {p['score']:,}. {PINBALL_SIDES[p['side']][1]}", {"hit": True}
    why = "The ball slips right between the flippers." if right else "Wrong flipper! The ball drains."
    p["ball"] += 1
    p["flips"] = 0
    if p["ball"] > 3:
        score = p["score"]
        b["pinball"] = None
        b["pinball_games"] += 1
        best = score > b["pinball_best"]
        b["pinball_best"] = max(b["pinball_best"], score)
        msg = f"{why} Game over. Final score {score:,}." + (" A new high score!" if best else "")
        replay = score >= PINBALL_REPLAY
        if replay:
            d["money"] = d.get("money", 0) + PINBALL_PRICE
            msg += " Knock! You won a free game."
        return True, msg, {"drain": True, "over": True, "replay": replay}
    p["side"] = int(rng() * 3)
    return True, f"{why} Ball {p['ball']} of 3. {PINBALL_SIDES[p['side']][1]}", {"drain": True}


# ---------------------------------------------------------------------------
# Laser tag: ten rounds in the dark arena. Hear where the other team is, and fire that way.
# ---------------------------------------------------------------------------
LASER_PRICE = 12
LASER_ROUNDS = 10
LASER_WIN = 7                    # tags you need for your team to win
LASER_PRIZE = 50
LASER_SPOTS = [("left", "You hear footsteps sneaking up on your left."),
               ("ahead", "Someone giggles behind the wall straight ahead."),
               ("right", "A vest beeps on your right.")]


def start_laser(d, rng=None):
    rng = rng or random.random
    b = ensure(d)
    if b["laser"]:
        return False, "You are already in the laser tag arena."
    if d.get("money", 0) < LASER_PRICE:
        return False, f"Laser tag costs ${LASER_PRICE}. You do not have enough cash."
    d["money"] -= LASER_PRICE
    spot = int(rng() * 3)
    b["laser"] = {"round": 1, "tags": 0, "hits": 0, "spot": spot}
    return True, (f"You pay ${LASER_PRICE}, strap on a glowing vest and grab a blaster. The lights go down and the fog "
                  f"rolls in. Round 1 of {LASER_ROUNDS}. {LASER_SPOTS[spot][1]}")


def fire(d, choice, rng=None):
    """choice: 0 left, 1 ahead, 2 right. Returns (ok, message, info {"tag", "hit", "over", "won"})."""
    rng = rng or random.random
    b = ensure(d)
    lz = b["laser"]
    if not lz:
        return False, "Start a laser tag game first.", {}
    info = {}
    if choice == lz["spot"]:
        lz["tags"] += 1
        msg = "Zap! You tag them. Their vest buzzes."
        info["tag"] = True
    else:
        msg = "You miss!"
        if rng() < 0.4:
            lz["hits"] += 1
            msg += " Zap, they tag you back. Your vest flashes."
            info["hit"] = True
    lz["round"] += 1
    if lz["round"] > LASER_ROUNDS:
        tags = lz["tags"]
        b["laser"] = None
        b["laser_games"] += 1
        b["laser_best"] = max(b["laser_best"], tags)
        won = tags >= LASER_WIN
        msg += f" The lights come up. You made {tags} tags and got tagged {lz['hits']} times."
        if won:
            b["laser_wins"] += 1
            d["money"] = d.get("money", 0) + LASER_PRIZE
            msg += f" Your team wins! The prize is ${LASER_PRIZE}."
        else:
            msg += " The other team wins this time."
        return True, msg, dict(info, over=True, won=won)
    lz["spot"] = int(rng() * 3)
    return True, f"{msg} Round {lz['round']} of {LASER_ROUNDS}. {LASER_SPOTS[lz['spot']][1]}", info


# ---------------------------------------------------------------------------
# Karaoke night: pick a song, then sing it step by step (the same step-by-step tasks as work shifts).
# Song names are made up for the game.
# ---------------------------------------------------------------------------
KARAOKE_PRICE = 3
SONGS = [("Highway Heartbeat", "country"), ("Disco Moon Over Main Street", "disco"), ("Rock the Pin Deck", "rock"),
         ("Sweet Summer Lemonade", "pop"), ("Blue Jeans and Red Lights", "rock and roll"),
         ("My Dog Thinks I'm Famous", "funny"), ("Ten Pins, One Heart", "love song"), ("Gospel Morning Sun", "gospel")]


def _k(key, prompt, sound, done):
    return {"key": key, "prompt": prompt, "sound": sound, "done": done}


def karaoke_steps(song_idx):
    name, kind = SONGS[song_idx]
    return [
        _k("m", "Walk up on the little stage and take the microphone.", "mouse_click", "Tap, tap. Is this thing on? It is!"),
        _k("v", f"Sing the first verse of {name}.", "bar_crowd", f"The crowd starts to listen. This {kind} song suits you."),
        _k("c", "Sing the chorus. Everybody knows this part!", "concert_crowd", "The whole bowling alley sings along."),
        _k("h", "Hit the big high note.", "bowl_cheer", "You hold it... and hold it... Nailed it!"),
        _k("b", "Take a bow.", "karaoke_applause", "Big applause from the lanes."),
    ]


def start_karaoke(d, song_idx):
    if not 0 <= song_idx < len(SONGS):
        return False, "Choose a song first.", "", []
    if d.get("money", 0) < KARAOKE_PRICE:
        return False, f"A karaoke song costs ${KARAOKE_PRICE}. You do not have enough cash.", "", []
    d["money"] -= KARAOKE_PRICE
    name = SONGS[song_idx][0]
    return True, f"You pay ${KARAOKE_PRICE} and the DJ calls your name. Your song is {name}.", f"Karaoke: {name}", karaoke_steps(song_idx)


def finish_karaoke(d, song_idx, rng=None):
    rng = rng or random.random
    b = ensure(d)
    b["songs"] += 1
    stars = 3 + int(rng() * 3)
    tip = 5 * stars if stars == 5 else 0
    d["money"] = d.get("money", 0) + tip
    msg = f"The karaoke screen gives you {stars} stars out of 5 for {SONGS[song_idx][0]}."
    if tip:
        msg += f" A perfect score! The crowd tips you ${tip}."
    return msg


# ---------------------------------------------------------------------------
# The snack bar
# ---------------------------------------------------------------------------
# (name, price, how much it fills you up, sound)
SNACKS = [("Big tub of buttered popcorn", 4.0, 12, "snack_popcorn"), ("Nachos with cheese and jalapenos", 6.5, 22, "snack_popcorn"),
          ("Slice of pepperoni pizza", 4.5, 20, "eat_meal"), ("Hot dog with mustard", 3.5, 16, "eat_meal"),
          ("Basket of chicken tenders and fries", 9.0, 35, "eat_meal"), ("Soft pretzel", 3.0, 10, "eat_meal"),
          ("Can of soda", 2.0, 3, "snack_soda"), ("Fountain soda, extra ice", 2.5, 3, "snack_pour"),
          ("Blue raspberry slushie", 3.5, 4, "snack_pour")]


def buy_snack(d, idx, daily):
    """daily: the day's needs, with "hunger" (0 starving to 100 full)."""
    if not 0 <= idx < len(SNACKS):
        return False, "Choose something from the snack bar first.", None
    name, price, fill, sound = SNACKS[idx]
    if d.get("money", 0) < price:
        return False, f"{name} costs ${price:.2f}. You do not have enough cash.", None
    d["money"] -= price
    ensure(d)["snacks"] += 1
    daily["hunger"] = min(100, daily.get("hunger", 50) + fill)
    return True, f"You buy {name.lower()} for ${price:.2f}. Yum!", sound


def snack_rows():
    return [f"{n}, ${p:.2f}" for n, p, _f, _s in SNACKS]
