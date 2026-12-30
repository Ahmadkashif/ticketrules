"""The FTC's own examples, hand-written cases, and one listing checked in three places."""

import copy
import json
import re
from pathlib import Path

from .check import check


def changed(base, change):
    x = copy.deepcopy(base)
    for k, v in change.items():
        if k.startswith("steps."):
            _, step, key = k.split(".")
            next(s for s in x["steps"] if s["name"] == step)[key] = v
        else:
            x[k] = v
    return x


def broken(x, law=None):
    return sorted({r["section"] for r in check(x)["rules"] if r["answer"] == "breaks" and law in (None, r["law"])})


LEAVES_OUT = re.compile(r"tax|shipping|insurance|protection|package|optional|rental|binoculars|damage", re.I)


def simple_total(x, skip):
    """A plain rule: the total has to hold the price and every charge that `skip` does not let out."""
    need = x["base_price"] + sum(c["amount"] for c in x["charges"] if not skip(c))
    return any(s.get("total") is not None and s["total"] < need for s in x["steps"])


def ftc(folder):
    rows = []
    for e in json.loads((folder / "ftc_examples.json").read_text())["examples"]:
        x = e["listing"]
        rows.append({"listing_shows": e["listing_shows"], "breaks": e["breaks"], "found": broken(x), "ticketrules": bool(broken(x)),
                     "every charge must be in the total": simple_total(x, lambda c: False), "go by the charge's name": simple_total(x, lambda c: LEAVES_OUT.search(c["name"]))})
    methods = ("ticketrules", "every charge must be in the total", "go by the charge's name")
    bad = [r for r in rows if r["breaks"]]
    return {"examples": len(rows), "bad": len(bad), "good": len(rows) - len(bad), "rows": rows,
            "methods": {m: {"right": sum(r[m] == r["breaks"] for r in rows), "bad_caught": sum(r[m] for r in bad), "good_wrongly_flagged": sum(r[m] for r in rows if not r["breaks"])} for m in methods}}


def hand_cases(cases):
    rows = [{"place": c["place"], "what": c["what"], "expected": sorted(c["breaks"]), "found": broken(changed(cases["base"][c["place"]], c["change"]))} for c in cases["cases"]]
    return {"cases": len(rows), "same_sections": sum(r["expected"] == r["found"] for r in rows), "misses": [r for r in rows if r["expected"] != r["found"]]}


def run(folder: Path) -> dict:
    cases = json.loads((folder / "cases.json").read_text())
    federal = cases["base"]["US"]  # clean under the federal rule, tax added when paying
    return {"ftc": ftc(folder), "hand_written": hand_cases(cases),
            "federal_listing_elsewhere": {p: [{"section": r["section"], "about": r["about"], "answer": r["answer"], "found": r["found"]} for r in check(federal | {"place": p})["rules"] if r["answer"] in ("breaks", "unclear")] for p in ("US", "MN", "MD")}}
