import json
from pathlib import Path
import re
import subprocess
import unittest

SOURCE = Path(__file__).with_name('app').joinpath('report.html').read_text()


def run(players, script):
    """Run the template's rating code on synthetic players: id -> (score, parts, goals, assists)."""
    pick = lambda name: re.search(r'^const ' + name + r'=.*$', SOURCE, re.M).group(0)
    badge = re.search(r'function ratingLabel\(id\) \{.*?\n\}\nfunction ratingBadge\(id, decorative\) \{.*?\n\}', SOURCE, re.S).group(0)
    data = {'ratings': {k: v[0] and {'score': v[0], 'parts': v[1]} for k, v in players.items()},
            'stats': {k: {'Goals': v[2], 'Assists': v[3]} for k, v in players.items()}}
    code = '\n'.join(['const D=' + json.dumps(data), 'const S=D.stats', pick('ratings'), pick('exactRating'),
                      pick('contributions'), pick('manOfMatch'), "const starIcon='*'", badge, script])
    return subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True).stdout.strip()


class LineupTests(unittest.TestCase):
    def test_exact_rating_breaks_display_tie(self):
        players = {'a': (7.4, {'x': 1.3726}, 1, 0), 'b': (7.4, {'x': 1.3863}, 0, 0), 'c': (6.9, {'x': .9}, 0, 0)}
        self.assertEqual(run(players, 'console.log(manOfMatch)'), 'b')

    def test_contributions_break_exact_tie(self):
        players = {'a': (8.0, {'x': 2}, 0, 0), 'b': (8.0, {'x': 2}, 0, 1)}
        self.assertEqual(run(players, 'console.log(manOfMatch)'), 'b')

    def test_badge_colours_and_single_star(self):
        players = {'top': (9.0, {'x': 3}, 2, 0), 'g': (7.0, {'x': 1}, 0, 0), 'o': (6.9, {'x': .9}, 0, 0),
                   'o5': (5.0, {'x': -1}, 0, 0), 'r': (4.9, {'x': -1.1}, 0, 0), 'n': (None, {}, 0, 0)}
        out = json.loads(run(players, 'console.log(JSON.stringify(Object.keys(D.ratings).map(id=>[id,ratingBadge(id,true)])))'))
        level = {k: re.search(r'class="rating-badge([^"]*)"', v).group(1).strip() for k, v in out}
        self.assertEqual(level, {'top': 'rating-top', 'g': 'rating-high', 'o': '', 'o5': '', 'r': 'rating-low', 'n': 'rating-unavailable'})
        self.assertEqual(sum('*' in v for _, v in out), 1)


if __name__ == '__main__':
    unittest.main()
