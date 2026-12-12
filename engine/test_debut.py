import unittest
from debut import first_rss,article,intro,rss_items,image_url,reader_items,slot_key
class DebutTest(unittest.TestCase):
    def setUp(self):
        self.x=dict(id='x',url='https://note.com/x/n/nabcdef',date='2026-12-05',time='12:00',title='はじめてのnote',name='X',tags=['はじめてのnote'])
    def test_first(self):
        self.assertEqual(first_rss([self.x],self.x),'single_match')
        self.assertEqual(first_rss([self.x,{**self.x,'date':'2026-12-04'}],self.x),'older_post')
        self.assertEqual(first_rss([self.x,{**self.x,'time':'13:00'}],self.x),'multiple_posts')
        self.assertEqual(first_rss([],self.x),'unavailable')
    def test_title(self):
        self.assertTrue(intro('はじめてのnote｜自己紹介',[]))
        self.assertTrue(intro('自己紹介',['自己紹介']))
        self.assertFalse(intro('日記',['自己紹介']))
        self.assertFalse(intro('2回目のはじめてのnote',['はじめてのnote']))
    def test_metadata(self):
        p='<meta property="og:title" content="初投稿｜X"><meta property="article:published_time" content="2026-12-05T12:00:00+09:00"><meta property="og:image" content="https://assets.st-note.com/test.png">'
        r=article(p,self.x,'2026-12-12')
        self.assertEqual(r['thumbnail'],'https://assets.st-note.com/test.png')
        self.assertIsNone(article(p,{**self.x,'date':'2026-12-06'},'2026-12-12'))
        self.assertIsNone(image_url('https://assets.st-note.com.evil.example/x'))
    def test_rss(self):
        raw='<rss><channel><item><title>初投稿</title><link>https://note.com/x/n/nabcdef</link><pubDate>Sat, 05 Dec 2026 12:00:00 +0900</pubDate></item></channel></rss>'
        self.assertEqual(rss_items(raw)[0]['date'],'2026-12-05')

    def test_reader_import(self):
        x={'url':'https://note.com/x/n/nabcdef','urlname':'x','name':'はじめてのnote','nickname':'X','publishAt':'2026-12-05T12:00:00+09:00','description':'private','liked':True}
        p={'format':'royal-origin-hashtag-v1','hashtag':'はじめてのnote','items':[x]}
        r=reader_items(p,'2026-12-12')
        self.assertEqual(len(r),1)
        self.assertNotIn('description',r[0])
        self.assertNotIn('liked',r[0])
        self.assertEqual(reader_items({**p,'hashtag':'other'},'2026-12-12'),[])
        self.assertEqual(reader_items({**p,'items':[{**x,'urlname':'y'}]},'2026-12-12'),[])
