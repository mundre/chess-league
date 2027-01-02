"""Deterministic league calculation. No network or third-party dependencies."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import re

DRAWS = {'agreed', 'repetition', 'stalemate', 'insufficient', '50move', 'timevsinsufficient'}
LOSSES = {'checkmated', 'timeout', 'resigned', 'lose', 'abandoned'}
GAME_URL = re.compile(r'https://www\.chess\.com/(?:game/live|live/game)/[0-9]+/?$')


def validate(config):
    roster = config['roster']
    if not isinstance(roster, list) or not all(isinstance(p, str) and re.fullmatch(r'[A-Za-z0-9_-]{2,50}', p) for p in roster):
        raise ValueError('Roster must contain Chess.com usernames')
    if len({p.lower() for p in roster}) != len(roster):
        raise ValueError('Duplicate roster username (case insensitive)')
    if date.fromisoformat(config['start_date']) > date.fromisoformat(config['end_date']):
        raise ValueError('Season ends before it starts')
    ZoneInfo(config['timezone'])


def bounds(config):
    zone = ZoneInfo(config['timezone'])
    start = datetime.combine(date.fromisoformat(config['start_date']), datetime.min.time(), zone)
    end = datetime.combine(date.fromisoformat(config['end_date']) + timedelta(days=1), datetime.min.time(), zone)
    return int(start.timestamp()), int(end.timestamp())


def months(config, now):
    start, end = bounds(config)
    first = datetime.fromtimestamp(start, timezone.utc).date().replace(day=1)
    last = datetime.fromtimestamp(min(end - 1, int(now.timestamp())), timezone.utc).date().replace(day=1)
    while first <= last:
        yield f'{first.year:04d}/{first.month:02d}'
        first = (first.replace(day=28) + timedelta(days=4)).replace(day=1)


def score(game):
    w, b = game['white']['result'], game['black']['result']
    if w == 'win' and b in LOSSES:
        return 1, 0
    if b == 'win' and w in LOSSES:
        return 0, 1
    if w in DRAWS and b in DRAWS:
        return .5, .5
    return None  # Aborted, unfinished, variants and unfamiliar codes never become draws.


GAMES_PER_PAIR = 3

DIVISIONS = {
    'blitz': {'name': 'Blitz', 'time_class': 'blitz', 'controls': ('180', '180+0', '180+2', '300', '300+0')},
    'rapid': {'name': 'Rapid', 'time_class': 'rapid', 'controls': ('600', '600+0', '600+5', '900', '900+0', '900+10')},
}


def calculate(config, games, division='rapid'):
    validate(config)
    settings = DIVISIONS[division]
    roster = {p.lower(): p for p in config['roster']}
    start, end = bounds(config)
    excluded = set(config.get('excluded_games', []))
    eligible = {}
    for g in games:
        try:
            white, black = g['white']['username'].lower(), g['black']['username'].lower()
            url = g['url'].rstrip('/')
            if (white == black or white not in roster or black not in roster
                or not GAME_URL.fullmatch(url) or url in excluded
                or g.get('rated') is not True or g.get('rules') != 'chess'
                or g.get('time_class') != settings['time_class'] or g.get('time_control') not in settings['controls']
                or not start <= g['end_time'] < end or score(g) is None):
                continue
            eligible[url] = {'url': url, 'white': roster[white], 'black': roster[black],
                             'end_time': g['end_time'], 'time_control': g['time_control'], 'white_score': score(g)[0], 'black_score': score(g)[1]}
        except (KeyError, TypeError, AttributeError):
            continue
    selected = {}
    extras = []
    results = []
    for g in sorted(eligible.values(), key=lambda g: (g['end_time'], g['url']), reverse=True):
        key = tuple(sorted((g['white'], g['black'])))
        pair_games = selected.setdefault(key, [])
        if len(pair_games) < GAMES_PER_PAIR:
            pair_games.append(g)
            results.append(g)
        else:
            extras.append(g)
    results.reverse()
    extras.reverse()
    for pair_games in selected.values():
        pair_games.reverse()
    players = list(roster.values())
    fixtures = []
    for i, first in enumerate(players):
        for second in players[i+1:]:
            pair_games = selected.get(tuple(sorted((first, second))), [])
            for slot in range(GAMES_PER_PAIR):
                fixtures.append({'players': [first, second], 'number': slot + 1,
                                 'game': pair_games[slot] if slot < len(pair_games) else None})
    rows = {p: {'player': p, 'played': 0, 'wins': 0, 'draws': 0, 'losses': 0,
                'points': 0, 'head_to_head': 0, 'sonneborn_berger': 0} for p in roster.values()}
    for g in results:
        for color in ('white', 'black'):
            r, s = rows[g[color]], g[f'{color}_score']
            r['played'] += 1
            r['points'] += s
            r['wins' if s == 1 else 'draws' if s == .5 else 'losses'] += 1
    # Mini-league score among all players tied on total points; no recursive reapplication.
    for g in results:
        w, b = rows[g['white']], rows[g['black']]
        for r, opponent, s in ((w, b, g['white_score']), (b, w, g['black_score'])):
            r['sonneborn_berger'] += opponent['points'] * s
            if r['points'] == opponent['points']:
                r['head_to_head'] += s
    standings = sorted(rows.values(), key=lambda r: (-r['points'], -r['head_to_head'], -r['sonneborn_berger'], r['player'].lower()))
    previous = None
    for i, r in enumerate(standings, 1):
        key = (r['points'], r['head_to_head'], r['sonneborn_berger'])
        r['rank'] = standings[i-2]['rank'] if key == previous else i
        r['remaining'] = GAMES_PER_PAIR * max(0, len(roster)-1) - r['played']
        previous = key
    cross = {p: {q: None if p == q else {'points': sum(g['white_score'] if g['white'] == p else g['black_score'] for g in results if {g['white'], g['black']} == {p, q}),
                                         'played': sum({g['white'], g['black']} == {p, q} for g in results)}
                 for q in roster.values()} for p in roster.values()}
    return {'standings': standings, 'fixtures': fixtures, 'results': results, 'crosstable': cross,
            'extra_games': extras, 'total_games': len(fixtures), 'completed_games': len(results)}
