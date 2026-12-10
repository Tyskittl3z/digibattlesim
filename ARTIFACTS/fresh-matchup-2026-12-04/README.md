# BeelStarmon versus Shoutmon X7 intake

**Architecture correction (2026-12-08):** This saved game is a diagnostic
trace of engine-offered choices. Its A/B bots ranked candidates supplied by
effect-specific code, and its automated judge did not independently interpret
arbitrary card wording. The accepted action count and exact replay establish
software consistency for this trace, not the user's requested proposal-first
bot and referee workflow. The AD1-006 halt remains saved; no further effect
handler should advance it under the old choice path.

These are the user's exact two submitted lists. No cards or quantities were
changed. Both pass the engine's structural deck check: 50 main cards and 4
Digi-Eggs. There are 38 distinct card numbers across the matchup. All 38
numbers and submitted names match Bandai's English card pages, whose bytes and
SHA-256 hashes are preserved under `RULES/matchups/beelstarmon-vs-shoutmon-x7-2026-12-04/sources/`.

Tournament legality and most card effect behavior remain unreviewed. The context now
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
The original first-card-effect halt is preserved in
`game-0000-first-card-effect-halt.json`. Bandai's BT19-061 Q3118 confirms that
the top-3 search must add 1 eligible card when possible. The new strict judge
checks that choice and sends the other revealed cards to trash, as printed.

The earlier checkpoint, `game-0000-after-bt19-search-halt.json`, uses the same
seed, first player, Bot A/B policies, and first 14 choices and physical states.
The BT19-061 play and search passed the engine, strict rule gate, physical
judge, and Bot C tracker. Its next halt is on command 22, during a candidate
digivolution route involving BT25-082 and BT21-074: the imported wording
`Multicolor 4 from Sup.` is not yet reviewed. The halted command leaves the
board unchanged. `bt19-search-prefix-proof.json` records the prefix check,
and exact replay of that checkpoint passed.

Bandai prints Satellamon BT21-074 with a `Multicolor 4 from Sup.` route. The
Comprehensive Rules v4.4 section 2-4-3 defines multicolor as a card with
multiple colors. The current route readers now check both multicolor and the
printed `Sup./Appmon` form, so that route is not offered for BlackGatomon.
The next checkpoint, `game-0000-after-appmon-route-halt.json`, preserves the
previous 21 accepted commands and stops on Bot A's proposed attack because
Gazimon BT25-078 supplies inherited Retaliation. The attack has not changed
the state. `appmon-route-prefix-proof.json` records the source-bound prefix
comparison and exact replay.

Bandai prints Gazimon BT25-078 with inherited Retaliation. The rules manual
v4.4 section 16-13 says it triggers when only that Digimon is deleted in
battle; section 11-1-4 requires declaration effects to finish before Counter
timing. BlackGatomon BT25-082's [When Attacking] line is inherited text, so it
is inactive while BlackGatomon is the top card. The current strict judge
accepted Bot A's attack declaration and Bot B's explicit Counter and Block
declines. The prior checkpoint, `game-0000-retaliation-security-halt.json`,
stops at command 25 before the 6000 DP attacker battles the 12000 DP Security
Digimon. Retaliation's security-battle consequence remains unreviewed, so
neither card moved during the halted action. Exact replay and preservation of
the previous 21 accepted commands are recorded in
`retaliation-prefix-proof.json`.

The reviewed security battle now uses manual v4.4 sections 13-1-7, 13-1-8-3,
14-2-2 through 14-2-4, 15-1-8 and 16-13. The Security Digimon does not get
deleted by losing a battle; Gazimon's inherited Retaliation is the effect that
deletes the battled Security Digimon after the 6000 DP attacker loses. The
checked card and BlackGatomon's stack move to trash, and no other deletion
effect is active in this exact board. The strict judge checks that movement
and the opposite, non-triggering DP case. The previous checkpoint,
`game-0000-after-retaliation-halt.json`, preserves the previous 24 accepted
commands, accepts the Security battle and end of attack, then halts Bot A's
proposed Satellamon BT21-074 play before its unreviewed [On Play] effect.
`retaliation-resolution-prefix-proof.json` records exact replay and prefix
comparison. No cohort credit or learning update was awarded.

Bandai's printed BT21-074 text allows its [On Play] effect to place one card
with the [Appmon] or [Three Musketeers] trait from hand or trash under any of
your Digimon. The chosen Digimon then resists opponent effects that return it
to hand or deck or apply De-Digivolve until the end of the opponent's turn.
The word "By" makes the placement optional; a form named Appmon without the
printed trait does not qualify. The strict judge checks the source, target,
physical move, public grant, and expiry. Bot A selected its BT25-085 DUAL
card as Satellamon's bottom source. The pinned DUAL rules treat a DUAL card
on the field as a Digimon.

The new checkpoint, `game-0000-after-satellamon-halt.json`, keeps the same
seed, first player, and previous 26 accepted choices and physical states.
It accepts seven more commands, including the BT21-074 play and resolution,
then pauses unchanged at Bot B's proposed BT19-051 battle digivolution. Its
[When Digivolving] effect remains unreviewed. The strict judge, Bot C audit,
focused tests, and exact replay passed for the accepted prefix. See
`satellamon-prefix-proof.json` for the hashes and counts.

Bandai prints BT19-051's shared [On Play] [When Digivolving] effect: choose
one of your Digimon, give it +3000 DP, and prevent the opponent's effects
from returning it to hand or deck until the end of the opponent's turn.
The encountered use was a digivolution; the [On Play] route remains unreviewed.
The strict judge required a target because Bot B had an eligible Digimon,
then checked both public, timed grants. The next checkpoint,
`game-0000-after-atlurballistamon-halt.json`, preserves the previous 33
accepted choices and physical states, accepts this digivolution and its
effect, and pauses before Bot B's proposed Shoutmon X7 AD1-006 digivolution
effect. `atlurballistamon-prefix-proof.json` records the replay and prefix
comparison. No cohort credit or learning update was awarded.

This diagnostic has zero
fact-finding and final-evaluation credit; no learning update or cohort game
has run. The previous Ulforce checkpoint remains separate.
