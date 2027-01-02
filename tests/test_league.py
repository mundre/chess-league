import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, MagicMock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from league import bounds, calculate, months, score
from refresh import refresh, fetch
CONFIG = {'roster':['Alice','Bob','Carol'], 'name':'Test', 'timezone':'America/Los_Angeles', 'start_date':'2026-11-28','end_date':'2027-03-31','excluded_games':[]}
START, END = bounds(CONFIG)
def game(number=1, white='Alice', black='Bob', wr='win', br='resigned', end=START):
    return {'url':f'https://www.chess.com/game/live/{number}', 'white':{'username':white,'result':wr},'black':{'username':black,'result':br},'end_time':end,'time_control':'900','time_class':'rapid','rated':True,'rules':'chess'}
class LeagueTests(unittest.TestCase):
    def test_pacific_boundaries(self):
        self.assertEqual(START, int(datetime(2026,11,28,8,tzinfo=timezone.utc).timestamp()))
        self.assertEqual(END, int(datetime(2027,4,1,7,tzinfo=timezone.utc).timestamp()))
        for t,expected in [(START-1,0),(START,1),(END-1,1),(END,0)]:
            self.assertEqual(calculate(CONFIG,[game(end=t)])['completed_games'],expected)
    def test_filters(self):
        for field,value in [('time_control','1200'),('time_control','1200+0'),('time_control','900+1'),('time_control','900+5'),('time_control','900+15'),('time_control','600+10'),('rated',False),('rated','true'),('rules','chess960'),('time_class','blitz'),('url','javascript:alert(1)')]:
            g=game();g[field]=value
            with self.subTest(field=field,value=value): self.assertEqual(calculate(CONFIG,[g])['completed_games'],0)
        self.assertEqual(calculate(CONFIG,[game(white='Outsider')])['completed_games'],0)
        self.assertEqual(calculate(CONFIG,[game(black='Alice')])['completed_games'],0)
        for control in ('900', '900+0', '900+10'):
            with self.subTest(control=control):
                g=game();g['time_control']=control
                self.assertEqual(calculate(CONFIG,[g])['completed_games'],1)
    def test_mixed_time_controls_share_pair_limit(self):
        games=[game(i+1,end=START+i) for i in range(3)]
        games[1]['time_control']='900+10'
        result=calculate(CONFIG,games)
        self.assertEqual([g['url'] for g in result['results']], [games[0]['url'],games[1]['url']])
        self.assertEqual(len(result['extra_games']),1)
    def test_first_two_same_color_and_deduplication(self):
        early=game(2,white='alice',black='BOB',end=START+10);later=game(3,end=START+20)
        reverse=game(4,white='Bob',black='Alice',end=START+30)
        result=calculate(CONFIG,[later,early,reverse,copy.deepcopy(early)])
        self.assertEqual([g['url'] for g in result['results']],[early['url'],later['url']])
        self.assertEqual(len(result['extra_games']),1)
        self.assertEqual(result['total_games'],6)
        self.assertEqual(result['crosstable']['Alice']['Bob'],{'points':2,'played':2})
        self.assertIsNone(result['crosstable']['Alice']['Alice'])
        pair = [f for f in result['fixtures'] if f['players'] == ['Alice','Bob']]
        self.assertEqual([f['number'] for f in pair], [1,2])
        self.assertTrue(all(f['game'] for f in pair))
        remaining = [f for f in result['fixtures'] if f['players'] == ['Alice','Carol']]
        self.assertTrue(all(f['game'] is None for f in remaining))
        self.assertEqual(result['standings'][0]['remaining'],2)
    def test_first_two_opposite_colors(self):
        games=[game(1),game(2,white='Bob',black='Alice',end=START+1),game(3,end=START+2)]
        data=calculate(CONFIG,games)
        self.assertEqual([g['url'] for g in data['results']],[games[0]['url'],games[1]['url']])
        self.assertEqual(data['crosstable']['Alice']['Bob'],{'points':1,'played':2})
    def test_exclusion(self):
        config=copy.deepcopy(CONFIG);config['excluded_games']=[game()['url']]
        self.assertEqual(calculate(config,[game(),game(2)])['results'][0]['url'],game(2)['url'])
    def test_codes(self):
        for code in ['agreed','repetition','stalemate','insufficient','50move','timevsinsufficient']:
            self.assertEqual(score(game(wr=code,br=code)),(.5,.5))
        for code in ['checkmated','timeout','resigned','lose','abandoned']:
            self.assertEqual(score(game(br=code)),(1,0));self.assertEqual(score(game(wr=code,br='win')),(0,1))
        for wr,br in [('aborted','aborted'),('unknown','unknown'),('win','win'),('win','agreed'),('resigned','resigned')]:
            self.assertIsNone(score(game(wr=wr,br=br)))
    def test_tiebreaks(self):
        games=[game(1),game(2,white='Bob',black='Carol'),game(3,white='Carol',black='Alice')]
        rows=calculate(CONFIG,games)['standings']
        self.assertEqual([r['rank'] for r in rows],[1,1,1])
        self.assertEqual([r['head_to_head'] for r in rows],[1,1,1])
        self.assertEqual([r['sonneborn_berger'] for r in rows],[1,1,1])
        self.assertEqual(sum(r['points'] for r in rows),3)
        rows=calculate(CONFIG,games[:2])['standings']
        self.assertEqual([r['player'] for r in rows],['Alice','Bob','Carol'])
        self.assertEqual([r['head_to_head'] for r in rows],[1,0,0])
        self.assertEqual(rows[0]['wins'],1);self.assertEqual(rows[0]['remaining'],3)
    def test_draw(self):
        rows=calculate(CONFIG,[game(wr='agreed',br='agreed')])['standings']
        self.assertEqual(rows[0]['points'],.5);self.assertEqual(rows[0]['draws'],1)
        self.assertEqual(rows[0]['sonneborn_berger'],.25)
    def test_months(self):
        self.assertEqual(list(months(CONFIG,datetime(2027,4,2,tzinfo=timezone.utc))),['2026/11','2026/12','2027/01','2027/02','2027/03','2027/04'])
        self.assertEqual(list(months(CONFIG,datetime(2026,11,28,tzinfo=timezone.utc))),['2026/11'])
        self.assertEqual(list(months(CONFIG,datetime(2026,10,1,tzinfo=timezone.utc))),[])
    def test_roster(self):
        config=copy.deepcopy(CONFIG);config['roster']=['Alice','alice']
        with self.assertRaises(ValueError): calculate(config,[])
        config['roster']=['Alice'];self.assertEqual(calculate(config,[])['total_games'],0)
        config['roster']=[];self.assertEqual(calculate(config,[])['standings'],[])
    def test_roster_backfill(self):
        config=copy.deepcopy(CONFIG);config['roster']=['Alice']
        self.assertEqual(calculate(config,[game()])['completed_games'],0)
        config['roster'].append('Bob');self.assertEqual(calculate(config,[game()])['completed_games'],1)
    def test_refresh_fails_closed(self):
        calls=[]
        def get(url):
            calls.append(url)
            if len(calls)==2: raise RuntimeError('API unavailable')
            return {'games':[game()]}
        with self.assertRaises(RuntimeError): refresh(CONFIG,datetime(2026,11,29,tzinfo=timezone.utc),get)
        with self.assertRaises(ValueError): refresh(CONFIG,datetime(2026,11,29,tzinfo=timezone.utc),lambda url:{})
        data=refresh(CONFIG,datetime(2026,11,29,tzinfo=timezone.utc),lambda url:{'games':[game()]})
        self.assertEqual(data['completed_games'],1);self.assertEqual(len(data['sources']),3)
    def test_retry(self):
        import urllib.error
        response=MagicMock();response.__enter__.return_value.read.return_value=b'{"games":[]}'
        with patch('refresh.urllib.request.urlopen',side_effect=[urllib.error.HTTPError('url',429,'busy',{},None),response]) as request, patch('refresh.time.sleep'):
            self.assertEqual(fetch('https://api.chess.com/pub/player/alice/games/2026/11'),{'games':[]});self.assertEqual(request.call_count,2)
if __name__=='__main__': unittest.main()
