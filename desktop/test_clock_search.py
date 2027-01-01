"""Search and display should work even when the system provides no IANA data."""
from datetime import datetime, timezone
import unittest
from resetkitty import app, clocks, strings

WINTER = int(datetime(2026,1,3,3,15,tzinfo=timezone.utc).timestamp())
SUMMER = int(datetime(2026,7,3,3,15,tzinfo=timezone.utc).timestamp())


class ClockSearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=clocks.catalogue('zh', WINTER)

    def search(self, query):
        return [r.key for r in clocks.match(self.data, query)]

    def test_listed_once_and_localised(self):
        self.assertEqual(len(self.data),len(set(app.CLOCKS)))
        self.assertEqual(set(self.search('')),set(app.CLOCKS))
        self.assertEqual(self.search('')[:3],['local','UTC','Asia/Shanghai'])
        self.assertIn('Europe/Kyiv',app.CLOCKS)
        for lang in strings.LANGS:
            for key in clocks.QUICK:
                self.assertTrue(clocks.name(key,lang))
        for row in self.data:
            self.assertRegex(row.offset,r'^UTC[+-]\d\d:\d\d$')
            self.assertIn(row.key,self.search(row.key))

    def test_find_names_and_aliases(self):
        for q,key in [('本地时间','local'),('北京','Asia/Shanghai'),('上海','Asia/Shanghai'),
                      ('  new YORK  ','America/New_York'),('Europe/London','Europe/London'),
                      ('new_york','America/New_York'),('Sao Paulo','America/Sao_Paulo'),
                      ('东京','Asia/Tokyo'),('Mumbai','Asia/Kolkata'),('香港','Asia/Hong_Kong'),
                      ('san FRANCISCO','America/Los_Angeles'),('utc','UTC')]:
            self.assertEqual(self.search(q)[0],key)
        self.assertFalse(self.search('not an actual zone'))
        self.assertFalse(self.search('UTC+25:99'))

    def test_offset_matches_at_search_time(self):
        for query in ('UTC+8','+0800','GMT +08:00','＋８','+8'):
            with self.subTest(query=query):
                self.assertIn('Asia/Shanghai',self.search(query))
                self.assertNotIn('Asia/Tokyo',self.search(query))
        self.assertIn('Asia/Kathmandu',self.search('+5:45'))
        self.assertIn('Asia/Kolkata',self.search('UTC+0530'))
        self.assertIn('America/St_Johns',self.search('UTC−03:30'))
        self.assertIn('America/New_York',self.search('-5'))
        summer=clocks.catalogue('en',SUMMER)
        self.assertIn('America/New_York',[r.key for r in clocks.match(summer,'-4')])
        self.assertNotIn('America/New_York',[r.key for r in clocks.match(summer,'-5')])

    def test_local_day_rollover(self):
        self.assertIn('01-02 19:15  UTC-08:00',app.stamp_text(WINTER,'America/Los_Angeles'))
        self.assertIn('01-03 09:00  UTC+05:45',app.stamp_text(WINTER,'Asia/Kathmandu'))
        self.assertIn('01-03 14:15  UTC+11:00',app.stamp_text(WINTER,'Australia/Sydney'))
        self.assertIn('07-03 13:15  UTC+10:00',app.stamp_text(SUMMER,'Australia/Sydney'))
