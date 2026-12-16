import json
from pathlib import Path
import tempfile
import unittest
from portraits import Registry


class PortraitTests(unittest.TestCase):
    def test_identity(self):
        registry = Registry()
        game = {'meta': {}, 'players': {i: {'player': n} for i,n in
                zip('DdF', ['DOUE','Désiré Doué','Ronaldo'])}}
        registry.resolve(game)
        self.assertEqual(game['playerIds'], {'D':'desire-doue','d':'desire-doue'})
        self.assertIn('confirm identity', game['portraitWarnings'][0])
        game['meta']['playerIds'] = {'F':'ronaldo-nazario'}
        registry.resolve(game)
        self.assertEqual(game['playerIds']['F'], 'ronaldo-nazario')

    def test_links(self):
        game = {'meta': {}, 'players': {i: {'player': n} for i,n in
                zip('DdU', ['Doué','Désiré Doué','Dunga'])}}
        Registry().resolve(game)
        self.assertEqual(game['portraitUrls'], {'desire-doue':
                         'https://images.fifaindex.com/fc27/players/271421.webp'})
        self.assertEqual(game['portraitWarnings'], ['dunga: position fallback'])

    def test_invalid_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'registry.json').write_text(json.dumps({'x': {'name':'X','photo':'https://example.org/x.jpg'}}))
            with self.assertRaises(ValueError):
                Registry(root)
