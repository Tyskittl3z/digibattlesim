# Official source check, December 1, 2026

Scope: the 22 card numbers in the selected two-deck strict diagnostic probe.
This is a source freshness check, not a game rules verdict or cohort certificate.

- Bandai's live English Comprehensive Rules PDF matched the pinned v4.4 file
  byte for byte: SHA-256
  `4c1c601dd9309772a4c97285f443e0c72065246bd4198931c5c06cd3fb0913c1`.
  Its first page says "Last Updated: 2026/11/20."
- Each of the 22 saved official cardlist URLs was fetched again. For 18 cards,
  the normalized text of the first rendered card block matched the saved page.
  For BT22-023 and LM-056, LM-057, and LM-058, the card text matched up to
  the site navigation; the remainder differed because the live navigation
  includes BT-27. Those four pages have no dated card Q&A in the saved review
  packet.
- None of the 22 card numbers appeared in the live English restriction or
  errata page HTML. This check used exact card-number boundaries in the pages'
  text and does not replace a full format legality review.
- Relevant published rulings in the saved and current card pages agree:
  BT11-112 Q2143 allows its [All Turns] effect to activate a current
  [When Digivolving] effect after another simultaneous trigger, subject to
  that effect's remaining use (Q7199); EX13-023 Q7266 lets its controller
  order simultaneous On Play or When Digivolving effects, and Q7267 defines
  orientation as the suspended or unsuspended state.
- Comprehensive Rules v4.4 sections 1-3-3 and 15-14-1-4 support the logged
  no-change orientation choices and their once-per-turn use. Sections 12-1-4
  and 14-2-1 through 14-2-2 support the logged block eligibility and printed
  DP battle outcome.

The older `123129-vs-122110` rules lock remains `UNVERIFIED`. Its as-of date
precedes v4.4, and its `EFFECTIVE_DATE_MISSING` and `SEPARATE_REVIEW_MISSING`
blockers cannot be cleared by treating page retrieval dates as effective dates.
The saved probe continues to have zero fact-finding and final-evaluation credit.
