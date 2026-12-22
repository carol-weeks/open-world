"""Open World 2.34.0: the Craft Center. Take classes to learn crafts, make things, and sell them at the craft fair.

Ten crafts, each with a teacher and three classes: Beginner, Intermediate and Advanced. A class is done one
step at a time with real sounds (the same step-by-step tasks as work shifts). Every class you pass lets you
make a new project at home: pay for the materials, make it step by step, and it goes on your craft shelf.
Keep it, or sell everything on the shelf at the Saturday craft fair.

The phone game (www/crafts.js, data in www/goals_data.js) follows the same rules.
Copyright (C) 2026 Carol Weeks and Joshua Hildebrand. Licensed under the GNU AGPL version 3 or later.
"""


def _s(key, prompt, sound, done):
    return {"key": key, "prompt": prompt, "sound": sound, "done": done}


LEVELS = ["Beginner", "Intermediate", "Advanced"]
CLASS_PRICES = [50, 120, 250]
MATERIALS = [15, 35, 70]          # what the materials for a project cost, by level
SELL_VALUES = [40, 110, 260]      # what a finished project sells for at the craft fair

# Each craft: id, name, teacher, a few words, the projects (one per level) and the class steps (one list per level).
CRAFTS = [
    {"id": "knitting", "name": "Knitting and Crochet", "teacher": "Grandma Rose",
     "about": "Yarn, needles and a crochet hook. Make cozy things to wear and give.",
     "projects": ["Warm wool scarf", "Cable-knit beanie", "Crocheted granny-square blanket"],
     "classes": [
         [_s("y", "Pick a soft ball of yarn and a pair of needles.", "shopping_bag", "You choose a deep red wool."),
          _s("c", "Cast on twenty stitches.", "mouse_click", "Twenty loops sit on your needle."),
          _s("k", "Knit your first row.", "mouse_double", "Click, click. A whole row!"),
          _s("p", "Purl the next row.", "mouse_double", "Now you know both stitches."),
          _s("b", "Bind off and snip the yarn.", "craft_scissors", "You knitted your first swatch.")],
         [_s("r", "Knit in a round on circular needles.", "mouse_double", "No seams needed."),
          _s("c", "Twist stitches into a cable.", "mouse_click", "A braid pattern appears."),
          _s("d", "Decrease to shape the crown.", "mouse_double", "The hat starts to close."),
          _s("w", "Weave in the loose ends.", "craft_scissors", "Neat and tidy.")],
         [_s("h", "Pick up a crochet hook.", "drawer_open", "Grandma Rose shows you how to hold it."),
          _s("c", "Chain six and join a ring.", "mouse_click", "A little circle of yarn."),
          _s("t", "Work treble clusters around the ring.", "mouse_double", "A granny square takes shape."),
          _s("j", "Join the squares together.", "mouse_double", "The squares become a blanket."),
          _s("e", "Crochet a border all the way around.", "mouse_double", "Beautiful work.")],
     ]},
    {"id": "woodworking", "name": "Woodworking", "teacher": "Hank the carpenter",
     "about": "Saws, sandpaper and a hammer. Build things that last.",
     "projects": ["Wooden birdhouse", "Oak cutting board", "Hand-built rocking chair"],
     "classes": [
         [_s("g", "Put on your safety glasses.", "drawer_close", "Safety first, says Hank."),
          _s("m", "Measure and mark the board.", "class_writing", "Measure twice, cut once."),
          _s("s", "Saw along the line.", "build_saw", "A clean cut."),
          _s("a", "Sand the rough edges.", "craft_sand", "Smooth as glass."),
          _s("h", "Hammer the pieces together.", "build_hammer", "Your first box!")],
         [_s("p", "Plane the oak flat.", "craft_sand", "Long curls of wood fall away."),
          _s("g", "Glue strips into a block.", "drawer_close", "Clamp it tight."),
          _s("a", "Sand it with finer and finer paper.", "craft_sand", "It feels like silk."),
          _s("o", "Rub in food-safe oil.", "paint_brush", "The grain glows.")],
         [_s("d", "Draw the chair plan.", "class_writing", "Every curve on paper."),
          _s("s", "Saw out the rockers.", "build_saw", "Two matching curves."),
          _s("j", "Cut the joints.", "build_hammer_2", "Tight fitting joints."),
          _s("a", "Sand every piece.", "craft_sand", "No splinters anywhere."),
          _s("f", "Assemble and finish the chair.", "paint_brush", "It rocks perfectly.")],
     ]},
    {"id": "pottery", "name": "Pottery", "teacher": "Mei at the wheel",
     "about": "Clay, a spinning wheel and a hot kiln. Make bowls, mugs and vases.",
     "projects": ["Pinch-pot candy dish", "Glazed coffee mug", "Tall flower vase"],
     "classes": [
         [_s("w", "Wedge the clay to push out the air.", "cook_chop", "The clay is soft and even."),
          _s("p", "Pinch a pot with your thumbs.", "cook_chop_2", "A little bowl appears."),
          _s("s", "Smooth it with a wet sponge.", "sink_faucet", "No cracks."),
          _s("k", "Put it in the kiln.", "cook_oven", "It bakes hard."),
          _s("g", "Brush on glaze.", "paint_brush", "A shiny blue finish.")],
         [_s("c", "Center the clay on the wheel.", "cook_mixer", "It spins round and true."),
          _s("o", "Open the clay with your thumbs.", "cook_mixer", "A hollow forms."),
          _s("u", "Pull up the walls.", "cook_mixer", "A mug shape rises."),
          _s("h", "Attach a handle.", "cook_chop", "Perfect for coffee."),
          _s("k", "Fire and glaze it.", "cook_oven", "Ready to use.")],
         [_s("c", "Center a big lump of clay.", "cook_mixer", "Mei nods. Good."),
          _s("u", "Pull the walls up tall.", "cook_mixer", "Taller than ever."),
          _s("n", "Narrow the neck.", "cook_mixer", "A graceful vase."),
          _s("t", "Trim the bottom.", "craft_scissors", "Clean and light."),
          _s("k", "Fire it twice in the kiln.", "cook_oven", "A vase worth showing off.")],
     ]},
    {"id": "painting", "name": "Painting", "teacher": "Pablo the painter",
     "about": "Brushes, canvas and color. Paint landscapes and portraits.",
     "projects": ["Small watercolor of a lake", "Acrylic sunset on canvas", "Oil portrait in a frame"],
     "classes": [
         [_s("s", "Sketch the outline in pencil.", "class_writing", "Light, gentle lines."),
          _s("w", "Wet the paper.", "sink_faucet", "Ready for color."),
          _s("b", "Brush a blue wash for the sky.", "paint_brush", "It blends softly."),
          _s("d", "Add darker trees.", "paint_brush", "Your lake comes alive.")],
         [_s("m", "Mix orange, pink and purple.", "paint_brush", "A sunset palette."),
          _s("b", "Blend the sky.", "paint_brush", "Warm colors melt together."),
          _s("s", "Paint the sun low over the water.", "paint_brush", "Glowing."),
          _s("h", "Add highlights.", "paint_brush", "It sparkles.")],
         [_s("s", "Sketch your subject.", "class_writing", "The face takes form."),
          _s("u", "Paint the underlayer.", "paint_brush", "Shadows first."),
          _s("l", "Build up layers of oil.", "paint_brush", "Rich and deep."),
          _s("d", "Add details to the eyes.", "paint_brush", "They seem to look back."),
          _s("f", "Frame and sign it.", "build_hammer", "A real portrait.")],
     ]},
    {"id": "jewelry", "name": "Jewelry Making", "teacher": "Sofia the silversmith",
     "about": "Beads, wire and silver. Make bracelets, rings and necklaces.",
     "projects": ["Beaded friendship bracelet", "Hammered silver ring", "Silver pendant necklace"],
     "classes": [
         [_s("p", "Pick out colored beads.", "shop_chime", "A rainbow in a dish."),
          _s("s", "String them on stretchy cord.", "mouse_click", "Click, click, bead by bead."),
          _s("t", "Tie a strong knot.", "hangers", "It holds."),
          _s("c", "Clip the ends.", "craft_scissors", "A bracelet!")],
         [_s("c", "Cut a strip of silver.", "craft_scissors", "Shiny metal."),
          _s("b", "Bend it around the ring mandrel.", "craft_anvil", "A circle."),
          _s("h", "Hammer a texture into it.", "craft_anvil", "Tap tap tap."),
          _s("p", "Polish it.", "craft_sand", "It shines.")],
         [_s("s", "Saw out a pendant shape.", "build_saw", "A tiny heart."),
          _s("f", "File the edges.", "craft_sand", "Smooth."),
          _s("h", "Hammer it on the anvil.", "craft_anvil", "Ringing metal."),
          _s("l", "Add a loop and a chain.", "mouse_click", "It hangs just right."),
          _s("p", "Polish until it gleams.", "craft_sand", "Gorgeous.")],
     ]},
    {"id": "sewing", "name": "Sewing", "teacher": "Ms. Patel",
     "about": "Fabric, scissors and a sewing machine. Make bags, clothes and more.",
     "projects": ["Tote bag", "Throw pillow with a zipper", "Sundress you made yourself"],
     "classes": [
         [_s("t", "Thread the sewing machine.", "mouse_click", "Ms. Patel checks it. Good."),
          _s("c", "Cut two squares of fabric.", "craft_scissors", "Neat edges."),
          _s("p", "Pin them together.", "drawer_close", "Lined up."),
          _s("s", "Sew a straight seam.", "craft_sew", "Whirr! Straight as a ruler."),
          _s("i", "Press it with the iron.", "shower", "Crisp and flat.")],
         [_s("c", "Cut the pillow pieces.", "craft_scissors", "Front and back."),
          _s("z", "Sew in the zipper.", "craft_sew", "It zips open and shut."),
          _s("s", "Sew around the edges.", "craft_sew", "All four sides."),
          _s("f", "Turn it and stuff it.", "couch_sit", "Soft and plump.")],
         [_s("p", "Lay out the paper pattern.", "class_writing", "Every piece in place."),
          _s("c", "Cut out the fabric.", "craft_scissors", "Careful curves."),
          _s("s", "Sew the bodice.", "craft_sew", "It takes shape."),
          _s("k", "Gather and attach the skirt.", "craft_sew", "It twirls."),
          _s("h", "Hem the dress.", "craft_sew", "Ready to wear.")],
     ]},
    {"id": "candles", "name": "Candle Making", "teacher": "Willow",
     "about": "Wax, wicks and scents. Make candles that fill a room with a lovely smell.",
     "projects": ["Lavender jar candle", "Layered rainbow candle", "Hand-dipped taper candles"],
     "classes": [
         [_s("m", "Melt the wax on the stove.", "cook_stove", "It turns clear and liquid."),
          _s("s", "Stir in lavender scent.", "cook_boil", "Smells wonderful."),
          _s("w", "Set the wick in the jar.", "drawer_close", "Standing straight."),
          _s("p", "Pour the wax.", "coffee_pour", "Slowly to the top."),
          _s("l", "Light it when it sets.", "craft_match", "A warm little flame.")],
         [_s("m", "Melt three colors of wax.", "cook_stove", "Red, yellow and blue."),
          _s("p", "Pour the first layer.", "coffee_pour", "Let it cool."),
          _s("n", "Pour the next layers.", "coffee_pour", "Stripes of color."),
          _s("l", "Light it to test.", "craft_match", "It burns evenly.")],
         [_s("m", "Melt a deep pot of wax.", "cook_stove", "Hot and ready."),
          _s("d", "Dip the wick again and again.", "cook_boil", "Layer by layer."),
          _s("c", "Cool it in water between dips.", "sink_faucet", "It thickens."),
          _s("t", "Trim the bottoms.", "craft_scissors", "Two tall tapers."),
          _s("l", "Light one.", "craft_match", "Elegant.")],
     ]},
    {"id": "leather", "name": "Leatherworking", "teacher": "Big Jim",
     "about": "Leather, stamps and stitching. Make wallets, belts and bags.",
     "projects": ["Leather keychain", "Hand-stitched wallet", "Tooled leather belt"],
     "classes": [
         [_s("c", "Cut a strip of leather.", "craft_scissors", "It smells like a saddle shop."),
          _s("p", "Punch a hole.", "build_hammer", "Clean hole."),
          _s("s", "Stamp your initial.", "build_hammer_2", "Your letter shows."),
          _s("r", "Add the key ring.", "keys_jingle", "Jingle jingle.")],
         [_s("c", "Cut the wallet pieces.", "craft_scissors", "Outer and pockets."),
          _s("m", "Mark the stitch holes.", "class_writing", "Evenly spaced."),
          _s("p", "Punch the holes.", "build_hammer", "A neat row."),
          _s("s", "Saddle-stitch by hand.", "hangers", "Strong stitches."),
          _s("e", "Burnish the edges.", "craft_sand", "Smooth and dark.")],
         [_s("c", "Cut a long belt strap.", "craft_scissors", "Straight and true."),
          _s("w", "Wet the leather.", "sink_faucet", "Ready to tool."),
          _s("t", "Tool a pattern of leaves.", "build_hammer_3", "Tap tap tap."),
          _s("d", "Dye it brown.", "paint_brush", "Rich color."),
          _s("b", "Attach the buckle.", "keys_jingle", "A belt to be proud of.")],
     ]},
    {"id": "soap", "name": "Soap Making", "teacher": "Daisy",
     "about": "Oils, scents and molds. Make soap bars for gifts.",
     "projects": ["Honey oatmeal soap bar", "Swirled lavender soap", "Gift box of goat milk soaps"],
     "classes": [
         [_s("m", "Melt the soap base.", "cook_stove", "Smooth and warm."),
          _s("a", "Add honey and oats.", "cook_chop", "Smells sweet."),
          _s("p", "Pour it into a mold.", "coffee_pour", "A perfect rectangle."),
          _s("u", "Pop it out when it sets.", "drawer_open", "Your first bar.")],
         [_s("m", "Melt two colors.", "cook_stove", "White and purple."),
          _s("p", "Pour them together.", "coffee_pour", "Swirling."),
          _s("s", "Swirl with a stick.", "cook_boil", "Marble patterns."),
          _s("c", "Cut into bars.", "cook_chop", "Each one different.")],
         [_s("m", "Mix oils and goat milk.", "cook_mixer", "Creamy."),
          _s("s", "Stir until it thickens.", "cook_boil", "Like pudding."),
          _s("p", "Pour into molds.", "coffee_pour", "Six bars."),
          _s("c", "Cure them for weeks.", "drawer_close", "Patience pays."),
          _s("w", "Wrap them in a gift box.", "shopping_bag", "A perfect present.")],
     ]},
    {"id": "quilting", "name": "Quilting", "teacher": "Aunt Bea",
     "about": "Squares of fabric, stitched into quilts full of memories.",
     "projects": ["Patchwork potholder", "Baby quilt", "Full-size star quilt"],
     "classes": [
         [_s("c", "Cut fabric squares.", "craft_scissors", "Nine bright squares."),
          _s("a", "Arrange them.", "drawer_close", "A pretty pattern."),
          _s("s", "Sew them in rows.", "craft_sew", "Rows join."),
          _s("b", "Bind the edges.", "craft_sew", "A potholder!")],
         [_s("c", "Cut soft cotton squares.", "craft_scissors", "Pastel colors."),
          _s("s", "Sew the top together.", "craft_sew", "A little quilt top."),
          _s("l", "Layer batting and backing.", "couch_sit", "Soft as a cloud."),
          _s("q", "Quilt through the layers.", "craft_sew", "Wavy lines."),
          _s("b", "Bind the edges.", "craft_sew", "Ready for a baby.")],
         [_s("d", "Design a star pattern.", "class_writing", "Points everywhere."),
          _s("c", "Cut dozens of triangles.", "craft_scissors", "So many pieces."),
          _s("s", "Sew the star blocks.", "craft_sew", "Stars shine."),
          _s("j", "Join all the blocks.", "craft_sew", "It covers a whole bed."),
          _s("q", "Quilt and bind it.", "craft_sew", "An heirloom.")],
     ]},
]
CRAFT_BY_ID = {c["id"]: c for c in CRAFTS}


def ensure(d):
    c = d.setdefault("crafts", {})
    c.setdefault("levels", {})        # craft id -> classes passed (0 to 3)
    c.setdefault("shelf", [])         # [{"craft", "level", "name"}]
    c.setdefault("made", 0)
    c.setdefault("sold", 0)
    c.setdefault("earned", 0)
    return c


def level(d, cid):
    return ensure(d)["levels"].get(cid, 0)


def craft_rows(d):
    rows = []
    for c in CRAFTS:
        lv = level(d, c["id"])
        if lv >= len(LEVELS):
            nxt = "All three classes passed. You are a master."
        else:
            nxt = f"Next class: {LEVELS[lv]}, ${CLASS_PRICES[lv]}."
        known = f"You passed {lv} of 3 classes." if lv else "Not started."
        rows.append(f"{c['name']} with {c['teacher']}: {c['about']} {known} {nxt}")
    return rows


def start_class(d, cid):
    """Pay for the next class. Returns (ok, message, title, steps)."""
    c = CRAFT_BY_ID.get(cid)
    if c is None:
        return False, "Choose a craft first.", "", []
    lv = level(d, cid)
    if lv >= len(LEVELS):
        return False, f"You passed every {c['name']} class. Make a project instead.", "", []
    price = CLASS_PRICES[lv]
    if d.get("money", 0) < price:
        return False, f"The {LEVELS[lv]} {c['name']} class costs ${price}. You do not have enough cash.", "", []
    d["money"] -= price
    title = f"{LEVELS[lv]} {c['name']} class with {c['teacher']}"
    return True, f"You pay ${price} and sit down for the {title}. {c['teacher']} says: Let's begin!", title, c["classes"][lv]


def finish_class(d, cid):
    c = CRAFT_BY_ID[cid]
    cr = ensure(d)
    lv = cr["levels"].get(cid, 0)
    if lv < len(LEVELS):
        cr["levels"][cid] = lv + 1
    life = d.setdefault("life", {})
    life["mental"] = max(0, min(100, life.get("mental", 50) + 5))
    lv = cr["levels"][cid]
    return (f"You passed the {LEVELS[lv - 1]} {c['name']} class! {c['teacher']} says: Well done. "
            f"Now you can make a {c['projects'][lv - 1].lower()} at home.")


def project_choices(d, cid):
    """[(level index, project name)] that you can make for this craft."""
    c = CRAFT_BY_ID.get(cid)
    if c is None:
        return []
    return [(i, c["projects"][i]) for i in range(level(d, cid))]


def start_project(d, cid, lv):
    """Buy materials for a project. Returns (ok, message, title, steps)."""
    c = CRAFT_BY_ID.get(cid)
    if c is None:
        return False, "Choose a craft first.", "", []
    if lv >= level(d, cid):
        if level(d, cid) == 0:
            return False, f"Take the Beginner {c['name']} class first.", "", []
        return False, f"Pass the {LEVELS[lv]} {c['name']} class first.", "", []
    cost = MATERIALS[lv]
    if d.get("money", 0) < cost:
        return False, f"Materials for a {c['projects'][lv].lower()} cost ${cost}. You do not have enough cash.", "", []
    d["money"] -= cost
    title = f"Making a {c['projects'][lv].lower()}"
    return True, f"You buy materials for ${cost} and set up your craft table. Let's make a {c['projects'][lv].lower()}.", \
        title, c["classes"][lv]


def finish_project(d, cid, lv):
    c = CRAFT_BY_ID[cid]
    cr = ensure(d)
    cr["shelf"].append({"craft": cid, "level": lv, "name": c["projects"][lv]})
    cr["made"] += 1
    life = d.setdefault("life", {})
    life["mental"] = max(0, min(100, life.get("mental", 50) + 4))
    return (f"You made a {c['projects'][lv].lower()}! It goes on your craft shelf. "
            f"It would sell for ${SELL_VALUES[lv]} at the craft fair.")


def shelf_rows(d):
    shelf = ensure(d)["shelf"]
    if not shelf:
        return ["Your craft shelf is empty. Make a project to fill it."]
    return [f"{it['name']} ({CRAFT_BY_ID[it['craft']]['name']}), worth ${SELL_VALUES[it['level']]}." for it in shelf]


def sell_all(d):
    cr = ensure(d)
    if not cr["shelf"]:
        return False, "Your craft shelf is empty. Make something first."
    total = sum(SELL_VALUES[it["level"]] for it in cr["shelf"])
    n = len(cr["shelf"])
    cr["shelf"] = []
    cr["sold"] += n
    cr["earned"] += total
    d["money"] = d.get("money", 0) + total
    return True, (f"You set up a table at the craft fair. Shoppers love your work, and you sell "
                  f"{n} craft{'s' if n != 1 else ''} for ${total:,} in all.")


def summary(d):
    cr = ensure(d)
    passed = sum(cr["levels"].values())
    masters = sum(1 for v in cr["levels"].values() if v >= len(LEVELS))
    return (f"Classes passed: {passed} of {len(CRAFTS) * len(LEVELS)}. Crafts mastered: {masters} of {len(CRAFTS)}. "
            f"Things you made: {cr['made']}. On your shelf: {len(cr['shelf'])}. "
            f"Sold at the craft fair: {cr['sold']}, for ${cr['earned']:,}.")
