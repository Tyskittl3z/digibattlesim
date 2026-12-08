"""Encountered BT19-051 digivolution grant on the live Shoutmon board."""
import hashlib

from context_runtime import MechanicBinding, RuntimeHalt
from match_context import require


EFFECT='BT19-051.when_digivolving_grant'
LINE=("[On Play] [When Digivolving] Until the end of your opponent's turn, 1 of your "
      "Digimon can't be returned to hands or decks by your opponent's effects "
      'and gets +3000 DP.')
PROTECTION={'protections':['opponent_return_hand_deck']}
DP_BONUS={'dp_bonus':3000}


def choices(runtime,seat,source_key):
    source=runtime._source(seat,source_key,'main_text')
    if runtime.halted or runtime.state.terminal or source.card_number!='BT19-051':
        raise RuntimeHalt('ATLURBALLISTAMON_SOURCE_INVALID')
    expected=(EFFECT,seat,source_key,'main_text')
    activated=getattr(runtime,'_activated_effect',None)
    if activated is None or activated[:4]!=expected or activated[4] is None:
        from effect_scheduler import pending_options
        if not any(tuple(p[k] for k in ('effect_id','seat','source','field'))==expected
                   for p in pending_options(runtime,seat)):
            raise RuntimeHalt('ATLURBALLISTAMON_PENDING_REQUIRED')
    if LINE not in runtime.context.card(seat,'BT19-051').effect_text('main_text').splitlines():
        raise RuntimeHalt('ATLURBALLISTAMON_TEXT_CHANGED')
    targets=sorted(key for key,stack in runtime.state.battle[seat].items()
        if runtime.context.card(seat,stack.cards[-1].card_number).kind=='Digimon')
    return targets if targets else [None]


def resolve(runtime,seat,source_key,choice):
    if choice not in choices(runtime,seat,source_key):
        raise RuntimeHalt('ATLURBALLISTAMON_TARGET_INVALID')
    if choice is None:
        return {'target':None,'processing':'NO_ELIGIBLE_TARGET','full_match_credit':0}
    from effect_grants import grant_effect
    protection=grant_effect(runtime,seat,choice,PROTECTION,source_key)
    dp_bonus=grant_effect(runtime,seat,choice,DP_BONUS,source_key)
    return {'target':choice,'processing':'GRANTS_APPLIED',
            'grants':[protection,dp_bonus],'full_match_credit':0}


def bindings(context,root,rules_evidence):
    from selected_mechanics import _source_evidence
    result=[]
    for card in context.cards:
        if card.number!='BT19-051':continue
        require(LINE in card.effect_text('main_text').splitlines(),
                'BT19-051 When Digivolving text changed')
        source=_source_evidence(root,card.to_dict()['official_source'],
            '#BT19-051 printed When Digivolving grant')
        result.append(MechanicBinding(card.number,EFFECT,'main_text',card.definition_sha256,
            hashlib.sha256(card.effect_text('main_text').encode()).hexdigest(),
            (source,rules_evidence),resolve))
    return tuple(result)
