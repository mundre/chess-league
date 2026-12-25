import copy
from datetime import datetime, timezone
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh import refresh, sync_roster
from test_league import CONFIG, game

class RosterSyncTests(unittest.TestCase):
    def config(self):
        return {**copy.deepcopy(CONFIG), 'club':'khukuri-chess-club', 'roster':['Alice'], 'roster_mode':'club_auto_add'}
    def test_all_groups_dedup_and_keep_departed(self):
        config=self.config()
        config['roster'].append('FormerMember')
        payload={'weekly':[{'username':'ALICE'}], 'monthly':[{'username':'Bob'}], 'all_time':[{'username':'bob'},{'username':'Carol'}]}
        result,url=sync_roster(config,lambda url:payload)
        self.assertEqual(result['roster'],['Alice','FormerMember','bob','Carol'])
        self.assertEqual(config['roster'],['Alice','FormerMember'])
        self.assertTrue(url.endswith('/club/khukuri-chess-club/members'))
    def test_auto_enrollment_backfills_and_builds_fixtures(self):
        config=self.config();calls=[]
        def get(url):
            calls.append(url)
            return {'weekly':[{'username':'Alice'},{'username':'Bob'}],'monthly':[],'all_time':[]} if url.endswith('/members') else {'games':[game()]}
        result=refresh(config,datetime(2026,11,29,tzinfo=timezone.utc),get)
        self.assertEqual(result['config']['roster'],['Alice','Bob'])
        self.assertEqual(result['total_games'],2)
        self.assertEqual(result['completed_games'],1)
        self.assertEqual(len(result['sources']),3)
        self.assertTrue(calls[0].endswith('/members'))
    def test_bad_membership_fails_closed(self):
        for payload in [{},{'weekly':[],'monthly':[],'all_time':[]}, {'weekly':[{}],'monthly':[],'all_time':[]}, {'weekly':[{'username':'bad/name'}],'monthly':[],'all_time':[]}]:
            with self.subTest(payload=payload):
                config=self.config()
                with self.assertRaises(ValueError): sync_roster(config,lambda url:payload)
                self.assertEqual(config['roster'],['Alice'])
    def test_manual_mode_does_not_fetch_members(self):
        config=self.config();config['roster_mode']='manual'
        result,url=sync_roster(config,lambda url:self.fail('must not fetch'))
        self.assertEqual(result,config);self.assertIsNone(url)
    def test_archive_failure_does_not_mutate_input(self):
        config=self.config()
        def get(url):
            if url.endswith('/members'): return {'weekly':[{'username':'Bob'}],'monthly':[],'all_time':[]}
            raise RuntimeError('archive failed')
        with self.assertRaises(RuntimeError): refresh(config,datetime(2026,11,29,tzinfo=timezone.utc),get)
        self.assertEqual(config['roster'],['Alice'])
