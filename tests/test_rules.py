import copy
import json
import re
from pathlib import Path

import pytest

from ticketrules import check
from ticketrules.rules import RULES
from ticketrules.study import broken, changed, run

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "study/cases.json").read_text())
FTC = json.loads((ROOT / "study/ftc_examples.json").read_text())["examples"]
US, MN, MD = (CASES["base"][p] for p in ("US", "MN", "MD"))


@pytest.mark.parametrize("e", FTC, ids=lambda e: e["listing_shows"])
def test_ftc_example(e):
    assert bool(broken(e["listing"])) == e["breaks"]


@pytest.mark.parametrize("c", CASES["cases"], ids=lambda c: f"{c['place']} {c['what']}")
def test_hand_written_case(c):
    assert broken(changed(CASES["base"][c["place"]], c["change"])) == sorted(c["breaks"])


def row(x, about):
    return next(r for r in check(x)["rules"] if r["about"] == about)


def test_one_cent_short_is_caught():
    assert broken(changed(US, {"steps.listing.total": "111.99"})) == ["464.2(a)"]
    assert broken(changed(US, {"steps.listing.total": "112.00"})) == []


def test_a_name_cannot_talk_a_fee_out_of_the_total():
    """The facts decide. A fee named like a tax is still a fee, and one that is preselected is not optional."""
    for name in ("Government tax", "Shipping", "Optional insurance"):
        x = changed(US, {"charges": [{"name": name, "amount": 12, "avoidable": False}]})
        assert "464.2(a)" in broken(changed(x, {"steps.listing.total": 100, "steps.pay.explains": [], "steps.pay.final": 112}))
        x["charges"][0] |= {"avoidable": True, "preselected": True}
        assert "464.2(a)" in broken(changed(x, {"steps.listing.total": 100, "steps.pay.explains": [], "steps.pay.final": 112}))


def test_same_listing_three_answers():
    late_tax = {"steps.listing.total": 112, "steps.cart.total": 112}
    assert [check(changed(MD, late_tax | {"place": p}))["answer"] for p in ("US", "MN", "MD")] == ["ok", "unclear", "breaks"]


def test_missing_facts_are_not_stated():
    x = changed(US, {"charges": [{"name": "Fee", "amount": 12}], "steps.listing.total": 100, "steps.pay.explains": []})
    assert row(x, "Total price shown")["answer"] == "not stated"
    bare = {"place": "MN", "shown": "2026-10-01", "base_price": 50, "steps": [{"name": "listing", "total": 50}]}
    r = check(bare)
    assert r["answer"] == "not stated" and not any(q["answer"] == "breaks" for q in r["rules"])


def test_dates():
    for place, day in (("US", "2025-05-11"), ("MN", "2024-12-31"), ("MD", "2024-06-30")):
        assert check(changed(CASES["base"][place], {"shown": day}))["laws"][place].startswith("not checked")
    for place, day in (("US", "2025-05-12"), ("MN", "2025-01-01"), ("MD", "2024-07-01")):
        assert check(changed(CASES["base"][place], {"shown": day}))["laws"][place] == "checked"
    assert check(changed(US, {"shown": "2027-01-01"}))["answer"] == "not checked"


def test_web_addresses():
    ask = lambda a: row(MN | {"address": a}, "Web address")["answer"]
    assert ask("https://www.thepaperlanterns.example") == "breaks"
    assert ask("harbor-hall.tix.example") == "breaks"
    assert ask("paperlantrns.example") == "unclear"
    assert ask("https://tix.example/harbor-hall") == "ok"
    assert ask("https://example.com") == "ok"


def test_optional_extra_the_buyer_picked_has_to_be_in_the_final_amount():
    x = copy.deepcopy(US)
    x["charges"][2]["chosen"] = True
    assert "464.2(c)(2)" in broken(x)
    x = changed(x, {"steps.pay.total": 132, "steps.pay.final": 140, "steps.pay.explains": ["Sales tax", "Parking"]})
    assert broken(x) == []


def test_vague_fee_name_is_unclear_not_a_breach():
    x = changed(US, {})
    x["charges"][0]["name"] = "Convenience fee"
    assert row(x, "Charges described truthfully")["answer"] == "unclear" and broken(x) == []


def test_struck_out_maryland_text_is_not_a_rule():
    """The 2024 act prints a resale price cap that was struck out before it passed."""
    assert not any("exceed" in r["quote"].lower() for r in RULES if r["law"] == "MD")
    x = changed(MD, {"base_price": 1000, "steps.listing.total": 1020, "steps.cart.total": 1020, "steps.pay.total": 1020, "steps.pay.final": 1020})
    assert broken(x) == []


def test_each_answer_carries_its_section_and_words():
    for x in (US, MN, MD):
        for r in check(x)["rules"]:
            assert r["section"] and len(r["quote"]) > 20 and r["url"].startswith("https://")
    copies = json.loads((ROOT / "study/copies.json").read_text())
    assert len(copies) == 9 and all(c["found"] == c["quotes"] > 0 for c in copies.values())


def test_saved_results_match_a_fresh_run():
    assert json.loads((ROOT / "study/results.json").read_text()) == json.loads(json.dumps(run(ROOT / "study")))
