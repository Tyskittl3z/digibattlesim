"""Snapshot official card pages and check the two user supplied lists."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import re
import urllib.request

import lxml.html

from match_context import DeckDefinition


ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path(__file__).resolve().parent
SOURCES = ROOT / 'RULES/matchups/beelstarmon-vs-shoutmon-x7-2026-12-04/sources'
SOURCES.mkdir(parents=True, exist_ok=True)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def fetch(row):
    seat, quantity, submitted, number = row
    url = f'https://world.digimoncard.com/cards/?card_no={number}&search=true'
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=20) as response:
        body = response.read()
    doc = lxml.html.fromstring(body)
    card = doc.get_element_by_id(number, None)
    if card is None:
        raise ValueError('Official card missing: ' + number)
    titles = [' '.join(item.text_content().split()) for item in
              card.xpath('.//div[@class="cardTitle"]')]
    types = [' '.join(item.text_content().split()) for item in
             card.xpath('.//li[@class="cardType"]')]
    if not titles or not types:
        raise ValueError('Official metadata missing: ' + number)
    path = SOURCES / f'official-{number}.html'
    path.write_bytes(body)
    return {'seat': seat, 'quantity': quantity, 'submitted_name': submitted,
            'card_number': number, 'official_titles': titles,
            'official_type': types[0],
            'submitted_name_matches': submitted == titles[0],
            'source': {'url': url, 'file': str(path.relative_to(ROOT)),
                       'sha256': sha(body), 'locator': '#' + number}}


def main():
    decks, rows = {}, []
    for seat, stem, label, egg in (
            ('A', 'beelstarmon', 'BeelStarmon', 'BT25-005'),
            ('B', 'shoutmon_x7', 'Shoutmon X7', 'BT10-003')):
        path = FOLDER / (stem + '.txt')
        entries = []
        for line in path.read_text().splitlines():
            if not line or line.startswith('//'):
                continue
            match = re.fullmatch(r'(\d+) (.+) ([A-Z][A-Z0-9]*-\d+)', line)
            if match is None:
                raise ValueError('Malformed deck entry: ' + line)
            quantity, title, number = int(match[1]), match[2], match[3]
            entries.append((quantity, title, number))
            rows.append((seat, quantity, title, number))
        definition = DeckDefinition.from_dict({
            'label': label, 'source_id': 'user-supplied-2026-12-04-' + stem,
            'main': [{'card_number': number, 'quantity': quantity}
                     for quantity, _, number in entries if number != egg],
            'eggs': [{'card_number': number, 'quantity': quantity}
                     for quantity, _, number in entries if number == egg]})
        decks[seat] = {'file': str(path.relative_to(ROOT)),
                       'sha256': sha(path.read_bytes()),
                       'composition_sha256': definition.composition_sha256,
                       'main_count': sum(q for _, q in definition.main),
                       'egg_count': sum(q for _, q in definition.eggs),
                       'distinct_cards': len(entries),
                       'deck_definition': definition.to_dict()}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        cards = list(pool.map(fetch, rows))
    if len(cards) != 38 or not all(item['submitted_name_matches'] for item in cards):
        raise ValueError('Card number/name comparison failed')
    image_url = 'https://world.digimoncard.com/images/cardlist/card/LM-032.png?261113'
    request = urllib.request.Request(image_url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=20) as response:
        image_bytes = response.read()
    image = SOURCES / 'official-LM-032.png'
    image.write_bytes(image_bytes)
    report = {
        'schema': 'fresh-matchup-source-intake-v1',
        'retrieved_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'format': 'English-version worldwide rules; tournament legality unverified',
        'decks': decks, 'official_card_checks': cards,
        'metadata_conflicts': [{'card_number': 'LM-032',
            'issue': 'HTML_CARD_TYPE_SAYS_DIGIMON_IMAGE_SAYS_OPTION',
            'html_source': next(item['source'] for item in cards
                                if item['card_number'] == 'LM-032'),
            'image_source': {'url': image_url, 'file': str(image.relative_to(ROOT)),
                             'sha256': sha(image_bytes)}}],
        'engine_blockers': [
            {'code': 'DUAL_TYPE_UNSUPPORTED', 'cards': ['BT25-085', 'LM-067'],
             'detail': 'Current CardDefinition accepts one type only; these official cards are Digimon/Option.'},
            {'code': 'OFFICIAL_METADATA_CONFLICT', 'cards': ['LM-032'],
             'detail': 'Official HTML type conflicts with the official card image; image says Option.'},
            {'code': 'STRICT_MECHANIC_PACK_NOT_REVIEWED',
             'detail': 'No strict judge bindings or MatchContext are completed for this selected pair.'}],
        'result': 'STRUCTURAL_INPUT_VALID_GAMEPLAY_BLOCKED',
        'fact_finding_credit': 0, 'final_evaluation_credit': 0}
    (FOLDER / 'intake-check.json').write_text(json.dumps(
        report, indent=2, ensure_ascii=False, sort_keys=True) + '\n')
    print(json.dumps({'result': report['result'], 'cards': len(cards),
                      'main_counts': {seat: deck['main_count'] for seat, deck in decks.items()},
                      'egg_counts': {seat: deck['egg_count'] for seat, deck in decks.items()},
                      'blockers': [item['code'] for item in report['engine_blockers']]},
                     indent=2))


if __name__ == '__main__':
    main()
