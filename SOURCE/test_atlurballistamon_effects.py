"""The encountered BT19-051 grant is mandatory, public, and temporary."""
from pathlib import Path
import unittest

from context_runtime import ContextRuntime,RuntimeHalt,Stack
from effect_grants import active_dp_bonus,active_protection,expire_turn_grants,grant_effect
from field_tracker import FieldTracker
from fresh_learning_campaign import run_game,replay_game
from interaction_learning import LearningState
from matchup_readiness import load_context_file
from return_effects import return_to_hand
from semantic_gate import SemanticGate
from selected_mechanics import build_selected_registry
from atlurballistamon_effects import DP_BONUS,PROTECTION


ROOT=Path(__file__).resolve().parents[1]
CONTEXT='ARTIFACTS/fresh-matchup-2026-12-04/context.json'


class AtlurBallistamonTests(unittest.TestCase):
    def test_saved_digivolution_and_mandatory_target(self):
        record=run_game(0,ROOT,context_file=CONTEXT,
            campaign_id='FRESH_BEEL_X7_DIAGNOSTIC_20261204',
            learning_state=LearningState(),max_commands=80,
            player_policy='BOARD_TEXT_HISTORY_STYLED',rules_mode='STRICT')
        self.assertEqual(record['halt_reason'],
            'RULE_BATTLE_EVOLUTION_EFFECT_UNREVIEWED: B:AD1-006#2')
        self.assertEqual(len(record['commands']),36)
        evolution,grant=record['commands'][33:35]
        self.assertEqual(evolution['result']['triggered_effects'],
            ['BT19-051.when_digivolving_grant'])
        self.assertEqual(grant['args']['choice'],'B:BT19-051#2')
        self.assertEqual([item['effect'] for item in grant['result']['grants']],
            [PROTECTION,DP_BONUS])
        self.assertTrue(evolution['judge']['accepted'] and grant['judge']['accepted'])
        self.assertEqual(grant['semantic_gate']['status'],'ALGORITHM_CHECK_PASSED')
        gate=SemanticGate(load_context_file(ROOT/CONTEXT),ROOT)
        for wrong in (None,'A:BT21-074#1','B:BT19-061#2'):
            with self.assertRaisesRegex(RuntimeHalt,'RULE_ATLURBALLISTAMON_TARGET_INVALID'):
                gate.preflight(grant['before'],{'command':'RESOLVE_PENDING','seat':'B',
                    'args':{'pending_id':grant['args']['pending_id'],'choice':wrong}})
        self.assertEqual(record['commands'][-1]['before'],record['commands'][-1]['after'])
        self.assertTrue(replay_game(record,ROOT)['exact_match'])

    def test_grants_block_opponent_return_and_expire_together(self):
        context=load_context_file(ROOT/CONTEXT)
        runtime=ContextRuntime(context,29,'B',build_selected_registry(context,ROOT),
                               allow_experimental=True)
        runtime.state.turn=4;runtime.state.phase='MAIN'
        deck=runtime.state.zones['B']['deck']
        source=next(card for card in deck if card.card_number=='BT19-051')
        deck.remove(source)
        runtime.state.entity_sequence=1
        runtime.state.battle['B'][source.key]=Stack([source],instance_id='entity-1',
            played_turn=3,ready_since_turn=4)
        grant_effect(runtime,'B',source.key,PROTECTION,source.key)
        grant_effect(runtime,'B',source.key,DP_BONUS,source.key)
        self.assertTrue(active_protection(runtime,'B',source.key,
                                          'opponent_return_hand_deck'))
        self.assertEqual(active_dp_bonus(runtime,'B',source.key),3000)
        tracker=FieldTracker(context);tracker.start(runtime.snapshot())
        self.assertEqual(tracker.player_view('A')['players']['B']['battle'][source.key]['statuses'],
                         runtime.public_view('A')['players']['B']['battle'][source.key]['statuses'])
        before=runtime.snapshot()['state']
        with self.assertRaisesRegex(RuntimeHalt,'PROTECTED_FROM_OPPONENT_RETURN'):
            return_to_hand(runtime,'A','B',source.key)
        self.assertEqual(runtime.snapshot()['state'],before)
        runtime.state.active='A';runtime.state.turn=5
        expire_turn_grants(runtime,'A')
        self.assertFalse(active_protection(runtime,'B',source.key,
                                           'opponent_return_hand_deck'))
        self.assertEqual(active_dp_bonus(runtime,'B',source.key),0)
        runtime.verify()


if __name__=='__main__':unittest.main()
