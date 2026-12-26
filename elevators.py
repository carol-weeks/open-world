#!/usr/bin/env python3
"""2.40.0: elevators. Apartment buildings and the mansion have an elevator: you ride it up to your floor when
you go home, and down to the lobby when you leave, and you can ride it to the building's other floors.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""

# Each building's stops, lowest first: (floor number, name, what you find there). "home" is your floor.
BUILDINGS = {
    "apt": {"name": "Maple Court Apartments", "home": 4, "lobby": 0, "stops": [
        (-1, "Basement laundry room", "Washers and dryers hum, and there is a folding table and a vending machine."),
        (0, "Lobby", "The front doors, the mailboxes and a doorman's desk."),
        (4, "Fourth floor, your apartment", "Your hallway. Your front door is on the left."),
        (6, "Rooftop garden", "Planters, benches and a view over Maple Ridge. Wind chimes move in the breeze."),
    ]},
    "loft": {"name": "Ironport Brick Lofts", "home": 3, "lobby": 0, "stops": [
        (0, "Lobby", "An old freight lobby with brick walls and the mailboxes."),
        (3, "Third floor, your loft", "A wide hallway with steel doors. Yours is at the end."),
        (5, "Rooftop deck", "A deck over the busy streets of Ironport, with the river beyond."),
    ]},
    "penthouse": {"name": "Granite City Tower", "home": 40, "lobby": 0, "stops": [
        (-2, "Parking garage", "Rows of parked cars and the hum of the ventilation fans."),
        (0, "Lobby", "A marble lobby with a concierge desk and a fountain."),
        (12, "Fitness center", "Treadmills, weights and a pool with a view of the city."),
        (38, "Sky lounge", "A quiet lounge with big windows high above the traffic."),
        (40, "Fortieth floor, your penthouse", "A private landing. Your penthouse door is straight ahead."),
    ]},
    "mansion": {"name": "Ocean Bay Mansion", "home": 0, "lobby": 0, "private": True, "stops": [
        (-1, "Garage level", "Your garage and the wine cellar."),
        (0, "Main floor", "The front hall, the kitchen and the living room."),
        (2, "Bedroom floor", "The bedrooms and a balcony over the private beach."),
        (3, "Rooftop terrace", "A terrace with the ocean all around and gulls overhead."),
    ]},
}
SECONDS_PER_FLOOR = 0.35   # how long the ride takes, for the sounds
MIN_RIDE = 2.5


def building(hid):
    return BUILDINGS.get(hid)


def has_elevator(hid):
    return hid in BUILDINGS


def stop_name(hid, floor):
    b = BUILDINGS[hid]
    return next((n for f, n, _t in b["stops"] if f == floor), f"floor {floor}")


def where(data, hid):
    """The floor you are on in this building (the lobby, or the main floor of the mansion, when not set)."""
    b = BUILDINGS[hid]
    return data.setdefault("home", {}).get("elev_floor", {}).get(hid, b["lobby"])


def ride_seconds(a, b):
    return max(MIN_RIDE, abs(a - b) * SECONDS_PER_FLOOR + 1.5)


def ride(data, hid, to_floor):
    """Ride the elevator to a stop. Returns (seconds, sentence), or (0, why not)."""
    b = BUILDINGS.get(hid)
    if not b:
        return 0, "This home has no elevator."
    stops = [f for f, _n, _t in b["stops"]]
    if to_floor not in stops:
        return 0, "The elevator doesn't stop there."
    here = where(data, hid)
    if here == to_floor:
        return 0, f"You are already at {stop_name(hid, to_floor)}."
    data["home"].setdefault("elev_floor", {})[hid] = to_floor
    secs = ride_seconds(here, to_floor)
    way = "up" if to_floor > here else "down"
    about = next(t for f, _n, t in b["stops"] if f == to_floor)
    return secs, (f"You press the button and the elevator doors close. You ride {way} from {stop_name(hid, here)} "
                  f"to {stop_name(hid, to_floor)}. Ding! The doors open. {about}")


def ride_home(data, hid):
    """Going home: up from the lobby to your floor (nothing to ride when you are there already)."""
    b = BUILDINGS.get(hid)
    if not b or b.get("private") or where(data, hid) == b["home"]:
        return 0, ""
    return ride(data, hid, b["home"])


def ride_out(data, hid):
    """Leaving: down from your floor to the lobby."""
    b = BUILDINGS.get(hid)
    if not b or b.get("private"):
        return 0, ""
    data["home"].setdefault("elev_floor", {})[hid] = b["home"]
    return ride(data, hid, b["lobby"])


def at_home_floor(data, hid):
    b = BUILDINGS.get(hid)
    return not b or b.get("private") or where(data, hid) == b["home"]


def stops(hid):
    """[(floor, label)] for the elevator buttons."""
    b = BUILDINGS.get(hid)
    return [(f, n) for f, n, _t in b["stops"]] if b else []
