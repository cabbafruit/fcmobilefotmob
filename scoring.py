"""Score reviewed events using the original Game 1 definitions."""
import csv
import math
import re
from collections import Counter
from ratings import ROLES, rate


# Pin historical exports to their original schema, even after folder renames.
LEGACY_RECORDINGS = {
    "d78aabec66946b9ac206ac438947b92222b55a74f2046a7461e94715770b3632",
    "6c88032a01060df86f44d13b31003367715f8b1abc26685c11e86def3480d74e",
}
KEEPER_TAGS = {
    'dive': 'Diving save', 'sweep': 'Acted as sweeper', 'punch': 'Punches',
    'gkthrow': 'Throws', 'claim': 'High claim',
}
KEEPER_FLOATS = ['xGOT faced', 'Goals prevented']
KEEPER_EXTRA = ['Goals conceded', *KEEPER_FLOATS, 'Diving save', 'Saves inside box',
                'Acted as sweeper', 'Punches', 'Throws', 'High claim']
KEEPER_PANEL = ['Minutes played', 'Saves', *KEEPER_EXTRA[:3], 'Accurate passes',
                'Accurate long balls', *KEEPER_EXTRA[3:], 'Recoveries', 'Clearances', 'Touches']


def validate_roster(players, meta, source):
    if len(players) != len(list(csv.DictReader(source.splitlines()))):
        raise ValueError("Duplicate player code")
    sides = meta['sides']
    if len(sides) != 2 or sides[0]['name'] == sides[1]['name']:
        raise ValueError("Provide two distinct team names")
    for code, player in players.items():
        if any(c in player['team'] + player['player'] for c in '<>"'):
            raise ValueError('Invalid name')
        if not re.fullmatch('[a-zA-Z0-9]', code) or player['role'] not in ROLES:
            raise ValueError(f"Invalid player code or position: {player}")
        if player['team'] not in [side['name'] for side in sides]:
            raise ValueError("Unknown team: " + player['team'])
        if not 0 <= int(player['start']) <= int(player['end']) <= meta['minutes']:
            raise ValueError("Invalid minutes: " + code)
    for side in sides:
        lineup = [code for line in side['lines'] for code in line]
        starters = {i for i, p in players.items() if p['team'] == side['name'] and int(p['start']) == 0}
        if len(lineup) != 11 or len(starters) != 11 or set(lineup) != starters:
            raise ValueError("Check starting XI for " + side['name'])
        if len(side['lines'][0]) != 1 or not all(side['lines']):
            raise ValueError("Use a separate goalkeeper line and nonempty outfield lines")


def validate_score(players, events, meta, totals):
    if [t['Goals'] for t in totals.values()] != meta['score']:
        raise ValueError("Tagged goals disagree with the recorded result")
    if not events:
        raise ValueError("Missing events")
    playing = {i for i, p in players.items() if int(p['start']) == 0}
    appeared = set(playing)
    for event in events:
        code = event['id']
        if code not in playing:
            raise ValueError("Inactive player at " + event['clock'] + ": " + code)
        if event['action'].startswith('replaced by '):
            incoming = event['related']
            if incoming in appeared or players[incoming]['start'] != players[code]['end']:
                raise ValueError("Invalid substitution at " + event['clock'])
            playing.remove(code)
            playing.add(incoming)
            appeared.add(incoming)
    if appeared != set(players):
        raise ValueError("Missing substitution events")


def score(root, meta, output):
    def read(name):
        return (root / name).read_text(encoding="utf-8-sig")

    players = {r['id']: r for r in csv.DictReader(read('roster.csv').splitlines())}
    teams = [side['name'] for side in meta['sides']]
    validate_roster(players, meta, read('roster.csv'))

    def team(i):
        return players[i]['team']

    def name(i):
        return players[i]['player']
    groups = {'Overview': 'Minutes played|Goals|Assists|Expected goals (xG)|Expected goals on target (xGOT)|Expected assists (xA)|xG + xA|Accurate passes|Chances created|Shots on target|Shots off target|Shot accuracy', 'Attack': 'Big chances missed|Touches|Touches in opposition box|Successful dribbles|Passes into final third|Line-breaking passes|Accurate long balls|Dispossessed|Offsides|Non-penalty xG', 'Defense': 'Defensive contributions|Tackles|Blocks|Clearances|Interceptions|Recoveries|Dribbled past|Saves', 'Duels': 'Ground duels won|Aerial duels won|Was fouled|Fouls committed'}
    groups = {k: v.split('|') for k, v in groups.items()}
    labels = sum(groups.values(), [])
    ratios = {'Accurate passes': ('Completed passes', 'Pass attempts'), 'Shot accuracy': ('Shots on target', 'Shots'), 'Successful dribbles': ('Dribbles won', 'Dribble attempts'), 'Accurate long balls': ('Long balls completed', 'Long balls attempted'), 'Ground duels won': ('Ground wins', 'Ground duels'), 'Aerial duels won': ('Aerial wins', 'Aerial duels')}
    xg, xgot, xa = labels[3:6]
    floatkeys = [xg, xgot, xa, 'xG + xA', 'Non-penalty xG']

    def sigmoid(z):
        return 1 / (1 + math.exp(-z))

    def model(x, y, body, pressure, placement, pace, target):
        distance = math.hypot(x, y)
        angle = math.atan2(3.66 - y, x) - math.atan2(-3.66 - y, x)
        logit = -0.62 - 0.112 * distance + 1.3 * angle - 0.63 * (body == 'head') - 0.34 * pressure
        if body == 'pen':
            logit = math.log(0.76 / 0.24)
        pre = sigmoid(logit)
        post = sigmoid(logit - 0.85 + 2.2 * placement + 0.6 * pace) if target else 0
        return (pre, post, round(distance, 1), round(math.degrees(angle), 1))
    shots = ('saved', 'wood', 'goal', 'wide', 'blocked')
    simple = {'int': 'Interceptions', 'rec': 'Recoveries', 'clear': 'Clearances', 'block': 'Blocks', 'save': 'Saves', 'off': 'Offsides'}
    misc = {'line': 'breaks a line', 'third': 'enters final third', 'long': 'long ball', 'release': 'release at whistle', 'review': 'unresolved play', 'carry': 'carry', 'miss': 'incomplete pass'}
    paired = {'air': 'aerial win vs', 'win': 'ground win vs', 'beat': 'dribbled past', 'fail': 'failed dribble vs', 'lost': 'dispossessed by', 'tackle': 'tackled', 'foulby': 'fouled by', 'throw': 'throw-in to', 'sub': 'replaced by'}
    st = {i: Counter({'Minutes played': int(r['end']) - int(r['start'])}) for i, r in players.items()}
    events = []
    modern = meta['sha256'] not in LEGACY_RECORDINGS
    keepers = {i for i, r in players.items() if ROLES[r['role']] in ('Goalkeeper', 'Sweeper keeper')}
    active = {side['name']: side['lines'][0][0] for side in meta['sides']}
    if modern and set(active.values()) != {i for i in keepers if int(players[i]['start']) == 0}:
        raise ValueError('Check starting goalkeeper roles')
    awaiting_save = None

    def duel(w, l, kind='Ground'):
        if not team(w) != team(l):
            raise ValueError('Check team(w) != team(l)')
        st[w][kind + ' wins'] += 1
        for a in [w, l]:
            st[a][kind + ' duels'] += 1
    pending = None
    previous_time = 0.0
    for row in read('events.txt').splitlines():
        if not row.strip() or row.startswith('#'):
            continue
        ti, match, i, t, *tokens = row.split()
        ts = float(ti)
        idx = round(ts * 6)
        if not re.fullmatch('\\d{1,3}:[0-5]\\d(?:\\+\\d+)?', match):
            raise ValueError('Invalid match clock: ' + match)
        if not math.isfinite(ts) or ts < 0 or (not tokens):
            raise ValueError('Invalid event: ' + row)
        tc, _, bc = t.partition('.')
        tc, bc = (int(tc), int(bc or 0))
        if not 0 <= bc <= tc or ts < previous_time:
            raise ValueError('Check contact counts and chronological order: ' + row)
        previous_time = ts
        s = st[i]
        s['Touches'] += tc
        s['Touches in opposition box'] += bc
        e = dict(frame=idx, video=round((idx + 0.5) / 6, 2), clock=match, id=i, team=team(i), player=name(i), action='', related='', touches=tc, box=bc, review='~' in tokens, note='', outcome='', creator='', xG='', xGOT='', depth_m='', offset_m='', distance_m='', angle_deg='', body='', pressure='', placement='', pace='')
        desc = []
        related = []
        complete = False
        attempt = False
        passed = None
        if pending and (pending[1] != i or ts - pending[2] > 4 or 'sub' in row):
            pending = None
        keeper_actions = set()
        for j, tag in enumerate(tokens):
            key, *args = tag.split(':')
            if key in (*KEEPER_TAGS, 'save'):
                if active[team(i)] != i or key in keeper_actions or args or not tc:
                    raise ValueError('Invalid keeper action: ' + row)
                keeper_actions.add(key)
                if key == 'save':
                    if not awaiting_save or awaiting_save[0] != i:
                        raise ValueError('Unmatched save: ' + row)
                    s['Saves inside box'] += awaiting_save[1]
                    awaiting_save = None
                else:
                    s[KEEPER_TAGS[key]] += 1
                    desc.append(KEEPER_TAGS[key].lower())
                    continue
            if key in simple:
                s[simple[key]] += 1
                desc.append({'int': 'interception', 'rec': 'recovery', 'save': 'save', 'clear': 'clearance', 'off': 'offside', 'block': 'shot block'}[key])
            elif key in misc:
                desc.append(misc[key])
                if key == 'miss':
                    attempt = True
            elif len(key) == 2 and key[0] == 'p' and (key[1] in players):
                passed = key[1]
                if not (passed != i and team(passed) == team(i)):
                    raise ValueError('Check passed != i and team(passed) == team(i)')
                attempt = complete = True
                related.append(passed)
                desc.append('pass to ' + name(passed))
            elif key in paired:
                o = args[0]
                related.append(o)
                if not (team(o) == team(i)) == (key in ['throw', 'sub']):
                    raise ValueError("Check (team(o) == team(i)) == (key in ['throw', 'sub'])")
                desc.append(paired[key] + ' ' + name(o))
                if key == 'air':
                    duel(i, o, 'Aerial')
                if key in ('win', 'tackle', 'beat', 'foulby'):
                    duel(i, o)
                if key == 'win':
                    s['Standalone ground wins'] += 1
                    st[o]['Standalone ground losses'] += 1
                if key == 'tackle':
                    s['Tackles'] += 1
                if key in ('beat', 'fail'):
                    s['Dribble attempts'] += 1
                if key == 'beat':
                    s['Dribbles won'] += 1
                    st[o]['Dribbled past'] += 1
                if key in ('lost', 'fail'):
                    s['Dispossessed'] += 1
                if key == 'foulby':
                    s['Was fouled'] += 1
                    st[o]['Fouls committed'] += 1
            elif key in shots:
                x, y, body, pr, pl, pace = args
                if body not in ('head', 'pen', 'foot') or pr not in ('0', '1') or pace not in ('0', '1') or (not (0 <= float(pl) <= 1 and 0 < float(x) <= 120 and (0 <= float(y) <= 50))):
                    raise ValueError('Check shot inputs: ' + row)
                target = key in ('goal', 'saved')
                g, ot, d, a = model(float(x), float(y), body, int(pr), float(pl), int(pace), target)
                if awaiting_save:
                    raise ValueError('Missing save before ' + row)
                if target:
                    keeper = active[next(tm for tm in teams if tm != team(i))]
                    st[keeper]['xGOT faced'] += ot
                    st[keeper]['Goals conceded'] += key == 'goal'
                    if key == 'saved':
                        awaiting_save = (keeper, float(x) <= 16.5 and float(y) <= 20.16)
                s['Shots'] += 1
                s['Shots on target'] += target
                s['Shots off target'] += key in ('wide', 'wood')
                s[xg] += g
                s[xgot] += ot
                if body != 'pen':
                    s['Non-penalty xG'] += g
                s['Goals'] += key == 'goal'
                s['Big chances missed'] += g >= 0.3 and key != 'goal'
                e.update(outcome=key, xG=round(g, 4), xGOT=round(ot, 4), depth_m=x, offset_m=y, distance_m=d, angle_deg=a, body=body, pressure=pr, placement=pl, pace=pace)
                desc.append(dict(goal='GOAL', wood='woodwork', saved='saved', wide='wide', blocked='blocked')[key] + ' · ' + dict(head='header', foot='shot', pen='penalty')[body])
                if pending and body != 'pen':
                    creator = pending[0]
                    st[creator]['Chances created'] += 1
                    st[creator][xa] += g
                    st[creator]['Assists'] += key == 'goal'
                    e['creator'] = name(creator)
                    related.append(creator)
                    events[pending[3]]['action'] += ' · ' + ('assist' if key == 'goal' else 'chance created')
                pending = None
            else:
                if key != '~' and key[0].islower():
                    raise ValueError('unknown token ' + key)
                e['note'] = ' '.join(tokens[j + (key == '~'):])
                break
        if modern:
            if 'dive' in keeper_actions and 'save' not in keeper_actions:
                raise ValueError('Diving save requires save: ' + row)
            if 'gkthrow' in keeper_actions and not (attempt or 'release' in tokens):
                raise ValueError('Keeper throw needs pass outcome: ' + row)
            if {'claim', 'punch'} <= keeper_actions:
                raise ValueError('Separate claims and punches: ' + row)
            if desc and desc[0].startswith('replaced by '):
                if (i in keepers) != (related[0] in keepers) or awaiting_save:
                    raise ValueError('Check goalkeeper change: ' + row)
                if i in keepers:
                    active[team(i)] = related[0]
        if attempt:
            s['Pass attempts'] += 1
            s['Completed passes'] += complete
            if 'long' in tokens:
                s['Long balls attempted'] += 1
                s['Long balls completed'] += complete
            if complete:
                s['Line-breaking passes'] += 'line' in tokens
                s['Passes into final third'] += 'third' in tokens
            pending = (i, passed, ts, len(events)) if complete else None
        if not desc:
            raise ValueError('Missing action: ' + row)
        e['action'] = ' · '.join(desc)
        e['related'] = ''.join(dict.fromkeys(related))
        events.append(e)
    for e in events:
        if 'dispossessed by' in e['action'] or 'failed dribble' in e['action']:
            if not any((v['frame'] == e['frame'] and v['id'] == e['related'] and ('tackled' in v['action']) and (v['related'] == e['id']) for v in events)):
                raise ValueError("Check any((v['frame'] == e['frame'] and v['id'] == e['related'] and ('tackled' in v['action']) and (v['related'] == e['id']) for v in events))")

    def summary(s):
        s['Defensive contributions'] = sum((s[k] for k in ('Tackles', 'Blocks', 'Clearances', 'Interceptions')))
        s['xG + xA'] = s[xg] + s[xa]
        return {k: [s[x] for x in ratios[k]] if k in ratios else round(s[k], 5) if k in floatkeys else s[k] for k in labels}
    totals = {tm: sum((st[i] for i in players if team(i) == tm), Counter()) for tm in teams}
    for tm, t in totals.items():
        if not t['Minutes played'] == 11 * meta['minutes']:
            raise ValueError("Check t['Minutes played'] == 11 * meta['minutes']")
        if not t['Shots on target'] == t['Goals'] + sum((st[i]['Saves'] for i in players if team(i) != tm)):
            raise ValueError("Check t['Shots on target'] == t['Goals'] + sum((st[i]['Saves'] for i in players if team(i) != tm))")
        if not (t['Assists'] <= t['Goals'] and t[xa] <= t[xg] + 1e-09):
            raise ValueError("Check t['Assists'] <= t['Goals'] and t[xa] <= t[xg] + 1e-09")
    for kind in ('Aerial', 'Ground'):
        if not sum((t[kind + ' duels'] - 2 * t[kind + ' wins'] for t in totals.values())) == 0:
            raise ValueError("Check sum((t[kind + ' duels'] - 2 * t[kind + ' wins'] for t in totals.values())) == 0")

    if awaiting_save:
        raise ValueError('Missing keeper save')
    for i in keepers:
        st[i]['Goals prevented'] = st[i]['xGOT faced'] - st[i]['Goals conceded']
    def flat(i, s):
        row = players[i].copy()
        for k, v in summary(s).items():
            if k in ratios:
                n, d = ratios[k]
                row[n], row[d] = v
                row[k + ' %'] = round(100 * v[0] / v[1], 2) if v[1] else ''
            else:
                row[k] = round(v, 3) if k in floatkeys else v
        row['Rating'] = ratings[i]['score'] if ratings[i] else ''
        if modern:
            for k in KEEPER_EXTRA:
                row[k] = round(s[k], 5) if i in keepers else ''
        return row
    validate_score(players, events, meta, totals)
    ratings = {}
    for i, s in st.items():
        values = summary(s)
        keeper_stats = {**values, **{k: s[k] for k in KEEPER_EXTRA}} if i in keepers else None
        ground_duels = s['Standalone ground wins'], s['Standalone ground losses']
        ratings[i] = rate(players[i], values, events, ground_duels=ground_duels,
                          keeper_stats=keeper_stats, detailed_keeper=modern)
    output('players.csv', [flat(i, s) for i, s in st.items()])
    output('events.csv', events)
    stats = {i: summary(s) for i, s in st.items()}
    extra = {}
    for i in keepers:
        stats[i].update({k: st[i][k] for k in KEEPER_EXTRA})
        if not modern:
            stats[i].update(dict.fromkeys(KEEPER_TAGS.values()))
    extra['keeperPanel'] = KEEPER_PANEL
    floatkeys.extend(KEEPER_FLOATS)
    return dict(meta=meta, ratings=ratings, players=players, stats=stats, **extra, teams={tm: summary(t) for tm, t in totals.items()}, groups=groups, events=events, floats=floatkeys)
