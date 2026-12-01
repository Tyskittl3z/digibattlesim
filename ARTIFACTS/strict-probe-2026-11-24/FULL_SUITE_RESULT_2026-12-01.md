# Resumable full test result, December 1, 2026

**Passed: 817 of 817 discovered unittest cases.**

The initial verbose discovery run finished 307 test cases with `ok` before the
execution session ended. `run_full_suite_batches.py` verified that those IDs
are the exact prefix of the 817-case discovery order, then ran the remaining
510 cases in 26 batches. Every completed batch log ends with `OK`; the
`full-suite-batches-2026-12-01.json` manifest records the ordered IDs, log
SHA-256 values, and pinned tracked-SOURCE tree hash
`d0bb9f9386dba352115cded085f3c625408cb9e64875a86225923f024888710f`.
Running the batch script again validated all receipts and printed
`PASSED: 817 tests` without rerunning them.

One first attempt at batch 708-727 failed because a newer diagnostic game had
reused the filename of an older saved test fixture. The original 62-command
fixture was restored, the newer 106-command game was renamed
`game-0000-after-main-promo-search.json`, and the affected old and new tests
passed directly. The batch was then rerun and passed. The only tracked SOURCE
change between the first 707 tests and the resumed run was the new test's
fixture path; runtime implementation bytes did not change. The manifest
records the before and after source hashes and that correction.

This verifies internal tests and replay behavior on the current selected
implementation. It does not certify card rulings, the older matchup rules
lock, a 60-game fact-finding cohort, or a 10,000-game evaluation.
