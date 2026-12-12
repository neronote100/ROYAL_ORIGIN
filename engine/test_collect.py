import unittest
from collect import record, merge, parse_date
class Tests(unittest.TestCase):
    def test_jst(self):
        self.assertEqual(parse_date('2026-08-24T15:49:00Z'),('2026-08-25','00:49'))
    def test_candidate(self):
        self.assertEqual(record('https://note.com/a/n/nabc','はじめてのnote','2026-08-25T05:16:00+09:00','rss','2026-12-12')['status'],'candidate')
    def test_false_positive(self):
        self.assertIsNone(record('https://note.com/a/n/nabc','初投稿 3回目','2026-08-25T05:16:00+09:00','rss','2026-12-12'))
    def test_merge(self):
        r={'id':'a','date':'2026-08-25','time':'05:16','status':'self_reported'}
        new={**r,'date':'2026-08-24','status':'candidate'}
        self.assertEqual(merge([r],[new],set()),[r])
        self.assertEqual(merge([r],[new],{'a'}),[])

    def test_range(self):
        from collect import requested_days
        self.assertEqual(requested_days('2026-08-25','2026-08-27','2026-12-12'),['2026-08-25','2026-08-26','2026-08-27'])
        with self.assertRaises(ValueError):requested_days('2026-08-25','2026-08-28','2026-12-12')
        with self.assertRaises(ValueError):requested_days('2026-12-13','','2026-12-12')
