import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from inspection_pages import attach
from inspections import NS_FEED, identity, nova_scotia

FEED = '''<feed xmlns="http://www.w3.org/2005/Atom"><updated>2026-10-01</updated><entry>
<title>River Home, April</title><published>2026-10-01T00:00:00Z</published>
<link rel="alternate" type="application/pdf" title="2026-04 April"
href="https://notices.novascotia.ca/files/care-facility-report/river-home-april.pdf"/>
<summary><div><strong class="name">River Home</strong><span class="city">Town</span>
<span class="st">100 Main Street</span></div></summary></entry></feed>'''


class InspectionTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id='ns-a', province='NS', name='River Home', address='100 Main St.',
                        community='Town', postal='TEST', details={})

    def test_ns_requires_identity_and_keeps_distinct_date_precision(self):
        rows = [self.row]
        homes, _ = nova_scotia(rows, FEED)
        report = homes['ns-a']['reports'][0]
        self.assertEqual(('2026-04', '2026-10-01'), (report['period'], report['published']))
        for replacement in [dict(community='Elsewhere'), dict(address='101 Main St'), dict(name='River Lodge')]:
            self.assertEqual({}, nova_scotia([self.row | replacement], FEED)[0])
        self.assertEqual({}, nova_scotia([self.row, self.row | {'id':'ns-b'}], FEED)[0])
        self.assertEqual({}, attach([self.row | {'postal':'CHANGED'}], {'homes':homes}))

    def test_document_link_remains_on_publisher_host(self):
        with self.assertRaises(ValueError):
            nova_scotia([self.row], FEED.replace('https://notices.novascotia.ca/files','https://example.com/files'))


class DirectoryBridgeTests(unittest.TestCase):
    def test_code_pads_numeric_only_and_matches_full_address(self):
        from ontario_directories import collect_codes, match
        self.assertEqual({'0933','M571'},collect_codes(b'LTC_Home_Number\n933\nM571\n'))
        row = dict(id='x',name='River Home',address='103 River Road',postal='K1A0B1')
        postal = {'k1a0b1':[row]}
        self.assertIs(match('River Home\n103 River Road\nOttawa, K1A 0B1',postal),row)
        self.assertIsNone(match('River Home\n1103 River Road\nOttawa, K1A 0B1',postal))
        self.assertIsNone(match('River Home\n102 River Road\nOttawa, K1A 0B1',postal))
        self.assertIsNone(match('River Home\n103 River Road\nOttawa, K1A 0B1',{'k1a0b1':[row,row|{'id':'y'}]}))

    def test_stale_and_changed_matches_are_hidden(self):
        from datetime import date
        from ontario_directories import valid_matches
        row = dict(id='x',name='Example',address='One',postal='K1A0B1',community='Town',kind='Long-Term Care Home',province='ON')
        snap = {'checks':{'0024':dict(checked='2026-08-14',id='x',identity=identity(row))}}
        self.assertIn('x',valid_matches(snap,{'x':row},date(2026,8,20)))
        self.assertFalse(valid_matches(snap,{'x':row},date(2026,12,20)))
        self.assertFalse(valid_matches(snap,{'x':row|{'address':'Two'}},date(2026,8,20)))
