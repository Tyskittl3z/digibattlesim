"""The encountered protection remains public, scoped and expires on time."""
from pathlib import Path
import unittest

from context_runtime import ContextRuntime, RuntimeHalt, Stack
from effect_grants import active_protection, expire_turn_grants, grant_effect
from field_tracker import FieldTracker
from matchup_readiness import load_context_file
from return_effects import return_to_hand
from satellamon_effects import PROTECTION
from selected_mechanics import build_selected_registry


ROOT=Path(__file__).resolve().parents[1]
CONTEXT='ARTIFACTS/fresh-matchup-2026-12-04/context.json'


class SatellamonProtectionTests(unittest.TestCase):
    def test_opponent_return_halts_and_public_protection_expires(self):
        context=load_context_file(ROOT/CONTEXT)
        runtime=ContextRuntime(context,17,'A',build_selected_registry(context,ROOT),
                               allow_experimental=True)
        runtime.state.turn=3
        runtime.state.phase='MAIN'
        deck=runtime.state.zones['A']['deck']
        source=next(card for card in deck if card.card_number=='BT21-074')
        material=next(card for card in deck if card.card_number=='BT25-085')
        deck.remove(source);deck.remove(material)
        runtime.state.entity_sequence=1
        runtime.state.battle['A'][source.key]=Stack([material,source],
            instance_id='entity-1',played_turn=3,ready_since_turn=4)
        grant=grant_effect(runtime,'A',source.key,PROTECTION,source.key)
        self.assertEqual(grant['expires'],{'turn':4,'controller':'B','boundary':'turn_end'})
        self.assertTrue(active_protection(runtime,'A',source.key,
                                          'opponent_return_hand_deck'))
        tracker=FieldTracker(context)
        tracker.start(runtime.snapshot())
        self.assertEqual(tracker.player_view('B')['players']['A']['battle'][source.key]['statuses'],
                         runtime.public_view('B')['players']['A']['battle'][source.key]['statuses'])
        before=runtime.snapshot()['state']
        with self.assertRaisesRegex(RuntimeHalt,'PROTECTED_FROM_OPPONENT_RETURN'):
            return_to_hand(runtime,'B','A',source.key)
        self.assertEqual(runtime.snapshot()['state'],before)
        runtime.state.active='B';runtime.state.turn=4
        expire_turn_grants(runtime,'B')
        self.assertFalse(active_protection(runtime,'A',source.key,
                                           'opponent_return_hand_deck'))
        runtime.verify()


if __name__=='__main__':unittest.main()
