"""FC Tracker rating model v5. Score observed contributions by position."""

# Finishing, creation, distribution, carrying, defending, duels, goalkeeping
PROFILES = {
    "Goalkeeper":          (.75, .60, .70, .40, .60, .65, 1.00),
    "Sweeper keeper":      (.75, .65, 1.05, .55, .85, .75, .95),
    "Sweeper":             (.95, .75, 1.15, .65, 1.45, 1.10, 0),
    "Centre back":         (1.0, .70, .85, .65, 1.40, 1.35, 0),
    "Full back":           (.95, 1.05, .95, 1.05, 1.20, 1.10, 0),
    "Wing back":           (.95, 1.20, 1.00, 1.20, 1.05, 1.00, 0),
    "Defensive midfield":  (.95, .90, 1.20, .85, 1.25, 1.15, 0),
    "Central midfield":    (1.0, 1.10, 1.35, 1.00, .95, 1.00, 0),
    "Wide midfield":       (1.0, 1.20, 1.10, 1.25, .80, .90, 0),
    "Attacking midfield":  (1.1, 1.35, 1.10, 1.10, .65, .80, 0),
    "Winger":              (1.15, 1.20, .85, 1.40, .55, .80, 0),
    "Inside forward":      (1.25, 1.05, .80, 1.25, .55, .85, 0),
    "Second striker":      (1.20, 1.25, .95, 1.10, .50, .85, 0),
    "False nine":          (1.10, 1.30, 1.05, 1.00, .55, .85, 0),
    "Centre forward":      (1.25, 1.10, .85, .95, .50, 1.05, 0),
    "Striker":             (1.35, .90, .70, .85, .45, 1.10, 0),
}
POSITIONS = {
    "Goalkeeper": "GK G",
    "Sweeper keeper": "SK SWK",
    "Sweeper": "SW LIB",
    "Centre back": "CB LCB RCB CCB DC DCL DCR",
    "Full back": "LB RB FB DL DR",
    "Wing back": "LWB RWB WB WBL WBR",
    "Defensive midfield": "CDM DM LDM RDM LCDM RCDM DMC DML DMR",
    "Central midfield": "CM LCM RCM MC MCL MCR",
    "Wide midfield": "LM RM WM ML MR",
    "Attacking midfield": "CAM AM LAM RAM LCAM RCAM AMC AMCL AMCR",
    "Winger": "LW RW W AML AMR",
    "Inside forward": "LF RF IF LIF RIF",
    "Second striker": "SS LSS RSS",
    "False nine": "F9 CF9",
    "Centre forward": "CF LCF RCF FC",
    "Striker": "ST LS RS LST RST CST FW STC",
}
ROLES = {code: name for name, codes in POSITIONS.items() for code in codes.split()}
CATEGORIES = ["Finishing", "Creation", "Passing", "Carrying", "Defending", "Duels", "Keeping"]


def passing_points(stats, *, keeper):
    completed, attempts = stats['Accurate passes']
    long_ok, long_attempts = stats['Accurate long balls']
    short_ok = completed - long_ok
    short_missed = attempts - long_attempts - short_ok
    short_reward = .010 if keeper else .012
    long_reward = .045 if keeper else .035
    distribution = (short_reward * short_ok - .05 * short_missed
                    + long_reward * long_ok - .03 * (long_attempts - long_ok)
                    + .06 * stats['Progressive passes']
                    + .04 * stats['Line-breaking passes'])
    return max(-.65, min(.65 if keeper else .95, distribution))


def keeper_parts(stats, role, *, detailed):
    saves = stats['Saves']
    clean = stats['Minutes played'] >= 60 and not stats['Goals conceded'] and saves > 0
    weight = PROFILES[role][-1]
    parts = {
        'Penalty saves': .85 * stats['Penalty saves'],
        'Goals prevented': .85 * stats['Goals prevented'],
        'Saves': min(.45, .055 * saves),
        'Clean sheet': .15 if clean else 0,
    }
    if detailed:
        parts.update({
            'Diving saves': .35 * (stats['Diving save'] - stats['Diving penalty saves']),
            'Save difficulty': min(.20, .02 * stats['Saves inside box']),
            'High claims and punches': min(.30, .08 * stats['High claim'] + .04 * stats['Punches']),
            'Sweeping': min(.35, (.12 if role == 'Sweeper keeper' else .09) * stats['Acted as sweeper']),
        })
    return {key: value * weight for key, value in parts.items()}


def rate(player, stats, events, *, ground_duels, keeper_stats=None, detailed_keeper=False):
    """Use on-field events, including the order of same-minute substitutions."""
    role = ROLES[player['role']]
    pid = player['id']
    active = int(player['start']) == 0
    seen = False
    conceded = 0
    shot_execution = 0.0
    penalty_finishing = 0.0
    penalty_goals = 0
    box_contacts = 0
    for event in events:
        if event['action'].startswith('replaced by '):
            if event['id'] == pid:
                active = False
            if event['related'] == pid:
                active = True
            continue
        if not active or event['action'] == 'unresolved play':
            continue
        involved = event['id'] == pid or pid in event['related']
        seen = seen or involved
        if event['team'] != player['team'] and event['outcome'] == 'goal':
            conceded += 1
        if event['id'] != pid:
            continue
        if event['body'] == 'pen':
            goal = event['outcome'] == 'goal'
            penalty_goals += goal
            penalty_finishing += .45 * (goal - event['xG'])
        elif event['outcome'] in ('goal', 'saved'):
            shot_execution += .25 * (event['xGOT'] - event['xG'])
        elif not event['outcome']:
            box_contacts += event['box']
    keeper = keeper_stats is not None
    if not seen and not (keeper and conceded):
        return None
    ground_won, ground_lost = ground_duels
    aerial, aerial_total = stats['Aerial duels won']
    clean = stats['Minutes played'] >= 60 and not conceded
    base = [
        1.2 * (stats['Goals'] - penalty_goals) + .5 * penalty_goals - .60 * stats['Non-penalty xG']
        + shot_execution + penalty_finishing,
        .45 * stats['Expected assists (xA)'] + .05 * stats['Chances created'],
        passing_points(stats, keeper=keeper),
        .16 * stats['Successful dribbles'][0] - .13 * stats['Dispossessed'],
        .15 * stats['Tackles'] + .22 * stats['Blocks'] + .18 * stats['Interceptions']
        + .07 * stats['Recoveries'] + .055 * stats['Clearances'] - .11 * stats['Dribbled past']
        + (.14 if clean and role in ('Centre back', 'Full back', 'Wing back', 'Sweeper', 'Defensive midfield') else 0),
        .055 * (ground_won - ground_lost) + .09 * aerial
        - .055 * (aerial_total - aerial) - .10 * stats['Fouls committed'] + .055 * stats['Was fouled'],
    ]
    weights = PROFILES[role]
    parts = {key: value * weight for key, value, weight in zip(CATEGORIES, base, weights)}
    for label, bonus in [('Assists', .8), ('Big chances created', .45),
                         ('Clearances off the line', 1.), ('Last-man tackles', .7),
                         ('Penalties won', .75), ('Penalties conceded', -.65)]:
        if stats[label]:
            parts[label] = bonus * stats[label]
    if stats['Progressive carries']:
        parts['Progressive carries'] = min(.36, .09 * stats['Progressive carries']) * weights[3]
    keeping = keeper_parts(keeper_stats, role, detailed=detailed_keeper) if keeper else {}
    if keeper:
        parts.update(keeping)
    else:
        parts['Box involvement'] = min(.24, .025 * box_contacts) * weights[0]
        parts['Offsides'] = -.05 * stats['Offsides'] * weights[0]
    parts = {key: round(value, 4) for key, value in parts.items()}
    score = max(1, min(10, 6 + sum(parts.values())))
    # Group the same contributions for the report without scoring them twice.
    buckets = {
        'Shooting': ('Finishing', 'Box involvement', 'Offsides'),
        'Passing': ('Passing', 'Creation', 'Assists', 'Big chances created'),
        'Dribbling': ('Carrying', 'Progressive carries', 'Penalties won'),
        'Defending': ('Defending', 'Duels', 'Clearances off the line', 'Last-man tackles', 'Penalties conceded'),
        'Goalkeeping': tuple(keeping),
    }
    breakdown = {key: round(sum(parts.get(k, 0) for k in keys), 4)
                 for key, keys in buckets.items() if keys}
    return dict(score=round(score, 1), role=role, parts=parts, breakdown=breakdown)
