import json
import re
from pathlib import Path

import pytest

from ticketrules.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_exit_codes_and_text(capsys):
    assert main(["check", str(ROOT / "examples/clean.json")]) == 0
    assert main(["check", str(ROOT / "examples/problems.json")]) == 1
    out = capsys.readouterr().out
    assert "BREAKS: Total price shown" in out and '"A reseller may not sell or offer to sell speculative tickets."' in out and "Not legal advice" in out


@pytest.mark.parametrize("change, message", [
    ({"plase": "MN"}, "did you mean 'place'"), ({"place": "TX"}, "place must be one of"), ({"shown": "soon"}, "shown must be a date"), ({"base_price": -1}, "cannot be negative"),
    ({"base_price": "NaN"}, "endless"), ({"steps": []}, "at least one step"), ({"charges": [{"name": "Fee"}]}, "name and an amount"), ({"charges": [{"name": "Fee", "amount": 1, "avoidable": "no"}]}, "true or false"),
    ({"steps": [{"name": "pay", "explains": ["Moon tax"]}]}, "explains must be one of"), ({"steps": ["listing"]}, "must be an object"), ({"names": "Hall"}, "a list of")])
def test_bad_input_is_an_error(change, message, tmp_path, capsys):
    (tmp_path / "x.json").write_text(json.dumps(json.loads((ROOT / "examples/clean.json").read_text()) | change))
    assert main(["check", str(tmp_path / "x.json")]) == 2
    assert message in capsys.readouterr().err


def test_demo_page_is_self_contained(tmp_path):
    page = tmp_path / "index.html"
    assert main(["demo", "--out", str(page)]) == 0
    text = page.read_text()
    assert "/*DATA*/null" not in text and not re.search(r"\b(src|href)=", text) and "Not legal advice" in text
