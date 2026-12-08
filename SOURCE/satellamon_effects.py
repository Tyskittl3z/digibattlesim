"""Encountered Satellamon placement and its timed opponent-effect protection."""
import hashlib

from context_runtime import MechanicBinding, RuntimeHalt
from match_context import require


EFFECT='BT21-074.on_play_place_protect'
LINE=("[On Play] [When Digivolving] By placing 1 [Appmon] or [Three Musketeers] "
      "trait card from your hand or trash as any of your Digimon's bottom "
      "digivolution card, until your opponent's turn ends, their effects can't "
      'return that Digimon to hands or decks or affect it with ＜De-Digivolve＞ effects.')
PROTECTION={'protections':['opponent_return_hand_deck','opponent_de_digivolve']}


def choices(runtime,seat,source_key):
    source=runtime._source(seat,source_key,'main_text')
    if runtime.halted or runtime.state.terminal or source.card_number!='BT21-074':
        raise RuntimeHalt('SATELLAMON_SOURCE_INVALID')
    expected=(EFFECT,seat,source_key,'main_text')
    activated=getattr(runtime,'_activated_effect',None)
    if activated is None or activated[:4]!=expected or activated[4] is None:
        from effect_scheduler import pending_options
        if not any(tuple(p[k] for k in ('effect_id','seat','source','field'))==expected
                   for p in pending_options(runtime,seat)):
            raise RuntimeHalt('SATELLAMON_PENDING_REQUIRED')
    if LINE not in runtime.context.card(seat,'BT21-074').effect_text('main_text').splitlines():
        raise RuntimeHalt('SATELLAMON_TEXT_CHANGED')
    targets=sorted(key for key,stack in runtime.state.battle[seat].items()
        if runtime.context.card(seat,stack.cards[-1].card_number).kind in ('Digimon','Digimon/Option'))
    placed=sorted(card.key for zone in ('hand','trash') for card in runtime.state.zones[seat][zone]
        if {'Appmon','Three Musketeers'} &
           set(runtime.context.card(seat,card.card_number).to_dict()['traits']))
    return [None]+[[card,target] for card in placed for target in targets]


def resolve(runtime,seat,source_key,choice):
    if choice not in choices(runtime,seat,source_key):
        raise RuntimeHalt('SATELLAMON_CHOICE_INVALID')
    if choice is None:
        return {'placed':None,'target':None,'processing':'DECLINED','full_match_credit':0}
    physical_key,target=choice
    pool=next(runtime.state.zones[seat][zone] for zone in ('hand','trash')
        if any(card.key==physical_key for card in runtime.state.zones[seat][zone]))
    physical=next(card for card in pool if card.key==physical_key)
    pool.remove(physical)
    runtime.state.battle[seat][target].cards.insert(0,physical)
    from effect_grants import grant_effect
    grant=grant_effect(runtime,seat,target,PROTECTION,source_key,
                      duration='end_of_opponent_turn')
    return {'placed':physical_key,'target':target,'processing':'PLACED_AND_PROTECTED',
            'grant':grant,'full_match_credit':0}


def bindings(context,root,rules_evidence):
    from selected_mechanics import _source_evidence
    result=[]
    for card in context.cards:
        if card.number!='BT21-074':continue
        require(LINE in card.effect_text('main_text').splitlines(),
                'BT21-074 On Play text changed')
        source=_source_evidence(root,card.to_dict()['official_source'],
            '#BT21-074 printed On Play placement and opponent-effect protection')
        result.append(MechanicBinding(card.number,EFFECT,'main_text',card.definition_sha256,
            hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
            (source,rules_evidence),resolve))
    return tuple(result)
