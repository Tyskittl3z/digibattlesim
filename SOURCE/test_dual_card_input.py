"""Official DUAL card actions must declare their side before resolution."""
import unittest
from pathlib import Path

from context_runtime import ContextRuntime, RuntimeHalt
from context_evolution import printed_evolution_options
from imported_attempts import _apply, main_candidates
from match_context import CardDefinition, MatchContext
from matchup_readiness import load_context_file
from semantic_gate import SemanticGate
from semantic_gate import _special_cost
from interaction_learning import _action
from test_match_context import fixture


def dual_context():
    decks, cards, rules = fixture()
    root = Path(__file__).resolve().parents[1]
    rules['official_source'] = load_context_file(
        root / 'ARTIFACTS/strict-probe-2026-11-24/context.json').to_dict()['rules']['official_source']
    raw = cards['AT1-000'].to_dict()
    raw.update({'type': 'Digimon/Option', 'name': 'BeelStarmon',
                'level': 6, 'colors': ['Purple', 'Black'],
                'play_cost': None, 'dp': 12000,
                'normal_digivolution': {'Digivolve Cost 1': 'Purple Black 4 from Lv.5'},
                'special_conditions': {},
                'dual_option': {'colors': ['Purple'], 'use_cost': 6,
                    'main_text': '[Main] Delete 1 opponent Digimon. ＜Arts Digivolve＞',
                    'arts_digivolve': True}})
    cards['AT1-000'] = CardDefinition.from_dict(raw)
    raw = cards['AT1-001'].to_dict()
    raw.update({'level': 5, 'colors': ['Purple']})
    cards['AT1-001'] = CardDefinition.from_dict(raw)
    return MatchContext.create(*decks, cards, rules)


class DualCardInputTests(unittest.TestCase):
    def test_independent_judge_reads_printed_text_or_trait_route(self):
        context = load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        condition = context.card('A', 'BT25-078').to_dict()[
            'special_conditions']['[Special Digivolution Condition]']
        self.assertEqual(_special_cost(condition,
            context.card('A', 'BT25-005').to_dict()), 0)
        self.assertIsNone(_special_cost(condition,
            context.card('B', 'BT10-003').to_dict()))

    def test_independent_judge_checks_cost_first_save_icon_route(self):
        context = load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        condition = context.card('B', 'BT12-011').to_dict()[
            'special_conditions']['[Special Digivolution Condition]']
        self.assertEqual(_special_cost(condition,
            context.card('B', 'BT21-011').to_dict()), 2)
        self.assertIsNone(_special_cost(condition,
            context.card('B', 'BT10-003').to_dict()))

    def test_dual_definition_requires_both_explicit_sides(self):
        context = dual_context()
        self.assertEqual(context.card('A', 'AT1-000').kind, 'Digimon/Option')
        raw = context.card('A', 'AT1-000').to_dict()
        del raw['dual_option']
        with self.assertRaisesRegex(ValueError, 'dual_option'):
            CardDefinition.from_dict(raw)
        raw = context.card('A', 'AT1-000').to_dict()
        raw['dual_option']['arts_digivolve'] = False
        with self.assertRaisesRegex(ValueError, 'marker mismatch'):
            CardDefinition.from_dict(raw)

    def test_option_side_is_declared_and_unsupported_action_preserves_state(self):
        context = dual_context()
        runtime = ContextRuntime(context, 13, 'A', allow_experimental=True)
        card = next(c for c in runtime.state.zones['A']['deck'] if c.card_number == 'AT1-000')
        runtime.state.zones['A']['deck'].remove(card)
        runtime.state.zones['A']['hand'].append(card)
        runtime.state.phase = 'MAIN'
        runtime.state.turn = 3
        runtime.state.memory = 2
        actions = [action for action in main_candidates(runtime, 'A')
                   if action.get('hand_key') == card.key]
        self.assertEqual([action['kind'] for action in actions],
                         ['UNKNOWN_DUAL_OPTION_ACTION'])
        self.assertEqual(actions[0]['declared_side'], 'OPTION')
        self.assertEqual(actions[0]['printed_cost'], 6)
        self.assertEqual(_action(actions[0],'A')['declared_side'],'OPTION')
        before = runtime.snapshot()
        with self.assertRaisesRegex(RuntimeHalt, 'DUAL_OPTION_ACTION_UNREVIEWED'):
            _apply(runtime, actions[0]['kind'], 'A', actions[0], None)
        self.assertEqual(runtime.snapshot(), before)
        gate = SemanticGate(context, Path(__file__).resolve().parents[1])
        with self.assertRaisesRegex(RuntimeHalt, 'RULE_CHECK_NOT_INSTALLED'):
            gate.preflight(before, {'command': actions[0]['kind'], 'seat': 'A',
                                    'args': actions[0]})
        self.assertEqual(runtime.snapshot(), before)

    def test_direct_digivolution_uses_digimon_side_route(self):
        context = dual_context()
        routes = printed_evolution_options(context, 'A', 'AT1-001', 'AT1-000')
        self.assertEqual([(route.cost, route.basis) for route in routes],
                         [(4, 'PRINTED_NORMAL')])


if __name__ == '__main__':
    unittest.main()
