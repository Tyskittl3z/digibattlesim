"""Extract this selected pair's printed definitions from pinned Bandai HTML."""
import copy
import hashlib
import json
from pathlib import Path
import re

import lxml.html

from match_context import CardDefinition, DeckDefinition, MatchContext


ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path(__file__).resolve().parent
COLORS = ('Red', 'Blue', 'Yellow', 'Green', 'Black', 'Purple', 'White')


def printed_text(element):
    copied = copy.deepcopy(element)
    for br in copied.xpath('.//br'):
        br.tail = '\n' + (br.tail or '')
    lines = [' '.join(line.split()) for line in copied.text_content().splitlines()]
    return '\n'.join(line for line in lines if line)


def details(column):
    output = {}
    for row in column.xpath('./dl[@class="cardInfoBox col2"]'):
        labels, values = row.xpath('./dt'), row.xpath('./dd')
        if not labels or not values:
            continue
        label = printed_text(labels[0])
        value = ' '.join(values[0].itertext())
        output[label] = ' '.join(value.split())
    for row in column.xpath('./div[@class="cardInfoBox"]//dl[@class="cardInfoBoxSmall"]'):
        labels, values = row.xpath('./dt'), row.xpath('./dd')
        if labels and values:
            output[printed_text(labels[0])] = printed_text(values[0])
    return output


def number(value):
    return int(value) if isinstance(value, str) and value.isdecimal() else None


def effect(value):
    # Bandai prints a long dash as a visual placeholder for no inherited text.
    return '' if value in ('ー', '―', '-') else value


def definition(item):
    source = item['source']
    path = ROOT / source['file']
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != source['sha256']:
        raise ValueError('Official source hash changed: ' + item['card_number'])
    element = lxml.html.fromstring(body).get_element_by_id(item['card_number'])
    titles = [' '.join(entry.text_content().split()) for entry in
              element.xpath('.//div[@class="cardTitle"]')]
    types = [' '.join(entry.text_content().split()) for entry in
             element.xpath('.//li[@class="cardType"]')]
    if not titles or titles[0] != item['submitted_name'] or not types:
        raise ValueError('Official card identity changed: ' + item['card_number'])
    card_type = types[0]
    if item['card_number'] == 'LM-032':
        card_type = 'Option'  # Pinned official card image, not the HTML type field.
    columns = element.xpath('.//div[@class="cardInfoCol"]')
    if not columns:
        raise ValueError('Official card details missing: ' + item['card_number'])
    fields = details(columns[0])
    colors = [color for color in COLORS if color in fields.get('Color', '').split()]
    if not colors:
        raise ValueError('Printed color missing: ' + item['card_number'])
    levels = element.xpath('.//li[@class="cardLv"]')
    level = number(printed_text(levels[0]).replace('Lv.', '')) if levels else None
    normal = {key: value for key, value in fields.items()
              if key.startswith('Digivolve Cost ')}
    special = {key: value for key, value in fields.items()
               if key in ('[Special Digivolution Condition]', '[Special Play Condition]')}
    card = {'card_number': item['card_number'], 'name': titles[0], 'type': card_type,
            'level': level, 'colors': colors, 'play_cost': number(fields.get('Cost')),
            'dp': number(fields.get('DP')),
            'form': fields.get('Form'), 'attribute': fields.get('Attribute'),
            'traits': [part.strip() for part in fields.get('Type', '').split('/') if part.strip()],
            'normal_digivolution': normal, 'special_conditions': special,
            'main_text': effect(fields.get('[Effect]', '')),
            'inherited_text': effect(fields.get('[Inherited Effect]', '')),
            'security_text': effect(fields.get('[Security Effect]', '')),
            'official_source': source,
            'verification_status': 'OFFICIAL_HTML_EXTRACTED_PENDING_INDEPENDENT_REVIEW'}
    if card_type == 'Digimon/Option':
        if len(columns) < 2:
            raise ValueError('DUAL Option side missing: ' + item['card_number'])
        option = details(columns[1])
        option_colors = [color for color in COLORS if color in option.get('DUAL Color', '').split()]
        option_text = '\n'.join(value for key, value in option.items()
                                if key in ('[DUAL Effect]', '[DUAL Rule]'))
        card['dual_option'] = {'colors': option_colors,
                               'use_cost': number(option.get('DUAL Cost')),
                               'main_text': option_text,
                               'arts_digivolve': '＜Arts Digivolve＞' in option_text}
    return CardDefinition.from_dict(card)


def main():
    intake = json.loads((FOLDER / 'intake-check.json').read_text())
    cards = {item['card_number']: definition(item)
             for item in intake['official_card_checks']}
    decks = {seat: DeckDefinition.from_dict(intake['decks'][seat]['deck_definition'])
             for seat in ('A', 'B')}
    baseline = json.loads((ROOT / 'ARTIFACTS/strict-probe-2026-11-24/context.json').read_text())
    rules_source = baseline['context']['rules']['official_source']
    rules = {'name': 'English worldwide current',
             'region': 'English-version worldwide rules', 'language': 'English',
             'as_of_date': '2026-12-04', 'official_source': rules_source,
             'selection_status': 'USER_SELECTED_ENGLISH_WORLDWIDE'}
    context = MatchContext.create(decks['A'], decks['B'], cards, rules)
    body = {'context': context.to_dict(), 'matchup_id': context.matchup_id}
    (FOLDER / 'context.json').write_text(json.dumps(
        body, indent=2, ensure_ascii=False, sort_keys=True) + '\n')
    print(json.dumps({'matchup_id': context.matchup_id,
                      'distinct_cards': len(context.cards),
                      'deck_sizes': {seat: len(context.inventory(seat)) for seat in ('A', 'B')},
                      'dual_cards': [card.number for card in context.cards
                                     if card.kind == 'Digimon/Option']}, indent=2))


if __name__ == '__main__':
    main()
