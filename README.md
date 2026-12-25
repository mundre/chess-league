# Khukuri Chess Club

Automated [Chess.com club](https://www.chess.com/club/khukuri-chess-club) league. Website: https://mundre.github.io/chess-league/

**Season:** November 28, 2026 through March 31, 2027, inclusive in `America/Los_Angeles`. **Games:** rated standard rapid, 15+0 or 15+10 (15 minutes with either 0 or 10 seconds added per move). **Format:** double round robin, two games per opponent with random colors, flexible scheduling.

## Player quick start

| Setting | League rule |
| --- | --- |
| Season | November 28, 2026–March 31, 2027, inclusive, Pacific time |
| Game type | Rated Standard Rapid on Chess.com |
| Accepted clocks | **15+0** (15 minutes, no increment) or **15+10** (15 minutes, 10 seconds added per move) |
| Colors | Choose **Random** for every challenge; the same color twice is allowed |
| Games per opponent | **Two in total**, combining both accepted time controls |
| Official results | The first two eligible completed games between each pair count |
| League table | [Standings, fixtures, results and crosstable](https://mundre.github.io/chess-league/) |
| Updates | Automatic refresh scheduled every 15 minutes; publication may be delayed |

Agree on either accepted clock with your opponent before sending the challenge. You may play both games at 15+0, both at 15+10, or one of each. There is no separate two-game allowance for each clock. Complete both games before the season cutoff; no score submission is needed.

For practice, use a time control **other than both 15+0 and 15+10**, since either accepted clock can automatically count toward the league.

## Enable GitHub Pages (one time)

1. Open [Settings → Pages](https://github.com/mundre/chess-league/settings/pages).
2. Under **Build and deployment → Source**, select **GitHub Actions**.
3. Open [Actions](https://github.com/mundre/chess-league/actions), enable workflows if asked, select **Refresh league and deploy Pages**, and click **Run workflow** on `main`.
4. Wait for both refresh and deploy jobs to pass. Open https://mundre.github.io/chess-league/ . A 404 before the first successful deployment is expected.

No Chess.com keys or passwords are needed. The workflow uses the built-in `GITHUB_TOKEN` and declares contents-write and Pages-write permissions. If repository policy blocks these, an administrator must permit them. If refresh passes but deploy says Pages is not enabled, perform steps 1–3. Use GitHub Actions as the Pages source, not a branch.

## Automatic player enrollment

Invite players to [Khukuri Chess Club on Chess.com](https://www.chess.com/club/khukuri-chess-club). Every successful refresh reads **all three** public membership groups (weekly, monthly and all-time), deduplicates usernames, and adds new members to the season roster automatically. No manual GitHub edit is needed.

- `roster_mode: "club_auto_add"` in `league.json` enables automatic enrollment.
- New players get fixtures immediately on the next successful refresh, and eligible games are backfilled to the season start.
- The first two eligible 15+0 / 15+10 games per pair count, including games played before enrollment within the season dates.
- Once enrolled, a player stays in `roster` even if they leave the club. This preserves their games and opponents' scores.
- Malformed, empty, or unavailable membership responses fail the refresh and preserve the last successful roster and site. Chess.com caches membership data, so enrollment may lag behind joining.
- To freeze enrollment, change `roster_mode` to `manual`. The explicit `roster` remains available for organizer corrections. Removing a player recalculates results, so avoid doing so after play starts.
- The workflow persists both `league.json` and generated data. GitHub Actions already runs the job; NucBox is not required.

## How members play

Arrange a game with each roster opponent. Send a direct Chess.com challenge with **Standard**, **Rated**, **15 minutes**, **0 or 10 seconds increment**, and **Random** color. Play both games before the deadline; the same color may occur twice. No tournament registration or score submission is needed.

The **first two eligible completed games between each pair, regardless of colors,** count. Select Random color in each Chess.com challenge; the API reports actual colors but cannot verify how the challenge color was selected. All qualifying public games between roster members can count, including games outside the club. For practice, avoid both 15+0 and 15+10; use another time control. Later games beyond the first two do not replace results. Games are ordered by completion timestamp, then URL for deterministic ties. Aborted games and unrecognized result combinations do not count.

Eligibility uses **completion time**, not start time: `2026-11-28T08:00:00Z <= end_time < 2027-04-01T07:00:00Z`. March 31 Pacific games finishing on April 1 UTC are included; games finishing after midnight Pacific are excluded.

## Scoring and corrections

Win 1, draw ½, loss 0. Tiebreaks: total points, then head-to-head points among **all players tied on total points** (one mini-league pass), then Sonneborn–Berger (opponents' points multiplied by your score against them). Exact ties share a rank, with alphabetical display order. Tiebreaks are provisional until all games finish. Unplayed fixtures have no automatic forfeits.

To exclude a game, add its canonical replay URL to `excluded_games` in `league.json`, without a trailing slash, and commit. The next eligible game for that pair is selected. Corrections are public in Git history.

The website includes standings, per-player W/D/L and remaining games, fixtures, replay-linked results, player filters, progress, and a crosstable.

## Refresh and reliability

- Actions requests monthly game archives **serially** at minutes 7, 22, 37, and 52 each hour (15-minute intervals). Pushes and manual runs also refresh.
- It checks all season months through now, including the April UTC tail. This backfills late API publication and newly enrolled club members. It also automatically enrolls new club members while retaining existing season participants.
- Every response must succeed and validate before generated data is replaced. Transient failures retry; persistent failures fail the run, preserving the last successful site and timestamp. Check Actions for failures.
- The workflow commits the last successful data and deploys `docs/` directly via Pages Actions. The data commit uses `[skip ci]`; deployment happens in the same workflow. Successful refresh commits maintain repository activity during the season.
- The browser reloads published JSON every five minutes, preserves the selected view/filter, and flags data over one hour old. This is not real-time: GitHub schedules may be delayed or dropped, and Chess.com caches responses.
- Scheduled API fetch/deploy stops three days after the cutoff: April 4, 2027 at 12:00 a.m. Pacific. Pushes/manual runs still work. GitHub can disable public-repository schedules after 60 days without repository activity; re-enable in Actions if needed.
- No external packages, server, database, or secrets are required. Usernames and game links are public.

References: [Chess.com API](https://www.chess.com/news/view/published-data-api), [GitHub schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), [Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## Local development

Python 3.12+ with timezone data; standard library only.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/refresh.py
python3 -m http.server 8000 --directory docs
```

Visit http://localhost:8000 . `scripts/league.py` contains pure calculations. `scripts/refresh.py` fetches and atomically writes `docs/data/league.json`. The frontend needs no build step. `--offline-games response.json` accepts a saved monthly API response for local debugging; do not publish synthetic data as real results.
