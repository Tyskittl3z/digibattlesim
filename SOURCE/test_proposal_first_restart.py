"""Opening proposals use private own-hand text and preserve unknown moves."""
import json
from pathlib import Path
import unittest

from context_runtime import ContextRuntime
from field_tracker import FieldTracker
from match_preparation import begin_preparation
from matchup_readiness import load_context_file
from proposal_first_restart import CONTEXT,own_observation,run_opening


ROOT=Path(__file__).resolve().parents[1]


class ProposalFirstRestartTests(unittest.TestCase):
    def test_own_observation_excludes_opponent_hand(self):
        context=load_context_file(ROOT/CONTEXT)
        runtime=ContextRuntime(context,401,'A',allow_experimental=True)
        begin_preparation(runtime,ROOT)
        tracker=FieldTracker(context);tracker.start(runtime.snapshot())
        seen=own_observation(tracker,context,'A')
        self.assertEqual(len(seen['own_hand_printed']),5)
        self.assertTrue(all(card['main_text'] is not None
                            for card in seen['own_hand_printed'].values()))
        serialized=json.dumps(seen)
        for card in runtime.state.zones['B']['hand']:
            self.assertNotIn(card.key,serialized)
        self.assertEqual(seen['view']['players']['B']['hand'],{'count':5})

    def test_fresh_opening_saves_unreviewed_proposal_without_a_move(self):
        first=run_opening(ROOT)
        again=run_opening(ROOT)
        self.assertEqual(first['record_sha256'],again['record_sha256'])
        self.assertEqual(first['seed'],8295383704865843137)
        self.assertEqual(first['status'],'PAUSED_AT_REFEREE_LIMIT')
        self.assertEqual(first['referee_status'],'PROGRAMMED_BASIC_CHECK_ONLY')
        self.assertFalse(first['independent_card_text_referee'])
        self.assertEqual(first['fact_finding_match_credit'],0)
        self.assertEqual(first['final_evaluation_credit'],0)
        actions=first['actions']
        self.assertEqual(len(actions),8)
        self.assertEqual([step['actor'] for step in actions if step['actor'].startswith('Bot')],
                         ['Bot A','Bot B','Bot A','Bot A'])
        self.assertEqual(actions[-1]['command'],'PLAY_CARD')
        self.assertEqual(actions[-1]['args']['hand_key'],'A:EX7-008#1')
        self.assertEqual(actions[-1]['status'],'UNREVIEWED_RULE')
        self.assertEqual(actions[-1]['reason_code'],
                         'RULE_PLAY_CARD_TEXT_UNREVIEWED: EX7-008')
        self.assertTrue(actions[-1]['board_unchanged'])
        self.assertEqual(actions[-1]['before'],actions[-1]['after'])
        self.assertEqual(len(first['bot_c_observations']),7)
        for action in actions:
            if not action['actor'].startswith('Bot'):
                self.assertIsNone(action['bot_input'])
                continue
            other='B' if action['seat']=='A' else 'A'
            bot_input=json.dumps(action['bot_input'])
            self.assertEqual(action['bot_input_sha256'] is not None,True)
            for hidden in action['before']['state']['zones'][other]['hand']:
                self.assertNotIn(hidden,bot_input)


if __name__=='__main__':unittest.main()
