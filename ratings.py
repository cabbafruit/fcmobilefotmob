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


def rate(player, stats, events):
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
    if not seen:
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
    score = max(1, min(10, 6 + sum(parts.values())))
    return dict(score=round(score, 1), role=role, parts=parts)
