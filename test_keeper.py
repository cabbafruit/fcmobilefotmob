import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scoring import score, KEEPER_PANEL

ROOT = Path(__file__).parent / 'matches'


class KeeperTest(unittest.TestCase):
    def test_legacy(self):
        for path in (ROOT / 'game-1', ROOT / 'game-2'):
            def compare(name, rows):
                with (path / name).open(encoding='utf-8-sig') as f:
                    self.assertEqual(list(csv.DictReader(f)), [
                        {k: str(v) for k, v in row.items()} for row in rows])
            result = score(path, json.loads((path / 'match.json').read_text()), compare)
            self.assertEqual(result['keeperPanel'], KEEPER_PANEL)
            self.assertIsNone(result['stats']['C']['Throws'])
            self.assertIn('Goals prevented', result['ratings']['C']['parts'])
            self.assertNotIn('Save difficulty', result['ratings']['C']['parts'])
            self.assertEqual(result['stats']['C']['Goals conceded'], result['meta']['score'][1])

    def test_keeper(self):
        source = ROOT / 'game-2'
        meta = json.loads((source / 'match.json').read_text())
        meta.update(sha256='0'*64, score=[0, 1], half=[0, 0])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            roster = (source / 'roster.csv').read_text().replace('GK,0,90','GK,0,45',1)
            (path / 'roster.csv').write_text(roster + 'Z,spursjf,Test,SK,45,90\n')
            rows = """1 01:00 m 1.1 saved:16.5:20.16:foot:0:0.5:1
2 01:10 C 1.0 save dive
3 01:20 C 1.0 gkthrow pP long
4 02:00 C 1.0 punch
5 03:00 C 1.0 claim
6 04:00 C 1.0 sweep clear
7 45:00 C 0.0 sub:Z
8 45:00 G 0.0 sub:J
9 45:00 m 1.1 goal:10:1:foot:0:0.8:1
10 50:00 m 1.0 saved:17:0:foot:0:0.2:0
11 50:10 Z 1.0 save
"""
            out = {}
            def run(text):
                (path / 'events.txt').write_text(text)
                return score(path, meta, out.__setitem__)
            data = run(rows)
            self.assertEqual(len(KEEPER_PANEL), 16)
            first, second = data['stats']['C'], data['stats']['Z']
            for key in ['Diving save','Saves inside box','Throws','Punches','High claim','Acted as sweeper']:
                self.assertEqual(first[key], 1)
            self.assertEqual(first['Accurate long balls'], [1, 1])
            self.assertEqual(first['Goals conceded'], 0)
            self.assertEqual(second['Goals conceded'], 1)
            self.assertEqual(second['Saves inside box'], 0)
            self.assertAlmostEqual(second['Goals prevented'], second['xGOT faced'] - 1)
            self.assertAlmostEqual(first['xGOT faced'] + second['xGOT faced'],
                                   data['teams']['Xero']['Expected goals on target (xGOT)'], places=4)
            self.assertNotIn('Goals conceded', data['stats']['m'])
            self.assertEqual(len(out['players.csv'][0]), 72)
            parts = data['ratings']['C']['parts']
            self.assertEqual(parts['Save difficulty'], .02)
            self.assertEqual(parts['High claims and punches'], .12)
            self.assertEqual(parts['Sweeping'], .09)
            self.assertEqual(parts['Passing'], .0315)
            self.assertLess(data['ratings']['Z']['parts']['Goals prevented'], 0)
            plain = run(rows.replace('save dive', 'save').replace('sweep clear', 'clear'))
            self.assertGreater(data['ratings']['C']['score'], plain['ratings']['C']['score'])
            self.assertEqual(data['ratings']['m'], plain['ratings']['m'])
            self.assertEqual(data, run(rows))
            extra = run(rows + """12 51:00 m 1.1 off
13 52:00 m 1.0 pr long
14 53:00 m 1.0 win:P
""")
            sample = run(rows.replace('16.5:20.16:foot','11:0:pen').replace('9 45:00', '8.5 45:00 r 1 pm cross\n9 45:00').replace('goal:10','goal:4') + '''12 51:00 m 1 miss cross
13 52:00 P 1 clear goalline
14 53:00 m 1 lost:P
14 53:00 P 1 tackle:m lastman
15 54:00 m 1 foulby:P penwon
''')
            self.assertEqual(sample['teams']['Xero']['Crosses (accurate)'], [1,2])
            self.assertEqual(sample['stats']['m']['Crosses (accurate)'], [0,1])
            for pid, label in [('P','Clearances off the line'), ('P','Last-man tackles'),
                               ('m','Penalties won'), ('r','Big chances created'),
                               ('r','Assists'), ('C','Penalty saves')]:
                self.assertEqual(sample['stats'][pid][label], 1)
                self.assertGreater(sample['ratings'][pid]['parts'][label], .4)
            self.assertEqual(sample['ratings']['C']['parts']['Diving saves'], 0)
            for tag in ('cross', 'lastman', 'goalline', 'penwon'):
                with self.assertRaises(ValueError):
                    run(rows + '12 51:00 m 1 carry ' + tag)
            self.assertEqual(sample['stats']['P']['Penalties conceded'], 1)
            self.assertEqual(sample['ratings']['P']['parts']['Penalties conceded'], -.65)
            progress = run(rows + '12 51:00 m 1 carry progress\n13 52:00 m 1 pr line third\n14 53:00 m 1 miss third\n')
            self.assertEqual(progress['teams']['Xero']['Progressive passes'], 1)
            self.assertEqual(progress['stats']['m']['Progressive carries'], 1)
            self.assertAlmostEqual(progress['ratings']['m']['parts']['Passing'], (.012+.10-.05)*1.10)
            for rating in progress['ratings'].values():
                if rating:
                    self.assertAlmostEqual(sum(rating['parts'].values()), sum(rating['breakdown'].values()))
            for invalid in ('progress', 'carry progress progress', 'beat:P progress'):
                with self.assertRaises(ValueError):
                    run(rows + '12 51:00 m 1 ' + invalid)
            meta['reviewVersion'] = 4
            self.assertIsNone(run(rows)['stats']['m']['Progressive carries'])
            del meta['reviewVersion']
            before = data['ratings']['m']['parts']
            after = extra['ratings']['m']['parts']
            self.assertAlmostEqual(after['Passing'] - before['Passing'], .035 * 1.10)
            self.assertAlmostEqual(after['Duels'] - before['Duels'], .055 * .80)
            self.assertAlmostEqual(after['Box involvement'] - before['Box involvement'], .025 * 1.10)
            self.assertAlmostEqual(after['Offsides'] - before['Offsides'], -.05 * 1.10)

            for invalid in ['P 1.0 punch', 'C 1.0 dive', 'C 1.0 gkthrow', 'C 1.0 save']:
                with self.assertRaises(ValueError):
                    run(rows.replace('C 1.0 punch', invalid))
