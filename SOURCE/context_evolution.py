"""Printed routes for the selected imported cards, independent of seat globals.

These are printed candidate routes, not full action legality: live name/color
changes, prohibitions, memory payment, reductions and triggered effects still
require context-bound gameplay handlers and official review.
"""
from dataclasses import dataclass
import re


class UnsupportedEvolutionCondition(ValueError):
    pass


@dataclass(frozen=True)
class EvolutionRoute:
    cost: int
    basis: str
    printed_condition: str
    definition_sha256: str
    status: str = 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'


COLORS = ('Red', 'Blue', 'Yellow', 'Green', 'Black', 'Purple', 'White')


def _normal(raw, base):
    match = re.fullmatch(r'((?:(?:Red|Blue|Yellow|Green|Black|Purple|White)\s*)+)\s+(\d+) from Lv\.(\d+)', raw)
    if match:
        colors, cost, level = match.groups()
        accepted = set(re.findall('|'.join(COLORS), colors))
        return int(cost) if base.get('level') == int(level) and accepted.intersection(base['colors']) else None
    appmon = re.fullmatch(r'Multicolor (\d+) from (Sup\.)', raw)
    if appmon:
        cost, rank = appmon.groups()
        return (int(cost) if base.get('form') == rank+'/Appmon'
                and len(set(base.get('colors', ()))) >= 2 else None)
    raise UnsupportedEvolutionCondition('Unsupported printed normal route: ' + raw)


def _special(raw, base):
    # Both legacy "1 from [Name]" and current "[Name]: Cost 1" occur in
    # these exact imported decks. Unknown syntax fails before any fallback.
    legacy = re.fullmatch(r'\[Digivolve\] (\d+) from (.+)', raw)
    if legacy:
        cost, predicate = legacy.groups()
    else:
        modern = re.fullmatch(r'\[Digivolve\] (.+): Cost (\d+)', raw)
        if not modern:
            raise UnsupportedEvolutionCondition('Unsupported printed special route: ' + raw)
        predicate, cost = modern.groups()
    names = re.fullmatch(r'\[[^\]]+\](?:/\[[^\]]+\])*', predicate)
    if names:
        matched = base['name'] in re.findall(r'\[([^\]]+)\]', predicate)
    else:
        qualified = re.fullmatch(r'Lv\.(\d+) (.+)', predicate)
        if not qualified:
            raise UnsupportedEvolutionCondition('Unsupported printed predicate: ' + predicate)
        level, clauses = qualified.groups()
        alternatives = []
        for clause in clauses.split(' or '):
            arm = re.fullmatch(r'w/(\[[^\]]+\](?:/\[[^\]]+\])*|＜[^＞]+＞) (trait|in name|in text)', clause)
            if not arm:
                raise UnsupportedEvolutionCondition('Unsupported printed predicate: ' + predicate)
            values = ([arm[1]] if arm[1].startswith('＜') else
                      re.findall(r'\[([^\]]+)\]', arm[1]))
            alternatives.append((values, arm[2]))
        printed = [base.get('name', ''), base.get('form') or '',
                   base.get('attribute') or '', *base.get('traits', []),
                   *(base.get(field, '') for field in
                     ('main_text', 'inherited_text', 'security_text')),
                   *base.get('special_conditions', {}).values(),
                   *base.get('normal_digivolution', {}).values()]
        if isinstance(base.get('dual_option'), dict):
            printed.append(base['dual_option'].get('main_text', ''))
        matched = base.get('level') == int(level) and any(
            any(value in base.get('traits', []) if kind == 'trait' else
                value in base['name'] if kind == 'in name' else
                value in ' '.join(printed) for value in values)
            for values, kind in alternatives)
    return int(cost) if matched else None


def printed_evolution_options(context, seat, base_number, target_number):
    base = context.card(seat, base_number).to_dict()
    target_card = context.card(seat, target_number)
    target = target_card.to_dict()
    if base['type'] not in ('Digimon', 'Digimon/Option', 'Digi-Egg') or target['type'] not in ('Digimon', 'Digimon/Option'):
        return ()
    routes = []
    if 'normal_digivolution' not in target or 'special_conditions' not in target:
        raise UnsupportedEvolutionCondition('Explicit printed route metadata required')
    for raw in target['normal_digivolution'].values():
        cost = _normal(raw, base)
        if cost is not None:
            routes.append(EvolutionRoute(cost, 'PRINTED_NORMAL', raw, target_card.definition_sha256))
    raw_special = target['special_conditions'].get('[Special Digivolution Condition]', '')
    for raw in raw_special.splitlines():
        cost = _special(raw, base)
        if cost is not None:
            routes.append(EvolutionRoute(cost, 'PRINTED_SPECIAL', raw, target_card.definition_sha256))
    return tuple(sorted(routes, key=lambda r: (r.cost, r.basis, r.printed_condition)))
