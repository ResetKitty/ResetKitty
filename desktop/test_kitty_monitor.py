import unittest
import time
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from zoneinfo import ZoneInfo
from importlib.util import find_spec
from resetkitty import monitor as m

NOW=1800000000
day=datetime.fromtimestamp(NOW,ZoneInfo("America/Los_Angeles")).date().isoformat()
pid='2101234567891234567'
event={'day':day,'ts':NOW-100,'id':pid}
def row(n,stamp=NOW+300,length=300):
    return {'used':n,'resets':stamp,'minutes':length}

class Kitty(unittest.TestCase):
    def test_reads_only_increases_and_combines(self):
        old={'primary':row(100),'secondary':row(50,length=10080)}
        new={'primary':row(3,NOW+19000),'secondary':row(10,NOW+604800,10080)}
        self.assertEqual(m.gains({},new),[])
        self.assertEqual(m.gains(old,new),[(300,0,97),(10080,50,90)])
        self.assertEqual(m.gains(new,new),[])
        self.assertEqual(m.gains(new,old),[])
    def test_ignore_deadline_without_increase_and_incompatible_windows(self):
        self.assertEqual(m.gains({'primary':row(70)},{'primary':row(70,NOW+2000)}),[])
        self.assertEqual(m.gains({'primary':row(70)},{'primary':row(0,length=10080)}),[])
        self.assertEqual(m.gains({'primary':row(99)},{'secondary':row(0)}),[])
    def test_valid_first_sample_no_replay(self):
        filt=m.Confirmed()
        self.assertEqual(filt.compare({'checked':NOW,'events':[event]},NOW),[])
        self.assertEqual(filt.compare({'checked':NOW+60,'events':[event]},NOW+60),[])
        e={**event,'id':str(int(pid)+3),'ts':NOW+1}
        self.assertEqual(filt.compare({'checked':NOW+300,'events':[e,e]},NOW+300),[e])
        self.assertEqual(filt.compare({'checked':NOW+600,'events':[e]},NOW+600),[])
    def test_missing_data_and_future_post_are_not_confirmations(self):
        filt=m.Confirmed()
        for payload in [{'checked':NOW-999,'events':[event]}, {'checked':NOW,'events':[{**event,'ts':NOW+3600}]},
                        {'checked':NOW,'events':[{**event,'id':'<a>bad'}]}, {'checked':NOW}]:
            with self.assertRaises(ValueError):
                filt.compare(payload,NOW)
        self.assertEqual(filt.compare({'checked':NOW,'events':[event]},NOW),[])
    def test_old_announcement_later_confirmed(self):
        filt=m.Confirmed()
        filt.compare({'checked':NOW,'events':[]},NOW)
        self.assertEqual(filt.compare({'checked':NOW+300,'events':[event]},NOW+300),[event])
    def test_local_only_or_https(self):
        self.assertEqual(m.origin('http://127.0.0.1:18764'),'http://127.0.0.1:18764')
        self.assertEqual(m.origin('https://example.org'),'https://example.org')
        for v in ['http://example.org','file:///etc','http://127.0.0.1:18764@evil.example','https://example.org/private','https://example.org?q=x','https://a.example#z']:
            with self.assertRaises(ValueError):m.origin(v)
    @unittest.skipUnless(find_spec("watch"), "requires companion site")
    def test_only_confirmations_published(self):
        import watch
        data={'days':{day:{'kind':'report','id':pid,'ts':NOW}}}
        post={'text':'We will reset Codex limits tomorrow.'}
        s={'posts':{pid:post},'posts_ok':NOW}
        for kind in ('no','plan','report','bank'):
            data['days'][day]['kind']=kind
            self.assertEqual(watch.desktop_feed(s,data,NOW)['events'],[])
        data['days'][day]['kind']='report'
        post['text']='We reset Codex usage limits today.'
        self.assertEqual(watch.desktop_feed(s,data,NOW),{'checked':NOW,'events':[{**event,'ts':NOW}]})
        data['authors']={pid:'stranger'}
        self.assertEqual(watch.desktop_feed(s,data,NOW)['events'],[])
    @unittest.skipUnless(find_spec("watch"), "requires companion site")
    def test_do_not_realert_after_host_success(self):
        import watch
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(watch,'BASE',Path(folder)):
                watch.save_delivery([event],{pid})
                self.assertTrue(m.delivered(event,Path(folder)))
                self.assertFalse(m.delivered({**event,'id':'123'},Path(folder)))
