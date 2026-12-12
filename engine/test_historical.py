import unittest,datetime as dt
from historical import article,run,plan,query,JST
def page(day,tag=True,title='はじめてのnote'):
    return f'<meta property="og:title" content="{title}｜Test"><meta property="article:published_time" content="{day}T12:00:00+09:00">'+('<a href="/hashtag/はじめてのnote">#はじめてのnote</a>' if tag else '')
class Historical(unittest.TestCase):
    def test_date_tag(self):
        u='https://note.com/x/n/nabc'
        self.assertIsNotNone(article(page('2026-08-25'),u,'2026-08-25','2026-12-12'))
        self.assertIsNone(article(page('2026-08-26'),u,'2026-08-25','2026-12-12'))
        self.assertIsNone(article(page('2026-08-25',False),u,'2026-08-25','2026-12-12'))
        self.assertIsNone(article(page('2026-08-25',True,'再開 はじめてのnote'),u,'2026-08-25','2026-12-12'))
    def test_independent(self):
        d='2026-08-25';u='https://note.com/x/n/nabc';v='https://note.com/y/n/ndef'
        data={'records':[{'id':'royal','date':d}],'sync_candidates':[{'id':'x','date':d,'url':u}]}
        cfg={'allowed_ids':['royal']};state={};now=dt.datetime(2026,12,12,12,tzinfo=JST)
        calls=[]
        def provider(day,variant):calls.append((day,variant));return [u,v]
        r=run(data,state,cfg,now,provider,lambda url:page(d),benchmark=True)
        self.assertEqual(calls,[(d,0)])
        self.assertEqual(r['rediscovered'],1)
        self.assertEqual(r['verified_rediscovered'],1)
        self.assertEqual(r['added'],1)
        self.assertEqual(len(data['sync_candidates']),2)
        r=run(data,state,cfg,now,provider,lambda url:page(d),benchmark=True)
        self.assertEqual(r['added'],0)
    def test_rotation(self):
        self.assertEqual(plan(['a','b','c'],{'a':1},{'b':2,'c':1},2),['c','b'])
        self.assertIn('2026年8月25日',query('2026-08-25',0))
    def test_disabled(self):
        data={'records':[],'sync_candidates':[]};state={}
        r=run(data,state,{'allowed_ids':[]},dt.datetime(2026,12,12,tzinfo=JST))
        self.assertFalse(r['provider_ready']);self.assertEqual(r['queries'],0)
