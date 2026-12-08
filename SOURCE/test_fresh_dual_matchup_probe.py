"""A fresh matchup checks the encountered search and saves the next halt."""
from pathlib import Path
import copy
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
            'RULE_BATTLE_EVOLUTION_EFFECT_UNREVIEWED: B:AD1-006#2')
        self.assertEqual(len(record['commands']),36)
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
        declare,counter,block,confirm,end=record['commands'][21:26]
        self.assertEqual(declare['command'],'DECLARE_ATTACK')
        self.assertEqual(declare['result']['window'],'COUNTER')
        self.assertNotIn('triggered_effects',declare['result'])
        self.assertEqual(declare['after']['state']['pending'],[])
        self.assertEqual(counter['args']['card'],None)
        self.assertEqual(block['args']['card'],None)
        self.assertEqual(confirm['command'],'CONFIRM_ATTACK')
        self.assertEqual(confirm['result']['retaliation_source'],'A:BT25-078#1')
        self.assertTrue(confirm['result']['attacker_deleted'])
        self.assertTrue(confirm['result']['security_card_deleted'])
        self.assertEqual(confirm['result']['checked_card'],'B:BT19-014#4')
        self.assertEqual(confirm['after']['state']['zones']['B']['security'][-1],
                         confirm['before']['state']['zones']['B']['security'][-2])
        self.assertIn('B:BT19-014#4',confirm['after']['state']['zones']['B']['trash'])
        self.assertIn('A:BT25-078#1',confirm['after']['state']['zones']['A']['trash'])
        self.assertNotIn('A:BT25-082#1',confirm['after']['state']['battle']['A'])
        self.assertEqual(confirm['semantic_gate']['status'],'ALGORITHM_CHECK_PASSED')
        self.assertTrue(confirm['judge']['accepted'])
        self.assertIsNotNone(confirm['observation'])
        self.assertEqual(end['command'],'END_ATTACK')
        prior_retaliation=json.loads((ROOT/'ARTIFACTS/fresh-matchup-2026-12-04/game-0000-retaliation-security-halt.json').read_text())
        for old,new in zip(prior_retaliation['commands'][:24],record['commands'][:24]):
            self.assertEqual((old['command'],old['seat'],old['args']),
                             (new['command'],new['seat'],new['args']))
            self.assertEqual(old['before']['state'],new['before']['state'])
            self.assertEqual(old['after']['state'],new['after']['state'])
        safer=copy.deepcopy(confirm['before'])
        security=safer['state']['zones']['B']['security']
        security[0],security[-1]=security[-1],security[0]
        plan=gate.preflight(safer,{'command':'CONFIRM_ATTACK','seat':'A','args':{}})
        self.assertFalse(plan['expected_result']['attacker_deleted'])
        self.assertFalse(plan['expected_result']['security_card_deleted'])
        self.assertNotIn('retaliation_source',plan['expected_result'])
        self.assertIn('A:BT25-082#1',plan['expected']['state']['battle']['A'])
        prior_combat=json.loads((ROOT/'ARTIFACTS/fresh-matchup-2026-12-04/game-0000-after-retaliation-halt.json').read_text())
        for old,new in zip(prior_combat['commands'][:26],record['commands'][:26]):
            self.assertEqual((old['command'],old['seat'],old['args']),
                             (new['command'],new['seat'],new['args']))
            self.assertEqual(old['before']['state'],new['before']['state'])
            self.assertEqual(old['after']['state'],new['after']['state'])
        play_satellamon,protect=record['commands'][26:28]
        self.assertEqual(play_satellamon['result']['triggered_effects'],
            ['BT21-074.on_play_place_protect'])
        self.assertEqual(protect['args']['choice'],
            ['A:BT25-085#2','A:BT21-074#1'])
        self.assertEqual(protect['result']['placed'],'A:BT25-085#2')
        self.assertEqual(protect['result']['grant']['effect']['protections'],
            ['opponent_return_hand_deck','opponent_de_digivolve'])
        self.assertTrue(protect['judge']['accepted'])
        self.assertEqual(protect['semantic_gate']['status'],'ALGORITHM_CHECK_PASSED')
        self.assertEqual(protect['after']['state']['battle']['A']['A:BT21-074#1']['cards'],
            ['A:BT25-085#2','A:BT21-074#1'])
        for bad in (['A:BT25-085#2','B:BT19-061#2'],
                    ['A:BT21-074#1','A:BT21-074#1'],
                    ['A:BT25-085#2']):
            with self.assertRaisesRegex(RuntimeHalt,'RULE_SATELLAMON_CHOICE_INVALID'):
                gate.preflight(protect['before'],{'command':'RESOLVE_PENDING','seat':'A',
                    'args':{'pending_id':protect['args']['pending_id'],'choice':bad}})
        prior_satellamon=json.loads((ROOT/'ARTIFACTS/fresh-matchup-2026-12-04/game-0000-after-satellamon-halt.json').read_text())
        for old,new in zip(prior_satellamon['commands'][:33],record['commands'][:33]):
            self.assertEqual((old['command'],old['seat'],old['args']),
                             (new['command'],new['seat'],new['args']))
            self.assertEqual(old['before']['state'],new['before']['state'])
            self.assertEqual(old['after']['state'],new['after']['state'])
        self.assertTrue(replay_game(record, ROOT)['exact_match'])


if __name__ == '__main__':
    unittest.main()
