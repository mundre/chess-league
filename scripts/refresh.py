"""Serial Chess.com API refresh, atomic last-good data, static site generation."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
from league import calculate, months, validate, bounds, DIVISIONS

ROOT = Path(__file__).resolve().parents[1]
AGENT = 'KhukuriChessLeague/1.0 (+https://github.com/mundre/chess-league)'


def fetch(url):
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': AGENT, 'Accept': 'application/json'})
            with urllib.request.urlopen(request, timeout=45) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(min(30, 2 ** (attempt + 1)))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def sync_roster(config, get=fetch):
    """Enroll club members; keep prior participants so leaving cannot erase scores."""
    config = copy.deepcopy(config)
    if config.get('roster_mode', 'manual') != 'club_auto_add':
        return config, None
    url = f"https://api.chess.com/pub/club/{config['club']}/members"
    payload = get(url)
    groups = ('weekly', 'monthly', 'all_time')
    if not isinstance(payload, dict) or any(not isinstance(payload.get(k), list) for k in groups):
        raise ValueError('Invalid club membership response; preserving last successful data')
    members = []
    for group in groups:
        for member in payload[group]:
            if not isinstance(member, dict) or not isinstance(member.get('username'), str):
                raise ValueError('Invalid club member; preserving last successful data')
            members.append(member['username'])
    if not members:
        raise ValueError('Empty club membership response; preserving last successful data')
    # Validate all incoming names before making any roster changes.
    unique = {name.lower(): name for name in members}
    validate({**config, 'roster': list(unique.values())})
    known = {name.lower() for name in config['roster']}
    config['roster'].extend(sorted((name for key, name in unique.items() if key not in known), key=str.lower))
    config['roster_source'] = 'Automatically enroll Chess.com club members; retain all enrolled season players.'
    validate(config)
    return config, url


def refresh(config, now, get=fetch):
    validate(config)
    config, roster_url = sync_roster(config, get)
    games = []
    requested = [roster_url] if roster_url else []
    for player in config['roster']:
        for month in months(config, now):
            url = f'https://api.chess.com/pub/player/{player.lower()}/games/{month}'
            payload = get(url)
            if not isinstance(payload, dict) or not isinstance(payload.get('games'), list):
                raise ValueError(f'Invalid games response: {url}')
            games.extend(payload['games'])
            requested.append(url)
    boards = {key: calculate(config, games, key) for key in DIVISIONS}
    start, end = bounds(config)
    return {'config': config, 'updated_at': now.isoformat(), 'sources': requested,
            'start_time': start, 'end_time': end, 'leaderboards': boards,
            **boards['rapid']}


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2) + '\n')
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--offline-games', type=Path, help='Use a saved API response for local verification')
    args = parser.parse_args()
    config = json.loads((ROOT / 'league.json').read_text())
    get = fetch if args.offline_games is None else lambda url: json.loads(args.offline_games.read_text())
    if args.offline_games and config.get('roster_mode') == 'club_auto_add':
        parser.error('--offline-games requires roster_mode manual; automatic enrollment needs a live club response')
    data = refresh(config, datetime.now(timezone.utc), get)
    # No writes occur until every API response and calculation succeeds.
    write_atomic(ROOT / 'league.json', data['config'])
    write_atomic(ROOT / 'docs/data/league.json', data)
    print(f"Refreshed {len(data['config']['roster'])} players; Blitz {data['leaderboards']['blitz']['completed_games']}, Rapid {data['leaderboards']['rapid']['completed_games']} completed games")


if __name__ == '__main__':
    main()
