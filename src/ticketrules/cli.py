import argparse
import json
import sys
from pathlib import Path

from . import demo, study
from .check import LAWS, check

ROOT = Path(__file__).resolve().parents[2]


def show(r, every_rule=False):
    print(f"{r['name'] or 'Listing'}: {r['answer']}")
    for law, state in r["laws"].items():
        print(f"  {LAWS[law][0]}: {state}")
    for x in r["rules"]:
        if every_rule or x["answer"] != "ok":
            print(f"\n  {x['answer'].upper()}: {x['about']}. {x['found']}.\n    {x['section']}: \"{x['quote']}\"\n    {x['url']}")
    print(f"\n  {sum(x['answer'] == 'ok' for x in r['rules'])} of {len(r['rules'])} rules are met. Laws read on 2026-12-31. Not legal advice.")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ticketrules", description="Checks ticket listings against the federal fee rule, Minnesota and Maryland law. Not legal advice.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="check one or more listings (JSON)")
    c.add_argument("files", type=Path, nargs="+")
    c.add_argument("--all", action="store_true", help="show met rules too")
    c.add_argument("--json", action="store_true")
    sub.add_parser("study", help="rerun the measurements")
    d = sub.add_parser("demo", help="offline demo, writes a page")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    a = p.parse_args(argv)
    try:
        if a.command == "check":
            results = []
            for f in a.files:
                try:
                    results.append(check(json.loads(f.read_text())))
                except ValueError as e:
                    raise ValueError(f"{f}: {e}") from None
            if a.json:
                print(json.dumps(results, indent=1))
            else:
                for r in results:
                    show(r, a.all)
            return int(any(r["answer"] == "breaks" for r in results))
        if a.command == "study":
            result = study.run(ROOT / "study")
            (ROOT / "study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            print(json.dumps(result, indent=1))
        else:
            demo.write(a.out)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
