import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh import parse


class ProvincialTests(TestCase):
    def source(self, province):
        return dict(id=province+'-care',kind=province+'_care',page='https://example.org/',url='https://example.org/list.pdf')

    def test_alberta_categories_exclude_support_only_and_vacancy(self):
        row=dict(id=5,name='Example',city='Edmonton',province='AB',addressLine1='Main',addressLine2=None,
                 postalCode='',phoneNumber='',latitude=None,longitude=None,typeAFundedBedCount=12,
                 typeBFundedBedCount=0,typeBSecureFundedBedCount=0,typeCFundedBedCount=0,
                 seniorLodgeBedCount=2,typeAVacantBedCount=7)
        other=dict(row,id=6,typeAFundedBedCount=0,seniorLodgeBedCount=0,supportedLivingBedCount=4)
        rows=parse(self.source('ab'),json.dumps({'data':{'facilitiesByBoundingBox':[row,other]}}).encode())
        self.assertEqual([r['id'] for r in rows],['ab-care-5'])
        self.assertEqual(rows[0]['programs'],['Type A','Seniors lodge'])
        self.assertNotIn('vacant',str(rows).lower())

    def test_saskatchewan_requires_full_list(self):
        data=b'out of </span>1 results<div class="map-result"><ul><li><strong>A &amp; B</strong><br />Box 1 Lanigan, SK, S0K 2M0<br /></li></ul>'
        row=parse(self.source('sk'),data)[0]
        self.assertEqual((row['name'],row['community'],row['postal']),('A & B','Lanigan','S0K 2M0'))
        with self.assertRaises(ValueError):
            parse(self.source('sk'),data.replace(b'1 results',b'2 results'))

    def test_nl_reassembles_split_entry_and_preserves_extra_phone(self):
        pages=['CENTRAL ZONE\nExample\nBox 10\nGander, NL A1V 2L7\nUpdated January 2025',
               'Updated January 2025\nPhone: (709) 555-0100\nPhone: (709) 555-0101']
        pdf=SimpleNamespace(pages=[SimpleNamespace(extract_text=lambda p=p:p) for p in pages])
        with patch.dict(sys.modules,{'pypdf':SimpleNamespace(PdfReader=lambda stream:pdf)}):
            row=parse(self.source('nl'),b'')[0]
        self.assertEqual(row['community'],'Gander')
        self.assertEqual(row['phone'],'(709) 555-0100')
        self.assertIn('0101',row['details']['Published phone details'])
