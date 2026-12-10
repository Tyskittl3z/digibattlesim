"""Fail-closed rule checks on proposed actions, independent of engine handlers.

Generic turn checks and encountered effect checks compare expected transitions
with the engine on a copy. They do not supply independent rules certification.
"""
import copy
import hashlib
import json
from pathlib import Path
import random
import re

from context_runtime import RuntimeHalt
from match_context import canonical, digest
from rules_evidence import comprehensive_rules, rules_version


_OPENING_LOCATOR = 'Comprehensive rules v4.3: 5-2-1-1 through 5-2-1-8'
_PHASE_LOCATOR = 'Comprehensive rules v4.3: 1-2-3-2; 6-1 through 6-4; 15-4'
_BREEDING_LOCATOR = 'Comprehensive rules v4.3: 4-17; 4-18; 6-4; 6-5; 15-4'
_BREEDING_EVOLUTION_LOCATOR = ('Comprehensive rules v4.3: 1-3-11-1; 3-4-7-3 through 3-4-7-8; '
                               '6-5; 8-1-2-8; 8-1-3-1 through 8-1-3-3')
_BATTLE_EVOLUTION_LOCATOR = ('Comprehensive rules v4.3: 1-3-11-1; 3-4-5; 4-2-2; 6-5-1-2; '
    '8-1-1 through 8-1-3-3; 15-3-1; 15-4; 15-11-1; 15-13; 15-16-3-1')
_TURN_LOCATOR = ('Comprehensive rules v4.3: 6-1-3; 6-1-4; 6-5-1-7-1; 6-6; '
                 '15-8-3-6; 15-11-1; 15-13; 15-14-1-5-1; 15-16-12')
_PLAY_LOCATOR = 'Comprehensive rules v4.3: 1-3-11-1; 4-2; 6-5-1-1; 7-1-1 through 7-1-3-3'
_EX13_017_SEARCH = ('[When Moving] [On Play] Reveal the top 3 cards of your deck. '
    'Add 1 card with [Veedramon] in its text or the [Royal Knight] trait among them '
    'to the hand. Return the rest to the bottom of the deck.')
_BT19_061_SEARCH = ('This card is also treated as [Sparrowmon] for DigiXros.\n'
    '[On Play] [When Digivolving] Reveal the top 3 cards of your deck. Add 1 card '
    'with the [Xros Heart] or [Blue Flare] trait among them to the hand. Trash the rest.\n'
    '[On Deletion] You may place 1 Digimon card with the [Xros Heart] or [Blue Flare] '
    'trait from your hand or trash under any of your Tamers.')
_BT21_074_ON_PLAY = ("[On Play] [When Digivolving] By placing 1 [Appmon] or "
    "[Three Musketeers] trait card from your hand or trash as any of your Digimon's "
    "bottom digivolution card, until your opponent's turn ends, their effects can't "
    "return that Digimon to hands or decks or affect it with ＜De-Digivolve＞ effects.\n"
    '[When Digivolving] [When Attacking] [Once Per Turn] By trashing 1 card with '
    "the [Appmon] or [Three Musketeers] trait from your Digimon's digivolution "
    'cards, ＜De-Digivolve 1＞ 1 of your opponent\'s Digimon.')
_BT19_051_MAIN = ("This card is also treated as [Ballistamon] for DigiXros.\n"
    "[On Play] [When Digivolving] Until the end of your opponent's turn, "
    "1 of your Digimon can't be returned to hands or decks by your opponent's "
    'effects and gets +3000 DP.\n[On Deletion] You may place 1 Digimon card '
    'with the [Xros Heart] or [Blue Flare] trait from your hand or trash under '
    'any of your Tamers.')
_EX13_019_ATTACK = ('[When Attacking] [Once Per Turn] You may play 1 Tamer card with '
                    '[Veedramon] in its text from your hand with the cost reduced by 2.')
_EX13_022_PLAY = ('[On Play] [When Digivolving] [When Attacking] [Once Per Turn] You may '
    'play 1 Tamer card with [Veedramon] in its text from your hand without paying the cost.')
_EX13_022_INHERIT = ('[All Turns] [Once Per Turn] When this Digimon with [Veedramon] '
    'in its name suspends, it may unsuspend.')
_EX13_022_OBSERVER = ("[All Turns] [Once Per Turn] When any of your Tamers are played, 1 "
    "of your opponent's Digimon or Tamers can't suspend until their turn ends.")
_BT22_023_RETURN = ("[On Play] [When Digivolving] Return 1 of your opponent's level 4 "
    'or lower Digimon to the bottom of the deck.')
_BT22_023_INHERIT = ('[All Turns] [Once Per Turn] When this Digimon with [Veedramon] '
    'in its name suspends, if you have a blue Tamer, this Digimon may unsuspend.')
_BT12_029_UNSUSPEND = '[When Digivolving] Unsuspend this Digimon or 1 of your blue Tamers.'
_BT12_029_RETURN = ('[All Turns][Once Per Turn] When this Digimon becomes unsuspended, '
    'if you have a blue Tamer in play or this Digimon has [UlforceVeedramon] '
    'in its digivolution cards, return 1 of your opponent’s Digimon with the '
    'lowest level to its owner’s hand.')
_EX13_023_ORIENTATION = ('[On Play] [When Digivolving] [When Attacking] [Once Per Turn] '
    '1 of your Digimon may change orientation.')
_EX13_023_RETURN = ("[On Play] [When Digivolving] You may return all of your opponent's "
    'Digimon with the fewest digivolution cards to the bottom of the deck.')
_P_138_SEARCH = ('[On Play] [When Digivolving] Reveal the top 3 cards of your deck. '
    'Add 1 Digimon card with [Veedramon] in its name and 1 blue Tamer card among them '
    'to the hand. Return the rest to the bottom of the deck.')
_BT11_112_ON_PLAY = ('[On Play] Until the end of your opponent\'s turn, 1 of your '
    'Digimon with [Veemon] or [Veedramon] in its name gains ＜Blocker＞ and ＜Evade＞.')
_EX13_002_EGG = ('[Your Turn] [Once Per Turn] When any of your blue Tamers are played, '
    'this Digimon with [Veedramon] in its name may unsuspend.')
_EX1_013_UNSUSPEND = ('[Your Turn][Once Per Turn] When this Digimon becomes '
    'unsuspended during your main phase, gain 1 memory.')
_P_138_UNSUSPEND = ('[Your Turn] [Once Per Turn] When this Digimon becomes '
    'unsuspended, gain 1 memory.')
_BT11_112_UNSUSPEND = ('[Your Turn][Once Per Turn] When one of your blue Digimon '
    'becomes unsuspended, gain 1 memory.')
_BT11_112_SUSPEND = ('[All Turns] When one of your Digimon with [Veedramon] in its name '
    'becomes suspended, by suspending this Tamer, activate 1 of that Digimon\'s '
    '[When Digivolving] effects.')
_EX13_069_UNSUSPEND = ('[Your Turn] When any of your Digimon unsuspend, by suspending this '
    'Tamer, ＜Draw 1＞. After, 1 of your Digimon may digivolve into a Digimon card with '
    '[Veedramon] in its name in the hand with the cost reduced by 2.')
_EX13_069_START_MAIN = ('[Start of Your Main Phase] If you have a Digimon with [Veemon] '
    'or [Veedramon] in its name, gain 1 memory.')
_LM_057_SECURITY = ('[Security] Reveal the top 2 cards of your deck. Add 1 red or blue card '
    'among them to the hand. Return the rest to the bottom of the deck. Then, place this '
    'card in the battle area.')
_LM_056_SECURITY = ('[Security] Reveal the top 2 cards of your deck. Add 1 purple or blue card '
    'among them to the hand. Return the rest to the bottom of the deck. Then, place this '
    'card in the battle area.')
_SECURITY_TAMER_LOCATOR = ('Comprehensive rules v4.3: 3-4-3; 7-1-3; 13-1-6; 13-1-8-1; '
    '13-1-8-2; 13-1-8-4; 15-4; 15-16-2-1; 15-16-10-1 through 15-16-10-2')
_SECURITY_TAMER_TEXT = '[Security] Play this card without paying the cost.'
_SECURITY_OPTION_PLACE_TEXT = '[Security] Place this card in the battle area.'
_INHERITED_JAMMING = "＜Jamming＞ (This Digimon can't be deleted in battles against Security Digimon.)"
_BT25_078_RETALIATION = ('＜Retaliation＞ (When only this Digimon is deleted in battle, '
                         'delete the Digimon it battled.)')


def _tuples(value):
    if isinstance(value, list):
        return tuple(_tuples(item) for item in value)
    return value


def _opening(context, before, command, source):
    state = before['state']
    if (command['seat'] != before['first'] or state['phase'] != 'SCENARIO'
            or state['turn'] != 0 or state['memory'] != 0
            or state['preparation'] != {'started': False, 'choices': []}):
        raise RuntimeHalt('RULE_OPENING_WINDOW_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    for seat in ('A', 'B'):
        zones = state['zones'][seat]
        if (len(zones['deck']) != 50 or zones['hand'] or zones['security']
                or zones['trash'] or state['battle'][seat] or state['breeding'][seat]):
            raise RuntimeHalt('RULE_OPENING_ZONES_INVALID')
        new['zones'][seat]['hand'] = list(reversed(zones['deck'][-5:]))
        new['zones'][seat]['deck'] = zones['deck'][:-5]
    new['preparation'] = {'started': True, 'choices': [], 'rules_source': source}
    new['phase'] = 'INITIAL_HANDS'
    result = {'initial_hands': {'A': 5, 'B': 5}, 'next_controller': before['first'],
              'rules_source': source, 'full_match_credit': 0}
    return expected, result


def _redraw(context, before, command, source):
    state = before['state']
    args = command['args']
    choices = state['preparation'].get('choices', [])
    order = [before['first'], 'B' if before['first'] == 'A' else 'A']
    if (state['phase'] != 'INITIAL_HANDS' or not state['preparation'].get('started')
            or state['preparation'].get('rules_source') != source
            or len(choices) >= 2 or command['seat'] != order[len(choices)]
            or type(args.get('redraw')) is not bool):
        raise RuntimeHalt('RULE_REDRAW_WINDOW_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    seat = command['seat']
    if args['redraw']:
        rng = random.Random()
        rng.setstate(_tuples(before['rng_state']))
        zones = new['zones'][seat]
        zones['deck'].extend(zones['hand'])
        zones['hand'] = []
        rng.shuffle(zones['deck'])
        for _ in range(5):
            zones['hand'].append(zones['deck'].pop())
        expected['rng_state'] = json.loads(canonical(rng.getstate()))
    new['preparation']['choices'].append({'seat': seat, 'redraw': args['redraw']})
    if len(new['preparation']['choices']) == 2:
        for owner in ('A', 'B'):
            zones = new['zones'][owner]
            for _ in range(5):
                zones['security'].append(zones['deck'].pop())
        new['memory'] = 0
        new['turn'] = 1
        new['active'] = before['first']
        new['phase'] = 'START_OF_TURN'
    result = {'redraw': args['redraw'], 'phase': new['phase'], 'full_match_credit': 0}
    return expected, result


def _source_at(source, locator):
    version = re.search(r'Comprehensive rules v(\d+\.\d+):', source['locator'])
    return {**source, 'locator': locator.replace('Comprehensive rules v4.3:',
        'Comprehensive rules v' + version.group(1) + ':') if version else locator}


def _physical_number(key):
    if not isinstance(key, str) or not re.fullmatch(r'[AB]:[A-Z0-9-]+#[1-9][0-9]*', key):
        raise RuntimeHalt('RULE_PHYSICAL_KEY_INVALID')
    return key.split(':', 1)[1].split('#', 1)[0]


def _normal_cost(condition, base):
    """Read printed level or Appmon rank routes independently of the engine."""
    level_route=re.fullmatch(
        r'((?:(?:Red|Blue|Yellow|Green|Black|Purple|White)\s*)+)\s+(\d+) from Lv\.(\d+)',
        condition)
    if level_route:
        colors,cost,level=level_route.groups()
        requirements=set(re.findall(r'Red|Blue|Yellow|Green|Black|Purple|White',colors))
        return (int(cost) if base.get('level')==int(level)
                and requirements.intersection(base['colors']) else None)
    rank_route=re.fullmatch(r'Multicolor (\d+) from (Sup\.)',condition)
    if rank_route:
        cost,rank=rank_route.groups()
        return (int(cost) if base.get('form')==rank+'/Appmon'
                and len(set(base.get('colors',())))>=2 else None)
    raise RuntimeHalt('RULE_PRINTED_ROUTE_UNREVIEWED: '+condition)


def _special_cost(condition, base):
    legacy = re.fullmatch(r'\[Digivolve\] (\d+) from (.+)', condition)
    if legacy:
        cost, requirement = int(legacy.group(1)), legacy.group(2)
    else:
        current = re.fullmatch(r'\[Digivolve\] (.+): Cost (\d+)', condition)
        if current is None:
            raise RuntimeHalt('RULE_SPECIAL_ROUTE_UNREVIEWED: ' + condition)
        requirement, cost = current.group(1), int(current.group(2))
    if re.fullmatch(r'\[[^\]]+\](?:/\[[^\]]+\])*', requirement):
        return cost if base['name'] in re.findall(r'\[([^\]]+)\]', requirement) else None
    qualified = re.fullmatch(r'Lv\.(\d+) (.+)', requirement)
    if qualified is None:
        raise RuntimeHalt('RULE_SPECIAL_PREDICATE_UNREVIEWED: ' + requirement)
    level, clauses = qualified.groups()
    alternatives = []
    for clause in clauses.split(' or '):
        parsed = re.fullmatch(r'w/(\[[^\]]+\](?:/\[[^\]]+\])*|＜[^＞]+＞) (trait|in name|in text)', clause)
        if parsed is None:
            raise RuntimeHalt('RULE_SPECIAL_PREDICATE_UNREVIEWED: ' + requirement)
        values = ([parsed.group(1)] if parsed.group(1).startswith('＜') else
                  re.findall(r'\[([^\]]+)\]', parsed.group(1)))
        alternatives.append((values, parsed.group(2)))
    if base.get('level') != int(level):
        return None
    text_fields = [base.get('name', ''), base.get('form') or '',
        base.get('attribute') or '', *base.get('traits', []),
        base.get('main_text', ''), base.get('inherited_text', ''),
        base.get('security_text', ''),
        *base.get('special_conditions', {}).values(),
        *base.get('normal_digivolution', {}).values()]
    option = base.get('dual_option')
    if isinstance(option, dict):
        text_fields.append(option.get('main_text', ''))
    printed = ' '.join(text_fields)
    matched = any(any(value in base.get('traits', []) if scope == 'trait'
                      else value in base['name'] if scope == 'in name'
                      else value in printed for value in values)
                  for values, scope in alternatives)
    return cost if matched else None


def _ordinary_window(before, command, *, allow_negative=False):
    state = before['state']
    if (state['terminal'] or command['seat'] != state['active']
            or (state['memory'] < 0 and not allow_negative)
            or state['attack'] is not None or state['resolving_option'] is not None):
        raise RuntimeHalt('RULE_ORDINARY_WINDOW_INVALID')
    if state['pending']:
        raise RuntimeHalt('RULE_PHASE_PENDING_UNREVIEWED')
    return state


def _quiet_timing(context, state, seat, timing):
    """Defer a live printed timing until its effect checker is installed."""
    effects = []
    for stack in state['battle'][seat].values():
        cards = stack['cards']
        for index, physical in enumerate(cards):
            field = 'main_text' if index == len(cards) - 1 else 'inherited_text'
            text = context.card(seat, _physical_number(physical)).effect_text(field)
            if '[' + timing + ']' in text:
                if (timing == 'Start of Your Main Phase' and field == 'main_text'
                        and _physical_number(physical) == 'EX13-069'
                        and _EX13_069_START_MAIN in text.splitlines()):
                    effects.append((physical, stack['instance_id'],
                                    'EX13-069.start_main_memory'))
                    continue
                raise RuntimeHalt('RULE_PHASE_EFFECT_UNREVIEWED: ' + timing + ' card=' + physical)
    return effects


def _queue_reviewed_phase(new, seat, timing, effects):
    for physical, instance, effect in effects:
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect,
            'field': 'main_text', 'instance': instance, 'depth': 0,
            'trigger': {'kind': timing, 'phase': new['phase']}, 'usage': []})


def _queue_turn_unsuspend(new, seat, source, effect, field, instance, trigger, usage):
    new['effect_sequence'] += 1
    new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
        'seat': seat, 'source': source, 'effect_id': effect, 'field': field,
        'instance': instance, 'depth': 0, 'trigger': trigger, 'usage': usage})


def _turn_unsuspend_reactions(context, state, new, seat, changed):
    """Check printed turn-start unsuspend triggers against the changed cards."""
    for key, stack in changed:
        top = stack['cards'][-1]
        definition = context.card(seat, _physical_number(top))
        is_digimon = definition.kind == 'Digimon'
        for owner in ('A', 'B'):
            for observer in state['battle'][owner].values():
                for index, physical in enumerate(observer['cards']):
                    field = ('main_text' if index == len(observer['cards']) - 1
                             else 'inherited_text')
                    text = context.card(owner, _physical_number(physical)).effect_text(field)
                    for line in text.splitlines():
                        clause = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                        if not re.search(r'\bwhen\b.*\bunsuspend\w*\b', clause, re.I):
                            continue
                        if (not is_digimon and 'Digimon' in clause
                                or is_digimon and 'Digimon' not in clause):
                            continue
                        if ('[Your Turn]' in line and owner != state['active']
                                or owner != seat and re.search(r'\byour\b[^,.]*\bDigimon\b', clause, re.I)
                                and "opponent's Digimon" not in clause
                                or observer is not stack
                                and re.search(r'\bthis Digimon\b.*\bunsuspend\w*\b', clause, re.I)):
                            continue
                        number = _physical_number(physical)
                        known = (is_digimon and owner == seat and (
                            field == 'inherited_text' and observer is stack and (
                                number == 'P-138' and text == _P_138_UNSUSPEND
                                or number == 'EX1-013' and text == _EX1_013_UNSUSPEND)
                            or field == 'main_text' and observer is not stack and (
                                number == 'EX13-069' and _EX13_069_UNSUSPEND in text.splitlines()
                                or number == 'BT11-112' and _BT11_112_UNSUSPEND in text.splitlines())
                            or field == 'main_text' and observer is stack and number == 'BT12-029'
                            and _BT12_029_RETURN in text.splitlines()))
                        if not known:
                            raise RuntimeHalt('RULE_UNSUSPEND_REACTION_UNREVIEWED: ' + physical)
        if not is_digimon:
            continue
        for physical in stack['cards'][:-1]:
            number = _physical_number(physical)
            text = context.card(seat, number).effect_text('inherited_text')
            if number == 'P-138' and text == _P_138_UNSUSPEND:
                effect = 'P-138.unsuspend_memory'
                usage = [state['turn'], seat, physical, effect]
                if usage not in state['once_used']:
                    _queue_turn_unsuspend(new, seat, physical, effect, 'inherited_text',
                        stack['instance_id'], {'kind': 'ORIENTATION_CHANGED', 'entity': top,
                            'name_at_trigger': definition.name, 'phase': 'UNSUSPEND',
                            'suspended_before': True, 'suspended_after': False}, usage)
        for observer_key, observer in state['battle'][seat].items():
            if observer is stack:
                continue
            number = _physical_number(observer_key)
            text = context.card(seat, number).effect_text('main_text')
            if number == 'EX13-069' and _EX13_069_UNSUSPEND in text.splitlines():
                effect, usage = 'EX13-069.unsuspend_draw', []
            elif (number == 'BT11-112' and _BT11_112_UNSUSPEND in text.splitlines()
                    and 'Blue' in definition.to_dict()['colors']):
                effect = 'BT11-112.unsuspend_memory'
                usage = [state['turn'], seat, observer_key, observer['instance_id'], effect]
                if usage in state['once_used']:
                    continue
            else:
                continue
            _queue_turn_unsuspend(new, seat, observer_key, effect, 'main_text',
                observer['instance_id'], {'kind': 'DIGIMON_UNSUSPENDED', 'entity': top,
                    'name_at_trigger': definition.name, 'suspended_before': True,
                    'suspended_after': False}, usage)
        if _physical_number(top) == 'BT12-029':
            if _BT12_029_RETURN not in definition.effect_text('main_text').splitlines():
                raise RuntimeHalt('RULE_BT12_UNSUSPEND_TEXT_MISMATCH')
            effect = 'BT12-029.unsuspend_return_lowest'
            usage = [state['turn'], seat, top, effect]
            if usage not in state['once_used']:
                _queue_turn_unsuspend(new, seat, top, effect, 'main_text',
                    stack['instance_id'], {'kind': 'ORIENTATION_CHANGED', 'entity': top,
                        'suspended_before': True, 'suspended_after': False}, usage)


def _advance_phase(context, before, command, source):
    state = _ordinary_window(before, command)
    seat = command['seat']
    phase = state['phase']
    expected = copy.deepcopy(before)
    new = expected['state']
    rules = _source_at(source, _PHASE_LOCATOR)
    if phase == 'START_OF_TURN':
        _quiet_timing(context, state, seat, 'Start of Your Turn')
        new['phase'] = 'TURN_START_EFFECTS'
    elif phase == 'TURN_START_EFFECTS':
        changed = []
        for key, stack in state['battle'][seat].items():
            _reviewed_attack_statuses(context, state, seat, key, stack)
            if stack['suspended'] and not stack['statuses'].get('cannot_unsuspend', False):
                changed.append((key, stack))
                new['battle'][seat][key]['suspended'] = False
        new['phase'] = 'UNSUSPEND'
        _turn_unsuspend_reactions(context, state, new, seat, changed)
        if not new['pending']:
            new['phase'] = 'DRAW'
    elif phase == 'UNSUSPEND':
        new['phase'] = 'DRAW'
    elif phase == 'DRAW':
        if not (state['turn'] == 1 and seat == before['first']):
            deck = new['zones'][seat]['deck']
            if not deck:
                new['terminal'] = True
                new['winner'] = 'B' if seat == 'A' else 'A'
                new['terminal_reason'] = 'DRAW_PHASE_DECKOUT'
                return expected, {'phase': 'DRAW', 'winner': new['winner'],
                    'status': 'EXPERIMENTAL_TERMINAL', 'full_match_credit': 0,
                    'rules_source': rules}
            new['zones'][seat]['hand'].append(deck.pop())
        new['phase'] = 'BREEDING'
    elif phase == 'BREEDING_MOVING_EFFECTS':
        new['phase'] = 'MAIN'
        _queue_reviewed_phase(new, seat, 'Start of Your Main Phase',
                              _quiet_timing(context, new, seat, 'Start of Your Main Phase'))
    else:
        raise RuntimeHalt('RULE_PHASE_ADVANCE_UNREVIEWED: ' + str(phase))
    return expected, {'phase': new['phase'], 'full_match_credit': 0, 'rules_source': rules}


def _breeding_choice(context, before, command, source):
    state = _ordinary_window(before, command)
    seat = command['seat']
    action = command['args'].get('action')
    if state['phase'] != 'BREEDING' or action not in ('skip', 'hatch', 'promote'):
        raise RuntimeHalt('RULE_BREEDING_CHOICE_UNREVIEWED: ' + str(action))
    expected = copy.deepcopy(before)
    new = expected['state']
    if action == 'hatch':
        if state['breeding'][seat] or not state['zones'][seat]['eggdeck']:
            raise RuntimeHalt('RULE_HATCH_NOT_AVAILABLE')
        new['breeding'][seat] = [new['zones'][seat]['eggdeck'].pop()]
    elif action == 'promote':
        cards = state['breeding'][seat]
        if not cards:
            raise RuntimeHalt('RULE_PROMOTION_SOURCE_MISSING')
        top = cards[-1]
        top_def = context.card(seat, _physical_number(top)).to_dict()
        if top_def['type'] != 'Digimon' or not isinstance(top_def['level'], int) or top_def['level'] < 3:
            raise RuntimeHalt('RULE_PROMOTION_LEVEL_INVALID')
        for owner in ('A', 'B'):
            for key, stack in state['battle'][owner].items():
                _reviewed_attack_statuses(context, state, owner, key, stack)
        moving = None
        for index, card in enumerate(cards):
            field = 'main_text' if index == len(cards) - 1 else 'inherited_text'
            text = context.card(seat, _physical_number(card)).effect_text(field)
            if '[When Moving]' in text:
                if (index == len(cards) - 1 and _physical_number(card) == 'EX13-017'
                        and text == _EX13_017_SEARCH):
                    moving = card
                else:
                    raise RuntimeHalt('RULE_PROMOTION_EFFECT_UNREVIEWED: ' + card)
        new['entity_sequence'] += 1
        new['battle'][seat][top] = {'cards': list(cards), 'suspended': False,
            'statuses': {}, 'instance_id': 'entity-' + str(new['entity_sequence']),
            'played_turn': None, 'ready_since_turn': new['turn']}
        new['breeding'][seat] = []
        if moving is not None:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': moving, 'effect_id': 'EX13-017.on_play_search',
                'field': 'main_text', 'instance': new['battle'][seat][top]['instance_id'],
                'depth': 0, 'trigger': {'kind': 'When Moving', 'card': moving},
                'usage': []})
            new['phase'] = 'BREEDING_MOVING_EFFECTS'
            return expected, {'action': action, 'phase': new['phase'],
                'full_match_credit': 0, 'rules_source': _source_at(source, _BREEDING_LOCATOR)}
    new['phase'] = 'MAIN'
    _queue_reviewed_phase(new, seat, 'Start of Your Main Phase',
                          _quiet_timing(context, new, seat, 'Start of Your Main Phase'))
    for stack in state['battle']['B' if seat == 'A' else 'A'].values():
        for index, card in enumerate(stack['cards']):
            field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
            if "[Start of Opponent's Main Phase]" in context.card('B' if seat == 'A' else 'A',
                    _physical_number(card)).effect_text(field):
                raise RuntimeHalt('RULE_OPPONENT_MAIN_EFFECT_UNREVIEWED: ' + card)
    return expected, {'action': action, 'phase': 'MAIN', 'full_match_credit': 0,
                      'rules_source': _source_at(source, _BREEDING_LOCATOR)}


def _breeding_evolution(context, before, command, source):
    state = _ordinary_window(before, command)
    seat, args = command['seat'], command['args']
    if state['phase'] != 'MAIN':
        raise RuntimeHalt('RULE_BREEDING_EVOLUTION_BOARD_UNREVIEWED')
    for owner in ('A', 'B'):
        for key, observer in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, key, observer)
            for index, physical in enumerate(observer['cards']):
                field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                if 'breeding' in context.card(owner,
                        _physical_number(physical)).effect_text(field).lower():
                    raise RuntimeHalt('RULE_BREEDING_BOARD_OBSERVER_UNREVIEWED: ' + physical)
    stack = state['breeding'][seat]
    if not stack:
        raise RuntimeHalt('RULE_BREEDING_SOURCE_MISSING')
    base = stack[-1]
    if args.get('source_key', base) != base:
        raise RuntimeHalt('RULE_BREEDING_SOURCE_MISMATCH')
    hand = state['zones'][seat]['hand']
    target = next((card for card in hand if card == args.get('hand_key')), None)
    if target is None:
        raise RuntimeHalt('RULE_EVOLUTION_HAND_COPY_MISSING')
    base_def = context.card(seat, _physical_number(base)).to_dict()
    definition = context.card(seat, _physical_number(target))
    card_def = definition.to_dict()
    if base_def['type'] not in ('Digi-Egg', 'Digimon') or card_def['type'] != 'Digimon':
        raise RuntimeHalt('RULE_EVOLUTION_ROUTE_UNREVIEWED: ' + _physical_number(target))
    for physical in [target] + [card for owner in ('A', 'B') for card in state['breeding'][owner]]:
        definition_at = context.card(physical[0], _physical_number(physical))
        if any('breeding' in definition_at.effect_text(field).lower()
               for field in ('main_text', 'inherited_text')):
            raise RuntimeHalt('RULE_BREEDING_EFFECT_UNREVIEWED: ' + physical)
    routes = []
    for condition in card_def.get('normal_digivolution', {}).values():
        cost = _normal_cost(condition,base_def)
        if cost is not None:
            routes.append({'cost': cost, 'basis': 'PRINTED_NORMAL',
                'printed_condition': condition, 'definition_sha256': definition.definition_sha256,
                'status': 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'})
    for condition in card_def.get('special_conditions', {}).get('[Special Digivolution Condition]', '').splitlines():
        cost = _special_cost(condition, base_def)
        if cost is not None:
            routes.append({'cost': cost, 'basis': 'PRINTED_SPECIAL',
                'printed_condition': condition, 'definition_sha256': definition.definition_sha256,
                'status': 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'})
    routes.sort(key=lambda route: (route['cost'], route['basis'], route['printed_condition']))
    index = args.get('route_index')
    if type(index) is not int or not 0 <= index < len(routes):
        raise RuntimeHalt('RULE_PRINTED_ROUTE_MISSING')
    route = routes[index]
    for key in ('cost', 'basis', 'printed_condition', 'definition_sha256', 'status'):
        if key in args and args[key] != route[key]:
            raise RuntimeHalt('RULE_PRINTED_ROUTE_MISMATCH: ' + key)
    if route['cost'] > state['memory'] + 10:
        raise RuntimeHalt('RULE_EVOLUTION_COST_UNPAYABLE')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['memory'] -= route['cost']
    new_hand = new['zones'][seat]['hand']
    new_hand.remove(target)
    new['breeding'][seat].append(target)
    deck = new['zones'][seat]['deck']
    drew = bool(deck)
    if drew:
        new_hand.append(deck.pop())
    if new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    return expected, {'hand_key': target, 'source_key': base,
        'route_index': index, 'route': route, 'cost': route['cost'], 'drew': drew,
        'memory': new['memory'], 'phase': new['phase'],
        'rules_source': _source_at(source, _BREEDING_EVOLUTION_LOCATOR),
        'full_match_credit': 0}


def _quiet_end(context, state, seat):
    for owner in ('A', 'B'):
        timing = 'End of Your Turn' if owner == seat else "End of Opponent's Turn"
        for key, stack in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, key, stack)
            cards = stack['cards']
            for index, physical in enumerate(cards):
                field = 'main_text' if index == len(cards) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                if '[' + timing + ']' in text or '[End of All Turns]' in text:
                    raise RuntimeHalt('RULE_TURN_END_EFFECT_UNREVIEWED: ' + physical)


def _pass_turn(context, before, command, source):
    state = _ordinary_window(before, command)
    if state['phase'] != 'MAIN':
        raise RuntimeHalt('RULE_PASS_WINDOW_INVALID')
    seat = command['seat']
    _quiet_end(context, state, seat)
    expected = copy.deepcopy(before)
    expected['state']['memory'] = -3
    expected['state']['phase'] = 'END_OF_TURN'
    return expected, {'phase': 'END_OF_TURN', 'memory_before': state['memory'],
        'memory_after': -3, 'turn_postponed': False, 'pending_end_effects': 0,
        'rules_source': _source_at(source, _TURN_LOCATOR), 'full_match_credit': 0}


def _finish_turn(context, before, command, source):
    state = _ordinary_window(before, command, allow_negative=True)
    if state['phase'] != 'END_OF_TURN':
        raise RuntimeHalt('RULE_TURN_END_WINDOW_INVALID')
    seat = command['seat']
    _quiet_end(context, state, seat)
    expected = copy.deepcopy(before)
    new = expected['state']
    rules = _source_at(source, _TURN_LOCATOR)
    if state['memory'] >= 0:
        new['phase'] = 'MAIN'
        return expected, {'phase': 'MAIN', 'memory_before': state['memory'],
            'memory_after': state['memory'], 'turn_postponed': True,
            'rules_source': rules, 'full_match_credit': 0}
    for owner in ('A', 'B'):
        for stack in new['battle'][owner].values():
            grants = stack['statuses'].get('effect_grants', [])
            if not grants:
                continue
            retained = [grant for grant in grants
                if not (grant['expires']['turn'] < state['turn']
                    or (grant['expires']['turn'] == state['turn']
                        and grant['expires']['controller'] == seat))]
            if retained:
                stack['statuses']['effect_grants'] = retained
            else:
                stack['statuses'].pop('effect_grants')
    new['active'] = 'B' if seat == 'A' else 'A'
    new['memory'] = -state['memory']
    new['turn'] += 1
    new['once_used'] = []
    new['phase'] = 'START_OF_TURN'
    return expected, {'phase': 'START_OF_TURN', 'memory_before': state['memory'],
        'memory_after': new['memory'], 'next_controller': new['active'],
        'turn': new['turn'], 'turn_postponed': False,
        'rules_source': rules, 'full_match_credit': 0}


def _play_card(context, before, command, source):
    state = _ordinary_window(before, command)
    seat = command['seat']
    if state['phase'] != 'MAIN':
        raise RuntimeHalt('RULE_PLAY_BOARD_UNREVIEWED')
    key = command['args'].get('hand_key')
    if key not in state['zones'][seat]['hand']:
        raise RuntimeHalt('RULE_PLAY_HAND_COPY_MISSING')
    definition = context.card(seat, _physical_number(key)).to_dict()
    if definition['type'] not in ('Digimon', 'Tamer'):
        raise RuntimeHalt('RULE_PLAY_TYPE_UNREVIEWED: ' + definition['type'])
    for owner in ('A', 'B'):
        for observer_key, observer in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, observer_key, observer)
            for index, physical in enumerate(observer['cards']):
                field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                for line in text.splitlines():
                    body = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line)
                    if re.search(r'\b(?:cannot|can\'t) play\b', body, re.I):
                        raise RuntimeHalt('RULE_PLAY_RESTRICTION_UNREVIEWED: ' + physical)
                    if re.search(r'\bwhen\b[^.]*\bplayed\b', body, re.I):
                        if (_physical_number(physical) == 'EX13-002'
                                and field == 'inherited_text' and line == _EX13_002_EGG):
                            if definition['type'] == 'Digimon' or owner != seat:
                                continue
                            raise RuntimeHalt('RULE_PLAY_LIVE_EGG_REACTION_UNREVIEWED: ' + physical)
                        if (_physical_number(physical) == 'EX13-022'
                                and field == 'main_text' and line == _EX13_022_OBSERVER):
                            if definition['type'] == 'Digimon' or owner != seat:
                                continue
                            raise RuntimeHalt('RULE_PLAY_LIVE_TAMER_REACTION_UNREVIEWED: ' + physical)
                        raise RuntimeHalt('RULE_PLAY_OBSERVER_UNREVIEWED: ' + physical)
    cost = definition['play_cost']
    if type(cost) is not int or cost < 0 or cost > state['memory'] + 10:
        raise RuntimeHalt('RULE_PLAY_COST_UNPAYABLE')
    if 'printed_cost' in command['args'] and command['args']['printed_cost'] != cost:
        raise RuntimeHalt('RULE_PLAY_PRINTED_COST_MISMATCH')
    text = definition['main_text']
    if definition['card_number'] == 'EX13-017' and text == _EX13_017_SEARCH:
        effect_id = 'EX13-017.on_play_search'
    elif definition['card_number'] == 'BT19-061' and text == _BT19_061_SEARCH:
        effect_id = 'BT19-061.on_play_search'
    elif definition['card_number']=='BT21-074' and text==_BT21_074_ON_PLAY:
        effect_id='BT21-074.on_play_place_protect'
    elif definition['card_number'] == 'P-138' and text == _P_138_SEARCH:
        effect_id = 'P-138.on_play_search'
    elif (definition['card_number'] == 'BT11-112'
            and text == '\n'.join((_BT11_112_ON_PLAY, _BT11_112_SUSPEND,
                                    _BT11_112_UNSUSPEND))):
        effect_id = 'BT11-112.on_play_grant'
    elif text == '':
        effect_id = None
    else:
        raise RuntimeHalt('RULE_PLAY_CARD_TEXT_UNREVIEWED: ' + definition['card_number'])
    expected = copy.deepcopy(before)
    new = expected['state']
    new['zones'][seat]['hand'].remove(key)
    new['memory'] -= cost
    new['entity_sequence'] += 1
    instance = 'entity-' + str(new['entity_sequence'])
    new['battle'][seat][key] = {'cards': [key], 'suspended': False, 'statuses': {},
        'instance_id': instance, 'played_turn': new['turn'],
        'ready_since_turn': new['turn'] + 1}
    effects = []
    if effect_id is not None:
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': key, 'effect_id': effect_id, 'field': 'main_text',
            'instance': instance, 'depth': 0,
            'trigger': {'kind': 'On Play', 'card': key}, 'usage': []})
        effects.append(effect_id)
    elif new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    card_source = definition['official_source']
    return expected, {'played_card': key, 'cost': cost, 'memory_after': new['memory'],
        'full_match_credit': 0, 'rules_source': _source_at(source, _PLAY_LOCATOR),
        'card_source': {'url': card_source['url'], 'sha256': card_source['sha256'],
            'locator': '#' + definition['card_number'] + ' printed type, play cost and main effects'},
        'scope_context_id': context.matchup_id, 'printed_trigger': 'On Play',
        'triggered_effects': effects, 'play_method': 'MAIN_ACTION', 'assembly_materials': []}


def _printed_strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for key, item in value.items()
                for text in _printed_strings(key) + _printed_strings(item)]
    if isinstance(value, (list, tuple)):
        return [text for item in value for text in _printed_strings(item)]
    return []


def _search_has_veedramon(context, seat, key):
    card = context.card(seat, _physical_number(key)).to_dict()
    return any('Veedramon' in text for field in ('name', 'traits', 'main_text',
        'inherited_text', 'security_text', 'special_conditions', 'normal_digivolution')
        for text in _printed_strings(card.get(field)))


def _resolve_pending(context, before, command, source):
    state = before['state']
    seat = command['seat']
    if state['terminal'] or not state['pending']:
        raise RuntimeHalt('RULE_PENDING_WINDOW_UNREVIEWED')
    pending = next((effect for effect in state['pending']
                    if effect['id'] == command['args'].get('pending_id')), None)
    if pending is None:
        raise RuntimeHalt('RULE_PENDING_ID_INVALID')
    if pending['effect_id'] == 'EX13-019.attack_play_tamer':
        if len(state['pending']) != 1:
            raise RuntimeHalt('RULE_ATTACK_TAMER_PENDING_GROUP_UNREVIEWED')
        return _resolve_attack_tamer(context, before, command, source, pending)
    if pending['effect_id'] == 'BT11-112.on_play_grant':
        return _resolve_blocker_evade_grant(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-002.tamer_play_unsuspend':
        return _resolve_egg_unsuspend(context, before, command, source, pending)
    if pending['effect_id'] in ('EX1-013.unsuspend_memory',
                                'P-138.unsuspend_memory', 'BT11-112.unsuspend_memory'):
        return _resolve_memory_reaction(context, before, command, source, pending)
    if pending['effect_id'] == 'BT11-112.suspend_reactivation':
        return _resolve_rina_suspension(context, before, command, source, pending)
    if pending['effect_id'] in ('LM-056.main_search', 'LM-057.main_search') and pending['field'] == 'security_text':
        return _resolve_training_security(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-022.play_tamer':
        return _resolve_ulforce_tamer(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-022.tamer_play_restriction':
        return _resolve_ulforce_restriction(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-069.start_main_memory':
        return _resolve_start_main_memory(context, before, command, source, pending)
    if pending['effect_id'] == 'BT22-023.when_digivolving_return':
        return _resolve_aero_return(context, before, command, source, pending)
    if pending['effect_id'] == 'BT12-029.when_digivolving_unsuspend':
        return _resolve_bt12_unsuspend(context, before, command, source, pending)
    if pending['effect_id'] == 'BT12-029.unsuspend_return_lowest':
        return _resolve_bt12_return_checked(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-023.orientation':
        return _resolve_ulforce_orientation(context, before, command, source, pending)
    if pending['effect_id'] in ('BT22-023.inherited_unsuspend',
                                'EX13-022.inherited_unsuspend'):
        return _resolve_inherited_unsuspend(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-069.unsuspend_draw':
        return _resolve_rina_draw(context, before, command, source, pending)
    if pending['effect_id'] == 'EX13-069.unsuspend_evolve':
        return _resolve_rina_evolution(context, before, command, source, pending)
    if pending['effect_id'] == 'P-138.on_play_search':
        return _resolve_promo_search(context, before, command, source, pending)
    if pending['effect_id'] == 'BT19-061.on_play_search':
        return _resolve_bt19_search(context, before, command, source, pending)
    if pending['effect_id']=='BT21-074.on_play_place_protect':
        return _resolve_satellamon_on_play(context,before,command,source,pending)
    if pending['effect_id']=='BT19-051.when_digivolving_grant':
        return _resolve_atlurballistamon_grant(context,before,command,source,pending)
    if pending['effect_id'] == 'EX13-023.return_fewest':
        return _resolve_ulforce_return(context, before, command, source, pending)
    if pending['effect_id'] != 'EX13-017.on_play_search':
        raise RuntimeHalt('RULE_EFFECT_CHECK_NOT_INSTALLED: ' + pending['effect_id'])
    if (len(state['pending']) != 1 or state['attack'] is not None or state['resolving_option'] is not None
            or seat != state['active']):
        raise RuntimeHalt('RULE_PENDING_WINDOW_UNREVIEWED')
    if (pending['id'] != command['args'].get('pending_id') or pending['seat'] != seat
            or pending['field'] != 'main_text' or pending['source'] not in state['battle'][seat]
            or state['battle'][seat][pending['source']]['instance_id'] != pending['instance']
            or context.card(seat, _physical_number(pending['source'])).effect_text('main_text')
               != _EX13_017_SEARCH):
        raise RuntimeHalt('RULE_SEARCH_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if not isinstance(choice, dict) or set(choice) != {'selected', 'bottom_order'}:
        raise RuntimeHalt('RULE_SEARCH_CHOICE_INVALID')
    selected, bottom = choice['selected'], choice['bottom_order']
    deck = state['zones'][seat]['deck']
    revealed = list(reversed(deck[-3:]))
    eligible = [key for key in revealed if _search_has_veedramon(context, seat, key)
                or 'Royal Knight' in context.card(seat, _physical_number(key)).to_dict()['traits']]
    if (not isinstance(selected, list) or not isinstance(bottom, list)
            or any(not isinstance(key, str) for key in selected + bottom)
            or len(selected) != (1 if eligible else 0)
            or (selected and selected[0] not in eligible)
            or len(bottom) != len(revealed) - len(selected)
            or set(bottom) != set(revealed) - set(selected)
            or len(set(bottom)) != len(bottom)):
        raise RuntimeHalt('RULE_SEARCH_SELECTION_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new_deck = new['zones'][seat]['deck']
    if revealed:
        del new_deck[-len(revealed):]
    new['zones'][seat]['hand'].extend(selected)
    new_deck[:0] = bottom
    if new['phase'] == 'MAIN' and new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    return expected, {'revealed': revealed, 'selected': selected, 'bottom_order': bottom,
        'bottom_order_convention': 'first element is bottommost', 'status': 'EXPERIMENTAL'}


def _resolve_bt19_search(context, before, command, source, pending):
    """Independently check the encountered BT19-061 reveal and Q3118 choice."""
    state=before['state']
    seat=command['seat']
    if (len(state['pending'])!=1 or state['attack'] is not None
            or state['resolving_option'] is not None or seat!=state['active']
            or pending['seat']!=seat or pending['field']!='main_text'
            or pending['source'] not in state['battle'][seat]
            or state['battle'][seat][pending['source']]['instance_id']!=pending['instance']
            or set(state['battle'][seat])!={pending['source']}
            or state['battle']['B' if seat=='A' else 'A']
            or context.card(seat,_physical_number(pending['source'])).effect_text('main_text')
               !=_BT19_061_SEARCH):
        raise RuntimeHalt('RULE_BT19_SEARCH_WINDOW_UNREVIEWED')
    choice=command['args'].get('choice')
    if not isinstance(choice,dict) or set(choice)!={'selected'}:
        raise RuntimeHalt('RULE_BT19_SEARCH_CHOICE_INVALID')
    selected=choice['selected']
    deck=state['zones'][seat]['deck']
    revealed=list(reversed(deck[-3:]))
    eligible=[key for key in revealed if {'Xros Heart','Blue Flare'} &
        set(context.card(seat,_physical_number(key)).to_dict()['traits'])]
    if (not isinstance(selected,list) or any(not isinstance(key,str) for key in selected)
            or len(selected)!=(1 if eligible else 0)
            or (selected and selected[0] not in eligible)):
        raise RuntimeHalt('RULE_BT19_SEARCH_SELECTION_INVALID')
    expected=copy.deepcopy(before)
    new=expected['state']
    new['pending']=[]
    new_deck=new['zones'][seat]['deck']
    if revealed:del new_deck[-len(revealed):]
    new['zones'][seat]['hand'].extend(selected)
    trashed=[key for key in revealed if key not in selected]
    new['zones'][seat]['trash'].extend(trashed)
    if new['phase']=='MAIN' and new['memory']<0:
        new['phase']='END_OF_TURN'
    return expected, {'revealed':revealed,'selected':selected,'trashed':trashed,
        'status':'EXPERIMENTAL'}


def _resolve_satellamon_on_play(context,before,command,source,pending):
    state=before['state']
    seat=command['seat']
    key=pending['source']
    source_stack=state['battle'][seat].get(key)
    card=context.card(seat,'BT21-074')
    if (len(state['pending'])!=1 or state['attack'] is not None
            or state['resolving_option'] is not None or seat!=state['active']
            or pending['seat']!=seat or pending['field']!='main_text'
            or pending['effect_id']!='BT21-074.on_play_place_protect'
            or pending['id']!=command['args'].get('pending_id')
            or pending['usage']!=[] or pending['trigger']!={'kind':'On Play','card':key}
            or source_stack is None or source_stack['instance_id']!=pending['instance']
            or source_stack['cards'][-1]!=key or _physical_number(key)!='BT21-074'
            or card.effect_text('main_text')!=_BT21_074_ON_PLAY):
        raise RuntimeHalt('RULE_SATELLAMON_PENDING_WINDOW_INVALID')
    targets=sorted(key for key,stack in state['battle'][seat].items()
        if context.card(seat,_physical_number(stack['cards'][-1])).kind in ('Digimon','Digimon/Option'))
    placed=sorted(key for zone in ('hand','trash') for key in state['zones'][seat][zone]
        if {'Appmon','Three Musketeers'} &
            set(context.card(seat,_physical_number(key)).to_dict()['traits']))
    choice=command['args'].get('choice')
    if choice is not None and (not isinstance(choice,list) or len(choice)!=2
            or choice[0] not in placed or choice[1] not in targets):
        raise RuntimeHalt('RULE_SATELLAMON_CHOICE_INVALID')
    expected=copy.deepcopy(before)
    new=expected['state']
    new['pending']=[]
    if new['memory']<0:new['phase']='END_OF_TURN'
    if choice is None:
        return expected, {'placed':None,'target':None,'processing':'DECLINED',
            'full_match_credit':0}
    physical,target=choice
    pool=next(new['zones'][seat][zone] for zone in ('hand','trash')
        if physical in new['zones'][seat][zone])
    pool.remove(physical)
    new['battle'][seat][target]['cards'].insert(0,physical)
    target_stack=state['battle'][seat][target]
    grant={'controller':seat,'source':key,'source_instance':source_stack['instance_id'],
        'source_field':'main_text','source_kind':'Digimon',
        'source_definition_sha256':card.definition_sha256,
        'source_text_sha256':hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
        'target':target,'target_owner':seat,'target_instance':target_stack['instance_id'],
        'effect':{'protections':['opponent_return_hand_deck','opponent_de_digivolve']},
        'created_turn':state['turn'],
        'expires':{'turn':state['turn']+1,
                   'controller':'B' if seat=='A' else 'A','boundary':'turn_end'}}
    new['battle'][seat][target]['statuses'].setdefault('effect_grants',[]).append(grant)
    return expected, {'placed':physical,'target':target,'processing':'PLACED_AND_PROTECTED',
        'grant':grant,'full_match_credit':0}


def _resolve_atlurballistamon_grant(context,before,command,source,pending):
    state=before['state'];seat=command['seat'];key=pending['source']
    source_stack=state['battle'][seat].get(key)
    card=context.card(seat,'BT19-051')
    if (len(state['pending'])!=1 or state['attack'] is not None
            or state['resolving_option'] is not None or seat!=state['active']
            or pending['seat']!=seat or pending['field']!='main_text'
            or pending['effect_id']!='BT19-051.when_digivolving_grant'
            or pending['id']!=command['args'].get('pending_id')
            or pending['usage']!=[]
            or source_stack is None or source_stack['instance_id']!=pending['instance']
            or len(source_stack['cards'])<2
            or pending['trigger']!={'kind':'When Digivolving','card':key,
                                    'previous_top':source_stack['cards'][-2]}
            or source_stack['cards'][-1]!=key or _physical_number(key)!='BT19-051'
            or card.effect_text('main_text')!=_BT19_051_MAIN):
        raise RuntimeHalt('RULE_ATLURBALLISTAMON_PENDING_WINDOW_INVALID')
    targets=sorted(target for target,stack in state['battle'][seat].items()
        if context.card(seat,_physical_number(stack['cards'][-1])).kind=='Digimon')
    choice=command['args'].get('choice')
    if choice not in (targets if targets else [None]):
        raise RuntimeHalt('RULE_ATLURBALLISTAMON_TARGET_INVALID')
    expected=copy.deepcopy(before);new=expected['state'];new['pending']=[]
    if new['memory']<0:new['phase']='END_OF_TURN'
    if choice is None:
        return expected,{'target':None,'processing':'NO_ELIGIBLE_TARGET','full_match_credit':0}
    target_stack=state['battle'][seat][choice]
    common={'controller':seat,'source':key,'source_instance':source_stack['instance_id'],
        'source_field':'main_text','source_kind':'Digimon',
        'source_definition_sha256':card.definition_sha256,
        'source_text_sha256':hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
        'target':choice,'target_owner':seat,'target_instance':target_stack['instance_id'],
        'created_turn':state['turn'],
        'expires':{'turn':state['turn']+1,
                   'controller':'B' if seat=='A' else 'A','boundary':'turn_end'}}
    grants=[{**common,'effect':effect} for effect in (
        {'protections':['opponent_return_hand_deck']},{'dp_bonus':3000})]
    new['battle'][seat][choice]['statuses'].setdefault('effect_grants',[]).extend(grants)
    return expected,{'target':choice,'processing':'GRANTS_APPLIED',
                     'grants':grants,'full_match_credit':0}


def _resolve_attack_tamer(context, before, command, source, pending):
    state = before['state']
    seat, args = command['seat'], command['args']
    attack = state['attack']
    source_key = pending['source']
    stack = state['battle'][seat].get(source_key)
    usage = [state['turn'], seat, source_key, pending['instance'], pending['effect_id']]
    if (seat != pending['seat'] or seat != state['active']
            or pending['id'] != args.get('pending_id') or pending['field'] != 'main_text'
            or pending['usage'] != usage or usage in state['once_used']
            or stack is None or stack['instance_id'] != pending['instance']
            or attack is None or attack['controller'] != seat or attack['window'] != 'COUNTER'
            or _EX13_019_ATTACK not in context.card(seat, _physical_number(source_key))
                .effect_text('main_text').splitlines()):
        raise RuntimeHalt('RULE_ATTACK_TAMER_PENDING_MISMATCH')
    choice = args.get('choice')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new['once_used'] = sorted(state['once_used'] + [usage])
    if choice is None:
        return expected, {'played_card': None,
            'processing': 'OPTIONAL_PROCESSING_DECLINED_AFTER_ACTIVATION',
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    if not isinstance(choice, str) or choice not in state['zones'][seat]['hand']:
        raise RuntimeHalt('RULE_TAMER_CHOICE_INVALID')
    definition = context.card(seat, _physical_number(choice)).to_dict()
    if definition['type'] != 'Tamer' or not _search_has_veedramon(context, seat, choice):
        raise RuntimeHalt('RULE_TAMER_CHOICE_INVALID')
    if (definition['card_number'] != 'BT11-112'
            or _BT11_112_ON_PLAY not in definition['main_text'].splitlines()):
        raise RuntimeHalt('RULE_TAMER_PLAY_TEXT_UNREVIEWED: ' + definition['card_number'])
    cost = max(0, definition['play_cost'] - 2)
    if cost > state['memory'] + 10:
        raise RuntimeHalt('RULE_TAMER_COST_UNPAYABLE')
    new['memory'] -= cost
    new['zones'][seat]['hand'].remove(choice)
    new['entity_sequence'] += 1
    instance = 'entity-' + str(new['entity_sequence'])
    new['battle'][seat][choice] = {'cards': [choice], 'suspended': False,
        'statuses': {}, 'instance_id': instance, 'played_turn': new['turn'],
        'ready_since_turn': new['turn'] + 1}
    new['effect_sequence'] += 1
    new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
        'seat': seat, 'source': choice, 'effect_id': 'BT11-112.on_play_grant',
        'field': 'main_text', 'instance': instance, 'depth': pending['depth'] + 1,
        'trigger': {'kind': 'On Play', 'card': choice}, 'usage': []})
    effects = ['BT11-112.on_play_grant']
    for physical in stack['cards'][:-1]:
        text = context.card(seat, _physical_number(physical)).effect_text('inherited_text')
        if 'Tamer' not in text:
            continue
        if (physical != stack['cards'][0] or _physical_number(physical) != 'EX13-002'
                or _EX13_002_EGG not in text.splitlines()
                or 'Blue' not in definition['colors']
                or 'Veedramon' not in context.card(seat, _physical_number(source_key)).name):
            raise RuntimeHalt('RULE_TAMER_PLAY_REACTION_UNREVIEWED: ' + physical)
        egg_effect = 'EX13-002.tamer_play_unsuspend'
        egg_usage = [state['turn'], seat, physical, stack['instance_id'], egg_effect]
        if egg_usage not in state['once_used']:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': physical, 'effect_id': egg_effect,
                'field': 'inherited_text', 'instance': stack['instance_id'],
                'depth': pending['depth'] + 1,
                'trigger': {'kind': 'Tamer Played', 'played_card': choice,
                            'played_seat': seat}, 'usage': egg_usage})
            effects.append(egg_effect)
    card_source = definition['official_source']
    play = {'played_card': choice, 'cost': cost, 'memory_after': new['memory'],
        'full_match_credit': 0, 'rules_source': _source_at(source,
            'Comprehensive rules v4.3: 3-4-3; 7-1-3; 15-4; 15-9-2-2; EX13-022 Q7264'),
        'card_source': {'url': card_source['url'], 'sha256': card_source['sha256'],
            'locator': '#' + definition['card_number'] + ' printed type, play cost and main effects'},
        'scope_context_id': context.matchup_id, 'printed_trigger': 'On Play',
        'triggered_effects': effects, 'play_method': 'EFFECT_WITHOUT_PAYING_COST',
        'assembly_materials': []}
    return expected, {'played_card': choice, 'play': play,
        'processing': 'TAMER_PLAYED_WITH_COST_REDUCED_BY_2',
        'once_per_turn_consumed': True, 'full_match_credit': 0}


def _resolve_blocker_evade_grant(context, before, command, source, pending):
    state = before['state']
    seat = command['seat']
    source_key = pending['source']
    source_stack = state['battle'][seat].get(source_key)
    source_card = context.card(seat, _physical_number(source_key))
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or source_stack is None
            or source_stack['instance_id'] != pending['instance']
            or source_card.number != 'BT11-112'
            or _BT11_112_ON_PLAY not in source_card.effect_text('main_text').splitlines()):
        raise RuntimeHalt('RULE_GRANT_PENDING_MISMATCH')
    eligible = sorted(key for key, stack in state['battle'][seat].items()
        if context.card(seat, _physical_number(stack['cards'][-1])).kind == 'Digimon'
        and any(name in context.card(seat, _physical_number(stack['cards'][-1])).name
                for name in ('Veemon', 'Veedramon')))
    choice = command['args'].get('choice')
    if choice not in (eligible if eligible else [None]):
        raise RuntimeHalt('RULE_GRANT_TARGET_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [effect for effect in state['pending'] if effect['id'] != pending['id']]
    if not new['pending'] and new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    if choice is None:
        return expected, {'target': None, 'processing': 'NO_ELIGIBLE_TARGET',
                          'full_match_credit': 0}
    target_stack = state['battle'][seat][choice]
    grant = {'controller': seat, 'source': source_key,
        'source_instance': source_stack['instance_id'], 'source_field': 'main_text',
        'source_kind': 'Tamer', 'source_definition_sha256': source_card.definition_sha256,
        'source_text_sha256': hashlib.sha256(source_card.effect_text('main_text').encode()).hexdigest(),
        'target': choice, 'target_owner': seat, 'target_instance': target_stack['instance_id'],
        'effect': {'keywords': ['Blocker', 'Evade']}, 'created_turn': state['turn'],
        'expires': {'turn': state['turn'] + 1,
                    'controller': 'B' if seat == 'A' else 'A', 'boundary': 'turn_end'}}
    new['battle'][seat][choice]['statuses'].setdefault('effect_grants', []).append(grant)
    return expected, {'target': choice, 'processing': 'GRANT_APPLIED',
                      'grant': grant, 'full_match_credit': 0}


def _resolve_egg_unsuspend(context, before, command, source, pending):
    state = before['state']
    seat, source_key = command['seat'], pending['source']
    usage = [state['turn'], seat, source_key, pending['instance'], pending['effect_id']]
    stack = next((item for item in state['battle'][seat].values()
                  if source_key in item['cards'][:-1]), None)
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'inherited_text'
            or pending['usage'] != usage or usage in state['once_used']
            or stack is None or stack['instance_id'] != pending['instance']
            or context.card(seat, _physical_number(source_key)).effect_text('inherited_text')
               != _EX13_002_EGG or state['phase'] != 'MAIN'):
        raise RuntimeHalt('RULE_EGG_UNSUSPEND_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if type(choice) is not bool:
        raise RuntimeHalt('RULE_EGG_UNSUSPEND_CHOICE_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [effect for effect in state['pending']
                      if effect['id'] != pending['id']]
    new['once_used'] = sorted(state['once_used'] + [usage])
    if not new['pending'] and new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    if not choice:
        return expected, {'changed': False,
            'processing': 'OPTIONAL_PROCESSING_DECLINED_AFTER_ACTIVATION',
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    target = stack['cards'][-1]
    top = context.card(seat, _physical_number(target))
    if 'Veedramon' not in top.name or 'Blue' not in top.to_dict()['colors']:
        raise RuntimeHalt('RULE_EGG_UNSUSPEND_TARGET_INVALID')
    if not stack['suspended']:
        return expected, {'suspended_before': False, 'suspended_after': False,
            'changed': False, 'prohibition': None, 'processing': 'UNSUSPEND_SELECTED',
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    statuses = stack['statuses']
    if set(statuses) - {'effect_grants'} or any(
            'cannot_unsuspend' in grant['effect'].get('restrictions', [])
            for grant in statuses.get('effect_grants', [])):
        raise RuntimeHalt('RULE_EGG_UNSUSPEND_STATUS_UNREVIEWED')
    new_stack = next(item for item in new['battle'][seat].values()
                     if source_key in item['cards'][:-1])
    new_stack['suspended'] = False
    for physical in stack['cards'][:-1]:
        text = context.card(seat, _physical_number(physical)).effect_text('inherited_text')
        if 'becomes unsuspended' not in text:
            continue
        if _physical_number(physical) != 'EX1-013' or text != _EX1_013_UNSUSPEND:
            raise RuntimeHalt('RULE_UNSUSPEND_REACTION_UNREVIEWED: ' + physical)
        effect_id = 'EX1-013.unsuspend_memory'
        child_usage = [state['turn'], seat, physical, effect_id]
        if child_usage in state['once_used']:
            continue
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect_id,
            'field': 'inherited_text', 'instance': stack['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': target,
                'name_at_trigger': top.name, 'phase': state['phase'],
                'suspended_before': True, 'suspended_after': False},
            'usage': child_usage})
    for key, observer in state['battle'][seat].items():
        if key == target:
            continue
        physical = observer['cards'][-1]
        text = context.card(seat, _physical_number(physical)).effect_text('main_text')
        if 'becomes unsuspended' not in text:
            continue
        if (_physical_number(physical) != 'BT11-112'
                or _BT11_112_UNSUSPEND not in text.splitlines()):
            raise RuntimeHalt('RULE_UNSUSPEND_OBSERVER_UNREVIEWED: ' + physical)
        effect_id = 'BT11-112.unsuspend_memory'
        child_usage = [state['turn'], seat, physical, observer['instance_id'], effect_id]
        if child_usage in state['once_used']:
            continue
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect_id,
            'field': 'main_text', 'instance': observer['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'DIGIMON_UNSUSPENDED', 'entity': target,
                'name_at_trigger': top.name, 'suspended_before': True,
                'suspended_after': False}, 'usage': child_usage})
    return expected, {'suspended_before': True, 'suspended_after': False,
        'changed': True, 'prohibition': None, 'processing': 'UNSUSPEND_SELECTED',
        'once_per_turn_consumed': True, 'full_match_credit': 0}


def _resolve_memory_reaction(context, before, command, source, pending):
    state = before['state']
    seat, key, effect_id = command['seat'], pending['source'], pending['effect_id']
    tamer = effect_id == 'BT11-112.unsuspend_memory'
    field = 'main_text' if tamer else 'inherited_text'
    stack = next((item for item in state['battle'][seat].values()
                  if key in (item['cards'][-1:] if tamer else item['cards'][:-1])), None)
    definition = context.card(seat, _physical_number(key))
    expected_text = (_BT11_112_UNSUSPEND if tamer else
        _P_138_UNSUSPEND if effect_id == 'P-138.unsuspend_memory' else
        _EX1_013_UNSUSPEND)
    expected_usage = ([state['turn'], seat, key, pending['instance'], effect_id]
                      if tamer else [state['turn'], seat, key, effect_id])
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or command['args'].get('choice') is not None
            or pending['field'] != field or stack is None
            or stack['instance_id'] != pending['instance']
            or expected_text not in definition.effect_text(field).splitlines()
            or (effect_id == 'P-138.unsuspend_memory' and pending['trigger'] != {
                'kind': 'ORIENTATION_CHANGED', 'entity': stack['cards'][-1],
                'name_at_trigger': context.card(seat,
                    _physical_number(stack['cards'][-1])).name,
                'phase': state['phase'], 'suspended_before': True,
                'suspended_after': False})
            or pending['usage'] != expected_usage or expected_usage in state['once_used']
            or (state['phase'] != 'MAIN' and not (state['phase'] == 'UNSUSPEND'
                and effect_id in ('P-138.unsuspend_memory', 'BT11-112.unsuspend_memory')))):
        raise RuntimeHalt('RULE_UNSUSPEND_MEMORY_PENDING_MISMATCH: ' + effect_id)
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending']
        if item['id'] != pending['id'] and item['usage'] != expected_usage]
    new['once_used'] = sorted(state['once_used'] + [expected_usage])
    new['memory'] = min(10, state['memory'] + 1)
    result = {'memory_before': state['memory'], 'memory_after': new['memory'],
              'gained': new['memory'] - state['memory']}
    if tamer:
        result.update({'once_per_turn_consumed': True, 'full_match_credit': 0})
    return expected, result


def _resolve_ulforce_tamer(context, before, command, source, pending):
    state = before['state']
    seat, args = command['seat'], command['args']
    key = pending['source']
    stack = state['battle'][seat].get(key)
    usage = [state['turn'], seat, key, pending['instance'], pending['effect_id']]
    text = context.card(seat, _physical_number(key)).effect_text('main_text')
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != args.get('pending_id') or len(state['pending']) != 1
            or pending['field'] != 'main_text' or stack is None
            or stack['instance_id'] != pending['instance'] or stack['cards'][-1] != key
            or _physical_number(key) != 'EX13-022'
            or _EX13_022_PLAY not in text.splitlines()
            or _EX13_022_OBSERVER not in text.splitlines()
            or pending['trigger'].get('kind') != 'When Digivolving'
            or pending['trigger'].get('card') != key
            or pending['usage'] != usage or usage in state['once_used']):
        raise RuntimeHalt('RULE_ULFORCE_TAMER_PENDING_MISMATCH')
    choice = args.get('choice')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new['once_used'] = sorted(state['once_used'] + [usage])
    if choice is None:
        return expected, {'played_card': None,
            'processing': 'OPTIONAL_PROCESSING_DECLINED_AFTER_ACTIVATION',
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    if not isinstance(choice, str) or choice not in state['zones'][seat]['hand']:
        raise RuntimeHalt('RULE_TAMER_CHOICE_INVALID')
    definition = context.card(seat, _physical_number(choice)).to_dict()
    if definition['type'] != 'Tamer' or not _search_has_veedramon(context, seat, choice):
        raise RuntimeHalt('RULE_TAMER_CHOICE_INVALID')
    if definition['card_number'] != 'BT11-112' or _BT11_112_ON_PLAY not in definition['main_text'].splitlines():
        raise RuntimeHalt('RULE_TAMER_PLAY_TEXT_UNREVIEWED: ' + definition['card_number'])
    if context.card(seat, _physical_number(key)).name.find('Veedramon') < 0:
        raise RuntimeHalt('RULE_ULFORCE_TAMER_SOURCE_MISMATCH')
    reactions = []
    for observer in state['battle'][seat].values():
        for index, physical in enumerate(observer['cards']):
            field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
            observer_text = context.card(seat, _physical_number(physical)).effect_text(field)
            if 'Tamers are played' not in observer_text:
                continue
            if (_physical_number(physical) == 'EX13-002' and field == 'inherited_text'
                    and observer_text == _EX13_002_EGG):
                if ('Blue' not in definition['colors'] or 'Veedramon' not in
                        context.card(seat, _physical_number(observer['cards'][-1])).name):
                    continue
                effect = 'EX13-002.tamer_play_unsuspend'
            elif (_physical_number(physical) == 'EX13-022' and field == 'main_text'
                    and _EX13_022_OBSERVER in observer_text.splitlines()):
                effect = 'EX13-022.tamer_play_restriction'
            else:
                raise RuntimeHalt('RULE_TAMER_PLAY_REACTION_UNREVIEWED: ' + physical)
            observer_usage = [state['turn'], seat, physical, observer['instance_id'], effect]
            if observer_usage not in state['once_used']:
                reactions.append((physical, field, observer['instance_id'], effect,
                                  observer_usage))
    new['zones'][seat]['hand'].remove(choice)
    new['entity_sequence'] += 1
    instance = 'entity-' + str(new['entity_sequence'])
    new['battle'][seat][choice] = {'cards': [choice], 'suspended': False,
        'statuses': {}, 'instance_id': instance, 'played_turn': new['turn'],
        'ready_since_turn': new['turn'] + 1}
    new['effect_sequence'] += 1
    new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
        'seat': seat, 'source': choice, 'effect_id': 'BT11-112.on_play_grant',
        'field': 'main_text', 'instance': instance, 'depth': pending['depth'] + 1,
        'trigger': {'kind': 'On Play', 'card': choice}, 'usage': []})
    triggered = ['BT11-112.on_play_grant']
    for physical, field, observer_instance, effect, observer_usage in reactions:
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect,
            'field': field, 'instance': observer_instance,
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'Tamer Played', 'played_card': choice,
                        'played_seat': seat}, 'usage': observer_usage})
        triggered.append(effect)
    official = definition['official_source']
    play = {'played_card': choice, 'cost': 0, 'memory_after': state['memory'],
        'full_match_credit': 0, 'rules_source': _source_at(source,
            'Comprehensive rules v4.3: 3-4-3; 7-1-3; 15-4; 15-9-2-2; EX13-022 Q7264'),
        'card_source': {'url': official['url'], 'sha256': official['sha256'],
            'locator': '#BT11-112 printed type, play cost and main effects'},
        'scope_context_id': context.matchup_id, 'printed_trigger': 'On Play',
        'triggered_effects': triggered,
        'play_method': 'EFFECT_WITHOUT_PAYING_COST', 'assembly_materials': []}
    return expected, {'played_card': choice, 'play': play,
        'processing': 'TAMER_PLAYED_WITHOUT_PAYING_COST',
        'once_per_turn_consumed': True, 'full_match_credit': 0}


def _resolve_ulforce_restriction(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    opponent = 'B' if seat == 'A' else 'A'
    source_stack = state['battle'][seat].get(key)
    trigger = pending['trigger']
    played = trigger.get('played_card')
    usage = [state['turn'], seat, key, pending['instance'], pending['effect_id']]
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or len(state['pending']) != 1 or pending['field'] != 'main_text'
            or source_stack is None or source_stack['instance_id'] != pending['instance']
            or source_stack['cards'][-1] != key or _physical_number(key) != 'EX13-022'
            or _EX13_022_OBSERVER not in context.card(seat, _physical_number(key))
                .effect_text('main_text').splitlines()
            or trigger != {'kind': 'Tamer Played', 'played_card': played,
                           'played_seat': seat}
            or played not in state['battle'][seat]
            or context.card(seat, _physical_number(played)).kind != 'Tamer'
            or pending['usage'] != usage or usage in state['once_used']):
        raise RuntimeHalt('RULE_RESTRICTION_PENDING_MISMATCH')
    eligible = sorted(target for target, stack in state['battle'][opponent].items()
        if context.card(opponent, _physical_number(stack['cards'][-1])).kind
           in ('Digimon', 'Tamer'))
    choice = command['args'].get('choice')
    if choice not in (eligible if eligible else [None]):
        raise RuntimeHalt('RULE_RESTRICTION_TARGET_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new['once_used'] = sorted(state['once_used'] + [usage])
    if new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    if choice is None:
        return expected, {'target': None, 'processing': 'NO_ELIGIBLE_TARGET',
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    target_stack = state['battle'][opponent][choice]
    card = context.card(seat, _physical_number(key))
    grant = {'controller': seat, 'source': key,
        'source_instance': source_stack['instance_id'], 'source_field': 'main_text',
        'source_kind': 'Digimon', 'source_definition_sha256': card.definition_sha256,
        'source_text_sha256': hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
        'target': choice, 'target_owner': opponent,
        'target_instance': target_stack['instance_id'],
        'effect': {'restrictions': ['cannot_suspend']}, 'created_turn': state['turn'],
        'expires': {'turn': state['turn'] + 1, 'controller': opponent,
                    'boundary': 'turn_end'}}
    new['battle'][opponent][choice]['statuses'].setdefault('effect_grants', []).append(grant)
    return expected, {'target': choice, 'grant': grant,
        'processing': 'RESTRICTION_APPLIED', 'once_per_turn_consumed': True,
        'full_match_credit': 0}


def _resolve_ulforce_return(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    owner = 'B' if seat == 'A' else 'A'
    source_stack = state['battle'][seat].get(key)
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or pending['usage'] != []
            or source_stack is None or source_stack['instance_id'] != pending['instance']
            or source_stack['cards'][-1] != key or _physical_number(key) != 'EX13-023'
            or _EX13_023_RETURN not in context.card(seat, 'EX13-023')
                .effect_text('main_text').splitlines()
            or pending['trigger'].get('kind') != 'When Digivolving'
            or pending['trigger'].get('card') != key):
        raise RuntimeHalt('RULE_ULFORCE_RETURN_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if type(choice) is bool:
        active, order = choice, None
    elif (isinstance(choice, dict) and set(choice) == {'activate', 'bottom_order'}
            and choice['activate'] is True):
        active, order = True, choice['bottom_order']
    else:
        raise RuntimeHalt('RULE_ULFORCE_RETURN_CHOICE_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    if not active:
        if not new['pending'] and new['memory'] < 0:
            new['phase'] = 'END_OF_TURN'
        return expected, {'processing': 'OPTIONAL_RETURN_DECLINED', 'returned': [],
            'trashed_sources': [], 'full_match_credit': 0}
    digimon = [(target, stack) for target, stack in state['battle'][owner].items()
        if context.card(owner, _physical_number(stack['cards'][-1])).kind == 'Digimon']
    minimum = min((len(stack['cards']) - 1 for _, stack in digimon), default=None)
    targets = [(target, stack) for target, stack in digimon
               if len(stack['cards']) - 1 == minimum]
    keys = [target for target, _ in targets]
    if order is None:
        if len(targets) > 1:
            raise RuntimeHalt('RULE_ULFORCE_RETURN_ORDER_REQUIRED')
        order = list(keys)
    elif (not isinstance(order, list) or len(order) != len(keys)
            or len(set(order)) != len(order) or set(order) != set(keys)):
        raise RuntimeHalt('RULE_ULFORCE_RETURN_ORDER_INVALID')
    for target, stack in targets:
        _reviewed_attack_statuses(context, state, owner, target, stack)
        for index, physical in enumerate(stack['cards']):
            field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
            text = context.card(owner, _physical_number(physical)).effect_text(field)
            if re.search(r'would leave|doesn.t leave|can.t.*return|cannot.*return', text, re.I):
                raise RuntimeHalt('RULE_ULFORCE_RETURN_REPLACEMENT_UNREVIEWED: ' + physical)
    returned, trashed, steps = [], [], []
    for target, stack in targets:
        new['battle'][owner].pop(target)
        top, sources = stack['cards'][-1], stack['cards'][:-1]
        returned.append(top)
        trashed.extend(sources)
        new['zones'][owner]['trash'].extend(sources)
        steps.append({'operation': 'RETURN_DIGIMON_TO_DECK_BOTTOM',
            'owner': owner, 'card': top, 'trashed_sources': sources})
    new['zones'][owner]['deck'][:0] = order
    if not new['pending'] and new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    return expected, {'processing': 'RETURNED_FEWEST_SOURCE_DIGIMON' if targets
        else 'NO_ELIGIBLE_TARGET', 'returned': returned,
        'trashed_sources': trashed, 'steps': steps, 'full_match_credit': 0,
        'bottom_order': order, 'bottom_order_controller': seat,
        'bottom_order_convention': 'first element is bottommost'}


def _resolve_promo_search(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    stack = state['battle'][seat].get(key)
    if (seat != pending['seat'] or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or pending['usage'] != []
            or stack is None or stack['instance_id'] != pending['instance']
            or stack['cards'][-1] != key or _physical_number(key) != 'P-138'
            or context.card(seat, 'P-138').effect_text('main_text') != _P_138_SEARCH
            or pending['trigger'].get('kind') not in ('When Digivolving', 'On Play')
            or pending['trigger'].get('card') != key):
        raise RuntimeHalt('RULE_PROMO_SEARCH_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if not isinstance(choice, dict) or set(choice) != {'selected', 'bottom_order'}:
        raise RuntimeHalt('RULE_PROMO_SEARCH_SELECTION_INVALID')
    selected, bottom = choice['selected'], choice['bottom_order']
    if (not isinstance(selected, list) or not isinstance(bottom, list)
            or any(not isinstance(item, str) for item in selected + bottom)):
        raise RuntimeHalt('RULE_PROMO_SEARCH_SELECTION_INVALID')
    deck = state['zones'][seat]['deck']
    revealed = list(reversed(deck[-3:]))
    digimon = [item for item in revealed if
        context.card(seat, _physical_number(item)).kind == 'Digimon'
        and 'Veedramon' in context.card(seat, _physical_number(item)).name]
    tamers = [item for item in revealed if
        context.card(seat, _physical_number(item)).kind == 'Tamer'
        and 'Blue' in context.card(seat, _physical_number(item)).to_dict()['colors']]
    if (len(selected) != bool(digimon) + bool(tamers)
            or len(set(selected)) != len(selected)
            or sum(item in digimon for item in selected) != bool(digimon)
            or sum(item in tamers for item in selected) != bool(tamers)
            or len(bottom) != len(revealed) - len(selected)
            or set(bottom) != set(revealed) - set(selected)
            or len(set(bottom)) != len(bottom)):
        raise RuntimeHalt('RULE_PROMO_SEARCH_SELECTION_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    new_deck = new['zones'][seat]['deck']
    if revealed:
        del new_deck[-len(revealed):]
    new['zones'][seat]['hand'].extend(selected)
    new_deck[:0] = bottom
    if not new['pending'] and new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    return expected, {'revealed': revealed, 'selected': selected,
        'bottom_order': bottom, 'bottom_order_convention': 'first element is bottommost',
        'status': 'EXPERIMENTAL'}


def _resolve_rina_evolution(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    tamer = state['battle'][seat].get(key)
    trigger = pending['trigger']
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or pending['usage'] != []
            or tamer is None or tamer['instance_id'] != pending['instance']
            or not tamer['suspended'] or _physical_number(key) != 'EX13-069'
            or _EX13_069_UNSUSPEND not in context.card(seat, 'EX13-069')
                .effect_text('main_text').splitlines()
            or trigger.get('kind') != 'RINA_AFTER_DRAW'
            or trigger.get('parent_effect') != 'EX13-069.unsuspend_draw'
            or trigger.get('paid_source') != key
            or trigger.get('paid_instance') != tamer['instance_id']
            or trigger.get('suspension_paid') is not True
            or trigger.get('draw_completed') is not True
            or state['phase'] not in ('MAIN', 'UNSUSPEND')):
        raise RuntimeHalt('RULE_RINA_EVOLUTION_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    if choice is None:
        if not new['pending'] and new['memory'] < 0:
            new['phase'] = 'END_OF_TURN'
        return expected, {'evolution': None, 'processing': 'AFTER_DRAW_EVOLUTION_COMPLETE',
            'full_match_credit': 0}
    if not isinstance(choice, dict) or set(choice) != {'source_key', 'hand_key', 'route_index'}:
        raise RuntimeHalt('RULE_RINA_EVOLUTION_CHOICE_INVALID')
    source_key, target, index = (choice[field] for field in ('source_key', 'hand_key', 'route_index'))
    stack = state['battle'][seat].get(source_key)
    if stack is None or target not in state['zones'][seat]['hand']:
        raise RuntimeHalt('RULE_RINA_EVOLUTION_SOURCE_MISSING')
    _reviewed_attack_statuses(context, state, seat, source_key, stack)
    base = stack['cards'][-1]
    base_card = context.card(seat, _physical_number(base)).to_dict()
    card = context.card(seat, _physical_number(target))
    definition = card.to_dict()
    if (base_card['type'] != 'Digimon' or card.number != 'P-138'
            or card.kind != 'Digimon' or 'Veedramon' not in card.name
            or card.effect_text('main_text') != _P_138_SEARCH):
        raise RuntimeHalt('RULE_RINA_EVOLUTION_CARD_UNREVIEWED')
    routes = []
    for condition in definition['normal_digivolution'].values():
        match = re.fullmatch(r'((?:Red|Blue|Yellow|Green|Black|Purple|White)\s+)'
            r'(\d+) from Lv\.(\d+)', condition)
        if match is None:
            raise RuntimeHalt('RULE_RINA_EVOLUTION_ROUTE_UNREVIEWED')
        color, base_cost, level = match.groups()
        if base_card['level'] == int(level) and color.strip() in base_card['colors']:
            routes.append({'basis': 'PRINTED_NORMAL', 'cost': int(base_cost),
                'definition_sha256': card.definition_sha256,
                'printed_condition': condition,
                'status': 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'})
    if definition['special_conditions']:
        raise RuntimeHalt('RULE_RINA_SPECIAL_ROUTE_UNREVIEWED')
    routes.sort(key=lambda route: (route['cost'], route['basis'], route['printed_condition']))
    if type(index) is not int or not 0 <= index < len(routes):
        raise RuntimeHalt('RULE_RINA_EVOLUTION_ROUTE_INVALID')
    route = routes[index]
    cost = max(0, route['cost'] - 2)
    if cost > state['memory'] + 10:
        raise RuntimeHalt('RULE_RINA_EVOLUTION_COST_UNPAYABLE')
    for owner in ('A', 'B'):
        for observer_key, observer in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, observer_key, observer)
            for physical in observer['cards']:
                text = context.card(owner, _physical_number(physical)).effect_text('main_text')
                for line in text.splitlines():
                    body = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                    if body.startswith('When ') and re.search(r'\bdigivolv(?:e|es|ed|ing)\b|\bdraw(?:s|n)?\b', body, re.I):
                        raise RuntimeHalt('RULE_RINA_EVOLUTION_OBSERVER_UNREVIEWED: ' + physical)
    new['memory'] -= cost
    new['zones'][seat]['hand'].remove(target)
    evolved = new['battle'][seat].pop(source_key)
    evolved['cards'].append(target)
    new['battle'][seat][target] = evolved
    deck = new['zones'][seat]['deck']
    drawn = deck.pop() if deck else None
    if drawn is not None:
        new['zones'][seat]['hand'].append(drawn)
    new['effect_sequence'] += 1
    new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
        'seat': seat, 'source': target, 'effect_id': 'P-138.on_play_search',
        'field': 'main_text', 'instance': evolved['instance_id'],
        'depth': pending['depth'] + 1,
        'trigger': {'kind': 'When Digivolving', 'card': target,
                    'previous_top': source_key}, 'usage': []})
    sources = []
    for physical in (base, target):
        official = context.card(seat, _physical_number(physical)).to_dict()['official_source']
        sources.append({'url': official['url'], 'sha256': official['sha256'],
            'locator': '#' + _physical_number(physical)
                + ' printed identity, evolution conditions and active effect text'})
    evolution = {'source_key': source_key, 'hand_key': target, 'route_index': index,
        'route': route, 'cost': cost, 'cost_reduction': 2,
        'memory_after': new['memory'], 'drew': drawn is not None, 'drawn_card': drawn,
        'rules_source': _source_at(source, _BATTLE_EVOLUTION_LOCATOR),
        'card_sources': sources, 'scope_context_id': context.matchup_id,
        'triggered_effects': ['P-138.on_play_search'], 'steps': [
            {'operation': 'DECLARE_DIGIVOLUTION', 'source': source_key,
             'target': target, 'route_index': index, 'route': route},
            {'operation': 'PAY_DIGIVOLUTION_COST', 'cost': cost,
             'memory_before': state['memory'], 'memory_after': new['memory']},
            {'operation': 'STACK_DIGIMON', 'previous_top': source_key,
             'new_top': target, 'instance': evolved['instance_id']},
            {'operation': 'EVOLUTION_DRAW', 'card': drawn},
            {'operation': 'TRIGGER_WHEN_DIGIVOLVING',
             'effects': ['P-138.on_play_search']}], 'full_match_credit': 0}
    return expected, {'evolution': evolution,
        'processing': 'AFTER_DRAW_EVOLUTION_COMPLETE', 'full_match_credit': 0}


def _resolve_rina_draw(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    tamer = state['battle'][seat].get(key)
    trigger = pending['trigger']
    changed = state['battle'][seat].get(trigger.get('entity'))
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or pending['usage'] != []
            or tamer is None or tamer['instance_id'] != pending['instance']
            or _physical_number(key) != 'EX13-069'
            or _EX13_069_UNSUSPEND not in context.card(seat, 'EX13-069')
                .effect_text('main_text').splitlines()
            or changed is None or changed['suspended']
            or trigger != {'kind': 'DIGIMON_UNSUSPENDED',
                'entity': changed['cards'][-1],
                'name_at_trigger': context.card(seat, _physical_number(changed['cards'][-1])).name,
                'suspended_before': True, 'suspended_after': False}
            or state['phase'] not in ('MAIN', 'UNSUSPEND')):
        raise RuntimeHalt('RULE_RINA_DRAW_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if type(choice) is not bool:
        raise RuntimeHalt('RULE_RINA_DRAW_CHOICE_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    if not choice:
        return expected, {'suspension_paid': False, 'drawn_card': None,
            'processing': 'SUSPENSION_DECLINED' if not tamer['suspended']
                else 'SUSPENSION_COST_NOT_PAYABLE', 'full_match_credit': 0}
    if tamer['suspended'] or tamer['statuses']:
        raise RuntimeHalt('RULE_RINA_DRAW_SUSPEND_COST_UNREVIEWED')
    new['battle'][seat][key]['suspended'] = True
    deck = new['zones'][seat]['deck']
    drawn = deck.pop() if deck else None
    if drawn is not None:
        new['zones'][seat]['hand'].append(drawn)
    new['effect_sequence'] += 1
    continuation = 'effect-' + str(new['effect_sequence'])
    new['pending'].append({'id': continuation, 'seat': seat, 'source': key,
        'effect_id': 'EX13-069.unsuspend_evolve', 'field': 'main_text',
        'instance': tamer['instance_id'], 'depth': pending['depth'] + 1,
        'trigger': {'kind': 'RINA_AFTER_DRAW',
            'parent_effect': 'EX13-069.unsuspend_draw',
            'parent_pending_id': pending['id'], 'paid_source': key,
            'paid_instance': tamer['instance_id'], 'suspension_paid': True,
            'draw_completed': True, 'drawn_card': drawn}, 'usage': []})
    return expected, {'suspension_paid': True, 'drawn_card': drawn,
        'continuation_pending_id': continuation,
        'processing': 'DRAW_COMPLETE_EVOLUTION_PENDING', 'steps': [
            {'operation': 'SUSPEND_TAMER_AS_COST', 'card': key, 'changed': True},
            {'operation': 'DRAW', 'card': drawn},
            {'operation': 'CONTINUE_AFTER_DRAW', 'pending_id': continuation}],
        'full_match_credit': 0}


def _resolve_inherited_unsuspend(context, before, command, source, pending):
    state = before['state']
    seat, physical = command['seat'], pending['source']
    stack = next((item for item in state['battle'][seat].values()
        if physical in item['cards'][:-1]), None)
    usage = [state['turn'], seat, physical, pending['effect_id']]
    number = _physical_number(physical)
    printed = (_BT22_023_INHERIT if number == 'BT22-023' else
        _EX13_022_INHERIT if number == 'EX13-022' else None)
    attack = state['attack']
    off_turn_block = (attack is not None and attack['defender'] == seat
        and attack['window'] == 'CONFIRM' and attack['block_used']
        and stack is not None and attack['target_instance'] == stack['instance_id'])
    if ((seat != state['active'] and not off_turn_block) or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'inherited_text' or stack is None
            or stack['instance_id'] != pending['instance']
            or printed is None
            or pending['effect_id'] != number + '.inherited_unsuspend'
            or context.card(seat, number).effect_text('inherited_text') != printed
            or pending['usage'] != usage or usage in state['once_used']
            or pending['trigger'] != {'kind': 'ORIENTATION_CHANGED',
                'entity': stack['cards'][-1],
                'name_at_trigger': context.card(seat, _physical_number(stack['cards'][-1])).name,
                'phase': state['phase'], 'suspended_before': False, 'suspended_after': True}):
        raise RuntimeHalt('RULE_INHERITED_UNSUSPEND_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if type(choice) is not bool:
        raise RuntimeHalt('RULE_INHERITED_UNSUSPEND_CHOICE_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    new['once_used'] = sorted(state['once_used'] + [usage])
    if not choice:
        return expected, {'changed': False, 'processing': 'OPTIONAL_UNSUSPEND_DECLINED',
            'full_match_credit': 0}
    if not stack['suspended']:
        return expected, {'changed': False, 'processing': 'OPTIONAL_UNSUSPEND_SELECTED',
            'prohibition': None, 'suspended_after': False, 'suspended_before': False}
    top = stack['cards'][-1]
    top_card = context.card(seat, _physical_number(top))
    if ('Veedramon' not in top_card.name or not stack['suspended']
            or stack['statuses'] or number == 'BT22-023' and not any(
                context.card(seat, _physical_number(item['cards'][-1])).kind == 'Tamer'
                and 'Blue' in context.card(seat, _physical_number(item['cards'][-1])).to_dict()['colors']
                for item in state['battle'][seat].values())):
        raise RuntimeHalt('RULE_INHERITED_UNSUSPEND_CONDITION_UNREVIEWED')
    new_stack = next(item for item in new['battle'][seat].values()
                     if physical in item['cards'][:-1])
    new_stack['suspended'] = False
    for source_card in stack['cards'][:-1]:
        text = context.card(seat, _physical_number(source_card)).effect_text('inherited_text')
        if 'becomes unsuspended' not in text:
            continue
        card_number = _physical_number(source_card)
        expected_text = (_EX1_013_UNSUSPEND if card_number == 'EX1-013' else
            _P_138_UNSUSPEND if card_number == 'P-138' else None)
        if expected_text is None or text != expected_text:
            raise RuntimeHalt('RULE_UNSUSPEND_REACTION_UNREVIEWED: ' + source_card)
        effect = card_number + '.unsuspend_memory'
        child_usage = [state['turn'], seat, source_card, effect]
        if child_usage in state['once_used']:
            continue
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': source_card, 'effect_id': effect,
            'field': 'inherited_text', 'instance': stack['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': top,
                'name_at_trigger': top_card.name, 'phase': state['phase'],
                'suspended_before': True, 'suspended_after': False},
            'usage': child_usage})
    for source_key, observer in state['battle'][seat].items():
        if source_key == top:
            continue
        text = context.card(seat, _physical_number(observer['cards'][-1])).effect_text('main_text')
        observed_lines = [line for line in text.splitlines()
            if ('Digimon unsuspend' in line or 'Digimon becomes unsuspended' in line)
            and not re.search(r'\bWhen this Digimon (?:becomes )?unsuspend', line, re.I)]
        if not observed_lines:
            continue
        card_number = _physical_number(source_key)
        if (seat != state['active'] or card_number not in ('EX13-069', 'BT11-112')
                or (card_number == 'EX13-069' and _EX13_069_UNSUSPEND not in text.splitlines())
                or (card_number == 'BT11-112' and _BT11_112_UNSUSPEND not in text.splitlines())):
            raise RuntimeHalt('RULE_UNSUSPEND_OBSERVER_UNREVIEWED: ' + source_key)
        effect = (card_number + '.unsuspend_draw' if card_number == 'EX13-069'
            else 'BT11-112.unsuspend_memory')
        child_usage = ([state['turn'], seat, source_key, observer['instance_id'], effect]
            if card_number == 'BT11-112' else [])
        if child_usage and child_usage in state['once_used']:
            continue
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': source_key, 'effect_id': effect,
            'field': 'main_text', 'instance': observer['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'DIGIMON_UNSUSPENDED', 'entity': top,
                'name_at_trigger': top_card.name, 'suspended_before': True,
            'suspended_after': False}, 'usage': child_usage})
    return expected, {'suspended_before': True, 'suspended_after': False,
        'changed': True, 'prohibition': None,
        'processing': 'OPTIONAL_UNSUSPEND_SELECTED'}


def _resolve_bt12_unsuspend(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    stack = state['battle'][seat].get(key)
    text = context.card(seat, 'BT12-029').effect_text('main_text')
    trigger = pending['trigger']
    paid_source = trigger.get('paid_source')
    paid_tamer = state['battle'][seat].get(paid_source)
    ordinary = (stack is not None and len(stack['cards']) >= 2
        and len(state['pending']) == 1
        and trigger == {'kind': 'When Digivolving', 'card': key,
                        'previous_top': stack['cards'][-2] if stack else None})
    reactivated = (trigger == {
        'kind': 'RINA_REACTIVATED_WHEN_DIGIVOLVING',
        'parent_effect': 'BT11-112.suspend_reactivation',
        'parent_pending_id': trigger.get('parent_pending_id'),
        'paid_source': paid_source,
        'paid_instance': paid_tamer['instance_id'] if paid_tamer else None,
        'suspension_paid': True,
        'observed_instance': stack['instance_id'] if stack else None,
        'observed_source': key, 'current_source': key}
        and pending['depth'] > 0 and paid_tamer is not None
        and paid_tamer['suspended'] and not paid_tamer['statuses']
        and _physical_number(paid_source) == 'BT11-112'
        and _BT11_112_SUSPEND in context.card(seat, 'BT11-112')
            .effect_text('main_text').splitlines()
        and not any(item['id'] == trigger['parent_pending_id']
                    for item in state['pending']))
    if (seat != state['active'] or seat != pending['seat']
            or state['phase'] != 'MAIN' or state['attack'] is not None
            or not (ordinary or reactivated)
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or pending['usage'] != []
            or stack is None or stack['instance_id'] != pending['instance']
            or stack['cards'][-1] != key or _physical_number(key) != 'BT12-029'
            or text.splitlines() != [_BT12_029_UNSUSPEND, _BT12_029_RETURN]
            or command['args'].get('choice') != key or not stack['suspended']
            or stack['statuses']):
        raise RuntimeHalt('RULE_BT12_UNSUSPEND_PENDING_UNREVIEWED')
    top_name = context.card(seat, 'BT12-029').name
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    new['battle'][seat][key]['suspended'] = False
    for physical in stack['cards'][:-1]:
        inherited_text = context.card(seat, _physical_number(physical)).effect_text('inherited_text')
        if 'becomes unsuspended' not in inherited_text:
            continue
        number = _physical_number(physical)
        known = (_P_138_UNSUSPEND if number == 'P-138' else
            _EX1_013_UNSUSPEND if number == 'EX1-013' else None)
        if inherited_text != known:
            raise RuntimeHalt('RULE_BT12_UNSUSPEND_INHERITED_UNREVIEWED: ' + physical)
        effect = number + '.unsuspend_memory'
        usage = [state['turn'], seat, physical, effect]
        if usage in state['once_used']:
            continue
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect,
            'field': 'inherited_text', 'instance': stack['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': key,
                'name_at_trigger': top_name, 'phase': state['phase'],
                'suspended_before': True, 'suspended_after': False}, 'usage': usage})
    for observer_key, observer in state['battle'][seat].items():
        if observer_key == key:
            continue
        observer_text = context.card(seat,
            _physical_number(observer['cards'][-1])).effect_text('main_text')
        if ('Digimon unsuspend' not in observer_text
                and 'Digimon becomes unsuspended' not in observer_text):
            continue
        number = _physical_number(observer_key)
        if number == 'EX13-069' and _EX13_069_UNSUSPEND in observer_text.splitlines():
            effect, usage = 'EX13-069.unsuspend_draw', []
        elif number == 'BT11-112' and _BT11_112_UNSUSPEND in observer_text.splitlines():
            effect = 'BT11-112.unsuspend_memory'
            usage = [state['turn'], seat, observer_key, observer['instance_id'], effect]
            if usage in state['once_used']:
                continue
        else:
            raise RuntimeHalt('RULE_BT12_UNSUSPEND_OBSERVER_UNREVIEWED: ' + observer_key)
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': observer_key, 'effect_id': effect,
            'field': 'main_text', 'instance': observer['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'DIGIMON_UNSUSPENDED', 'entity': key,
                'name_at_trigger': top_name, 'suspended_before': True,
                'suspended_after': False}, 'usage': usage})
    blue_tamer = any(context.card(seat, _physical_number(item['cards'][-1])).kind == 'Tamer'
        and 'Blue' in context.card(seat,
            _physical_number(item['cards'][-1])).to_dict()['colors']
        for item in state['battle'][seat].values())
    ulforce_source = any('UlforceVeedramon' in context.card(seat,
        _physical_number(physical)).name for physical in stack['cards'][:-1])
    if blue_tamer or ulforce_source:
        effect = 'BT12-029.unsuspend_return_lowest'
        usage = [state['turn'], seat, key, effect]
        if usage not in state['once_used']:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': key, 'effect_id': effect,
                'field': 'main_text', 'instance': stack['instance_id'],
                'depth': pending['depth'] + 1,
                'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': key,
                    'suspended_before': True, 'suspended_after': False}, 'usage': usage})
    return expected, {'target': key, 'suspended_before': True,
        'suspended_after': False, 'changed': True, 'prohibition': None,
        'processing': 'UNSUSPEND_PRINTED_CHOICE'}


def _resolve_bt12_return_checked(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    opponent = 'B' if seat == 'A' else 'A'
    stack = state['battle'][seat].get(key)
    usage = [state['turn'], seat, key, pending['effect_id']]
    text = context.card(seat, 'BT12-029').effect_text('main_text')
    blue_tamer = any(context.card(seat, _physical_number(item['cards'][-1])).kind == 'Tamer'
        and 'Blue' in context.card(seat,
            _physical_number(item['cards'][-1])).to_dict()['colors']
        for item in state['battle'][seat].values())
    ulforce_source = (stack is not None and any('UlforceVeedramon' in context.card(
        seat, _physical_number(physical)).name for physical in stack['cards'][:-1]))
    levels = {}
    for target, item in state['battle'][opponent].items():
        card = context.card(opponent, _physical_number(item['cards'][-1]))
        if card.kind != 'Digimon':
            continue
        level = card.to_dict()['level']
        if type(level) is not int:
            raise RuntimeHalt('RULE_BT12_RETURN_LEVEL_UNREVIEWED: ' + target)
        levels[target] = level
    minimum = min(levels.values(), default=None)
    eligible = {target for target, level in levels.items() if level == minimum}
    choice = command['args'].get('choice')
    if (seat != state['active'] or seat != pending['seat']
            or state['phase'] not in ('MAIN', 'UNSUSPEND') or state['attack'] is not None
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or stack is None
            or stack['instance_id'] != pending['instance']
            or stack['cards'][-1] != key or _physical_number(key) != 'BT12-029'
            or text.splitlines() != [_BT12_029_UNSUSPEND, _BT12_029_RETURN]
            or pending['trigger'] != {'kind': 'ORIENTATION_CHANGED',
                'entity': key, 'suspended_before': True, 'suspended_after': False}
            or stack['suspended'] or pending['usage'] != usage
            or usage in state['once_used'] or not (blue_tamer or ulforce_source)
            or choice not in (eligible if eligible else {None})):
        raise RuntimeHalt('RULE_BT12_RETURN_TARGET_UNREVIEWED')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending']
        if item['id'] != pending['id'] and item['usage'] != usage]
    new['once_used'] = sorted(state['once_used'] + [usage])
    if choice is None:
        return expected, {'processing': 'CONDITION_OR_TARGET_UNAVAILABLE',
            'returned': None, 'trashed_sources': [],
            'once_per_turn_consumed': True, 'full_match_credit': 0}
    target = state['battle'][opponent][choice]
    _reviewed_attack_statuses(context, state, opponent, choice, target)
    if target['statuses']:
        raise RuntimeHalt('RULE_BT12_RETURN_TARGET_STATUS_UNREVIEWED: ' + choice)
    for physical in target['cards']:
        definition = context.card(opponent, _physical_number(physical))
        raw = definition.to_dict()
        special = json.dumps(raw.get('special_conditions', {}), sort_keys=True)
        if (re.search(r'\b(?:Overflow|Decode|Partition)\b',
                definition.effect_text('main_text') + '\n' +
                definition.effect_text('inherited_text') + '\n' + special, re.I)
                or re.search(r'\b(?:leave|leaves|return|trash)\b', special, re.I)):
            raise RuntimeHalt('RULE_BT12_RETURN_LEAVE_KEYWORD_UNREVIEWED: ' + physical)
    for owner in ('A', 'B'):
        for observer in state['battle'][owner].values():
            for index, physical in enumerate(observer['cards']):
                field = ('main_text' if index == len(observer['cards']) - 1
                         else 'inherited_text')
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                for line in text.splitlines():
                    clause = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                    if (re.search(r'\b(?:would leave|leaves the battle area|when\b[^,.]*\breturned?)\b',
                            clause, re.I)
                            or re.search(r'\b(?:can.t|cannot|doesn.t|does not)\b[^,.]*'
                                r'\b(?:leave|return|affected)\b', line, re.I)):
                        if observer is not target and re.search(r'\bthis Digimon\b', clause):
                            continue
                        raise RuntimeHalt('RULE_BT12_RETURN_DEPENDENCY_UNREVIEWED: ' + physical)
    new['battle'][opponent].pop(choice)
    top, sources = target['cards'][-1], target['cards'][:-1]
    new['zones'][opponent]['hand'].append(top)
    new['zones'][opponent]['trash'].extend(sources)
    return expected, {'processing': 'RETURN_LOWEST_LEVEL_DIGIMON_TO_HAND',
        'returned': top, 'trashed_sources': sources,
        'steps': [{'operation': 'RETURN_DIGIMON_TO_HAND', 'owner': opponent,
            'card': top, 'trashed_sources': sources}],
        'once_per_turn_consumed': True, 'full_match_credit': 0}


def _resolve_ulforce_orientation(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    stack = state['battle'][seat].get(key)
    usage = [state['turn'], seat, key, pending['effect_id']]
    trigger = pending['trigger']
    if trigger.get('kind') == 'RINA_REACTIVATED_WHEN_DIGIVOLVING':
        attack = state['attack']
        own_main = (attack is None and seat == state['active']
            and state['phase'] == 'MAIN')
        blocked_attack = (attack is not None and attack['defender'] == seat
            and attack['window'] == 'CONFIRM' and attack['block_used']
            and stack is not None and attack['target_instance'] == stack['instance_id'])
        paid = state['battle'][seat].get(trigger.get('paid_source'))
        if (seat != pending['seat'] or pending['id'] != command['args'].get('pending_id')
                or pending['field'] != 'main_text' or stack is None
                or stack['instance_id'] != pending['instance'] or stack['cards'][-1] != key
                or _physical_number(key) != 'EX13-023'
                or _EX13_023_ORIENTATION not in context.card(seat, 'EX13-023')
                    .effect_text('main_text').splitlines()
                or pending['usage'] != usage or usage in state['once_used']
                or not (own_main or blocked_attack)
                or paid is None or not paid['suspended']
                or paid['instance_id'] != trigger.get('paid_instance')
                or _physical_number(trigger['paid_source']) != 'BT11-112'
                or trigger != {'kind': 'RINA_REACTIVATED_WHEN_DIGIVOLVING',
                    'parent_effect': 'BT11-112.suspend_reactivation',
                    'parent_pending_id': trigger.get('parent_pending_id'),
                    'paid_source': trigger['paid_source'],
                    'paid_instance': paid['instance_id'], 'suspension_paid': True,
                    'observed_instance': stack['instance_id'],
                    'observed_source': key, 'current_source': key}):
            raise RuntimeHalt('RULE_ULFORCE_REACTIVATED_ORIENTATION_MISMATCH')
        if command['args'].get('choice') != key or not stack['suspended']:
            raise RuntimeHalt('RULE_ULFORCE_REACTIVATED_ORIENTATION_TARGET_INVALID')
        _reviewed_attack_statuses(context, state, seat, key, stack)
        for owner in ('A', 'B'):
            for observer in state['battle'][owner].values():
                for index, physical in enumerate(observer['cards']):
                    field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                    text = context.card(owner, _physical_number(physical)).effect_text(field)
                    for line in text.splitlines():
                        clause = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                        if not re.search(r'\bwhen\b.*\bunsuspend\w*\b', clause, re.I):
                            continue
                        if (field == 'inherited_text' and observer is not stack
                                and re.search(r'\bthis Digimon\b.*\bunsuspend\w*\b',
                                    clause, re.I)):
                            continue
                        if ('[Your Turn]' in line and owner != state['active']
                                or owner != seat
                                and re.search(r'\byour\b[^,.]*\bDigimon\b', clause, re.I)
                                and "opponent's Digimon" not in clause):
                            continue
                        if own_main and owner == seat and (
                                field == 'inherited_text' and observer is stack
                                and _physical_number(physical) == 'EX1-013'
                                and text == _EX1_013_UNSUSPEND
                                or field == 'main_text' and observer is not stack
                                and _physical_number(physical) == 'EX13-069'
                                and _EX13_069_UNSUSPEND in text.splitlines()
                                or field == 'main_text' and observer is not stack
                                and _physical_number(physical) == 'BT11-112'
                                and _BT11_112_UNSUSPEND in text.splitlines()):
                            continue
                        raise RuntimeHalt('RULE_UNSUSPEND_REACTION_UNREVIEWED: ' + physical)
        expected = copy.deepcopy(before)
        new = expected['state']
        new['pending'] = [effect for effect in state['pending'] if effect['id'] != pending['id']]
        new['once_used'] = sorted(state['once_used'] + [usage])
        new['battle'][seat][key]['suspended'] = False
        if own_main:
            top_name = context.card(seat, 'EX13-023').name
            for physical in stack['cards'][:-1]:
                if _physical_number(physical) != 'EX1-013':
                    continue
                effect = 'EX1-013.unsuspend_memory'
                child_usage = [state['turn'], seat, physical, effect]
                if child_usage in state['once_used']:
                    continue
                new['effect_sequence'] += 1
                new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                    'seat': seat, 'source': physical, 'effect_id': effect,
                    'field': 'inherited_text', 'instance': stack['instance_id'],
                    'depth': pending['depth'] + 1,
                    'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': key,
                        'name_at_trigger': top_name, 'phase': state['phase'],
                        'suspended_before': True, 'suspended_after': False},
                    'usage': child_usage})
            for source_key, observer in state['battle'][seat].items():
                if source_key == key:
                    continue
                physical = _physical_number(observer['cards'][-1])
                if physical == 'EX13-069':
                    effect, child_usage = 'EX13-069.unsuspend_draw', []
                elif physical == 'BT11-112':
                    effect = 'BT11-112.unsuspend_memory'
                    child_usage = [state['turn'], seat, source_key,
                        observer['instance_id'], effect]
                    if child_usage in state['once_used']:
                        continue
                else:
                    continue
                new['effect_sequence'] += 1
                new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                    'seat': seat, 'source': source_key, 'effect_id': effect,
                    'field': 'main_text', 'instance': observer['instance_id'],
                    'depth': pending['depth'] + 1,
                    'trigger': {'kind': 'DIGIMON_UNSUSPENDED', 'entity': key,
                        'name_at_trigger': top_name, 'suspended_before': True,
                        'suspended_after': False}, 'usage': child_usage})
        return expected, {'target': key, 'suspended_before': True,
            'suspended_after': False, 'changed': True, 'prohibition': None,
            'once_per_turn_consumed': True}
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text' or stack is None
            or stack['instance_id'] != pending['instance'] or stack['cards'][-1] != key
            or _physical_number(key) != 'EX13-023'
            or _EX13_023_ORIENTATION not in context.card(seat, 'EX13-023')
                .effect_text('main_text').splitlines()
            or pending['trigger'].get('kind') != 'When Digivolving'
            or pending['trigger'].get('card') != key
            or pending['usage'] != usage or usage in state['once_used']):
        raise RuntimeHalt('RULE_ULFORCE_ORIENTATION_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if choice != key:
        target = state['battle'][seat].get(choice) if isinstance(choice, str) else None
        if (target is None or target['suspended'] or target['statuses']
                or context.card(seat, _physical_number(target['cards'][-1])).kind != 'Digimon'):
            raise RuntimeHalt('RULE_ULFORCE_ORIENTATION_CHOICE_UNREVIEWED')
        target_top = target['cards'][-1]
        target_card = context.card(seat, _physical_number(target_top))
        inherited = [physical for physical in target['cards'][:-1]
            if re.search(r'\bWhen\b[^,.]*\b(?:suspends|becomes suspended)\b',
                context.card(seat, _physical_number(physical)).effect_text('inherited_text'), re.I)]
        inherited_number = _physical_number(inherited[0]) if len(inherited) == 1 else None
        inherited_text = (_BT22_023_INHERIT if inherited_number == 'BT22-023'
            else _EX13_022_INHERIT if inherited_number == 'EX13-022' else None)
        if (inherited_text is None
                or context.card(seat, inherited_number).effect_text('inherited_text') != inherited_text
                or 'Veedramon' not in target_card.name):
            raise RuntimeHalt('RULE_ULFORCE_TARGET_SUSPENSION_UNREVIEWED')
        rina = []
        for other_key, observer in state['battle'][seat].items():
            if other_key == choice:
                continue
            physical = observer['cards'][-1]
            text = context.card(seat, _physical_number(physical)).effect_text('main_text')
            if 'becomes suspended' not in text:
                continue
            if (_physical_number(physical) != 'BT11-112'
                    or _BT11_112_SUSPEND not in text.splitlines()):
                raise RuntimeHalt('RULE_ULFORCE_SUSPENSION_OBSERVER_UNREVIEWED: ' + physical)
            rina.append((physical, observer['instance_id']))
        expected = copy.deepcopy(before)
        new = expected['state']
        new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
        new['once_used'] = sorted(state['once_used'] + [usage])
        new['battle'][seat][choice]['suspended'] = True
        effect = inherited_number + '.inherited_unsuspend'
        child_usage = [state['turn'], seat, inherited[0], effect]
        if child_usage not in state['once_used']:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': inherited[0], 'effect_id': effect,
                'field': 'inherited_text', 'instance': target['instance_id'],
                'depth': pending['depth'] + 1,
                'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': target_top,
                    'name_at_trigger': target_card.name, 'phase': state['phase'],
                    'suspended_before': False, 'suspended_after': True},
                'usage': child_usage})
        for physical, instance in rina:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': physical,
                'effect_id': 'BT11-112.suspend_reactivation',
                'field': 'main_text', 'instance': instance,
                'depth': pending['depth'] + 1,
                'trigger': {'kind': 'DIGIMON_SUSPENDED',
                    'observed_instance': target['instance_id'],
                    'observed_source': target_top,
                    'name_at_trigger': target_card.name,
                    'suspended_before': False, 'suspended_after': True},
                'usage': []})
        return expected, {'target': choice, 'suspended_before': False,
            'suspended_after': True, 'changed': True, 'prohibition': None,
            'once_per_turn_consumed': True}
    if stack['suspended'] or stack['statuses']:
        raise RuntimeHalt('RULE_ULFORCE_ORIENTATION_STATUS_UNREVIEWED')
    if 'Veedramon' not in context.card(seat, 'EX13-023').name:
        raise RuntimeHalt('RULE_ULFORCE_ORIENTATION_NAME_CHANGED')
    inherited = [physical for physical in stack['cards'][:-1]
        if 'suspend' in context.card(seat, _physical_number(physical))
            .effect_text('inherited_text').lower().replace('unsuspend', '')]
    if (len(inherited) != 1 or _physical_number(inherited[0]) != 'BT22-023'
            or context.card(seat, 'BT22-023').effect_text('inherited_text') != _BT22_023_INHERIT):
        raise RuntimeHalt('RULE_ULFORCE_SUSPEND_REACTION_UNREVIEWED')
    has_tamer = any(context.card(seat, _physical_number(item['cards'][-1])).kind == 'Tamer'
        and 'Blue' in context.card(seat, _physical_number(item['cards'][-1])).to_dict()['colors']
        for item in state['battle'][seat].values())
    if not has_tamer:
        raise RuntimeHalt('RULE_ULFORCE_NO_TAMER_REACTION_UNREVIEWED')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [item for item in state['pending'] if item['id'] != pending['id']]
    new['once_used'] = sorted(state['once_used'] + [usage])
    new['battle'][seat][key]['suspended'] = True
    effect = 'BT22-023.inherited_unsuspend'
    child_usage = [state['turn'], seat, inherited[0], effect]
    if child_usage not in state['once_used']:
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': inherited[0], 'effect_id': effect,
            'field': 'inherited_text', 'instance': stack['instance_id'],
            'depth': pending['depth'] + 1,
            'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': key,
                'name_at_trigger': context.card(seat, 'EX13-023').name,
                'phase': state['phase'], 'suspended_before': False,
                'suspended_after': True}, 'usage': child_usage})
    return expected, {'target': key, 'suspended_before': False,
        'suspended_after': True, 'changed': True, 'prohibition': None,
        'once_per_turn_consumed': True}


def _resolve_aero_return(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    opponent = 'B' if seat == 'A' else 'A'
    source_stack = state['battle'][seat].get(key)
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or len(state['pending']) != 1 or pending['field'] != 'main_text'
            or pending['usage'] != [] or source_stack is None
            or source_stack['instance_id'] != pending['instance']
            or source_stack['cards'][-1] != key or _physical_number(key) != 'BT22-023'
            or _BT22_023_RETURN not in context.card(seat, 'BT22-023')
                .effect_text('main_text').splitlines()
            or pending['trigger'].get('kind') != 'When Digivolving'
            or pending['trigger'].get('card') != key):
        raise RuntimeHalt('RULE_AERO_RETURN_PENDING_MISMATCH')
    eligible = sorted(target for target, stack in state['battle'][opponent].items()
        if context.card(opponent, _physical_number(stack['cards'][-1])).kind == 'Digimon'
        and isinstance(context.card(opponent, _physical_number(stack['cards'][-1])).to_dict()['level'], int)
        and context.card(opponent, _physical_number(stack['cards'][-1])).to_dict()['level'] <= 4)
    choice = command['args'].get('choice')
    if choice not in (eligible if eligible else [None]):
        raise RuntimeHalt('RULE_AERO_RETURN_TARGET_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    if choice is None:
        if new['memory'] < 0:
            new['phase'] = 'END_OF_TURN'
        return expected, {'target': None, 'processing': 'NO_ELIGIBLE_TARGET',
            'full_match_credit': 0}
    target = state['battle'][opponent][choice]
    if len(target['cards']) != 1 or target['statuses']:
        raise RuntimeHalt('RULE_AERO_RETURN_STACK_INTERACTION_UNREVIEWED')
    for owner in ('A', 'B'):
        for observer in state['battle'][owner].values():
            for index, physical in enumerate(observer['cards']):
                field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                if re.search(r'\b(?:would leave|when .* leaves|can\'t be returned|cannot be returned)\b', text, re.I):
                    raise RuntimeHalt('RULE_AERO_RETURN_DEPENDENCY_UNREVIEWED: ' + physical)
    new['battle'][opponent].pop(choice)
    new['zones'][opponent]['deck'].insert(0, choice)
    if new['memory'] < 0:
        new['phase'] = 'END_OF_TURN'
    return expected, {'target': choice, 'returned': choice,
        'trashed_sources': [], 'processing': 'RETURNED_TO_DECK_BOTTOM',
        'full_match_credit': 0}


def _resolve_start_main_memory(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    stack = state['battle'][seat].get(key)
    if (seat != state['active'] or seat != pending['seat']
            or pending['id'] != command['args'].get('pending_id')
            or command['args'].get('choice') is not None
            or len(state['pending']) != 1 or pending['field'] != 'main_text'
            or state['phase'] != 'MAIN' or stack is None
            or stack['instance_id'] != pending['instance']
            or _physical_number(key) != 'EX13-069'
            or _EX13_069_START_MAIN not in context.card(seat, 'EX13-069')
                .effect_text('main_text').splitlines()
            or pending['trigger'] != {'kind': 'Start of Your Main Phase', 'phase': 'MAIN'}
            or pending['usage'] != []):
        raise RuntimeHalt('RULE_START_MAIN_PENDING_MISMATCH')
    condition = any(context.card(seat, _physical_number(item['cards'][-1])).kind == 'Digimon'
        and any(name in context.card(seat, _physical_number(item['cards'][-1])).name
                for name in ('Veemon', 'Veedramon'))
        for item in state['battle'][seat].values())
    if not condition:
        raise RuntimeHalt('RULE_START_MAIN_FALSE_CONDITION_UNREVIEWED')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new['memory'] = min(10, state['memory'] + 1)
    return expected, {'memory_before': state['memory'],
        'memory_after': new['memory'], 'condition_met': True}


def _resolve_rina_suspension(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    tamer = state['battle'][seat].get(key)
    trigger = pending['trigger']
    observed = state['battle'][seat].get(trigger.get('observed_source'))
    attack = state['attack']
    reaction_window = (attack is None and seat == state['active']
        and state['phase'] == 'MAIN' and pending['depth'] > 0) or (attack is not None and (
        (seat == state['active'] and attack['window'] == 'COUNTER'
         and attack['attacker_instance'] == trigger.get('observed_instance'))
        or (seat == attack['defender'] and attack['window'] == 'CONFIRM'
            and attack['block_used'] and attack['target_instance']
            == trigger.get('observed_instance'))))
    if (seat != pending['seat'] or not reaction_window
            or pending['id'] != command['args'].get('pending_id')
            or pending['field'] != 'main_text'
            or pending['usage'] != [] or tamer is None
            or tamer['instance_id'] != pending['instance']
            or context.card(seat, _physical_number(key)).number != 'BT11-112'
            or _BT11_112_SUSPEND not in context.card(seat, _physical_number(key))
                .effect_text('main_text').splitlines()
            or observed is None or observed['instance_id'] != trigger.get('observed_instance')
            or not observed['suspended']
            or trigger != {'kind': 'DIGIMON_SUSPENDED',
                'observed_instance': observed['instance_id'],
                'observed_source': observed['cards'][-1],
                'name_at_trigger': context.card(seat, _physical_number(observed['cards'][-1])).name,
                'suspended_before': False, 'suspended_after': True}):
        raise RuntimeHalt('RULE_RINA_SUSPENSION_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = [effect for effect in state['pending'] if effect['id'] != pending['id']]
    if choice is None:
        return expected, {'suspension_paid': False, 'activated_effect': None,
            'processing': 'RINA_REACTIVATION_DECLINED', 'full_match_credit': 0}
    current_source = observed['cards'][-1]
    current_number = _physical_number(current_source)
    printed_choice = (
        (choice == 'EX13-023.orientation' and current_number == 'EX13-023'
         and _EX13_023_ORIENTATION in context.card(seat, current_number)
             .effect_text('main_text').splitlines())
        or (choice == 'BT12-029.when_digivolving_unsuspend'
            and current_number == 'BT12-029'
            and _BT12_029_UNSUSPEND in context.card(seat, current_number)
                .effect_text('main_text').splitlines()))
    if (not printed_choice or tamer['suspended'] or tamer['statuses']
            or current_source != trigger['observed_source']):
        raise RuntimeHalt('RULE_RINA_PAID_CHOICE_UNREVIEWED')
    effect_usage = ([state['turn'], seat, current_source, choice]
                    if choice == 'EX13-023.orientation' else [])
    if effect_usage and effect_usage in state['once_used']:
        raise RuntimeHalt('RULE_RINA_EFFECT_ALREADY_USED')
    for owner in ('A', 'B'):
        for observer in state['battle'][owner].values():
            for index, physical in enumerate(observer['cards']):
                field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                if re.search(r'when[^,.]*tamer[^,.]*suspend', text, re.I):
                    raise RuntimeHalt('RULE_TAMER_SUSPENSION_OBSERVER_UNREVIEWED: ' + physical)
    new['battle'][seat][key]['suspended'] = True
    new['effect_sequence'] += 1
    next_id = 'effect-' + str(new['effect_sequence'])
    new['pending'].append({'id': next_id, 'seat': seat,
        'source': observed['cards'][-1], 'effect_id': choice,
        'field': 'main_text', 'instance': observed['instance_id'],
        'depth': pending['depth'] + 1,
        'trigger': {'kind': 'RINA_REACTIVATED_WHEN_DIGIVOLVING',
            'parent_effect': 'BT11-112.suspend_reactivation',
            'parent_pending_id': pending['id'], 'paid_source': key,
            'paid_instance': tamer['instance_id'], 'suspension_paid': True,
            'observed_instance': observed['instance_id'],
            'observed_source': trigger['observed_source'],
            'current_source': observed['cards'][-1]},
        'usage': effect_usage})
    return expected, {'suspension_paid': True, 'activated_effect': choice,
        'activated_source': observed['cards'][-1], 'activated_pending_id': next_id,
        'processing': 'RINA_WHEN_DIGIVOLVING_REACTIVATED', 'steps': [
            {'operation': 'SUSPEND_TAMER_AS_COST', 'card': key, 'changed': True},
            {'operation': 'ACTIVATE_WHEN_DIGIVOLVING_EFFECT',
             'source': observed['cards'][-1], 'effect': choice,
             'pending_id': next_id}], 'full_match_credit': 0}


def _resolve_training_security(context, before, command, source, pending):
    state = before['state']
    seat, key = command['seat'], pending['source']
    attack = state['attack']
    current = state['resolving_option']
    card = context.card(seat, _physical_number(key))
    printed = (_LM_056_SECURITY if card.number == 'LM-056' else
        _LM_057_SECURITY if card.number == 'LM-057' else None)
    if (seat != pending['seat'] or pending['id'] != command['args'].get('pending_id')
            or len(state['pending']) != 1 or pending['usage'] != []
            or printed is None or card.kind != 'Option'
            or pending['effect_id'] != card.number + '.main_search'
            or card.effect_text('security_text') != printed
            or attack is None or attack['window'] != 'END' or attack['defender'] != seat
            or attack['checked'] != key or current is None or current['seat'] != seat
            or current['stack']['cards'] != [key]
            or current['stack']['instance_id'] != pending['instance']
            or pending['trigger'] != {'kind': 'Security Check', 'card': key}):
        raise RuntimeHalt('RULE_SECURITY_SEARCH_PENDING_MISMATCH')
    choice = command['args'].get('choice')
    if not isinstance(choice, dict) or set(choice) != {'selected', 'bottom_order'}:
        raise RuntimeHalt('RULE_SECURITY_SEARCH_SELECTION_INVALID')
    selected, bottom = choice['selected'], choice['bottom_order']
    if (not isinstance(selected, list) or not isinstance(bottom, list)
            or any(not isinstance(item, str) for item in selected + bottom)):
        raise RuntimeHalt('RULE_SECURITY_SEARCH_SELECTION_INVALID')
    deck = state['zones'][seat]['deck']
    revealed = list(reversed(deck[-2:]))
    allowed_colors = {'Purple', 'Blue'} if card.number == 'LM-056' else {'Red', 'Blue'}
    eligible = [item for item in revealed if
        allowed_colors.intersection(context.card(seat, _physical_number(item)).to_dict()['colors'])]
    if (len(selected) != (1 if eligible else 0)
            or (selected and selected[0] not in eligible)
            or len(bottom) != len(revealed) - len(selected)
            or set(bottom) != set(revealed) - set(selected)
            or len(set(bottom)) != len(bottom)):
        raise RuntimeHalt('RULE_SECURITY_SEARCH_SELECTION_INVALID')
    expected = copy.deepcopy(before)
    new = expected['state']
    new['pending'] = []
    new_deck = new['zones'][seat]['deck']
    if revealed:
        del new_deck[-len(revealed):]
    new['zones'][seat]['hand'].extend(selected)
    new_deck[:0] = bottom
    placed = new['resolving_option']['stack']
    placed['played_turn'] = state['turn']
    new['battle'][seat][key] = placed
    new['resolving_option'] = None
    return expected, {'revealed': revealed, 'selected': selected,
        'bottom_order': bottom, 'placed_option': key,
        'bottom_order_convention': 'first element is bottommost',
        'status': 'EXPERIMENTAL', 'full_match_credit': 0}


def _battle_evolution(context, before, command, source):
    state = _ordinary_window(before, command)
    seat, args = command['seat'], command['args']
    if state['phase'] != 'MAIN' or args.get('cost_reduction', 0) != 0:
        raise RuntimeHalt('RULE_BATTLE_EVOLUTION_WINDOW_UNREVIEWED')
    source_key, target = args.get('source_key'), args.get('hand_key')
    stack = state['battle'][seat].get(source_key)
    if stack is None or target not in state['zones'][seat]['hand']:
        raise RuntimeHalt('RULE_BATTLE_EVOLUTION_SOURCE_MISSING')
    _reviewed_attack_statuses(context, state, seat, source_key, stack)
    base = stack['cards'][-1]
    base_def = context.card(seat, _physical_number(base)).to_dict()
    definition = context.card(seat, _physical_number(target))
    card_def = definition.to_dict()
    if base_def['type'] != 'Digimon' or card_def['type'] != 'Digimon':
        raise RuntimeHalt('RULE_BATTLE_EVOLUTION_TYPE_INVALID')
    routes = []
    for condition in card_def['normal_digivolution'].values():
        cost=_normal_cost(condition,base_def)
        if cost is not None:
            routes.append({'cost': cost, 'basis': 'PRINTED_NORMAL',
                'printed_condition': condition, 'definition_sha256': definition.definition_sha256,
                'status': 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'})
    for condition in card_def.get('special_conditions', {}).get('[Special Digivolution Condition]', '').splitlines():
        cost = _special_cost(condition, base_def)
        if cost is not None:
            routes.append({'cost': cost, 'basis': 'PRINTED_SPECIAL',
                'printed_condition': condition, 'definition_sha256': definition.definition_sha256,
                'status': 'PRINTED_CANDIDATE_NOT_FULL_ACTION_LEGALITY'})
    routes.sort(key=lambda route: (route['cost'], route['basis'], route['printed_condition']))
    index = args.get('route_index')
    if type(index) is not int or not 0 <= index < len(routes):
        raise RuntimeHalt('RULE_PRINTED_ROUTE_MISSING')
    route = routes[index]
    for field in ('cost', 'basis', 'printed_condition', 'definition_sha256', 'status'):
        if field in args and args[field] != route[field]:
            raise RuntimeHalt('RULE_PRINTED_ROUTE_MISMATCH: ' + field)
    if route['cost'] > state['memory'] + 10:
        raise RuntimeHalt('RULE_EVOLUTION_COST_UNPAYABLE')
    for owner in ('A', 'B'):
        for observer_key, observer in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, observer_key, observer)
            for physical in observer['cards']:
                text = context.card(owner, _physical_number(physical)).effect_text('main_text')
                for line in text.splitlines():
                    body = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                    if body.startswith('When ') and re.search(r'\bdigivolv(?:e|es|ed|ing)\b|\bdraw(?:s|n)?\b', body, re.I):
                        raise RuntimeHalt('RULE_BATTLE_EVOLUTION_OBSERVER_UNREVIEWED: ' + physical)
    text = card_def['main_text']
    lines = [line for line in text.splitlines() if '[When Digivolving]' in line]
    if definition.number == 'EX13-022' and lines == [_EX13_022_PLAY]:
        effects = ['EX13-022.play_tamer']
    elif definition.number == 'BT22-023' and lines == [_BT22_023_RETURN]:
        effects = ['BT22-023.when_digivolving_return']
    elif definition.number == 'EX13-023' and lines == [_EX13_023_ORIENTATION,
                                                       _EX13_023_RETURN]:
        effects = ['EX13-023.orientation', 'EX13-023.return_fewest']
    elif definition.number == 'BT12-029' and lines == [_BT12_029_UNSUSPEND]:
        effects = ['BT12-029.when_digivolving_unsuspend']
    elif definition.number == 'BT19-051' and text == _BT19_051_MAIN:
        effects = ['BT19-051.when_digivolving_grant']
    elif lines:
        raise RuntimeHalt('RULE_BATTLE_EVOLUTION_EFFECT_UNREVIEWED: ' + target)
    else:
        effects = []
    expected = copy.deepcopy(before)
    new = expected['state']
    new['memory'] -= route['cost']
    new['zones'][seat]['hand'].remove(target)
    evolved = new['battle'][seat].pop(source_key)
    evolved['cards'].append(target)
    new['battle'][seat][target] = evolved
    deck = new['zones'][seat]['deck']
    drawn = deck.pop() if deck else None
    if drawn is not None:
        new['zones'][seat]['hand'].append(drawn)
    for effect in effects:
        new['effect_sequence'] += 1
        usage = ([state['turn'], seat, target, evolved['instance_id'], effect]
                 if effect == 'EX13-022.play_tamer' else
                 [state['turn'], seat, target, effect]
                 if effect == 'EX13-023.orientation' else [])
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': target, 'effect_id': effect, 'field': 'main_text',
            'instance': evolved['instance_id'], 'depth': 0,
            'trigger': {'kind': 'When Digivolving', 'card': target, 'previous_top': source_key},
            'usage': usage})
    official = []
    for physical in (base, target):
        card_source = context.card(seat, _physical_number(physical)).to_dict()['official_source']
        official.append({'url': card_source['url'], 'sha256': card_source['sha256'],
            'locator': '#' + _physical_number(physical)
                + ' printed identity, evolution conditions and active effect text'})
    return expected, {'source_key': source_key, 'hand_key': target, 'route_index': index,
        'route': route, 'cost': route['cost'], 'cost_reduction': 0,
        'memory_after': new['memory'], 'drew': drawn is not None, 'drawn_card': drawn,
        'rules_source': _source_at(source, _BATTLE_EVOLUTION_LOCATOR),
        'card_sources': official, 'scope_context_id': context.matchup_id,
        'triggered_effects': effects, 'steps': [
            {'operation': 'DECLARE_DIGIVOLUTION', 'source': source_key,
             'target': target, 'route_index': index, 'route': route},
            {'operation': 'PAY_DIGIVOLUTION_COST', 'cost': route['cost'],
             'memory_before': state['memory'], 'memory_after': new['memory']},
            {'operation': 'STACK_DIGIMON', 'previous_top': source_key,
             'new_top': target, 'instance': evolved['instance_id']},
            {'operation': 'EVOLUTION_DRAW', 'card': drawn},
            {'operation': 'TRIGGER_WHEN_DIGIVOLVING', 'effects': effects}],
        'full_match_credit': 0}


def _reviewed_attack_statuses(context, state, owner, key, stack):
    statuses = stack['statuses']
    if not statuses:
        return
    grants = statuses.get('effect_grants')
    if set(statuses) != {'effect_grants'} or not isinstance(grants, list) or not grants:
        raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)
    for grant in grants:
        source_key = grant.get('source') if isinstance(grant, dict) else None
        target_key = grant.get('target') if isinstance(grant, dict) else None
        controller = grant.get('controller') if isinstance(grant, dict) else None
        if controller not in ('A', 'B') or target_key not in stack['cards']:
            raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)
        source_stack = next((item for item in state['battle'][controller].values()
            if source_key in item['cards']), None)
        card = context.card(controller, _physical_number(source_key))
        created = grant.get('created_turn')
        source_instance = (source_stack['instance_id'] if source_stack is not None
            else grant.get('source_instance'))
        if card.number == 'BT11-112' and owner == controller:
            expected_effect = {'keywords': ['Blocker', 'Evade']}
            source_kind = 'Tamer'
            text_ok = _BT11_112_ON_PLAY in card.effect_text('main_text').splitlines()
        elif card.number == 'EX13-022' and owner != controller:
            expected_effect = {'restrictions': ['cannot_suspend']}
            source_kind = 'Digimon'
            text_ok = _EX13_022_OBSERVER in card.effect_text('main_text').splitlines()
        elif card.number=='BT21-074' and owner==controller:
            expected_effect={'protections':['opponent_return_hand_deck',
                                            'opponent_de_digivolve']}
            source_kind='Digimon'
            text_ok=card.effect_text('main_text')==_BT21_074_ON_PLAY
        elif card.number=='BT19-051' and owner==controller:
            allowed=({'protections':['opponent_return_hand_deck']},{'dp_bonus':3000})
            if grant.get('effect') not in allowed:
                raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)
            expected_effect=grant['effect']
            source_kind='Digimon'
            text_ok=card.effect_text('main_text')==_BT19_051_MAIN
        else:
            raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)
        if (not isinstance(created, int) or not isinstance(source_instance, str)
                or not re.fullmatch(r'entity-[1-9][0-9]*', source_instance)
                or created > state['turn'] or state['turn'] > created + 1
                or not text_ok
                or grant != {'controller': controller, 'source': source_key,
                    'source_instance': source_instance, 'source_field': 'main_text',
                    'source_kind': source_kind, 'source_definition_sha256': card.definition_sha256,
                    'source_text_sha256': hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
                    'target': target_key, 'target_owner': owner, 'target_instance': stack['instance_id'],
                    'effect': expected_effect, 'created_turn': created,
                    'expires': {'turn': created + 1,
                        'controller': 'B' if controller == 'A' else 'A', 'boundary': 'turn_end'}}):
            raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)


def _declare_attack(context, before, command, source):
    state = _ordinary_window(before, command)
    seat, args = command['seat'], command['args']
    if state['phase'] != 'MAIN' or args.get('target') != 'PLAYER':
        raise RuntimeHalt('RULE_ATTACK_TARGET_UNREVIEWED')
    key = args.get('attacker')
    stack = state['battle'][seat].get(key)
    if stack is None or stack['suspended']:
        raise RuntimeHalt('RULE_ATTACKER_NOT_READY')
    top = stack['cards'][-1]
    if (context.card(seat, _physical_number(top)).kind != 'Digimon'
            or stack['played_turn'] == state['turn']
            or stack['ready_since_turn'] is None
            or stack['ready_since_turn'] > state['turn']):
        raise RuntimeHalt('RULE_ATTACK_HISTORY_UNREVIEWED')
    _reviewed_attack_statuses(context, state, seat, key, stack)
    if stack['statuses'].get('cannot_suspend'):
        raise RuntimeHalt('RULE_ATTACK_STATUS_UNREVIEWED: ' + key)
    suspension_observers = []
    inherited_reactions = []
    for owner in ('A', 'B'):
        for other_key, other_stack in state['battle'][owner].items():
            _reviewed_attack_statuses(context, state, owner, other_key, other_stack)
            for index, physical in enumerate(other_stack['cards']):
                field = 'main_text' if index == len(other_stack['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                known_suspension = (_physical_number(physical) == 'BT11-112'
                    and field == 'main_text' and _BT11_112_SUSPEND in text.splitlines())
                inherited_number = _physical_number(physical)
                known_inherited = (owner == seat and other_key == key
                    and field == 'inherited_text'
                    and 'Veedramon' in context.card(seat, _physical_number(top)).name
                    and (inherited_number == 'EX13-022' and text == _EX13_022_INHERIT
                        or inherited_number == 'BT22-023' and text == _BT22_023_INHERIT))
                for line in text.splitlines():
                    trigger = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                    if not re.search(r'\bwhen\b.*\bsuspend\w*\b', trigger, re.I):
                        continue
                    if 'unsuspend' in trigger.lower():
                        continue
                    if ('this Digimon' in trigger and other_key != key
                            or owner != seat and 'your Digimon' in trigger
                            and "opponent's Digimon" not in trigger):
                        continue
                    if not (known_suspension or known_inherited):
                        raise RuntimeHalt('RULE_ATTACK_ORIENTATION_EFFECT_UNREVIEWED: ' + physical)
                if known_inherited:
                    if (inherited_number == 'BT22-023' and not any(
                            context.card(seat, _physical_number(item['cards'][-1])).kind == 'Tamer'
                            and 'Blue' in context.card(seat,
                                _physical_number(item['cards'][-1])).to_dict()['colors']
                            for item in state['battle'][seat].values())):
                        continue
                    effect = inherited_number + '.inherited_unsuspend'
                    usage = [state['turn'], seat, physical, effect]
                    if usage not in state['once_used']:
                        inherited_reactions.append((physical, other_stack['instance_id'], usage,
                            effect))
                if known_suspension and owner == seat and 'Veedramon' in context.card(seat, _physical_number(top)).name:
                    suspension_observers.append((physical, other_stack['instance_id']))
                if (other_key != key and owner == seat
                        and 'when any of your digimon attacks' in text.lower()):
                    raise RuntimeHalt('RULE_ATTACK_OBSERVER_UNREVIEWED: ' + physical)
                if other_key == key and physical != top and '[When Attacking]' in text:
                    raise RuntimeHalt('RULE_ATTACK_INHERITED_EFFECT_UNREVIEWED: ' + physical)
                if other_key==key and physical!=top and '＜' in text:
                    if not (_physical_number(physical)=='BT25-078'
                            and field=='inherited_text' and text==_BT25_078_RETALIATION):
                        raise RuntimeHalt('RULE_ATTACK_INHERITED_KEYWORD_UNREVIEWED: '+physical)
    top_text = context.card(seat, _physical_number(top)).effect_text('main_text')
    if _EX13_019_ATTACK in top_text.splitlines() and _physical_number(top) == 'EX13-019':
        effect_id = 'EX13-019.attack_play_tamer'
    elif _EX13_023_ORIENTATION in top_text.splitlines() and _physical_number(top) == 'EX13-023':
        effect_id = 'EX13-023.orientation'
    elif '[When Attacking]' in top_text:
        raise RuntimeHalt('RULE_ATTACK_EFFECT_UNREVIEWED: ' + top)
    else:
        effect_id = None
    expected = copy.deepcopy(before)
    new = expected['state']
    new['battle'][seat][key]['suspended'] = True
    other = 'B' if seat == 'A' else 'A'
    new['attack'] = {'attacker': key, 'attacker_instance': stack['instance_id'],
        'target': 'PLAYER', 'target_instance': '', 'controller': seat,
        'defender': other, 'window': 'COUNTER', 'counter_used': False,
        'block_used': False, 'checked': None}
    result = {'attacker': key, 'target': 'PLAYER', 'window': 'COUNTER', 'full_match_credit': 0}
    triggered = []
    for physical, instance, usage, effect in inherited_reactions:
        new['effect_sequence'] += 1
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': physical, 'effect_id': effect,
            'field': 'inherited_text', 'instance': instance, 'depth': 0,
            'trigger': {'kind': 'ORIENTATION_CHANGED', 'entity': top,
                'suspended_before': False, 'suspended_after': True,
                'name_at_trigger': context.card(seat, _physical_number(top)).name,
                'phase': state['phase']}, 'usage': usage})
        triggered.append(effect)
    for observer, instance in suspension_observers:
        new['effect_sequence'] += 1
        effect = 'BT11-112.suspend_reactivation'
        new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
            'seat': seat, 'source': observer, 'effect_id': effect, 'field': 'main_text',
            'instance': instance, 'depth': 0,
            'trigger': {'kind': 'DIGIMON_SUSPENDED', 'observed_instance': stack['instance_id'],
                'observed_source': top,
                'name_at_trigger': context.card(seat, _physical_number(top)).name,
                'suspended_before': False, 'suspended_after': True}, 'usage': []})
        triggered.append(effect)
    if effect_id is not None:
        usage = ([state['turn'], seat, top, effect_id]
            if effect_id == 'EX13-023.orientation' else
            [state['turn'], seat, top, stack['instance_id'], effect_id])
        if usage not in state['once_used']:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': top, 'effect_id': effect_id,
                'field': 'main_text', 'instance': stack['instance_id'], 'depth': 0,
                'trigger': {'kind': 'When Attacking', 'attacker': top, 'target': 'PLAYER'},
                'usage': usage})
            triggered.append(effect_id)
    if triggered:
        result['triggered_effects'] = triggered
    return expected, result


def _attack_decline(context, before, command, source):
    state = before['state']
    attack = state['attack']
    kind = command['command']
    required = 'COUNTER' if kind == 'COUNTER_CHOICE' else 'BLOCK'
    if (state['terminal'] or state['phase'] != 'MAIN' or state['pending']
            or attack is None or attack['window'] != required
            or command['seat'] != attack['defender'] or state['active'] != attack['controller']):
        raise RuntimeHalt('RULE_ATTACK_CHOICE_WINDOW_INVALID: ' + kind)
    blocker = command['args'].get('card')
    if blocker is not None:
        if kind != 'BLOCK_CHOICE' or not isinstance(blocker, str):
            raise RuntimeHalt('RULE_ATTACK_CHOICE_CARD_UNREVIEWED: ' + kind)
        seat = command['seat']
        stack = state['battle'][seat].get(blocker)
        if stack is None or stack['suspended'] or stack['statuses'].get('cannot_suspend'):
            raise RuntimeHalt('RULE_BLOCKER_NOT_READY')
        _reviewed_attack_statuses(context, state, seat, blocker, stack)
        top = stack['cards'][-1]
        definition = context.card(seat, _physical_number(top))
        if definition.kind != 'Digimon':
            raise RuntimeHalt('RULE_BLOCKER_NOT_DIGIMON')
        grants = stack['statuses'].get('effect_grants', [])
        has_grant = any('Blocker' in grant['effect'].get('keywords', [])
            and state['turn'] <= grant['expires']['turn'] for grant in grants)
        printed = ('＜Blocker＞ ＜Evade＞' in definition.effect_text('main_text').splitlines()
            and definition.number == 'EX13-023')
        if not (has_grant or printed):
            raise RuntimeHalt('RULE_BLOCKER_KEYWORD_MISSING')
        reactions = []
        for index, physical in enumerate(stack['cards']):
            field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
            text = context.card(seat, _physical_number(physical)).effect_text(field)
            for line in text.splitlines():
                trigger = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', line).split(',', 1)[0]
                if not re.search(r'\bwhen\b.*\bsuspend\w*\b', trigger, re.I):
                    continue
                if 'unsuspend' in trigger.lower():
                    continue
                if (field == 'inherited_text' and _physical_number(physical) == 'BT22-023'
                        and text == _BT22_023_INHERIT and 'Veedramon' in definition.name):
                    effect = 'BT22-023.inherited_unsuspend'
                    usage = [state['turn'], seat, physical, effect]
                    if usage not in state['once_used']:
                        reactions.append((physical, field, stack['instance_id'], effect,
                            usage, {'kind': 'ORIENTATION_CHANGED', 'entity': top,
                                'suspended_before': False, 'suspended_after': True,
                                'name_at_trigger': definition.name, 'phase': state['phase']}))
                else:
                    raise RuntimeHalt('RULE_BLOCK_SUSPENSION_EFFECT_UNREVIEWED: ' + physical)
        for key, observer in state['battle'][seat].items():
            if key == blocker:
                continue
            for index, physical in enumerate(observer['cards']):
                field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                text = context.card(seat, _physical_number(physical)).effect_text(field)
                if (_physical_number(physical) == 'BT11-112' and field == 'main_text'
                        and _BT11_112_SUSPEND in text.splitlines()
                        and 'Veedramon' in definition.name):
                    reactions.append((physical, field, observer['instance_id'],
                        'BT11-112.suspend_reactivation', [],
                        {'kind': 'DIGIMON_SUSPENDED', 'observed_instance': stack['instance_id'],
                         'observed_source': top, 'name_at_trigger': definition.name,
                         'suspended_before': False, 'suspended_after': True}))
                elif 'when one of your digimon' in text.lower() and 'becomes suspended' in text.lower():
                    raise RuntimeHalt('RULE_BLOCK_OBSERVER_UNREVIEWED: ' + physical)
        expected = copy.deepcopy(before)
        new = expected['state']
        new['battle'][seat][blocker]['suspended'] = True
        new['attack'].update({'target': blocker, 'target_instance': stack['instance_id'],
                              'block_used': True, 'window': 'CONFIRM'})
        for physical, field, instance, effect, usage, trigger in reactions:
            new['effect_sequence'] += 1
            new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
                'seat': seat, 'source': physical, 'effect_id': effect,
                'field': field, 'instance': instance, 'depth': 0,
                'trigger': trigger, 'usage': usage})
        return expected, {'choice': 'BLOCK_WITH_DIGIMON', 'blocker': blocker,
            'window': 'CONFIRM', 'target': blocker, 'suspended': True}
    expected = copy.deepcopy(before)
    if kind == 'COUNTER_CHOICE':
        expected['state']['attack']['window'] = 'BLOCK'
        return expected, {'choice': 'EXPLICIT_COUNTER_DECLINE',
                          'window': 'BLOCK', 'strategy_status': 'UNTRAINED'}
    expected['state']['attack']['window'] = 'CONFIRM'
    return expected, {'choice': 'EXPLICIT_NO_BLOCK', 'window': 'CONFIRM'}


def _confirm_attack(context, before, command, source):
    state = before['state']
    attack = state['attack']
    seat = command['seat']
    if (state['terminal'] or state['phase'] != 'MAIN' or state['pending']
            or attack is None or attack['window'] != 'CONFIRM'
            or attack['controller'] != seat or state['active'] != seat
            or attack['checked'] is not None):
        raise RuntimeHalt('RULE_ATTACK_CONFIRM_WINDOW_INVALID')
    attacker = state['battle'][seat].get(attack['attacker'])
    if attacker is None or attacker['instance_id'] != attack['attacker_instance']:
        raise RuntimeHalt('RULE_ATTACKER_CHANGED_UNREVIEWED')
    defender = attack['defender']
    if attack['target'] != 'PLAYER':
        target_key = attack['target']
        target = state['battle'][defender].get(target_key)
        if (not attack['block_used'] or target is None
                or target['instance_id'] != attack['target_instance']):
            raise RuntimeHalt('RULE_BLOCKED_TARGET_CHANGED_UNREVIEWED')
        for owner, key, stack in ((seat, attack['attacker'], attacker),
                                  (defender, target_key, target)):
            _reviewed_attack_statuses(context, state, owner, key, stack)
            if context.card(owner, _physical_number(stack['cards'][-1])).kind != 'Digimon':
                raise RuntimeHalt('RULE_BATTLE_PARTICIPANT_NOT_DIGIMON')
        attacker_dp = context.card(seat, _physical_number(attacker['cards'][-1])).to_dict()['dp']
        defender_dp = context.card(defender, _physical_number(target['cards'][-1])).to_dict()['dp']
        if (type(attacker_dp) is not int or type(defender_dp) is not int
                or min(attacker_dp, defender_dp) <= 0):
            raise RuntimeHalt('RULE_BATTLE_DP_UNREVIEWED')
        losers = []
        if attacker_dp <= defender_dp:
            losers.append('ATTACKER')
        if defender_dp <= attacker_dp:
            losers.append('DEFENDER')
        for label, owner, key, stack in (
                ('ATTACKER', seat, attack['attacker'], attacker),
                ('DEFENDER', defender, target_key, target)):
            if label not in losers:
                continue
            for index, physical in enumerate(stack['cards']):
                field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                if ('＜Evade＞' in text or '[On Deletion]' in text
                        or 'would be deleted' in text.lower()):
                    raise RuntimeHalt('RULE_BATTLE_PREVENTION_OR_DELETION_UNREVIEWED: ' + physical)
            if not stack['suspended'] and any('Evade' in grant['effect'].get('keywords', [])
                    for grant in stack['statuses'].get('effect_grants', [])):
                raise RuntimeHalt('RULE_BATTLE_EVADE_CHOICE_UNREVIEWED: ' + key)
        for owner in ('A', 'B'):
            for observer in state['battle'][owner].values():
                for index, physical in enumerate(observer['cards']):
                    field = 'main_text' if index == len(observer['cards']) - 1 else 'inherited_text'
                    text = context.card(owner, _physical_number(physical)).effect_text(field)
                    if '[On Deletion]' in text or re.search(r'when[^,.]*\bdeleted\b', text, re.I):
                        raise RuntimeHalt('RULE_BATTLE_DELETION_OBSERVER_UNREVIEWED: ' + physical)
        if 'DEFENDER' in losers and 'ATTACKER' not in losers:
            for physical in attacker['cards']:
                card = context.card(seat, _physical_number(physical))
                if '＜Piercing＞' in card.effect_text('main_text') + card.effect_text('inherited_text'):
                    raise RuntimeHalt('RULE_BATTLE_PIERCING_UNREVIEWED: ' + physical)
        expected = copy.deepcopy(before)
        new = expected['state']
        for label, owner, key, stack in (
                ('ATTACKER', seat, attack['attacker'], attacker),
                ('DEFENDER', defender, target_key, target)):
            if label in losers:
                new['zones'][owner]['trash'].extend(stack['cards'])
                del new['battle'][owner][key]
        new['attack']['window'] = 'END'
        return expected, {'success': True, 'battle_losers': losers}
    security = state['zones'][defender]['security']
    if not security:
        raise RuntimeHalt('RULE_DIRECT_WIN_CHECK_UNREVIEWED')
    checked = security[-1]
    card = context.card(defender, _physical_number(checked))
    definition = card.to_dict()
    if card.number in ('LM-056', 'LM-057') and card.kind == 'Option':
        return _confirm_training_security(context, before, command, source, checked, card)
    if card.kind == 'Option' and card.effect_text('security_text') == _SECURITY_OPTION_PLACE_TEXT:
        return _confirm_security_option_place(context, before, command, source, checked, card)
    if card.kind == 'Digimon' and not card.effect_text('security_text'):
        return _confirm_plain_security_digimon(context, before, command, source,
            checked, card, attacker)
    if (card.number != 'EX13-069' or card.kind != 'Tamer'
            or card.effect_text('security_text') != _SECURITY_TAMER_TEXT
            or '[On Play]' in card.effect_text('main_text')):
        raise RuntimeHalt('RULE_SECURITY_CARD_UNREVIEWED: ' + checked)
    for stack in state['battle'][defender].values():
        for index, physical in enumerate(stack['cards']):
            field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
            text = context.card(defender, _physical_number(physical)).effect_text(field)
            if 'Tamer' in text and ('played' in text or 'play' in text):
                raise RuntimeHalt('RULE_SECURITY_TAMER_REACTION_UNREVIEWED: ' + physical)
    expected = copy.deepcopy(before)
    new = expected['state']
    new['zones'][defender]['security'].pop()
    new['entity_sequence'] += 1
    new['battle'][defender][checked] = {'cards': [checked], 'suspended': False,
        'statuses': {}, 'instance_id': 'entity-' + str(new['entity_sequence']),
        'played_turn': new['turn'], 'ready_since_turn': new['turn'] + 1}
    new['attack']['checked'] = checked
    new['attack']['window'] = 'END'
    card_source = definition['official_source']
    locator = _source_at(source, _SECURITY_TAMER_LOCATOR)['locator']
    play = {'played_card': checked, 'cost': 0, 'memory_after': state['memory'],
        'full_match_credit': 0, 'rules_source': _source_at(source, _SECURITY_TAMER_LOCATOR),
        'card_source': {'url': card_source['url'], 'sha256': card_source['sha256'],
            'locator': '#' + card.number + ' printed type, play cost and main effects'},
        'scope_context_id': context.matchup_id, 'printed_trigger': 'On Play',
        'triggered_effects': [], 'play_method': 'EFFECT_WITHOUT_PAYING_COST',
        'assembly_materials': []}
    return expected, {'success': True, 'checked_card': checked,
        'security_effect': 'EX13-069.security_play', 'attacker_deleted': False,
        'security_card_deleted': False,
        'source': {'url': card_source['url'], 'sha256': card_source['sha256'],
            'locator': '#' + card.number + ' exact mandatory Security play; ' + locator},
        'play': play, 'steps': [
            {'operation': 'REVEAL_SECURITY_CARD', 'card': checked},
            {'operation': 'ACTIVATE_SECURITY_EFFECT_IMMEDIATELY',
             'effect_id': 'EX13-069.security_play', 'field': 'security_text',
             'source_area': None},
            {'operation': 'PLAY_CHECKED_TAMER', 'card': checked, 'cost': 0}],
        'full_match_credit': 0}


def _confirm_training_security(context, before, command, source, checked, card):
    state = before['state']
    defender = state['attack']['defender']
    printed = (_LM_056_SECURITY if card.number == 'LM-056' else
        _LM_057_SECURITY if card.number == 'LM-057' else None)
    if (printed is None or card.effect_text('security_text') != printed
            or state['resolving_option'] is not None or state['pending']
            or checked != state['zones'][defender]['security'][-1]):
        raise RuntimeHalt('RULE_SECURITY_OPTION_TEXT_UNREVIEWED: ' + checked)
    expected = copy.deepcopy(before)
    new = expected['state']
    new['zones'][defender]['security'].pop()
    new['entity_sequence'] += 1
    instance = 'entity-' + str(new['entity_sequence'])
    new['resolving_option'] = {'seat': defender, 'stack': {
        'cards': [checked], 'suspended': False, 'statuses': {},
        'instance_id': instance, 'played_turn': None, 'ready_since_turn': None}}
    new['attack']['checked'] = checked
    new['attack']['window'] = 'END'
    new['effect_sequence'] += 1
    effect = card.number + '.main_search'
    new['pending'].append({'id': 'effect-' + str(new['effect_sequence']),
        'seat': defender, 'source': checked, 'effect_id': effect,
        'field': 'security_text', 'instance': instance, 'depth': 0,
        'trigger': {'kind': 'Security Check', 'card': checked}, 'usage': []})
    official = card.to_dict()['official_source']
    return expected, {'success': True, 'checked_card': checked,
        'security_effect': effect, 'attacker_deleted': False,
        'security_card_deleted': False, 'source': {
            'url': official['url'], 'sha256': official['sha256'],
            'locator': '#' + card.number + ' exact printed Security search and placement'},
        'full_match_credit': 0}


def _confirm_security_option_place(context, before, command, source, checked, card):
    state = before['state']
    defender = state['attack']['defender']
    if (card.kind != 'Option'
            or card.effect_text('security_text') != _SECURITY_OPTION_PLACE_TEXT
            or state['resolving_option'] is not None or state['pending']
            or checked != state['zones'][defender]['security'][-1]):
        raise RuntimeHalt('RULE_SECURITY_OPTION_PLACE_UNREVIEWED: ' + checked)
    for owner in ('A', 'B'):
        for stack in state['battle'][owner].values():
            for index, physical in enumerate(stack['cards']):
                field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
                text = context.card(owner, _physical_number(physical)).effect_text(field)
                if re.search(r'when[^,.]*\b(?:option|card)\b[^,.]*\bplaced\b', text, re.I):
                    raise RuntimeHalt('RULE_SECURITY_OPTION_PLACE_OBSERVER_UNREVIEWED: ' + physical)
    expected = copy.deepcopy(before)
    new = expected['state']
    new['zones'][defender]['security'].pop()
    new['entity_sequence'] += 1
    new['battle'][defender][checked] = {'cards': [checked], 'suspended': False,
        'statuses': {}, 'instance_id': 'entity-' + str(new['entity_sequence']),
        'played_turn': state['turn'], 'ready_since_turn': None}
    new['attack']['checked'] = checked
    new['attack']['window'] = 'END'
    effect = card.number + '.security_place'
    official = card.to_dict()['official_source']
    return expected, {'success': True, 'checked_card': checked,
        'security_effect': effect, 'placed_option': checked,
        'attacker_deleted': False, 'security_card_deleted': False,
        'source': {'url': official['url'], 'sha256': official['sha256'],
            'locator': '#' + card.number + ' exact printed Security placement'},
        'full_match_credit': 0}


def _confirm_plain_security_digimon(context, before, command, source,
                                     checked, card, attacker):
    state = before['state']
    attack = state['attack']
    defender = attack['defender']
    seat = attack['controller']
    attacker_top = attacker['cards'][-1]
    attacker_card = context.card(seat, _physical_number(attacker_top))
    attacker_dp = attacker_card.to_dict()['dp']
    security_dp = card.to_dict()['dp']
    if (card.kind != 'Digimon' or card.effect_text('security_text')
            or '[Security]' in card.effect_text('main_text')
            or type(attacker_dp) is not int or type(security_dp) is not int
            or min(attacker_dp, security_dp) <= 0
            or attacker['statuses'] or not attacker['suspended']
            or checked != state['zones'][defender]['security'][-1]):
        raise RuntimeHalt('RULE_PLAIN_SECURITY_DIGIMON_UNREVIEWED: ' + checked)
    jamming_sources = []
    retaliation_sources = []
    for index, physical in enumerate(attacker['cards']):
        field = 'main_text' if index == len(attacker['cards']) - 1 else 'inherited_text'
        text = context.card(seat, _physical_number(physical)).effect_text(field)
        if field=='inherited_text' and '＜Retaliation＞' in text:
            if _physical_number(physical)!='BT25-078' or text!=_BT25_078_RETALIATION:
                raise RuntimeHalt('RULE_SECURITY_RETALIATION_SOURCE_UNREVIEWED: '+physical)
            retaliation_sources.append(physical)
        if '＜Jamming＞' not in text:
            continue
        if field != 'inherited_text' or text != _INHERITED_JAMMING:
            raise RuntimeHalt('RULE_SECURITY_JAMMING_SOURCE_UNREVIEWED: ' + physical)
        jamming_sources.append(physical)
    if len(jamming_sources)>1 or len(retaliation_sources)>1:
        raise RuntimeHalt('RULE_SECURITY_KEYWORD_MULTIPLE_SOURCES_UNREVIEWED')
    deleted=attacker_dp<=security_dp and not jamming_sources
    if deleted and not retaliation_sources:
        raise RuntimeHalt('RULE_SECURITY_BATTLE_OUTCOME_UNREVIEWED: ' + checked)
    if deleted and ('[On Deletion]' in card.effect_text('main_text')
            or 'when deleted' in card.effect_text('main_text').lower()):
        raise RuntimeHalt('RULE_SECURITY_RETALIATION_DELETION_TRIGGER_UNREVIEWED: '+checked)
    expected = copy.deepcopy(before)
    new = expected['state']
    new['zones'][defender]['security'].pop()
    if deleted:
        new['zones'][seat]['trash'].extend(attacker['cards'])
        del new['battle'][seat][attack['attacker']]
    new['zones'][defender]['trash'].append(checked)
    new['attack']['checked'] = checked
    new['attack']['window'] = 'END'
    official = card.to_dict()['official_source']
    result={'success': True, 'checked_card': checked,
        'attacker_deleted': bool(deleted), 'security_card_deleted': bool(deleted),
        'source': {'url': official['url'], 'sha256': official['sha256'],
            'locator': '#' + card.number + ' plain Security Digimon printed DP'}}
    if deleted:result['retaliation_source']=retaliation_sources[0]
    return expected,result


def _end_attack(context, before, command, source):
    state = before['state']
    attack = state['attack']
    seat = command['seat']
    if (state['terminal'] or state['pending'] or attack is None
            or attack['window'] != 'END' or attack['controller'] != seat
            or state['active'] != seat or state['phase'] != 'MAIN'):
        raise RuntimeHalt('RULE_ATTACK_END_WINDOW_INVALID')
    for owner in ('A', 'B'):
        for stack in state['battle'][owner].values():
            for index, physical in enumerate(stack['cards']):
                field = 'main_text' if index == len(stack['cards']) - 1 else 'inherited_text'
                if '[End of Attack]' in context.card(owner,
                        _physical_number(physical)).effect_text(field):
                    raise RuntimeHalt('RULE_END_ATTACK_EFFECT_UNREVIEWED: ' + physical)
    expected = copy.deepcopy(before)
    expected['state']['attack'] = None
    if expected['state']['memory'] < 0:
        expected['state']['phase'] = 'END_OF_TURN'
    return expected, {'attack_ended': True, 'full_match_credit': 0}


class SemanticGate:
    """Reusable action checker registry; absent mechanics have no verdict."""
    def __init__(self, context, root, checkers=()):
        self.context = context
        self.root = Path(root).resolve()
        self.checkers = {'BEGIN_PREPARATION': _opening, 'REDRAW_CHOICE': _redraw,
                         'ADVANCE_PHASE': _advance_phase, 'BREEDING_CHOICE': _breeding_choice,
                         'BREEDING_EVOLUTION': _breeding_evolution, 'PASS_TURN': _pass_turn,
                         'FINISH_TURN': _finish_turn, 'PLAY_CARD': _play_card,
                         'BATTLE_EVOLUTION': _battle_evolution,
                         'RESOLVE_PENDING': _resolve_pending,
                         'DECLARE_ATTACK': _declare_attack,
                         'COUNTER_CHOICE': _attack_decline, 'BLOCK_CHOICE': _attack_decline,
                         'CONFIRM_ATTACK': _confirm_attack, 'END_ATTACK': _end_attack}
        for name, checker in checkers:
            if name in self.checkers or not callable(checker):
                raise ValueError('Duplicate or invalid semantic checker: ' + str(name))
            self.checkers[name] = checker

    def preflight(self, before, command):
        if before.get('context_id') != self.context.matchup_id:
            raise RuntimeHalt('RULE_CONTEXT_MISMATCH')
        if (not isinstance(command, dict) or not isinstance(command.get('command'), str)
                or command.get('seat') not in ('A', 'B') or not isinstance(command.get('args'), dict)):
            raise RuntimeHalt('RULE_COMMAND_SCHEMA_INVALID')
        source = self.context.to_dict()['rules'].get('official_source')
        if source is None:
            raise RuntimeHalt('RULES_SOURCE_NOT_SELECTED_FOR_STRICT_JUDGE')
        if rules_version(self.context) is None:
            raise RuntimeHalt('RULES_MANUAL_VERSION_UNREVIEWED')
        evidence = comprehensive_rules(self.context, self.root, _OPENING_LOCATOR).manifest()
        kind = command['command']
        checker = self.checkers.get(kind)
        if checker is None:
            detail = kind
            if kind == 'RESOLVE_PENDING':
                selected = next((p for p in before['state']['pending']
                    if p['id'] == command['args'].get('pending_id')), None)
                if selected is not None:
                    detail += ' effect=' + selected['effect_id'] + ' source=' + selected['source']
            elif 'hand_key' in command['args']:
                detail += ' card=' + str(command['args']['hand_key'])
            raise RuntimeHalt('RULE_CHECK_NOT_INSTALLED: ' + detail)
        expected, expected_result = checker(self.context, before, command, evidence)
        return {'checker': kind, 'source': evidence, 'before_sha256': digest(before),
                'command_sha256': digest(command), 'expected': expected,
                'expected_result': expected_result}

    def postflight(self, plan, before, command, after, result):
        if (plan['before_sha256'] != digest(before) or plan['command_sha256'] != digest(command)):
            raise RuntimeHalt('RULE_PLAN_INPUT_CHANGED')
        if canonical(after) != canonical(plan['expected']) or canonical(result) != canonical(plan['expected_result']):
            raise RuntimeHalt('RULE_TRANSITION_MISMATCH: ' + plan['checker'])
        return {'schema': 'semantic-gate-receipt-v1', 'status': 'ALGORITHM_CHECK_PASSED',
                'checker': plan['checker'], 'rules_source': plan['source'],
                'before_sha256': plan['before_sha256'], 'command_sha256': plan['command_sha256'],
                'after_sha256': digest(after), 'independent_rules_certification': False}


def checked_trial(runtime, gate, command, apply):
    """Inspect a copy; the caller commits it only after every judge accepts."""
    before = runtime.snapshot()
    plan = gate.preflight(before, command)
    trial = copy.deepcopy(runtime)
    result = apply(trial)
    receipt = gate.postflight(plan, before, command, trial.snapshot(), result)
    return trial, result, receipt
