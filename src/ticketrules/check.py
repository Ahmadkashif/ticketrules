import datetime as dt

from .listing import read, sort_charges
from .rules import RULES

READ_ON = dt.date(2026, 12, 31)
LAWS = {"US": ("Federal fee rule", dt.date(2025, 5, 12)), "MN": ("Minnesota ticket law", dt.date(2025, 1, 1)), "MD": ("Maryland ticket law", dt.date(2024, 7, 1))}
ORDER = ("breaks", "unclear", "not stated", "ok")


def check(raw: dict) -> dict:
    """Every rule that applies to this listing on its date, with the section and its words."""
    x = read(raw)
    x["sorted"] = sort_charges(x)
    rows, laws = [], {}
    for law in dict.fromkeys(("US", x["place"])):
        label, start = LAWS[law]
        if x["shown"] > READ_ON:
            laws[law] = f"not checked: the law was read on {READ_ON}"
        elif x["shown"] < start:
            laws[law] = f"not checked: in force from {start}"
        elif x["item"] in (("film ticket", "long rental") if law == "US" else ("short stay", "long rental")) or law == "MN" and x["item"] == "film ticket":
            laws[law] = f"does not cover a {x['item']}"
        elif law == "MD" and x["item"] == "film ticket":
            laws[law] = "not checked: the law does not say plainly whether a film counts"
        else:
            laws[law] = "checked"
            for r in RULES:
                found = r["check"](x) if r["law"] == law else None
                if found:
                    rows.append({k: r[k] for k in ("law", "section", "about", "quote", "url")} | {"answer": found[0], "found": found[1]})
    rows.sort(key=lambda r: ORDER.index(r["answer"]))
    return {"name": x["name"], "place": x["place"], "laws": laws, "answer": rows[0]["answer"] if rows else "not checked", "rules": rows}
