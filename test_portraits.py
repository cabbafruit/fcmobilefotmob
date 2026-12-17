import json
import re
import subprocess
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

    def test_older_edition_fallback(self):
        source = Path(__file__).with_name('app').joinpath('report.html').read_text()
        function = re.search(r'function olderPortrait\(url\) \{.*?\n\}', source, re.S).group(0)
        script = function + """
const chain = []
let url = 'https://images.fifaindex.com/fc27/players/190871.webp'
while (url) { chain.push(url.split('.com/')[1]); url = olderPortrait(url) }
console.log(JSON.stringify(chain))"""
        chain = json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)
        editions = [c.split('/')[0] for c in chain[::2]]
        self.assertEqual(editions, ['fc27', 'fc26', 'fc25', 'fc24', *('fifa%d' % n for n in range(23, 14, -1))])
        self.assertEqual(chain[:3], ['fc27/players/190871.webp', 'fc27/players/190871.png', 'fc26/players/190871.webp'])
        self.assertEqual(chain[-1], 'fifa15/players/190871.png')

    def test_neymar_registry(self):
        game = {'meta': {}, 'players': {'Y': {'player': 'Neymar Jr'}}}
        Registry().resolve(game)
        self.assertEqual(game['portraitUrls'], {'neymar-jr': 'https://images.fifaindex.com/fc24/players/190871.webp'})
