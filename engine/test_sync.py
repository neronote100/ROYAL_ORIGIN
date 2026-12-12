import unittest
from sync import public_article,profile,valid_seed
class SyncTests(unittest.TestCase):
    def test_exact_date(self):
        page='<meta property="og:title" content="初投稿｜山田"><meta property="article:published_time" content="2026-08-25T01:00:00+09:00">'
        url='https://note.com/sample/n/nabcdef'
        self.assertEqual(public_article(page,url,'2026-08-25','2026-12-12')['date'],'2026-08-25')
        self.assertIsNone(public_article(page,url,'2026-08-26','2026-12-12'))
        self.assertIsNone(public_article(page.replace('初投稿','再開 初投稿'),url,'2026-08-25','2026-12-12'))
    def test_count(self):
        self.assertEqual(profile('<meta property="og:title" content="山田｜note"><script>{"followerCount":123}</script>','x'),('山田',123))
        self.assertIsNone(profile('<script>{"followerCount":123,"followersCount":456}</script>','x')[1])
        self.assertIsNone(profile('<p>1.2万フォロワー</p>','x')[1])
    def test_scope(self):
        self.assertFalse(valid_seed({'url':'https://note.com/royal/n/nabcdef','day':'2026-08-25'},{'2026-08-25'},{'royal'}))
