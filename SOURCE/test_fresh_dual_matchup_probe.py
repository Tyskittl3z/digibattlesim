"""A fresh matchup checks the encountered search and saves the next halt."""
from pathlib import Path
import json
import unittest

from fresh_learning_campaign import replay_game, run_game
from interaction_learning import LearningState
from context_runtime import RuntimeHalt
from matchup_readiness import load_context_file
from semantic_gate import SemanticGate


ROOT = Path(__file__).resolve().parents[1]
CONTEXT = 'ARTIFACTS/fresh-matchup-2026-12-04/context.json'


class FreshDualMatchupProbeTests(unittest.TestCase):
    def test_bt19_search_is_judged_and_prior_choices_survive_next_halt(self):
        record = run_game(0, ROOT, context_file=CONTEXT,
            campaign_id='FRESH_BEEL_X7_DIAGNOSTIC_20261204',
            learning_state=LearningState(), max_commands=60,
            player_policy='BOARD_TEXT_HISTORY_STYLED', rules_mode='STRICT')
        self.assertEqual(record['status'], 'HALT')
        self.assertEqual(record['halt_reason'],
            'RULE_RETALIATION_SECURITY_BATTLE_REVIEW_REQUIRED: A:BT25-082#1')
        self.assertEqual(len(record['commands']),25)
        play, search = record['commands'][14:16]
        self.assertEqual(play['result']['triggered_effects'],['BT19-061.on_play_search'])
        self.assertEqual(play['judge']['accepted'],True)
        self.assertEqual(search['result']['revealed'],
            ['B:BT19-061#3','B:BT21-083#1','B:BT19-051#2'])
        self.assertEqual(search['args']['choice'],{'selected':['B:BT19-051#2']})
        self.assertEqual(search['result']['trashed'],['B:BT19-061#3','B:BT21-083#1'])
        self.assertEqual(search['judge']['accepted'],True)
        self.assertEqual(search['semantic_gate']['status'],'ALGORITHM_CHECK_PASSED')
        gate=SemanticGate(load_context_file(ROOT/CONTEXT),ROOT)
        blackgatomon=gate.context.card('A','BT25-082')
        self.assertNotIn('[When Attacking]',blackgatomon.effect_text('main_text'))
        self.assertIn('[When Attacking]',blackgatomon.effect_text('inherited_text'))
        for choice in ({'selected':[]},
                       {'selected':['B:BT10-003#1']},
                       {'selected':['B:BT19-051#2','B:BT19-061#3']},
                       {'selected':['B:BT19-051#2'],'bottom_order':[]}):
            with self.assertRaisesRegex(RuntimeHalt,'RULE_BT19_SEARCH_'):
                gate.preflight(search['before'],{'command':'RESOLVE_PENDING','seat':'B',
                    'args':{'pending_id':search['args']['pending_id'],'choice':choice}})
        self.assertEqual(record['commands'][-1]['before'], record['commands'][-1]['after'])
        self.assertEqual(record['accepted_fact_finding_credit'], 0)
        self.assertEqual(record['final_evaluation_credit'], 0)
        prior=json.loads((ROOT/'ARTIFACTS/fresh-matchup-2026-12-04/game-0000-first-card-effect-halt.json').read_text())
        self.assertEqual(record['seed'],prior['seed'])
        for old, new in zip(prior['commands'][:14],record['commands'][:14]):
            self.assertEqual((old['command'],old['seat'],old['args']),
                             (new['command'],new['seat'],new['args']))
            self.assertEqual(old['before']['state'],new['before']['state'])
            self.assertEqual(old['after']['state'],new['after']['state'])
        prior_search=json.loads((ROOT/'ARTIFACTS/fresh-matchup-2026-12-04/game-0000-after-bt19-search-halt.json').read_text())
        for old, new in zip(prior_search['commands'][:21],record['commands'][:21]):
            self.assertEqual((old['command'],old['seat'],old['args']),
                             (new['command'],new['seat'],new['args']))
            self.assertEqual(old['before']['state'],new['before']['state'])
            self.assertEqual(old['after']['state'],new['after']['state'])
        declare,counter,block,confirm=record['commands'][21:25]
        self.assertEqual(declare['command'],'DECLARE_ATTACK')
        self.assertEqual(declare['result']['window'],'COUNTER')
        self.assertNotIn('triggered_effects',declare['result'])
        self.assertEqual(declare['after']['state']['pending'],[])
        self.assertEqual(counter['args']['card'],None)
        self.assertEqual(block['args']['card'],None)
        self.assertEqual(confirm['command'],'CONFIRM_ATTACK')
        self.assertEqual(confirm['before'],confirm['after'])
        self.assertTrue(replay_game(record, ROOT)['exact_match'])


if __name__ == '__main__':
    unittest.main()
