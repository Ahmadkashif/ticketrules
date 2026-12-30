# ticketrules: spec

**User.** Someone who runs a ticket site, or checks them for a consumer office, and needs to know whether a listing shows its price the way the law asks.

**Core idea.** A listing is a price, its charges and what each screen shows. Each rule is a small check tied to one section and the words it rests on.

## Acceptance criteria

1. Whether a charge belongs in the total is decided from the facts (can a buyer avoid it, is it preselected, who gets the money), never from its name.
2. Listings built from the FTC's own examples get the answer the FTC gives.
3. Hand-written cases for the federal rule, Minnesota and Maryland name exactly the expected sections.
4. Every answer names its section, quotes it and links to it, and every quote is found word for word in each copy of the law we fetched.
5. Each law applies only from its start date, and only to what it covers.
6. What the listing leaves out is `not stated`. What the law leaves open is `unclear`.
7. Bad input gives a clear error, and the demo runs offline.

## Out of scope

- Reading a live web page. Someone fills in the facts.
- Bots, waiting in line for hire, copied site designs and proof of purchase.
- Judging whether shipping charges are reasonable, or whether text is easy to read.
- Other states and court rulings.
