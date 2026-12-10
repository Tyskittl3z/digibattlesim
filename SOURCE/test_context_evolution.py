import unittest
from pathlib import Path
from context_evolution import printed_evolution_options, UnsupportedEvolutionCondition, _normal, _special
from match_context import CardDefinition, MatchContext
from matchup_readiness import load_context_file
from semantic_gate import _normal_cost
from test_selected_mechanics import selected_context


class EvolutionTests(unittest.TestCase):
    def test_printed_multicolor_appmon_rank_route_requires_both(self):
        context=load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        routes=printed_evolution_options(context,'A','BT25-082','BT21-074')
        self.assertEqual([(r.cost,r.printed_condition) for r in routes],[
            (3,'[Digivolve] Lv.4 w/[Three Musketeers] in text: Cost 3'),
            (4,'Purple Black 4 from Lv.4')])
        base={'form':'Sup./Appmon','colors':['Purple','Black'],'level':4}
        self.assertEqual(_normal('Multicolor 4 from Sup.',base),4)
        self.assertEqual(_normal_cost('Multicolor 4 from Sup.',base),4)
        self.assertIsNone(_normal('Multicolor 4 from Sup.',{**base,'colors':['Purple']}))
        self.assertIsNone(_normal_cost('Multicolor 4 from Sup.',{**base,'colors':['Purple']}))
        self.assertIsNone(_normal('Multicolor 4 from Sup.',{**base,'form':'Champion'}))
        self.assertIsNone(_normal_cost('Multicolor 4 from Sup.',{**base,'form':'Champion'}))

    def test_printed_in_text_route_reads_egg_inherited_text(self):
        context = load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        routes = printed_evolution_options(context, 'A', 'BT25-005', 'EX7-051')
        self.assertEqual([(route.cost, route.basis) for route in routes],
                         [(0, 'PRINTED_SPECIAL')])
        raw = context.card('A', 'EX7-051').to_dict()
        condition = raw['special_conditions']['[Special Digivolution Condition]']
        self.assertIsNone(_special(condition, context.card('B', 'BT10-003').to_dict()))

    def test_printed_or_condition_accepts_text_or_trait_without_guessing(self):
        context = load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        routes = printed_evolution_options(context, 'A', 'BT25-005', 'BT25-078')
        self.assertEqual([(route.cost, route.basis) for route in routes],
                         [(0, 'PRINTED_SPECIAL')])
        condition = context.card('A', 'BT25-078').to_dict()[
            'special_conditions']['[Special Digivolution Condition]']
        self.assertIsNone(_special(condition, context.card('B', 'BT10-003').to_dict()))

    def test_printed_cost_first_save_icon_route_checks_level_and_text(self):
        context = load_context_file(Path(__file__).resolve().parents[1] /
            'ARTIFACTS/fresh-matchup-2026-12-04/context.json')
        routes = printed_evolution_options(context, 'B', 'BT21-011', 'BT12-011')
        self.assertIn((2, 'PRINTED_SPECIAL'),
                      [(route.cost, route.basis) for route in routes])
        self.assertEqual(printed_evolution_options(context, 'B', 'BT10-003', 'BT12-011'), ())

    def test_uses_official_printed_cost_instead_of_third_party_cost(self):
        c = selected_context()
        routes = printed_evolution_options(c, 'B', 'EX2-001', 'BT19-007')
        self.assertEqual([(r.cost, r.basis) for r in routes], [(0, 'PRINTED_NORMAL')])

    def test_compact_multicolor_printing_accepts_either_printed_color(self):
        c = selected_context()
        routes = printed_evolution_options(c, 'B', 'BT19-007', 'EX8-012')
        self.assertEqual([(r.cost, r.basis) for r in routes], [(3, 'PRINTED_NORMAL')])
        self.assertEqual(printed_evolution_options(c, 'A', 'BT11-023', 'EX13-023'), ())

    def test_exact_name_route_is_not_name_contains(self):
        c = selected_context()
        routes = printed_evolution_options(c, 'B', 'BT19-009', 'EX8-012')
        self.assertEqual([(r.cost, r.basis) for r in routes], [(0, 'PRINTED_SPECIAL')])
        self.assertEqual(printed_evolution_options(c, 'B', 'BT9-011', 'EX8-012'), ())

    def test_name_alternatives_and_old_printed_special_syntax(self):
        c = selected_context()
        self.assertIn((0, 'PRINTED_SPECIAL'), [(r.cost,r.basis) for r in printed_evolution_options(c,'B','EX2-001','EX8-009')])
        self.assertEqual([(r.cost,r.basis) for r in printed_evolution_options(c,'B','BT19-009','BT9-011')], [(0,'PRINTED_SPECIAL')])
        self.assertEqual([(r.cost,r.basis) for r in printed_evolution_options(c,'A','BT11-032','BT12-029')], [(1,'PRINTED_SPECIAL')])

    def test_trait_and_name_contains_conditions_respect_printed_level(self):
        c = selected_context()
        routes = printed_evolution_options(c,'A','EX13-017','EX13-019')
        self.assertEqual([(r.cost,r.basis) for r in routes], [(2,'PRINTED_NORMAL'),(2,'PRINTED_SPECIAL')])
        routes = printed_evolution_options(c,'B','BT19-011','P-186')
        self.assertEqual([(r.cost,r.basis) for r in routes], [(3,'PRINTED_SPECIAL'),(4,'PRINTED_NORMAL')])

    def test_unknown_special_condition_cannot_silently_fall_back_to_normal(self):
        c = selected_context(); cards={x.number:x for x in c.cards}
        raw=cards['EX13-019'].to_dict()
        raw['special_conditions']['[Special Digivolution Condition]']='[Digivolve] a condition not implemented: Cost 0'
        cards['EX13-019']=CardDefinition.from_dict(raw)
        changed=MatchContext.create(c.deck_a,c.deck_b,cards,c.to_dict()['rules'])
        with self.assertRaises(UnsupportedEvolutionCondition):
            printed_evolution_options(changed,'A','EX13-017','EX13-019')

    def test_wrong_seat_and_tamer_cannot_supply_evolution_base(self):
        c=selected_context()
        with self.assertRaisesRegex(ValueError,'not in seated deck'):
            printed_evolution_options(c,'A','EX2-001','BT19-007')
        self.assertEqual(printed_evolution_options(c,'A','BT11-112','EX13-019'),())


if __name__=='__main__':unittest.main()
