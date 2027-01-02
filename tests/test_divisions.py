import copy
from datetime import datetime,timezone
import unittest
from test_league import CONFIG,game
from league import calculate,bounds,months
from refresh import refresh

class DivisionTests(unittest.TestCase):
    def config(self): return {**copy.deepcopy(CONFIG),'start_date':'2027-01-01','end_date':'2027-05-31'}
    def sample(self,clock,category,number=1):
        g=game(number,end=bounds(self.config())[0]);g['time_class']=category;g['time_control']=clock;return g
    def test_all_clocks_and_category_isolation(self):
        for category,controls in [('blitz',['180','180+0','180+2','300','300+0']),('rapid',['600','600+0','600+5','900','900+0','900+10'])]:
            for clock in controls:
                g=self.sample(clock,category)
                with self.subTest(clock=clock):
                    self.assertEqual(calculate(self.config(),[g],category)['completed_games'],1)
                    other='rapid' if category=='blitz' else 'blitz'
                    self.assertEqual(calculate(self.config(),[g],other)['completed_games'],0)
    def test_unlisted_clocks_and_wrong_class(self):
        for clock,category in [('180+1','blitz'),('300+2','blitz'),('60','bullet'),('600+10','rapid'),('1200','rapid'),('180','rapid'),('600','blitz')]:
            for board in ['blitz','rapid']:
                self.assertEqual(calculate(self.config(),[self.sample(clock,category)],board)['completed_games'],0)
    def test_each_format_keeps_its_latest_three(self):
        games = []
        for category, clocks in {
            'blitz': ['180', '180+2', '300', '180'],
            'rapid': ['600', '900+10', '900', '600+5'],
        }.items():
            for index, clock in enumerate(clocks):
                match = self.sample(clock, category, len(games) + 1)
                match['end_time'] += index
                if index == 0:
                    match['white']['result'] = 'resigned'
                    match['black']['result'] = 'win'
                games.append(match)
        data = refresh(self.config(), datetime(2027, 1, 2, tzinfo=timezone.utc),
                       lambda url: {'games': list(reversed(games))})
        for category, expected in [('blitz', games[1:4]), ('rapid', games[5:8])]:
            board = data['leaderboards'][category]
            self.assertEqual([g['url'] for g in board['results']], [g['url'] for g in expected])
            self.assertEqual(len(board['extra_games']), 1)
            self.assertEqual(board['standings'][0]['points'], 3)
            self.assertEqual(board['crosstable']['Alice']['Bob'], {'points': 3, 'played': 3})

    def test_new_season_pacific_and_utc_tail(self):
        start,end=bounds(self.config())
        self.assertEqual(start,int(datetime(2027,1,1,8,tzinfo=timezone.utc).timestamp()))
        self.assertEqual(end,int(datetime(2027,6,1,7,tzinfo=timezone.utc).timestamp()))
        for stamp,count in [(start-1,0),(start,1),(end-1,1),(end,0)]:
            g=self.sample('600','rapid');g['end_time']=stamp
            self.assertEqual(calculate(self.config(),[g])['completed_games'],count)
        self.assertEqual(list(months(self.config(),datetime(2027,7,1,tzinfo=timezone.utc))),['2027/01','2027/02','2027/03','2027/04','2027/05','2027/06'])
