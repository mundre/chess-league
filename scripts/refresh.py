"""Serial Chess.com API refresh, atomic last-good data, static site generation."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
from league import calculate, months, validate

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


def refresh(config, now, get=fetch):
    validate(config)
    games = []
    requested = []
    for player in config['roster']:
        for month in months(config, now):
            url = f'https://api.chess.com/pub/player/{player.lower()}/games/{month}'
            payload = get(url)
            if not isinstance(payload, dict) or not isinstance(payload.get('games'), list):
                raise ValueError(f'Invalid games response: {url}')
            games.extend(payload['games'])
            requested.append(url)
    return {'config': config, 'updated_at': now.isoformat(), 'sources': requested,
            **calculate(config, games)}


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
    data = refresh(config, datetime.now(timezone.utc), get)
    # No writes occur until every API response and calculation succeeds.
    write_atomic(ROOT / 'docs/data/league.json', data)
    print(f"Refreshed {len(config['roster'])} players; {data['completed_games']}/{data['total_games']} games")


if __name__ == '__main__':
    main()
