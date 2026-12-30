"""The rules. Each has its section, the words it rests on, and a check that returns
None (does not apply) or (answer, what we found).
Answers: "breaks", "ok", "not stated" (the listing leaves it out), "unclear" (the rule leaves it open).
"""

import difflib
import re
from decimal import Decimal as D

URLS = {"US": "https://www.ecfr.gov/current/title-16/part-464", "MN": "https://www.revisor.mn.gov/statutes/cite/325F.676",
        "MD": "https://mgaleg.maryland.gov/mgawebsite/Laws/StatuteText?article=gcl&section={}"}
RULES = []


def usd(x):
    return f"${x:,.2f}"


def rule(law, section, about, quote):
    def keep(f):
        RULES.append({"law": law, "section": section, "about": about, "quote": quote, "check": f, "url": URLS[law].format(section.split("(")[0])})
        return f
    return keep


def total_of(charges):
    return sum((c["amount"] for c in charges), D(0))


def names(charges):
    return " and ".join(c["name"] for c in charges)


def worst(answers):
    """The most serious answer over all steps; the first of them in case of a tie."""
    order = ("breaks", "unclear", "not stated", "ok")
    return min(answers, key=lambda a: order.index(a[0])) if answers else None


def every_step(x, f):
    return worst([(a[0], f"On the {s['name']} screen, {a[1]}") for s in x["steps"] if s["shows_price"] and (a := f(s))])


def before(x, s):
    """Optional things the buyer had picked. Only the last screen counts them."""
    return [c for c in x["sorted"]["optional"] if c["chosen"]] if s is x["steps"][-1] else []


def full_price(x, s, also, doubtful=()):
    """Is every charge that has to be in the total in it?"""
    must = x["sorted"]["must"] + also
    least, rest = x["base"] + total_of(must), total_of(doubtful)
    if s["total"] is None:
        return "breaks", "a price is shown without the total price"
    if s["total"] < least:
        return "breaks", f"the total is {usd(s['total'])}, and with {names(must) or 'nothing added'} it is {usd(least)}"
    if x["sorted"]["unknown"] and s["total"] < least + total_of(x["sorted"]["unknown"]):
        return "not stated", f"the total leaves out {names(x['sorted']['unknown'])}, and it is not given whether a buyer can avoid it"
    if s["total"] < least + rest:
        return "unclear", f"the total of {usd(s['total'])} leaves out {names(doubtful)}. The law speaks of fees and surcharges and does not mention taxes"
    most = least + total_of(c for k in ("government", "shipping", "optional", "unknown") for c in x["sorted"][k] if c not in also)
    if s["total"] > most:
        return "unclear", f"the total is {usd(s['total'])}, more than all the charges make ({usd(most)})"
    return "ok", f"the total is {usd(s['total'])}"


def largest(s):
    if s["total"] is None:
        return None
    if s["total_size"] is None:
        return "not stated", "how the total compares with other prices is not given"
    return ("ok" if s["total_size"] == "largest" else "breaks"), f"the total is {'the most prominent price' if s['total_size'] == 'largest' else s['total_size'] + ' next to other prices'}"


def shown(key, yes, no):
    def f(s):
        if s[key] is None:
            return "not stated", f"it is not given whether {yes}"
        return ("ok", yes) if s[key] else ("breaks", no)
    return f


def final_amount(x):
    s, last = x["sorted"], x["steps"][-1]
    if not last["pay"]:
        return None
    owed = x["base"] + total_of(s["must"] + s["government"] + s["shipping"] + before(x, last))
    if last["final"] is None:
        return "breaks", f"The {last['name']} screen does not show the final amount, {usd(owed)}"
    if s["unknown"] and last["final"] != owed:
        return "not stated", f"It is not given whether a buyer can avoid {names(s['unknown'])}"
    return ("ok" if last["final"] == owed else "breaks"), f"The final amount shown is {usd(last['final'])}, and the charges make {usd(owed)}"


# ---- Federal rule, 16 CFR part 464 ----
@rule("US", "464.2(a)", "Total price shown", "to offer, display, or advertise any price of a covered good or service without clearly and conspicuously disclosing the total price")
def us_total(x):
    return every_step(x, lambda s: full_price(x, s, before(x, s)))


@rule("US", "464.2(b)", "Total price stands out", "a business must disclose the total price more prominently than any other pricing information")
def us_largest(x):
    def f(s):
        if s is x["steps"][-1] and s["final"] is not None:
            if s["final_size"] is None:
                return "not stated", "how the final amount compares with the total is not given"
            return ("breaks" if s["final_size"] == "smaller" else "ok"), f"the final amount is {'less prominent than' if s['final_size'] == 'smaller' else 'at least as prominent as'} the total"
        return largest(s)
    return every_step(x, f)


@rule("US", "464.2(c)(1)", "Left-out charges explained", "The nature, purpose, and amount of any fee or charge imposed on the transaction that has been excluded from total price")
def us_explained(x):
    s, last = x["sorted"], x["steps"][-1]
    left_out = s["government"] + s["shipping"] + before(x, last)
    if not left_out or not last["pay"]:
        return None
    if last["explains"] is None:
        return "not stated", "What the last screen says about each charge is not given"
    missing = [c for c in left_out if c["name"] not in last["explains"]]
    return ("breaks", f"Before paying, nothing explains {names(missing)}") if missing else ("ok", f"Explained before paying: {names(left_out)}")


@rule("US", "464.2(c)(2)", "Final amount shown before paying", "The final amount of payment for the transaction.")
def us_final(x):
    return final_amount(x)


VAGUE = re.compile(r"^(convenience|service|processing)( (fee|charge))?s?$", re.I)


@rule("US", "464.3", "Charges described truthfully", "to misrepresent any fee or charge, including: the nature, purpose, amount, or refundability of any fee or charge")
def us_truth(x):
    for c in x["charges"]:
        if c["said_to_be"] and c["said_to_be"] != c["goes_to"]:
            return "breaks", f"{c['name']} is called a {c['said_to_be']} charge, but it goes to the {c['goes_to']}"
        if c["true_purpose"] is False:
            return "breaks", f"{c['name']} is not used for what its name says"
    vague = [c for c in x["charges"] if VAGUE.match(c["name"].strip())]
    if vague:
        return "unclear", f"FTC staff ask sellers to avoid vague names such as {names(vague)} and say what the fee is for"
    return "ok", "No charge is described wrongly"


@rule("US", "464.3", "Tickets really available", "it is an unfair and deceptive practice and a violation of this part for any business to misrepresent any fee or charge")
def us_speculative(x):
    if x["has_ticket"] != "no" or x["item"] != "live event ticket":
        return None
    return "breaks", "The seller does not have the ticket. FTC staff give this as an example of what may violate this section"


# ---- Shared by the two states ----
def own_address(x):
    """Is a venue, event or performer named in the web address?"""
    if x["address"] is None or x["names"] is None:
        return "not stated", "The web address, or the names of the venue and performers, are not given"
    host = re.sub(r"^[a-z]+://", "", x["address"].lower()).split("/")[0]
    parts = [re.sub(r"[^a-z0-9]", "", p) for p in host.split(".")[:-1] if p != "www"]
    for n in x["names"]:
        plain = re.sub(r"[^a-z0-9]", "", re.sub(r"^the ", "", n.lower()))
        if len(plain) > 2 and any(plain in p for p in parts):
            return "breaks", f"The address {host} contains the name {n}"
        for p in parts:
            m = difflib.SequenceMatcher(None, plain, p, autojunk=False)
            size = sum(b.size for b in m.get_matching_blocks())
            if len(plain) > 5 and size / len(plain) >= 0.85:
                return "unclear", f"The address {host} looks close to the name {n}. The law bars names that are substantially similar"
    return "ok", f"The address {host} has none of the names"


def for_sellers(*kinds):
    """Run a check only for these sellers."""
    def wrap(f):
        def g(x):
            if x["seller"] is None:
                return "not stated", "Whether the seller is the venue, a reseller or a marketplace is not given"
            return f(x) if x["seller"] in kinds else None
        return g
    return wrap


# ---- Minnesota, section 325F.676 ----
def mn_small(f):
    """Subdivision 2(f): the display duties leave out anyone selling under $5,000 a year."""
    return lambda x: None if x["yearly_sales"] is not None and x["yearly_sales"] < 5000 else f(x)


@rule("MN", "325F.676, subd. 2(a)(1)", "Total cost at all times", "the total cost of the ticket, inclusive of all fees and surcharges that must be paid in order to purchase the ticket")
@mn_small
def mn_total(x):
    return every_step(x, lambda s: full_price(x, s, before(x, s), x["sorted"]["government"]))


@rule("MN", "325F.676, subd. 2(a)(2)", "Fees listed one by one", "the portion of the ticket price that represents a service charge")
@mn_small
def mn_items(x):
    return every_step(x, shown("itemized", "each fee is listed", "the fees are not listed")) if x["charges"] else None


@rule("MN", "325F.676, subd. 2(b)", "Total is the largest price", "must not be presented more prominently or in the same or larger size than the total price")
@mn_small
def mn_largest(x):
    return every_step(x, largest)


@rule("MN", "325F.676, subd. 2(b)", "Price does not go up", "The price of a ticket must not increase with respect to a particular person after the ticket is first displayed to the person")
@mn_small
def mn_rise(x):
    s, seen = x["sorted"], [t for t in x["steps"] if t["shows_price"] and t["total"] is not None]
    if not seen:
        return None
    first, last = seen[0]["total"], max([t["total"] for t in seen] + [t["final"] for t in seen if t["final"] is not None])
    rise = last - first - total_of(s["shipping"] + before(x, x["steps"][-1]))
    if rise <= 0:
        return "ok", f"The first price shown is {usd(first)}, and only delivery or extras the buyer picked add to it"
    if rise <= total_of(s["government"]):
        return "unclear", f"Tax adds {usd(rise)} after the first price. The law does not say whether tax counts"
    return "breaks", f"The price goes from {usd(first)} to {usd(last)}"


for part, about, key, quote in (
    ("(c)(1)", "Says it is a resale site", "resale_site", "that the website or electronic service is owned or operated by a ticket reseller or online ticket marketplace"),
    ("(c)(1)", "Says the price may differ", "price_may_differ", "that the price of a resale ticket offered for sale may be higher or lower than the original purchase price"),
    ("(c)(2)", "Says to check with the venue", "check_with_venue", "that the purchaser is responsible for checking with the place of entertainment for information on changes to the event or cancellations"),
    ("(c)(3)", "Refund policy shown", "refund_policy", "the refund policy of the ticket reseller or online ticket marketplace"),
):
    rule("MN", "325F.676, subd. 2" + part, about, quote)(mn_small(for_sellers("reseller", "marketplace")(
        lambda x, key=key: ("not stated", "What the site tells buyers is not given") if x["says"] is None else ("ok", "It is there") if key in x["says"] else ("breaks", "It is missing"))))


@rule("MN", "325F.676, subd. 2(c)", "Buyer confirms reading it", "must require a purchaser to confirm having read the disclosures required by this paragraph before completing a transaction")
@mn_small
@for_sellers("reseller", "marketplace")
def mn_confirm(x):
    return ("not stated", "Whether the buyer has to confirm is not given") if x["buyer_confirms"] is None else ("ok", "The buyer confirms") if x["buyer_confirms"] else ("breaks", "The buyer is not asked to confirm")


@rule("MN", "325F.676, subd. 3(a)(3)", "Place and seat given", "without first informing the person of the location of the place of entertainment and the ticket's assigned seat")
@for_sellers("reseller", "marketplace")
def mn_seat(x):
    return every_step({**x, "steps": x["steps"][:1]}, shown("place_and_seat", "the place and seat are given", "the place or seat is missing"))


@rule("MN", "325F.676, subd. 3(e)", "Seller has the ticket", "the ticket is in the possession or constructive possession of the operator, online ticket marketplace, or ticket reseller")
def mn_has(x):
    h = x["has_ticket"]
    if h is None:
        return "not stated", "Whether the seller has the ticket is not given"
    if h == "season package":
        return "unclear", "Subdivision 3(a)(5) allows early sale from a season package, but 3(e) asks for the ticket or a contract"
    return ("breaks", "The seller has neither the ticket nor a written contract with the venue") if h == "no" else ("ok", "The seller has the ticket" if h == "yes" else "The seller has a contract with the venue")


rule("MN", "325F.676, subd. 3(b)", "Web address", "the name of an event, including the name of a person scheduled to perform or appear at the event")(own_address)


# ---- Maryland, Commercial Law 13-310.1 and 14-4003 ----
@rule("MD", "13-310.1(b)(2)(i)", "Total with fees and taxes", "Clearly and conspicuously disclose the total price of the ticket, including all fees and taxes other than shipping costs that are not determinable at a step in the transaction")
def md_total(x):
    return every_step(x, lambda s: full_price(x, s, x["sorted"]["government"] + before(x, s)))


@rule("MD", "13-310.1(b)(2)(ii)", "Charges listed one by one", "Provide an itemized listing of all charges that comprise the total price of the ticket, including all fees and taxes")
def md_items(x):
    return every_step(x, shown("itemized", "each charge is listed", "the charges are not listed"))


@rule("MD", "13-310.1(b)(2)(iii)", "Seat and section given", "Identify the seat number and zone or section of the ticket, to the extent applicable to the seat and venue")
def md_seat(x):
    return every_step(x, shown("place_and_seat", "the place and seat are given", "the place or seat is missing"))


@rule("MD", "13-310.1(b)(3)(iii)", "Final price before paying", "The total price of the ticket, including all fees, taxes, and shipping costs, shall be clearly and conspicuously disclosed prior to final purchase of the ticket.")
def md_final(x):
    return final_amount(x)


def md_has(x):
    if x["has_ticket"] in (None, "season package"):
        return "not stated", "Whether the seller has the ticket, or a contract to get it, is not given"
    return ("breaks", "The seller does not have the ticket or a contract to get it") if x["has_ticket"] == "no" else ("ok", "The seller has the ticket, or a contract to get it")


rule("MD", "13-310.1(c)", "Seller has the ticket", "A reseller may not sell or offer to sell speculative tickets.")(for_sellers("reseller")(md_has))
rule("MD", "13-310.1(d)", "Marketplace blocks tickets nobody has", "A secondary ticket exchange may not provide a marketplace for the sale or resale of a ticket that violates this section.")(for_sellers("marketplace")(md_has))
for n, key, about, quote in ((1, "counterfeit", "Refund for a fake ticket", "The ticket purchased is counterfeit"),
                             (2, "canceled", "Refund if canceled", "The event for which the ticket is purchased is canceled"),
                             (3, "not_as_described", "Refund if not as described", "The ticket fails to conform to the description as advertised or represented to the purchaser by the seller.")):
    rule("MD", f"13-310.1(e)({n})", about, quote)(lambda x, key=key: ("not stated", "The refund terms are not given") if x["refunds"] is None
                                                  else ("ok", "Full refund promised") if key in x["refunds"] else ("breaks", "No full refund for this"))
rule("MD", "14-4003(b)", "Web address", "may not use in the URL of the ticket website a lower-level domain name that contains")(own_address)
