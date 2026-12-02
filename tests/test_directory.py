import unittest,json,sys,tempfile,shutil
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from refresh import parse,validate,base
from build import build,slug,health_region

class DirectoryTests(unittest.TestCase):
 def test_captured_data_has_unique_ids_and_valid_provenance(self):
  c=json.loads((ROOT/'web/data/latest.json').read_text());cfg=json.loads((ROOT/'config.json').read_text());validate(c['records'],c['sources'],cfg);self.assertTrue(all(s['retrieved_at'] for s in c['sources']))
 def test_manitoba_preserves_source_community_region_and_capacity(self):
  cfg=json.loads((ROOT/'config.json').read_text())
  source=next(s for s in cfg['sources'] if s['kind']=='mb_care')
  row={'Facility_Key':'key','Facility':'A home','Community':'Seven Oaks','Regional_Health_Authority':'Winnipeg',
       'Address':'123 Street','Postal_Code':'R2P 1S6','Phone_Number':None,'Owner_Operator':'Operator',
       'Language':'Bilingual','Beds':None,'Status_of_Licence':'Licence with Condition'}
  record=parse(source,json.dumps({'features':[{'attributes':row}]}).encode())[0]
  self.assertEqual(record['id'],'mb-care-key')
  self.assertIn('Facility_Key%3D%27key%27',record['record_url'])
  self.assertEqual(record['community'],'Seven Oaks')
  self.assertEqual(health_region(record),'Winnipeg')
  self.assertEqual(record['details']['Published beds'],'Not reported')
  self.assertEqual(record['details']['Licence status in source'],'Licence with Condition')
 def test_drop_is_rejected_before_replacement(self):
  s={'id':'test'};r=base(s,'1','Name','BC','Town','Type');cfg={'sources':[{'id':'test','minimum':1}],'minimum_retained_fraction':.8}
  with self.assertRaises(ValueError):validate([], [s], cfg)
  with self.assertRaises(ValueError):validate([r], [s], cfg,{'records':[r]*3})
  with self.assertRaises(ValueError):validate([r,r],[s],cfg)
 def test_unknown_is_not_zero_or_an_expiry_date(self):
  c=json.loads((ROOT/'web/data/latest.json').read_text());name=json.loads((ROOT/'tool.json').read_text())['id']
  if name=='carehomeatlas':
   r=next(r for r in c['records'] if r['province']=='ON');self.assertEqual(r['details']['Beds / current vacancies'],'Not supplied');self.assertIn('2022',next(s for s in c['sources'] if s['id']=='bc-care')['edition'])
  if name=='tradelicence':
   self.assertTrue(all('Annual payment date (not expiry)' in r['details'] for r in c['records']));self.assertFalse(any('expiry' in k.lower() and 'not expiry' not in k.lower() for r in c['records'] for k in r['details']))
  if name=='schoolcompass':
   r=next(r for r in c['records'] if r['province']=='BC');self.assertEqual(r['details']['Exact grades'],'Not supplied in this source');self.assertTrue(any(r['province']=='ON' and r['details']['Grades'] for r in c['records']))
 def test_real_build_sitemap_has_working_canonicals_and_no_query_pages(self):
  build(ROOT);out=ROOT/'dist';tool=json.loads((ROOT/'tool.json').read_text());index=json.loads((out/'data/search.json').read_text());self.assertEqual(len(index['records']),len(json.loads((ROOT/'web/data/latest.json').read_text())['records']))
  ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
  for loc in ET.parse(out/'sitemap.xml').findall('.//s:loc',ns):
   url=loc.text;self.assertNotIn('?',url);p=out/url.split(tool['url'],1)[1]/'index.html';self.assertTrue(p.is_file());self.assertIn('rel="canonical" href="'+url+'"',p.read_text())
  for row in index['records'][::max(1,len(index['records'])//10)]:self.assertTrue(any(r['id']==row['id'] for r in json.loads((out/'data/chunks'/(row['chunk']+'.json')).read_text())))
 def test_nullable_licence_fields_preserve_searchable_number(self):
  fixture={'Numéro de licence':'1234-5678-90',"Nom de l'intervenant":None,'Municipalité':'Montréal','Type de licence':'Entrepreneur','Adresse':'1 Test','Numéro de téléphone':None,'Statut de la licence':'Active','Restriction':None,'Date de début de la restriction':None,'Date de fin de la restriction':None,'Date de délivrance':None,'Date du paiement annuel':None,'Catégories et sous-catégories':None,'NEQ':None,'Région administrative':None,'Autre nom':None}
  rows=parse({'id':'test','kind':'qc_trade'},json.dumps({'Liste Licence':[{'Licence':fixture}]}).encode())
  self.assertEqual(rows[0]['name'],'Name not supplied by publisher');self.assertEqual(rows[0]['details']['Licence number'],'1234-5678-90');self.assertEqual(rows[0]['programs'],[])
  fixture['Catégories et sous-catégories']=[{'Categorie':'Specialisee','Sous-catégories':'16'},{'Sous-catégories':'GPC'}]
  record=parse({'id':'test','kind':'qc_trade'},json.dumps({'Liste Licence':[{'Licence':fixture}]}).encode())[0]
  self.assertEqual(record['programs'],['16']);self.assertEqual(record['details']['Other published qualification codes'],'GPC')
 def test_slug_handles_new_places_and_accents(self):self.assertEqual(slug('QC-Trois-Rivières'),'qc-trois-rivieres');self.assertEqual(slug('BC-Kelowna'),'bc-kelowna')
if __name__=='__main__':unittest.main()
