# BeelStarmon versus Shoutmon X7 intake

These are the user's exact two submitted lists. No cards or quantities were
changed. Both pass the engine's structural deck check: 50 main cards and 4
Digi-Eggs. There are 38 distinct card numbers across the matchup. All 38
numbers and submitted names match Bandai's English card pages, whose bytes and
SHA-256 hashes are preserved under `RULES/matchups/beelstarmon-vs-shoutmon-x7-2026-12-04/sources/`.

This is **source intake only**. Tournament legality and card effect behavior
are unreviewed. The current engine cannot represent BT25-085 and LM-067 as
their printed Digimon/Option dual types. Bandai's LM-032 HTML calls Purple
Scramble a Digimon, but the preserved official card image says Option. The
image is the evidence for that metadata conflict; no gameplay type was
guessed from the HTML. See `intake-check.json` for exact inputs, composition
hashes, page locators, source hashes, and blockers.

The pinned Comprehensive Rules Manual v4.4 sections 4-6-1 through 4-6-3
define DUAL cards, require declaring the Digimon or Option use, and treat a
DUAL card on the field as a Digimon. Supporting these distinctions is required
before either dual card can be judged correctly in this matchup.

No gameplay, judge actions, Bot C observations, learning updates, or cohort
credit were produced. The previous Ulforce checkpoint remains separate. Next
engine work is to support dual type cards and reconcile LM-032's type from
the official image, then create this pair's independent context and allow a
strict diagnostic game to halt on the first genuinely unsupported interaction.
