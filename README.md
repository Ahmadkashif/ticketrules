# ticketrules

A concert ticket can start at one price and end at another, and since 2025 a federal rule says the full price has to be there from the start. ticketrules checks how a listing shows its price against that rule and two state laws, and quotes the section behind every answer.

![Demo page: a made-up listing shows $112 twice and $120 when paying, which breaks one Maryland rule](demo/screenshot.png)

**Not legal advice.** Court rulings are not checked.

## Quick start

```sh
uv run ticketrules demo                           # offline, writes demo/index.html
uv run ticketrules check examples/problems.json   # exit code 1 if a rule is broken
```

A listing is a JSON file with the price, each charge and what each screen shows. Copy `examples/clean.json` to start. Leave out what you don't know.

## How it works

There are 6 federal rules, 12 for Minnesota and 10 for Maryland.

1. **Sort the charges by facts.** Can the buyer avoid it? Is it preselected? Who gets the money? A fee called "Government tax" that goes to the seller is still a fee.
2. **Walk through the screens.** On each one, is the total there, is it big enough, and does it stand out?
3. **Check the rest.** Does the seller have the ticket? Is the seat given? Are refunds promised? Is the performer's name in the web address?

Each rule answers `breaks`, `ok`, `not stated` (the listing file does not say) or `unclear` (the law leaves it open).

**Dates.** The federal rule applies from 2025-05-12, Minnesota's law from 2025-01-01 and Maryland's from 2024-07-01. Every quote was found word for word in the first and the latest copy of each law. The one exception is Maryland's web address rule, which we could only compare with today's text.

No language model is used.

## Measured results

The FTC's guide to its rule gives worked examples with the answers. We turned them into 28 listings, and compared our answer with the FTC's.

| Checker | Right | Bad listings caught | Good ones wrongly flagged |
|---|---|---|---|
| **ticketrules** | 28 of 28 | 16 of 16 | 0 of 12 |
| Every charge must be in the total | 14 of 28 | 12 of 16 | 10 of 12 |
| Go by the charge's name | 17 of 28 | 8 of 16 | 3 of 12 |

**What this does and does not show.** The answers are the FTC's, not ours. But we had read the guide before we wrote the rules, and we typed in the facts of each example, such as "a buyer cannot avoid this fee". Much of the judgment is in those facts. The guide is also the view of FTC staff and does not bind the Commission.

In 34 more cases that we wrote ourselves from the three laws, it named exactly the expected sections every time.

**One listing, three answers.** Take a listing that shows price and fees from the start and adds tax only when paying:

| Where | Answer |
|---|---|
| Federal rule | fine, tax may be left out until then |
| Minnesota | unclear, the law speaks of fees and surcharges and does not mention tax |
| Maryland | breaks 13-310.1(b)(2)(i), which asks for "all fees and taxes" |

```sh
uv run ticketrules study
uv run python scripts/verify.py    # finds every quote in every copy, needs pdftotext
```

## A trap in the Maryland act

The 2024 act prints a cap on resale prices and a 10% limit on marketplace fees. Both were struck out before it passed, but the line through them is lost when the PDF is turned into text. The law in force has neither. We take rules only from the current code, and a test guards this.

## Limits

- **None of the three laws caps the resale price**, so this does not either. Maine's law was the one we wanted next, but its site did not answer.
- It does not read web pages. Someone has to look at the screens and fill in the facts.
- Whether text is easy to notice is a judgment. We only ask how the total compares with other prices.
- Minnesota's 3(a)(5) and 3(e) seem to disagree about selling early from a season package, so that is `unclear`.
- "Substantially similar" web addresses are found by comparing letters and are only ever `unclear`.
- Bots, copied site designs and proof of purchase are not checked.

## Data

The laws and the FTC guide, from official sites. All listings are made up. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
