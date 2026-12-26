#!/usr/bin/env python3
"""2.39.0: buying homes. Buy the Starter Apartment instead of renting it, and buy the apartment or any
house with a payment plan: a down payment now, then monthly payments that come out by themselves when
they are due (from checking, else cash). Renting stays as it was.
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import datetime

APARTMENT_PRICE = 25000     # buying the Starter Apartment in Maple Ridge outright
DOWN_RATE = 0.10            # a payment plan starts with 10 percent down
FEE_RATE = 0.06             # and a 6 percent finance charge on the rest
PAYMENTS = 24               # paid in 24 monthly payments
PERIOD_DAYS = 30            # one payment every 30 days


def money(v):
    v = round(float(v), 2)
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def _date(iso):
    return datetime.date.fromisoformat(iso)


def _add_days(iso, days):
    return (_date(iso) + datetime.timedelta(days=days)).isoformat()


def terms(price):
    """What a payment plan for this price costs: down payment, then PAYMENTS payments."""
    price = round(float(price), 2)
    down = round(max(500.0, price * DOWN_RATE), 2) if price > 500 else price
    rest = round(price - down, 2)
    owed = round(rest * (1 + FEE_RATE), 2)
    payment = round(owed / PAYMENTS, 2) if owed > 0 else 0.0
    return {"price": price, "down": down, "financed": rest, "owed": owed, "payment": payment,
            "payments": PAYMENTS if owed > 0 else 0, "total": round(down + owed, 2)}


def terms_text(price):
    t = terms(price)
    return (f"{money(t['down'])} down, then {t['payments']} monthly payments of {money(t['payment'])} "
            f"(total {money(t['total'])}, a {int(FEE_RATE * 100)} percent finance charge)")


def plans(data):
    return data.setdefault("home", {}).setdefault("plans", {})


def has_plan(data, hid):
    return hid in plans(data)


def apartment_owned(data):
    return bool(data.get("home", {}).get("apt_owned"))


def own(data, hid):
    """Mark a home as yours (bought outright or on a plan)."""
    h = data.setdefault("home", {})
    h.setdefault("owned", [])
    if hid not in h["owned"]:
        h["owned"].append(hid)
    if hid == "apt":
        h["apt_owned"] = True
        h["apt_rented"] = True      # the apartment's doors, lock and rooms work as for a lease


def open_plan(data, hid, name, price, today):
    """After the down payment is paid: the home is yours, and the plan is recorded."""
    t = terms(price)
    own(data, hid)
    if t["owed"] > 0:
        plans(data)[hid] = {"name": name, "price": t["price"], "owed": t["owed"], "payment": t["payment"],
                            "payments_left": t["payments"], "next_due": _add_days(today, PERIOD_DAYS),
                            "started": today}
    return t


def _take(data, amount):
    """Take a payment from checking (when the bank account has enough), else from cash. Returns the
    words for where it came from, or None when there isn't enough."""
    bank = data.get("bank", {})
    if bank.get("opened") and bank.get("checking", 0) >= amount:
        bank["checking"] = round(bank["checking"] - amount, 2)
        return f"checking ({money(bank['checking'])} left)"
    if data.get("money", 0) >= amount:
        data["money"] = round(data["money"] - amount, 2)
        return f"cash ({money(data['money'])} left)"
    return None


def _note(data, text):
    bank = data.get("bank")
    if isinstance(bank, dict) and isinstance(bank.get("history"), list):
        bank["history"].insert(0, text)


def pay(data, hid):
    """Make the next payment on a plan now (early is fine). Returns (ok, message)."""
    p = plans(data).get(hid)
    if not p:
        return False, "You have no payment plan on that home."
    amount = min(p["payment"], p["owed"]) if p["payments_left"] > 1 else p["owed"]
    via = _take(data, amount)
    if via is None:
        return False, (f"The payment on {p['name']} is {money(amount)}, and you don't have that in checking or cash. "
                       f"It is due {p['next_due']}.")
    p["owed"] = round(p["owed"] - amount, 2)
    p["payments_left"] -= 1
    _note(data, f"Home payment, {p['name']} (-{money(amount)})")
    if p["payments_left"] <= 0 or p["owed"] <= 0.005:
        del plans(data)[hid]
        return True, f"Paid {money(amount)} from {via}. That was the last payment: {p['name']} is paid off and all yours!"
    p["next_due"] = _add_days(p["next_due"], PERIOD_DAYS)
    return True, (f"Paid {money(amount)} on {p['name']} from {via}. {p['payments_left']} payments left, "
                  f"{money(p['owed'])} owed. Next payment due {p['next_due']}.")


def pay_off(data, hid):
    """Pay everything still owed on a plan at once."""
    p = plans(data).get(hid)
    if not p:
        return False, "You have no payment plan on that home."
    via = _take(data, p["owed"])
    if via is None:
        return False, f"Paying off {p['name']} takes {money(p['owed'])}, and you don't have that in checking or cash."
    _note(data, f"Home paid off, {p['name']} (-{money(p['owed'])})")
    del plans(data)[hid]
    return True, f"Paid {money(p['owed'])} from {via}. {p['name']} is paid off and all yours!"


def autopay(data, today):
    """Payments that are due come out by themselves. Returns sentences to say (nothing when nothing was due)."""
    out = []
    for hid in list(plans(data)):
        p = plans(data).get(hid)
        while p and p["next_due"] <= today:
            ok, msg = pay(data, hid)
            if not ok:
                if p.get("warned") != p["next_due"]:
                    p["warned"] = p["next_due"]
                    out.append(f"A home payment of {money(p['payment'])} on {p['name']} is due, and there isn't enough "
                               f"in checking or cash. It comes out by itself as soon as you have it.")
                break
            out.append("Automatic home payment. " + msg)
            p = plans(data).get(hid)
    return out


def summary(data):
    """One sentence about each plan, or "" when there are none."""
    ps = plans(data)
    if not ps:
        return ""
    parts = [f"{p['name']}: {money(p['owed'])} owed, {p['payments_left']} payments left of {money(p['payment'])} each, "
             f"next due {p['next_due']}" for p in ps.values()]
    return "Payment plans: " + "; ".join(parts) + "."
