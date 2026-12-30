# Status

**State:** done.

**Tests:** `uv run pytest`: `86 passed`

**Demo:** `uv run ticketrules demo` (offline, under a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Facts, not names | `test_a_name_cannot_talk_a_fee_out_of_the_total` |
| 2. FTC examples | `test_ftc_example` (28), `study/results.json` |
| 3. Hand-written cases | `test_hand_written_case` (34) |
| 4. Section, quote, link | `test_each_answer_carries_its_section_and_words`, `study/copies.json` |
| 5. Dates and scope | `test_dates`, two FTC examples on films and rentals |
| 6. Not stated and unclear | `test_missing_facts_are_not_stated`, `test_same_listing_three_answers` |
| 7. Errors and offline demo | `test_bad_input_is_an_error`, `test_demo_page_is_self_contained` |

## Known gaps

- No lawyer has read the rules, and court rulings are not covered.
- Someone has to type in the facts of a listing, and those facts carry much of the judgment.
- Two states, neither with a resale price cap.
