# Khukuri Chess Club · Blitz & Rapid

[League website: standings, fixtures, results and rules](https://mundre.github.io/chess-league/) · [Chess.com club](https://www.chess.com/club/khukuri-chess-club)

## Season and player rules

**January 1, 2027–May 31, 2027**, inclusive, Pacific time (`America/Los_Angeles`).

| Leaderboard | Accepted rated Standard clocks |
| --- | --- |
| **Blitz** | **3+0**, **3+2**, **5+0** |
| **Rapid** | **10+0**, **10+5**, **15+0**, **15+10** |

A clock such as 3+2 means three minutes per player with two seconds added after each move.

- Play other enrolled club members on Chess.com; choose **Standard**, **Rated**, an accepted clock, and **Random** colors.
- Each category has its own standings, fixtures, results and crosstable. Scores never transfer between categories.
- Play **two games per opponent in each category**. The first two eligible completed games across that category's accepted clocks count, even if both have the same colors. You may mix clocks within a category; there is no separate two-game allowance per clock.
- Win **1**, draw **½**, loss **0**. Ties use head-to-head among players tied on points, then Sonneborn–Berger. Exact ties share rank. No automatic forfeits.
- All games must finish within the season: `2027-01-01T08:00:00Z <= end_time < 2027-06-01T07:00:00Z`. May 31 Pacific games finishing on June 1 UTC count until midnight Pacific.
- No score submission is needed. Avoid **all listed clocks** for practice against members, since qualifying games count automatically.
- Completed games from the previous season, before January 1, are excluded.

Both leaderboards and the rules appear on the same website. Select **Blitz** or **Rapid** to inspect that category's fixtures, results and progress.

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
- The first two eligible games per pair in each category count, including games played before enrollment within the season dates.
- Once enrolled, a player stays in `roster` even if they leave the club. This preserves their games and opponents' scores.
- Malformed, empty, or unavailable membership responses fail the refresh and preserve the last successful roster and site. Chess.com caches membership data, so enrollment may lag behind joining.
- To freeze enrollment, change `roster_mode` to `manual`. The explicit `roster` remains available for organizer corrections. Removing a player recalculates results, so avoid doing so after play starts.
- The workflow persists both `league.json` and generated data. GitHub Actions already runs the job; NucBox is not required.

## Scoring and corrections

Win 1, draw ½, loss 0. Tiebreaks: total points, then head-to-head points among **all players tied on total points** (one mini-league pass), then Sonneborn–Berger (opponents' points multiplied by your score against them). Exact ties share a rank, with alphabetical display order. Tiebreaks are provisional until all games finish. Unplayed fixtures have no automatic forfeits.

To exclude a game, add its canonical replay URL to `excluded_games` in `league.json`, without a trailing slash, and commit. The next eligible game for that pair is selected. Corrections are public in Git history.

The website includes standings, per-player W/D/L and remaining games, fixtures, replay-linked results, player filters, progress, and a crosstable.

## Refresh and reliability

- Actions requests monthly game archives **serially** at minutes 7, 22, 37, and 52 each hour (15-minute intervals). Pushes and manual runs also refresh.
- It checks all season months through now, including the June UTC tail. This backfills late API publication and newly enrolled club members. It also automatically enrolls new club members while retaining existing season participants.
- Every response must succeed and validate before generated data is replaced. Transient failures retry; persistent failures fail the run, preserving the last successful site and timestamp. Check Actions for failures.
- The workflow commits the last successful data and deploys `docs/` directly via Pages Actions. The data commit uses `[skip ci]`; deployment happens in the same workflow. Successful refresh commits maintain repository activity during the season.
- The browser reloads published JSON every five minutes, preserves the selected view/filter, and flags data over one hour old. This is not real-time: GitHub schedules may be delayed or dropped, and Chess.com caches responses.
- Scheduled API fetch/deploy stops three days after the cutoff: June 4, 2027 at 12:00 a.m. Pacific. Pushes/manual runs still work. GitHub can disable public-repository schedules after 60 days without repository activity; re-enable in Actions if needed.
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
