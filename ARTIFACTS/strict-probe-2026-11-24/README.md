# Strict v4.4 diagnostic probe

This is one software probe, **not** a member of the requested new 60-game
fact-finding cohort. It uses the styled Bot A/B policies, cohort index 0,
original seed `8204123595783142766`, and English-version worldwide context
`79ad61d1d63442f6485318823e643605181321c605d1548760ba633a3e104d78`.
The context pins Bandai's November 20, 2026 Comprehensive Rules Manual v4.4
by SHA-256. The card-page snapshots still need freshness and rules review.

`game-0000-before-route.json` halted at EX13-019's printed digivolution
route. `game-0000-after-route.json` passed that action and halted before
playing EX13-017. `game-0000-after-search.json` passed the play and search,
then halted before breeding promotion. `game-0000-after-promotion.json` passed
that move and halted before A's attack declaration. The two
`game-0000-after-attack-*.json` records passed the declaration and pause at
EX13-019's optional Tamer play; the second one names that missing effect
checker. The subsequent records pass the selected BT11-112 Tamer play, its
Blocker and Evade grant, the inherited egg unsuspend, and both memory gains.
The defender declines Counter and Block. The first security check reveals
EX13-069, whose printed Security effect plays that Tamer without cost, then
the attack ends. The second declaration checks the live Blocker and Evade grant
and BT11-112's suspension trigger. Bot A declines that optional effect. The
next security check reveals LM-057; its printed Security text searches two
cards and places the Option in the battle area. Bot A then plays EX13-017 on
the populated board. A later record digivolves the suspended stack into
EX13-022, draws a card, and plays
BT11-112 without paying its cost. The new Tamer grants Blocker and Evade, and
EX13-022 restricts an opposing Digimon from suspending until the opponent's
turn ends. Turn transition and the ready-card unsuspend window pass. Later
records check Bot B's breeding promotion, EX13-069's conditional memory
gain, and BT22-023's printed digivolution and return of A's standalone
EX13-017 to the bottom of A's deck. Subsequent records check Bot B's
EX13-023 digivolution, its orientation change,
BT22-023's inherited unsuspend, the inherited memory gain, and EX13-069's
Tamer suspension and draw. The following records check EX13-069's
reduced-cost follow-up digivolution, P-138's printed
search, EX13-023's return of the opponent's fewest-source stack, and the
expiry of a temporary suspension restriction at turn end. The latest records
check Bot A's breeding digivolution on a populated board, BT11-112's main
play on Bot A's turn, the turn-end handling of its grant when there is no
eligible target, and Bot B's turn-start Tamer unsuspend. Bot B then plays
BT11-112 through EX13-022. Its On Play grant, the inherited EX13-002 egg on a
different live stack, and EX13-022's restriction are queued in printed order.
The selected egg effect is activated while its Digimon is already ready; it
changes no orientation and leaves the restriction pending. The current record,
`game-0000-after-block.json`, then passes Bot A's breeding promotion,
queues and resolves EX13-017's printed [When Moving] search before the main
phase, and checks Bot A's attack declaration. The attack observer check now
distinguishes Bot B's inactive self-suspension effect from a trigger on Bot A's
attacker. Bot B blocks with EX13-023 using its active Blocker grant; the block
queues BT22-023's inherited unsuspend and BT11-112's Tamer suspension reaction.
The next records check Bot B's paid BT11-112 reaction during Bot A's attack,
the reactivated EX13-023 orientation effect that readies the blocker, and the
older BT22-023 unsuspend trigger. That last optional trigger is activated when
the blocker is already ready, so it changes no orientation and consumes its
once-per-turn use. The newer record, `game-0000-after-main-promo-search.json`,
checks the battle against Bot B's blocker using printed DP, trashes Bot A's
losing stack, and leaves security unchanged. Bot A then plays P-138 and
resolves its printed [On Play] search. The subsequent records pass command
106, where Bot B uses EX13-023 to suspend a different Digimon and queues its
BT22-023 and BT11-112 reactions. Command 107 then pays BT11-112's suspension
cost during Bot B's own main phase and reactivates EX13-023's printed [When
Digivolving] orientation effect. The latest record,
`game-0000-after-main-reactivated-orientation.json`, passes command 108:
EX13-023 becomes unsuspended and queues its inherited EX1-013 memory gain,
EX13-069 draw, and BT11-112 memory gain in observed order. The probe passes
six more checked pending actions. The latest record,
`game-0000-after-main-attack-declaration.json`, checks Bot B's attack at
command 115: EX13-022's inherited unsuspend and BT11-112's reaction are
queued from the live board. Bot B declines the Tamer reaction. The newer
record, `game-0000-after-attack-inherited-unsuspend.json`, checks command
117: EX13-022 readies its Digimon, queuing inherited P-138 memory and
EX13-069 draw. The newest record, `game-0000-after-promo-unsuspend-memory.json`,
checks P-138's printed memory gain and Bot A's Counter and block declines.
The latest record, `game-0000-after-image-training-security.json`, checks
LM-056's printed Security search for a purple or blue card and places it in
the battle area. After that attack ends, Bot B declares another attack and
Bot A again declines Counter and block. The newer record,
`game-0000-after-security-option-placement.json`, checks LM-034's printed
Security placement and closes that attack. Bot B then declares another
attack. The latest record, `game-0000-after-used-inherited-attack.json`,
checks that declaration while BT22-023's once-per-turn inherited effect is
already used. Bot B declines BT11-112's reaction, and Bot A declines Counter
and block. The newest record, `game-0000-after-jamming-security-battle.json`,
checks the 12,000 DP security battle against BT11-032. EX13-019's inherited
Jamming keeps Bot B's attacker in play, while the checked card moves to
trash. The attack ends and Bot B digivolves in breeding. The latest record,
`game-0000-after-bt12-evolution.json`, checks the printed special
digivolution into BT12-029 for 1 memory, draws a card, and queues its
[When Digivolving] unsuspend. The newer record,
`game-0000-after-bt12-unsuspend.json`, checks that choice: BT12-029 becomes
ready and queues EX13-069's draw and its own printed lowest-level return.
The newest record, `game-0000-after-bt12-no-target.json`, checks the
no-target return, consumes BT12-029's once-per-turn use, and records Bot B's
decline of EX13-069's optional draw. Bot B then attacks with BT12-029; Bot A
declines Counter and block. The record
`game-0000-after-higher-dp-security.json` checks that
12,000 DP versus 1,000 DP battle and moves BT11-023 from security to trash.
Bot B then evolves in breeding and ends its turn. Bot A hatches, plays P-138,
resolves its search, and ends the turn. Command 159 pauses at Bot B's turn-start
unsuspend because the judge has not reviewed a live EX13-023 stack's reactions
in that phase (`RULE_UNSUSPEND_INTERACTION_UNREVIEWED`).
The newest record, `game-0000-after-turn-start-unsuspend.json`, checks the
simultaneous turn-start ready step and six queued printed reactions. Command
160 pauses on BT11-112's memory reaction because the judge currently limits
that `[Your Turn]` effect to the main phase
(`RULE_UNSUSPEND_MEMORY_PENDING_MISMATCH`). The record preserves the seed,
prior choices, and state prefix; its exact replay passed.
The newer record, `game-0000-after-bt11-turn-unsuspend-memory.json`, checks
that reaction during the unsuspend phase: Bot B gains 1 memory and the second
queued trigger from the same once-per-turn source is removed. Command 161
pauses on BT12-029's printed lowest-level return targeting A:P-138#3. The
judge has reviewed the no-target branch but not this live target branch
(`RULE_BT12_RETURN_NO_TARGET_UNREVIEWED`). Its exact replay and prefix
comparison passed.
The newest record, `game-0000-after-bt12-return-to-hand.json`, verifies
BT12-029's lowest-level return: A:P-138#3 leaves the battle area and goes
to Bot A's hand. The printed source-stack rule was checked against
Comprehensive Rules v4.4 section 4-7-8. Command 162 pauses on Bot B choosing
to pay EX13-069's unsuspend draw during the unsuspend phase
(`RULE_RINA_DRAW_PENDING_MISMATCH`). The 160 earlier successful commands,
retry selection, and before-state match the prior record; exact replay passed.
The newer record, `game-0000-after-turn-unsuspend-rina-draw.json`, checks
EX13-069's `[Your Turn]` reaction in the unsuspend phase: its Tamer suspends,
Bot B draws a card, and the printed After continuation is queued. Command
163 pauses on Bot B declining that continuation because the judge currently
limits its phase to main (`RULE_RINA_EVOLUTION_PENDING_MISMATCH`). The saved
record exactly replays and its prefix comparison passed.
The latest record, `game-0000-after-rina-after-decline.json`, verifies Bot B's
decline of the After evolution during unsuspend. The second EX13-069 reaction
has no payable suspension cost, P-138 gains 1 memory, and the turn proceeds
through draw, breeding promotion, and battle evolution. Command 171 pauses
on a live EX13-023 orientation choice to suspend Bot B's BT12-029 stack
(`RULE_ULFORCE_TARGET_SUSPENSION_UNREVIEWED`). The same seed, earlier choices,
and states passed prefix comparison; exact replay passed.
The newest record, `game-0000-after-ex13-other-stack-suspend.json`, checks
EX13-023 suspending the BT12-029 stack and queues its inherited EX13-022
unsuspend and BT11-112's suspension reaction. Command 172 pauses when Bot B
chooses to pay BT11-112 to reactivate BT12-029's current [When Digivolving]
unsuspend effect (`RULE_RINA_PAID_CHOICE_UNREVIEWED`). Its prefix comparison
and exact replay passed.
The current record, `game-0000-after-rina-bt12-paid.json`, checks that paid
BT11-112 choice against BT12-029's printed effect. Command 172 resolves,
suspends Rina, and queues BT12-029's unsuspend. Command 173 pauses on that
reactivated unsuspend (`RULE_BT12_UNSUSPEND_PENDING_UNREVIEWED`). The seed,
first 171 successful actions and states, and retried action and pre-action
state match the prior record. Exact replay passed. This diagnostic has zero
fact-finding or final-evaluation credit.
The newer record, `game-0000-after-rina-bt12-unsuspend.json`, checks command
173's BT12-029 unsuspend with its Rina reactivation trigger and preserves the
earlier pending effects. The game advances through command 184 and pauses at
command 185 on `RULE_UNSUSPEND_OBSERVER_UNREVIEWED: B:BT12-029#1`. The seed,
first 172 successful actions and states, and retried action and pre-action
state match the prior record. Exact replay passed; cohort credit remains zero.
The latest record, `game-0000-after-other-stack-inherited-unsuspend.json`,
checks that BT12-029's printed "this Digimon" unsuspend trigger does not react
when another stack unsuspends. Command 185 resolves; command 188 pauses on
`RULE_ULFORCE_ORIENTATION_PENDING_MISMATCH`. The seed, first 184 successful
actions and states, and retried action and pre-action state match the prior
record. Exact replay passed; cohort credit remains zero.
Each record exactly replayed under its recorded source version at creation.
The latest record exactly replays under the current source version. The
`prefix-comparison*.json` files show that each update retained the original
seed, prior successful choices and states, and the retried failed selection.
The comparisons exclude `execution_id` because source hashes can change; they
record the source changes.

The comparison is diagnostic evidence, not a formal source-only migration or
independent official rules certification. Every probe record has zero fact-finding
and final-evaluation credit. The new cohort and 10,000-game evaluation have
not started.
