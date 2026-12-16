"""Resolve match players to shared FIFA Index URLs without network or disk caching."""
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent / 'players'


def normalize(name):
    return ''.join(c for c in unicodedata.normalize('NFKD', name.casefold()) if c.isalnum())


class Registry:
    def __init__(self, root=ROOT):
        self.records = json.loads((root / 'registry.json').read_text())
        self.aliases = {}
        for key, record in self.records.items():
            if not re.fullmatch('[a-z0-9-]+', key):
                raise ValueError('Invalid profile ID ' + key)
            photo = record.get('photo')
            if photo and not re.fullmatch(r'https://images\.fifaindex\.com/(?:fc|fifa)[0-9]+/players/[0-9]+\.webp', photo):
                raise ValueError('Invalid portrait URL for ' + key)
            for name in [record['name'], *record.get('aliases', [])]:
                self.aliases.setdefault(normalize(name), set()).add(key)

    def resolve(self, game):
        links, missing, photos = {}, [], {}
        meta = game['meta']
        overrides = meta.get('playerIds', {})
        if overrides.keys() - game['players'].keys():
            raise ValueError('Unknown roster code in playerIds')
        for code, player in game['players'].items():
            choices = self.aliases.get(normalize(player['player']), set())
            key = overrides.get(code)
            if key is None and len(choices) == 1:
                key = next(iter(choices))
            if not key:
                missing.append(f"{code} {player['player']}: confirm identity")
                continue
            if key not in self.records:
                raise ValueError('Unknown playerId ' + key)
            links[code] = key
            photo = self.records[key].get('photo')
            if photo:
                photos[key] = photo
            else:
                missing.append(key + ': position fallback')
        game['portraitUrls'] = photos
        game['playerIds'] = links
        game['portraitWarnings'] = sorted(set(missing))
