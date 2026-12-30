"""Offline demo: made-up listings checked under federal, Minnesota and Maryland rules."""

import json
from pathlib import Path

from .check import LAWS, check
from .study import changed

ROOT = Path(__file__).resolve().parents[2]


def listings():
    base = json.loads((ROOT / "study/cases.json").read_text())["base"]["MD"]
    named = lambda name, change: changed(base, change | {"name": name})
    usage = [{"name": "Venue upkeep fee", "amount": 12, "avoidable": False, "said_to_be": "government"}] + base["charges"][1:]
    return [
        named("Tax added at the end", {"steps.listing.total": 112, "steps.cart.total": 112}),
        named("Fee added at the end", {"steps.listing.total": 100, "steps.cart.total": 112, "steps.listing.itemized": False}),
        named("All in from the start", {}),
        named("No ticket in hand", {"has_ticket": "no"}),
        named("Fee called a tax", {"charges": usage}),
    ]


def write(out: Path) -> None:
    rows = [{"listing": x, "results": {p: check(x | {"place": p}) for p in LAWS}} for x in listings()]
    study = json.loads((ROOT / "study/results.json").read_text())
    page = (Path(__file__).parent / "page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", json.dumps({"rows": rows, "ftc": study["ftc"]}).replace("</", "<\\/")))
    print(f"{'made-up listing':<24}{'federal rule':<16}{'with Minnesota':<18}with Maryland")
    for r in rows:
        print(f"{r['listing']['name']:<24}{r['results']['US']['answer']:<16}{r['results']['MN']['answer']:<18}{r['results']['MD']['answer']}")
    f = study["ftc"]
    print("\nSaved study: listings built from examples in the FTC's own guide")
    for name, m in f["methods"].items():
        print(f"  {name}: {m['right']} of {f['examples']} right")
    print("Not legal advice.\nwrote", out)
