# Fresh BeelStarmon vs Shoutmon X7 restart

This is a new, separate game with Bot A assigned the user's BeelStarmon list
and Bot B assigned the user's Shoutmon X7 list. The lists were not edited.
Their source files have SHA-256 hashes `87e9bb9e585be72704efc6de2ac91ea70257c9aa1ec18fe5b5872d06f2ba7f5f`
and `c2c4c57af6b3c90a41bf7072f90c705908264dbfb92ff6398262cf0bdecdaca2`.
The pinned context hash is `5470bcb15716ca0873c579d7d39c41e8b60cf82f392ea55b9491b32a50a406fb`.

`game-0001-opening.json` uses fresh seed `8295383704865843137`, with A first.
It logs the exact input shown to each acting bot, its proposal, the programmed
rule checks, and Bot C's observation after each accepted action. Both bots
redrew their starting hands. Bot A hatched Pagumon BT25-005 and proposed
playing ToyAgumon EX7-008 from hand. The program cannot independently judge
ToyAgumon's printed search effect, so it recorded `UNREVIEWED_RULE` and left
the board unchanged at turn 1, Main Phase, memory 0. That proposal is neither
an illegal play nor a poor play. No learning update was made.

The new pilot is a simple generic opening policy. It receives the public
board, its own hand's printed information, and publicly visible card text.
Its current choices use card type, level and cost; it does not yet interpret
arbitrary effect wording. A and B are assigned aggressive and defensive
profiles, but those styles have no separate opening rule. The current rule
checker verifies the standard opening and physical state; it is not an
independent card-text referee. The record is an incomplete diagnostic game
with zero 60-game fact-finding or final-evaluation credit.

Next, the proposal-first referee must assess EX7-008's actual search wording
against the live deck and let Bot A choose from only the cards it reveals.
Only then can the saved game advance without adding an effect-specific choice
generator to the pilot.
