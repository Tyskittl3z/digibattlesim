"""Fresh proposal-first opening; stop before an unsupported card decision.

Bots receive their own public view and printed own-hand cards. No engine
candidate list or effect-specific choice handler is passed to a bot here.
The existing semantic gate remains a programmed check, not a text referee.
"""
import copy
import json
from pathlib import Path

from context_runtime import ContextRuntime, RuntimeHalt
from field_tracker import FieldTracker
from fresh_learning_campaign import ROOT
from imported_attempts import _apply, _load_context_selection
from judge_ledger import judge_action
from match_context import digest
from selected_mechanics import build_selected_registry
from semantic_gate import SemanticGate, checked_trial


CONTEXT='ARTIFACTS/fresh-matchup-2026-12-04/context.json'
CAMPAIGN='PROPOSAL_FIRST_BEEL_X7_20261209'
OUTPUT='ARTIFACTS/proposal-first-beel-x7-2026-12-09'


def own_observation(tracker, context, seat):
    """Build the only information supplied to the acting bot."""
    view=tracker.player_view(seat)
    printed_fields=('card_number','name','type','level','play_cost','dp',
        'colors','traits','normal_digivolution','special_conditions',
        'main_text','inherited_text','security_text','dual_option')
    def printed(key):
        owner,rest=key.split(':',1)
        number=rest.split('#',1)[0]
        card=context.card(owner,number).to_dict()
        return {field:card.get(field) for field in printed_fields}
    hand={}
    for key in view['players'][seat]['hand']:
        hand[key]=printed(key)
    visible=set(view['players'][seat]['breeding'])
    for owner in ('A','B'):
        player=view['players'][owner]
        visible.update(player['trash'])
        for stack in player['battle'].values():
            visible.update(stack['cards'])
    return {'view':view,'own_hand_printed':hand,
            'public_cards_printed':{key:printed(key) for key in sorted(visible)}}


def propose_redraw(observation):
    hand=observation['own_hand_printed'].values()
    levels=[card['level'] for card in hand if card['type']=='Digimon']
    return {'command':'REDRAW_CHOICE','args':{'redraw':not any(level==3 for level in levels)},
            'reason':'opening hand has a level 3' if 3 in levels else 'opening hand has no level 3'}


def propose_breeding(observation,seat):
    own=observation['view']['players'][seat]
    action='hatch' if own['eggdeck']['count'] and not own['breeding'] else 'skip'
    return {'command':'BREEDING_CHOICE','args':{'action':action,'kind':'BREEDING_CHOICE'},
            'reason':'current breeding area and egg count'}


def propose_first_main(observation,seat):
    """One simple board-development proposal, derived from the private hand."""
    own=observation['view']['players'][seat]
    hand=observation['own_hand_printed']
    affordable=[]
    for key,card in hand.items():
        cost=card['play_cost']
        if (card['type']=='Digimon' and type(cost) is int
                and cost<=own.get('memory',observation['view']['memory'])+10):
            affordable.append((card['level']!=3,cost,key))
    if not affordable:
        return {'command':'PASS_TURN','args':{'kind':'PASS_TURN'},
                'reason':'no payable Digimon in own hand'}
    _,cost,key=min(affordable)
    return {'command':'PLAY_CARD','args':{'kind':'PLAY_CARD','hand_key':key,
            'printed_cost':cost,'legality':'PRINTED_PAYABLE_NOT_FULL_LEGALITY'},
            'reason':'put a payable Digimon from own hand into the battle area'}


def run_opening(root=ROOT):
    root=Path(root).resolve()
    context,relative,context_sha=_load_context_selection(root,CONTEXT)
    seed=int(digest({'domain':'proposal-first-game-seed-v1',
                     'context_id':context.matchup_id,'campaign':CAMPAIGN})[:16],16)
    runtime=ContextRuntime(context,seed,'A',build_selected_registry(context,root),
                           allow_experimental=True)
    tracker=FieldTracker(context);tracker.start(runtime.snapshot())
    gate=SemanticGate(context,root)
    initial=runtime.snapshot()
    actions=[]

    def attempt(seat,command,args,actor,reason,observation=None):
        nonlocal runtime
        before=runtime.snapshot()
        item={'actor':actor,'seat':seat,'command':command,'args':copy.deepcopy(args),
              'reason':reason,'before':before,
              'bot_input':copy.deepcopy(observation),
              'bot_input_sha256':digest(observation) if observation is not None else None,
              'proposal_source':'OWN_VIEW_AND_OWN_HAND_TEXT' if observation is not None
                  else 'RULE_PROCEDURE'}
        try:
            proposed={'command':command,'seat':seat,'args':args}
            trial,result,verdict=checked_trial(runtime,gate,proposed,
                lambda candidate:_apply(candidate,command,seat,copy.deepcopy(args),root))
            after=trial.snapshot()
            tracker_command={**proposed,'status':'EXPERIMENTAL_RESOLVED'}
            judged=judge_action(trial,tracker_command,before,after,result,
                                root=root,tracker=tracker)
            if not judged['accepted']:
                raise RuntimeHalt('JUDGE_AUDIT_FAILED: '+str(judged.get('reason')))
            observation_c=tracker.observe(tracker_command,before,after,result,judged)
            runtime=trial
            item.update({'status':'ACCEPTED_PROGRAMMED_CHECK','after':after,
                         'result':result,'semantic_gate':verdict,'judge':judged,
                         'bot_c':observation_c})
        except RuntimeHalt as exc:
            reason_code=str(exc)
            # A missing card-text referee is not a judged illegal bot play.
            classification=('UNREVIEWED_RULE' if 'UNREVIEWED' in reason_code
                            or 'UNSUPPORTED' in reason_code else 'REJECTED_BY_PROGRAMMED_CHECK')
            item.update({'status':classification,'reason_code':reason_code,
                         'after':runtime.snapshot(),'board_unchanged':runtime.snapshot()==before})
        actions.append(item)
        return item

    attempt('A','BEGIN_PREPARATION',{},'SYSTEM','official opening procedure')
    for seat in ('A','B'):
        observation=own_observation(tracker,context,seat)
        proposal=propose_redraw(observation)
        attempt(seat,proposal['command'],proposal['args'],'Bot '+seat,
                proposal['reason'],observation)
    for _ in range(8):
        if runtime.state.phase in ('BREEDING','MAIN'):
            break
        step=attempt(runtime.state.active,'ADVANCE_PHASE',{},'SYSTEM',
                     'official phase procedure')
        if step['status']!='ACCEPTED_PROGRAMMED_CHECK':
            raise RuntimeHalt('PROPOSAL_FIRST_OPENING_PROCEDURE_FAILED')
    else:
        raise RuntimeHalt('PROPOSAL_FIRST_OPENING_PHASE_LIMIT')
    seat=runtime.state.active
    observation=own_observation(tracker,context,seat)
    proposal=propose_breeding(observation,seat)
    attempt(seat,proposal['command'],proposal['args'],'Bot '+seat,
            proposal['reason'],observation)
    observation=own_observation(tracker,context,seat)
    proposal=propose_first_main(observation,seat)
    last=attempt(seat,proposal['command'],proposal['args'],'Bot '+seat,
                 proposal['reason'],observation)
    status=('PAUSED_AT_CARD_TEXT_REFEREE' if runtime.state.pending
            else 'PAUSED_AFTER_FIRST_MAIN_PROPOSAL') if last['status'].startswith('ACCEPTED') else 'PAUSED_AT_REFEREE_LIMIT'
    body={'schema':'proposal-first-opening-v1','campaign':CAMPAIGN,
          'context_file':relative,'context_sha256':context_sha,
          'context_id':context.matchup_id,'seed':seed,'first':'A',
          'decks':{'A':'ARTIFACTS/fresh-matchup-2026-12-04/beelstarmon.txt',
                   'B':'ARTIFACTS/fresh-matchup-2026-12-04/shoutmon_x7.txt'},
          'bot_profiles':{'A':'AGGRESSIVE','B':'DEFENSIVE'},
          'profile_effect_on_opening':'NO_STYLE_DIFFERENCE_BEFORE_MAIN',
          'player_policy':'OWN_VIEW_OWN_HAND_TEXT_GENERIC_FIRST_ACTION',
          'referee_status':'PROGRAMMED_BASIC_CHECK_ONLY',
          'independent_card_text_referee':False,
          'status':status,'actions':actions,'initial':initial,
          'final':runtime.snapshot(),'bot_c_observations':tracker.observations,
          'fact_finding_match_credit':0,'final_evaluation_credit':0}
    return {**body,'record_sha256':digest(body)}


if __name__=='__main__':
    record=run_opening()
    directory=ROOT/OUTPUT
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/'game-0001-opening.json'
    path.write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(json.dumps({key:record[key] for key in ('seed','status','record_sha256')},sort_keys=True))
