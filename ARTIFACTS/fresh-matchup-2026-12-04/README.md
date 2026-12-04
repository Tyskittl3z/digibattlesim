# BeelStarmon versus Shoutmon X7 intake

These are the user's exact two submitted lists. No cards or quantities were
changed. Both pass the engine's structural deck check: 50 main cards and 4
Digi-Eggs. There are 38 distinct card numbers across the matchup. All 38
numbers and submitted names match Bandai's English card pages, whose bytes and
SHA-256 hashes are preserved under `RULES/matchups/beelstarmon-vs-shoutmon-x7-2026-12-04/sources/`.

Tournament legality and card effect behavior are unreviewed. The context now
stores BT25-085 and LM-067 with separate printed Digimon and Option information.
The engine exposes the Option declaration but halts its unreviewed resolution;
the option effect and optional Arts Digivolve sequence are not implemented yet.
Bandai's LM-032 HTML calls Purple
Scramble a Digimon, but the preserved official card image says Option. The
image is the evidence for that metadata conflict; no gameplay type was
guessed from the HTML. `build_context.py` uses that image to classify LM-032
as an Option in `context.json`. The extracted text remains pending an
independent card review. See `intake-check.json` for exact inputs, composition
hashes, page locators, source hashes, and original intake blockers.

The pinned Comprehensive Rules Manual v4.4 sections 4-6-1 through 4-6-3
define DUAL cards, require declaring the Digimon or Option use, and treat a
DUAL card on the field as a Digimon. Bandai's pinned revised ruling clarifies
the sequence: use the Option side and resolve its [Main] effect first, then
optionally Arts Digivolve instead of trashing it, checking digivolution
requirements and drawing for digivolution. Direct digivolution uses the Digimon
side. See `dual-ruling-source.json` and its pinned HTML.

Fresh diagnostic Game 0000 uses seed `3885992243947447115`, first player A,
styled Bot A/B policies with no imported match history, and the strict judge.
The latest record, `game-0000-first-card-effect-halt.json`, contains 14 accepted
actions and halts on command 15: Bot B proposes `PLAY_CARD` with BT19-061 at
2 memory. Its printed [On Play] top-3 search is not yet judged. The halted
command leaves the board unchanged. Exact replay and the prior successful
prefix comparison passed. Earlier source-bound halt records are preserved.
Bot C logged the accepted actions. This diagnostic has zero fact-finding and
final-evaluation credit; no learning update or cohort game has run. The
previous Ulforce checkpoint remains separate.
