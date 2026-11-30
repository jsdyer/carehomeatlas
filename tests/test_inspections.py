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
