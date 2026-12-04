"""A fresh matchup saves its first unreviewed card action without credit."""
from pathlib import Path
import unittest

from fresh_learning_campaign import replay_game, run_game
from interaction_learning import LearningState


ROOT = Path(__file__).resolve().parents[1]
CONTEXT = 'ARTIFACTS/fresh-matchup-2026-12-04/context.json'


class FreshDualMatchupProbeTests(unittest.TestCase):
    def test_first_card_effect_halts_without_cohort_credit_and_exactly_replays(self):
        record = run_game(0, ROOT, context_file=CONTEXT,
            campaign_id='FRESH_BEEL_X7_DIAGNOSTIC_20261204',
            learning_state=LearningState(), max_commands=30,
            player_policy='BOARD_TEXT_HISTORY_STYLED', rules_mode='STRICT')
        self.assertEqual(record['status'], 'HALT')
        self.assertEqual(record['halt_reason'], 'RULE_PLAY_CARD_TEXT_UNREVIEWED: BT19-061')
        self.assertEqual(sum(command['status'] == 'EXPERIMENTAL_RESOLVED'
                             for command in record['commands']), 14)
        self.assertEqual(record['commands'][-1]['before'], record['commands'][-1]['after'])
        self.assertEqual(record['accepted_fact_finding_credit'], 0)
        self.assertEqual(record['final_evaluation_credit'], 0)
        self.assertTrue(replay_game(record, ROOT)['exact_match'])


if __name__ == '__main__':
    unittest.main()
