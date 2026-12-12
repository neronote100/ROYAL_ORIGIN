import json, unittest
from reader_import import merge_exports
from debut import rss_record
class ReaderImportTest(unittest.TestCase):
    def test_fifty_dedup(self):
        rows=[dict(url='https://note.com/test'+str(i)+'/n/n'+format(i,'x'),urlname='test'+str(i),name='日々の記録',nickname='test',publishAt=f'2026-12-12T12:{i:02}:00+09:00',thumbnail='https://assets.st-note.com/test.png',liked=True,description='private') for i in range(50)]
        payload=dict(format='royal-origin-hashtag-v1',hashtag='はじめてのnote',items=rows)
        state={};data={'debuts':[]}
        raw=json.dumps(payload).encode()
        s=merge_exports(state,data,[raw,raw],'2026-12-12',set())
        self.assertEqual(s['new'],50)
        self.assertEqual(len(state['queue']),50)
        self.assertEqual(state['queue'][0]['id'],'test49')
        self.assertNotIn('liked',state['queue'][0])
        payload['items']=rows[25:]
        s=merge_exports(state,data,[json.dumps(payload).encode()],'2026-12-12',set())
        self.assertEqual(s['duplicate'],25)
        self.assertEqual(s['new'],0)
        r=state['queue'][0]
        v,out=rss_record([r],r,'2026-12-12')
        self.assertEqual(v,'single_match')
        self.assertEqual(out['source'],'reader_export_and_creator_rss')
        self.assertEqual(out['thumbnail'],'https://assets.st-note.com/test.png')
        payload['hashtag']='自己紹介'
        self.assertEqual(merge_exports(state,data,[json.dumps(payload).encode()],'2026-12-12',set())['new'],0)
