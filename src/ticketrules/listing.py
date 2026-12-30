"""A listing as plain facts: the price, each charge, and what each screen shows."""

import datetime as dt
import difflib
from decimal import Decimal

TOP = ("name", "place", "shown", "item", "seller", "yearly_sales", "base_price", "charges", "steps", "has_ticket", "says", "buyer_confirms", "refunds", "address", "names")
CHARGE = ("name", "amount", "goes_to", "said_to_be", "avoidable", "preselected", "chosen", "after_purchase", "true_purpose")
STEP = ("name", "shows_price", "total", "total_size", "itemized", "place_and_seat", "final", "final_size", "explains", "pay")
CHOICES = {"place": ("US", "MN", "MD"), "item": ("live event ticket", "film ticket", "short stay", "long rental"), "seller": ("operator", "reseller", "marketplace"),
           "has_ticket": ("yes", "contract", "season package", "no")}
GOES_TO = ("seller", "government", "shipping")
SIZES = ("largest", "same", "smaller")
SAYS = ("resale_site", "price_may_differ", "check_with_venue", "refund_policy")
REFUNDS = ("counterfeit", "canceled", "not_as_described")


def known(raw, allowed, where):
    if not isinstance(raw, dict):
        raise ValueError(f"{where} must be an object")
    for k in raw:
        if k not in allowed:
            near = difflib.get_close_matches(str(k), allowed, 1)
            raise ValueError(f"{where}: unknown entry {k!r}" + (f", did you mean {near[0]!r}?" if near else ""))


def money(v, where):
    if v is None:
        return None
    try:
        if isinstance(v, bool):
            raise ArithmeticError
        d = Decimal(str(v))
    except ArithmeticError:
        raise ValueError(f"{where} must be an amount, got {v!r}") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"{where} cannot be negative or endless")
    return d


def one_of(v, allowed, where):
    if v is not None and v not in allowed:
        raise ValueError(f"{where} must be one of {', '.join(allowed)}, got {v!r}")
    return v


def yes_no(v, where):
    if v is not None and not isinstance(v, bool):
        raise ValueError(f"{where} must be true or false")
    return v


def some_of(v, allowed, where):
    if v is None:
        return None
    if not isinstance(v, list):
        raise ValueError(f"{where} must be a list")
    for x in v:
        one_of(x, allowed, where)
    return v


def read(raw: dict) -> dict:
    known(raw, TOP, "listing")
    try:
        shown = dt.date.fromisoformat(raw["shown"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("shown must be a date such as 2026-10-01") from None
    if raw.get("base_price") is None or not raw.get("steps") or not isinstance(raw["steps"], list) or not isinstance(raw.get("charges", []), list):
        raise ValueError("a listing needs base_price, a list of charges and at least one step")
    x = {k: one_of(raw.get(k), v, k) for k, v in CHOICES.items()}
    x["place"], x["item"] = x["place"] or "US", x["item"] or "live event ticket"
    x |= {"name": str(raw.get("name", "")), "shown": shown, "base": money(raw["base_price"], "base_price"), "yearly_sales": money(raw.get("yearly_sales"), "yearly_sales"),
          "says": some_of(raw.get("says"), SAYS, "says"), "refunds": some_of(raw.get("refunds"), REFUNDS, "refunds"),
          "buyer_confirms": yes_no(raw.get("buyer_confirms"), "buyer_confirms"), "address": raw.get("address"), "names": raw.get("names"), "charges": [], "steps": []}
    if x["address"] is not None and not isinstance(x["address"], str) or x["names"] is not None and not (isinstance(x["names"], list) and all(isinstance(n, str) for n in x["names"])):
        raise ValueError("address must be text and names a list of venue, event and performer names")
    for c in raw.get("charges", []):
        known(c, CHARGE, "charge")
        if not c.get("name") or c.get("amount") is None:
            raise ValueError("each charge needs a name and an amount")
        where = f"charge {c['name']}"
        x["charges"].append({"name": str(c["name"]), "amount": money(c["amount"], where), "goes_to": one_of(c.get("goes_to", "seller"), GOES_TO, where), "said_to_be": one_of(c.get("said_to_be"), GOES_TO, where),
                             "true_purpose": yes_no(c.get("true_purpose"), where)} | {k: yes_no(c.get(k), where) for k in ("avoidable", "preselected", "chosen", "after_purchase")})
    for s in raw["steps"]:
        known(s, STEP, "step")
        where = f"step {s.get('name', len(x['steps']) + 1)}"
        explains = s.get("explains")
        if explains is not None:
            some_of(explains, [c["name"] for c in x["charges"]], f"{where} explains")
        x["steps"].append({"name": str(s.get("name", len(x["steps"]) + 1)), "shows_price": s.get("shows_price", True) is not False, "total": money(s.get("total"), where), "final": money(s.get("final"), where),
                           "total_size": one_of(s.get("total_size"), SIZES, where), "final_size": one_of(s.get("final_size"), SIZES, where),
                           "itemized": yes_no(s.get("itemized"), where), "place_and_seat": yes_no(s.get("place_and_seat"), where), "explains": explains, "pay": bool(yes_no(s.get("pay"), where))})
    return x


def sort_charges(x: dict) -> dict:
    """Group the charges by the facts, never by their names.

    A charge someone cannot avoid, or that is added unless they object, has to be paid.
    """
    out = {"must": [], "government": [], "shipping": [], "optional": [], "later": [], "unknown": []}
    for c in x["charges"]:
        kind = ("later" if c["after_purchase"] else c["goes_to"] if c["goes_to"] != "seller" else "must" if c["avoidable"] is False or c["preselected"]
                else "optional" if c["avoidable"] else "unknown")
        out[kind].append(c)
    return out
