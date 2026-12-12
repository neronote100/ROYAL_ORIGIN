import unittest
from daily import rules_for, allowed
class DailyTest(unittest.TestCase):
    def test_rules(self):
        rules=rules_for(['User-agent: *','Disallow: /*/archives','Disallow: /api/*','Allow: /'])
        self.assertFalse(allowed('https://note.com/nero/archives',rules))
        self.assertFalse(allowed('https://note.com/api/v1/notes',rules))
        self.assertTrue(allowed('https://note.com/nero/rss',rules))
    def test_wildcard(self):
        rules=rules_for(['User-agent: *','Disallow: /*/test$'])
        self.assertFalse(allowed('https://note.com/nero/test',rules))
        self.assertTrue(allowed('https://note.com/nero/test1',rules))

    def test_scope_catalog(self):
        from daily import scope_catalog
        d={'royal_members':[{'id':'yes'},{'id':'no'}],'records':[{'id':'yes'},{'id':'no'}],'daily':{'member_checked':['yes','no'],'seen':['no']}}
        self.assertEqual(scope_catalog(d,{'allowed_ids':['yes'],'scope':'test'}),{'yes'})
        self.assertEqual(d['records'],[{'id':'yes'}])
        self.assertEqual(d['royal_members'],[{'id':'yes'}])
        self.assertEqual(d['daily']['member_checked'],['yes'])
