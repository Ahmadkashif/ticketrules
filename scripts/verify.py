"""Fetch the laws once into data/, then look for every quote in every copy.

    uv run python scripts/verify.py          # nine small files the first time, needs pdftotext
    uv run python scripts/verify.py --live   # fetch all of them again
"""

import gzip
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from ticketrules.rules import RULES

DATA = Path(__file__).resolve().parents[1] / "data"
ECFR = "https://www.ecfr.gov/api/versioner/v1/full/{}/title-16.xml?part=464"
MN = "https://www.revisor.mn.gov/statutes/{}/cite/325F.676"
MD = "https://mgaleg.maryland.gov/mgawebsite/Laws/StatuteText?article=gcl&section={}&enactments=false"
COPIES = [("US", "2025-05-12", "us-first.xml", ECFR.format("2025-05-12"), None), ("US", "2026-12-28", "us-now.xml", ECFR.format("2026-12-28"), None),
          *[("MN", y, f"mn-{y}.html", MN.format(y), None) for y in ("2024", "2025", "2026")],
          ("MD", "2024 act", "md-act.pdf", "https://mgaleg.maryland.gov/2024RS/Chapters_noln/CH_456_sb0539t.pdf", "13-310.1"),
          ("MD", "now", "md-now.html", MD.format("13-310.1"), "13-310.1"), ("MD", "now, addresses", "md-url.html", MD.format("14-4003"), "14-4003")]


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9$]+", " ", text.lower()).split())


def words(path):
    if path.suffix == ".pdf":
        raw = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
        return plain(re.sub(r"(?m)^\s*(–\d+–|(WES MOORE, Governor\s+)?Ch\. 456.*)$", "", raw))
    return plain(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", "", path.read_text(errors="replace")))))


seen, bad = {}, 0
for law, when, name, url, section in COPIES:
    path = DATA / name
    if "--live" in sys.argv:
        path.unlink(missing_ok=True)
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ticketrules-fetch/0.1", "Accept-Encoding": "gzip"}), timeout=60) as r:
            body = r.read()
        path.write_bytes(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)
        time.sleep(1)
    text = words(path)
    rules = [r for r in RULES if r["law"] == law and (section is None or r["section"].startswith(section))]
    gone = [r["section"] + " " + r["about"] for r in rules if plain(r["quote"]) not in text]
    seen[f"{law} {when}"] = {"quotes": len(rules), "found": len(rules) - len(gone), "missing": gone}
    print(f"{law} {when}: {len(rules) - len(gone)} of {len(rules)} quotes found", *gone, sep="  ")
    bad += len(gone)
examples = json.loads((DATA.parent / "study/ftc_examples.json").read_text())
page = DATA / "ftc.html"
if not page.exists():
    with urllib.request.urlopen(urllib.request.Request(examples["source"], headers={"User-Agent": "ticketrules-fetch/0.1"}), timeout=60) as r:
        page.write_bytes(r.read())
text = words(page)
gone = [e["quote"] for e in examples["examples"] if plain(e["quote"]) not in text]
seen["FTC guide"] = {"quotes": len(examples["examples"]), "found": len(examples["examples"]) - len(gone), "missing": gone}
print(f"FTC guide: {len(examples['examples']) - len(gone)} of {len(examples['examples'])} quotes found", *gone, sep="  ")
bad += len(gone)
(DATA.parent / "study/copies.json").write_text(json.dumps(seen, indent=1) + "\n")
sys.exit(bool(bad))
