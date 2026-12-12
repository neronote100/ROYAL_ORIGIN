import unittest
from debut import first_rss,article,intro,rss_items,image_url,reader_items,slot_key,rss_record,observe,known_older,capture,scheduled_tags
class DebutTest(unittest.TestCase):
    def setUp(self):
        self.x=dict(id='x',url='https://note.com/x/n/nabcdef',date='2026-12-05',time='12:00',title='はじめてのnote',name='X',tags=['はじめてのnote'])
    def test_first(self):
        self.assertEqual(first_rss([self.x],self.x),'single_match')
        self.assertEqual(first_rss([self.x,{**self.x,'url':'https://note.com/x/n/nabca','date':'2026-12-04'}],self.x),'older_post')
        self.assertEqual(first_rss([self.x,{**self.x,'url':'https://note.com/x/n/nabcded','time':'13:00'}],self.x),'oldest_match')
        self.assertEqual(first_rss([],self.x),'unavailable')
    def test_title(self):
        self.assertFalse(intro('はじめてのnote｜自己紹介',[]))
        self.assertFalse(intro('自己紹介',['自己紹介']))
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

    def test_rss_image_and_name(self):
        raw='<rss xmlns:media="http://search.yahoo.com/mrss/" xmlns:note="https://note.com"><channel><item><title>初投稿</title><link>https://note.com/x/n/nabcdef</link><pubDate>Sat, 05 Dec 2026 12:00:31 +0900</pubDate><media:thumbnail>https://assets.st-note.com/test.png</media:thumbnail><note:creatorName>名前</note:creatorName></item></channel></rss>'
        r=rss_items(raw)[0]
        self.assertEqual(r['thumbnail'],'https://assets.st-note.com/test.png')
        self.assertEqual(r['name'],'名前')
        self.assertTrue(r['published_at'].endswith('12:00:31+09:00'))
        v,record=rss_record([r],{**r,'tags':['はじめてのnote'],'trusted_tag':True},'2026-12-12')
        self.assertEqual(v,'single_match')
        self.assertEqual(record['thumbnail'],r['thumbnail'])
    def test_multiple_and_full(self):
        a={**self.x,'trusted_tag':True}
        other={**a,'time':'12:01','url':'https://note.com/x/n/nabcded'}
        self.assertEqual(rss_record([a,other],a,'2026-12-12')[0],'oldest_match')
        self.assertEqual(first_rss([a,{**other,'time':'12:00'}],a),'ambiguous_time')
        self.assertEqual(first_rss([{**a,'feed_count':25}],a),'incomplete_feed')
        full=[{**a,'url':'https://note.com/x/n/n'+format(i,'x'),'time':f'13:{i:02}'} for i in range(24)]+[a]
        self.assertEqual(first_rss(full,a),'full_feed')
    def test_local_older(self):
        from collections import Counter
        seen={};queue={};done=set();stats=Counter()
        earlier={**self.x,'date':'2026-12-04','url':'https://note.com/x/n/nabcded','title':'日記'}
        capture([self.x,earlier],'はじめてのnote','2026-12-12','2026-12-05',set(),{},done,queue,seen,stats)
        self.assertTrue(known_older(seen,self.x))
        self.assertEqual(stats['local_older'],1)
        self.assertEqual(queue,{})
    def test_tags(self):
        self.assertEqual(scheduled_tags(0,True),('はじめてのnote',))
        self.assertEqual(scheduled_tags(5),('はじめてのnote',))
        self.assertFalse(intro('日常の話',['初note']))
        self.assertTrue(intro('日常の話',['はじめてのnote']))
        self.assertFalse(intro('復帰しました',['初note']))

    def test_other_tag_not_captured(self):
        from collections import Counter
        seen={};queue={};done=set();stats=Counter()
        capture([self.x],'自己紹介','2026-12-12','2026-12-05',set(),{},done,queue,seen,stats)
        self.assertEqual(queue,{})
        self.assertEqual(seen,{})
        self.assertIsNone(rss_record([self.x],{**self.x,'tags':['初投稿'],'trusted_tag':True},'2026-12-12')[1])
