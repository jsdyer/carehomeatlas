import unittest,json,sys,tempfile,shutil
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from unittest.mock import patch
from refresh import parse,validate,base,retrieve
from build import build,slug,health_region

class DirectoryTests(unittest.TestCase):
 def test_directory_count_and_edition_are_checked_for_each_province(self):
  config=json.loads((ROOT/'config.json').read_text())
  for kind,code,licence,field in [('nb_care','efvh-czff','NBOGL','name_nom'),('ns_care','x76a-axw2','OGL_NOVA_SCOTIA','facility_name')]:
   with self.subTest(kind=kind):
    source=next(s for s in config['sources'] if s['kind']==kind)
    meta=dict(id=code,licenseId=licence,rowsUpdatedAt=123,
              columns=[dict(fieldName=field,cachedContents=dict(count='2'))])
    def run(rows,after):
     calls=[(json.dumps(m).encode(),{}) for m in (meta,rows,after)]
     with patch('refresh.fetch',side_effect=calls),patch('refresh.parse',return_value=rows):
      return retrieve(source)[0]
    self.assertEqual(len(run([1,2],meta)),2)
    with self.assertRaisesRegex(ValueError,'Expected 2 homes'):run([1],meta)
    with self.assertRaisesRegex(ValueError,'changed during download'):run([1,2],dict(meta,rowsUpdatedAt=124))
    with self.assertRaisesRegex(ValueError,'identity'):run([1,2],dict(meta,id='other'))
    with self.assertRaisesRegex(ValueError,'Missing provincial'):run([1,2],dict(meta,columns=[]))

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
 def test_guide_links_match_the_snapshot(self):
  from care_types import province_card
  from html import unescape
  from urllib.parse import parse_qs
  import re
  records=json.loads((ROOT/'web/data/latest.json').read_text())['records']
  for code in {r['province'] for r in records}:
   rows=[r for r in records if r['province']==code]
   html=province_card(code,code,rows)
   total=0
   for query,count in re.findall(r'href="../[?]([^#]+)#result-count">[^<]*[(]([0-9,]+)[)]<',html):
    filters=parse_qs(unescape(query))
    self.assertEqual(filters['province'],[code])
    matches=[r for r in rows if r['kind']==filters['kind'][0] and ('directory' not in filters or r['source_id']==filters['directory'][0])]
    self.assertEqual(len(matches),int(count.replace(',','')))
    total+=len(matches)
   self.assertEqual(total,len(rows))
  self.assertIn('New &amp; expanded',province_card('XX','Sample',[{'kind':'New & expanded'}]))
 def test_nullable_licence_fields_preserve_searchable_number(self):
  fixture={'Numéro de licence':'1234-5678-90',"Nom de l'intervenant":None,'Municipalité':'Montréal','Type de licence':'Entrepreneur','Adresse':'1 Test','Numéro de téléphone':None,'Statut de la licence':'Active','Restriction':None,'Date de début de la restriction':None,'Date de fin de la restriction':None,'Date de délivrance':None,'Date du paiement annuel':None,'Catégories et sous-catégories':None,'NEQ':None,'Région administrative':None,'Autre nom':None}
  rows=parse({'id':'test','kind':'qc_trade'},json.dumps({'Liste Licence':[{'Licence':fixture}]}).encode())
  self.assertEqual(rows[0]['name'],'Name not supplied by publisher');self.assertEqual(rows[0]['details']['Licence number'],'1234-5678-90');self.assertEqual(rows[0]['programs'],[])
  fixture['Catégories et sous-catégories']=[{'Categorie':'Specialisee','Sous-catégories':'16'},{'Sous-catégories':'GPC'}]
  record=parse({'id':'test','kind':'qc_trade'},json.dumps({'Liste Licence':[{'Licence':fixture}]}).encode())[0]
  self.assertEqual(record['programs'],['16']);self.assertEqual(record['details']['Other published qualification codes'],'GPC')
 def test_slug_handles_new_places_and_accents(self):self.assertEqual(slug('QC-Trois-Rivières'),'qc-trois-rivieres');self.assertEqual(slug('BC-Kelowna'),'bc-kelowna')

class AddedDirectoryTests(unittest.TestCase):
 def test_bc_profile_id_and_no_automatic_join_to_historical_registry(self):
  s={'id':'bc-advocate','kind':'bc_advocate'}
  data={'name':'Same Home','city':'Victoria','region':'Island','url':'https://www.seniorsadvocatebc.ca/quickfacts/location/4521/','type':'AL'}
  row=parse(s,json.dumps([data]).encode())[0]
  self.assertEqual(row['id'],'bc-advocate-4521')
  self.assertEqual(row['kind'],'Assisted living')
  self.assertEqual(health_region(row),'Island')
  with self.assertRaises(ValueError):parse(s,json.dumps([dict(data,url='https://example.org/')]).encode())

 def test_quebec_filters_by_mission_and_keeps_leading_zero(self):
  data='INSTAL_COD,INSTAL_NOM,INSTAL_N_1,RSS_NOM,ETAB_NOM,DATE_MAJ,CHSLD,MUN_NOM,ADRESSE,CODE_POSTA,LATITUDE,LONGITUDE\n001,Maison,Maison,Est,Institution,2030-01-01,Oui,Québec,A,B,46,-71\n002,Other,,,,,Non,,,,,'
  rows=parse({'id':'qc-care','kind':'qc_care','page':'https://example.org'},data.encode())
  self.assertEqual([r['id'] for r in rows],['qc-care-001'])
  self.assertEqual(health_region(rows[0]),'Est')

 def test_island_excludes_hospitals(self):
  attrs=dict(Facility_Type='Public Nursing Home',Facility_Name='Home',Community='Town',Street_Address='A',Postal_Code='B',Location_1='(46.2, -63.1)')
  data={'features':[{'attributes':attrs},{'attributes':dict(Facility_Type='Community Hospital')}]}
  rows=parse({'id':'pe-care','kind':'pe_care','page':'https://example.org'},json.dumps(data).encode())
  self.assertEqual([(r['name'],r['longitude']) for r in rows],[('Home',-63.1)])

 def test_new_brunswick_missing_capacity_remains_unknown(self):
  row=dict(name_nom='Home',municipality_municipalit='Moncton',addresse_adresse='A',region_r_gion='1')
  rows=parse({'id':'nb-care','kind':'nb_care','page':'https://example.org'},json.dumps([row]).encode())
  self.assertEqual(rows[0]['details']['Published beds'],'Not reported')
  self.assertIsNone(rows[0]['latitude'])
if __name__=='__main__':unittest.main()
