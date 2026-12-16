"""FC Tracker v2. Role multipliers applied to identical underlying event values."""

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


def keeper_parts(stats, role):
    """Keeper v1. Use full-precision shot values and bounded action bonuses."""
    saves = stats['Saves']
    completed, attempts = stats['Accurate passes']
    long_ok, long_total = stats['Accurate long balls']
    short_ok = completed - long_ok
    short_miss = attempts - long_total - short_ok
    distribution = (.012 * short_ok - .075 * short_miss
                    + .045 * long_ok - .025 * (long_total - long_ok))
    clean = stats['Minutes played'] >= 60 and not stats['Goals conceded'] and saves > 0
    return {
        'Passing': max(-.65, min(.55, distribution)) * PROFILES[role][2],
        'Goals prevented': .85 * stats['Goals prevented'],
        'Saves': min(.60, .08 * saves),
        'Save difficulty': min(.25, .035 * stats['Diving save'] + .025 * stats['Saves inside box']),
        'Clean sheet': .15 if clean else 0,
        'High claims and punches': min(.35, .08 * stats['High claim'] + .04 * stats['Punches']),
        'Sweeping': min(.40, (.12 if role == 'Sweeper keeper' else .09) * stats['Acted as sweeper']),
    }


def rate(player, stats, events, *, keeper_stats=None):
    """Use on-field events, including the order of same-minute substitutions."""
    role = ROLES[player['role']]
    pid = player['id']
    active = int(player['start']) == 0
    seen = False
    conceded = 0
    faced = 0.0
    for event in events:
        if event['action'].startswith('replaced by '):
            if event['id'] == pid:
                active = False
            if event['related'] == pid:
                active = True
            continue
        if not active:
            continue
        if (event['id'] == pid or pid in event['related']) and event['action'] != 'unresolved play':
            seen = True
        if event['team'] != player['team'] and event['outcome']:
            faced += event['xGOT']
            conceded += event['outcome'] == 'goal'
    if not seen and not (keeper_stats is not None and conceded):
        return None
    goals = stats['Goals']
    on_target = stats['Shots on target']
    passing, attempts = stats['Accurate passes']
    ground, ground_total = stats['Ground duels won']
    aerial, aerial_total = stats['Aerial duels won']
    clean = stats['Minutes played'] >= 60 and not conceded
    base = [
        1.14 * goals + .14 * (on_target - goals)
        - .52 * stats['Expected goals (xG)'] - .18 * stats['Big chances missed'],
        .60 * stats['Assists'] + .55 * stats['Expected assists (xA)'] + .09 * stats['Chances created'],
        .022 * passing - .072 * (attempts - passing)
        + .066 * stats['Line-breaking passes'] + .04 * stats['Passes into final third'],
        .14 * stats['Successful dribbles'][0] - .17 * stats['Dispossessed'],
        .14 * stats['Tackles'] + .22 * stats['Blocks'] + .16 * stats['Interceptions']
        + .055 * (stats['Clearances'] + stats['Recoveries']) - .12 * stats['Dribbled past']
        + (.16 if clean and role in ('Centre back', 'Full back', 'Wing back', 'Sweeper') else 0),
        .04 * ground - .05 * (ground_total - ground) + .085 * aerial
        - .065 * (aerial_total - aerial) - .12 * stats['Fouls committed'] + .04 * stats['Was fouled'],
        .135 * stats['Saves'] + .66 * (faced - conceded) + (.20 if clean and stats['Saves'] else 0),
    ]
    parts = {key: round(value * weight, 4)
             for key, value, weight in zip(CATEGORIES, base, PROFILES[role])}
    if keeper_stats is not None:
        del parts['Keeping']
        parts.update({k: round(v, 4) for k, v in keeper_parts(keeper_stats, role).items()})
    score = max(1, min(10, 6 + sum(parts.values())))
    return dict(score=round(score, 1), role=role, parts=parts)
