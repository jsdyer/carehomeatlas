"""Retrieve reviewed public sources, validate complete captures, then replace atomically."""
import provincial
import csv,io,json,hashlib,re,time,zipfile
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode,urlsplit
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
def fetch(url,payload=None):
 headers={'User-Agent':'CoolCode directory importer (+https://coolcode.ca/)'}
 if payload is not None:headers['Content-Type']='application/json'
 for attempt in range(3):
  try:
   with urlopen(Request(url,data=payload,headers=headers),timeout=60) as r:
    b=r.read(150_000_001)
    if len(b)>150_000_000:raise ValueError('Source exceeds reviewed size limit')
    return b,dict(r.headers)
  except Exception:
   if attempt==2:raise
   time.sleep(attempt+1)

def text(x):return '' if x is None else str(x).strip()
def number(x):
 try:return float(x)
 except (ValueError,TypeError):return None
def safe_url(x):
 x=text(x)
 if x and not re.match(r'^https?://',x,re.I):x='https://'+x
 p=urlsplit(x)
 return x if p.scheme in ('https','http') and p.netloc and not p.username and not any(c.isspace() for c in x) else ''
def csv_rows(b):
 try:s=b.decode('utf-8-sig')
 except UnicodeDecodeError:s=b.decode('cp1252')
 return list(csv.DictReader(io.StringIO(s)))
def xlsx_rows(b):
 ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ss=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)] if 'xl/sharedStrings.xml' in z.namelist() else []
  rows=[]
  for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:row',ns):
   d={}
   for c in row:
    col=re.sub(r'\d','',c.attrib['r']);v=c.findtext('s:v',default='',namespaces=ns)
    d[col]=ss[int(v)] if c.get('t')=='s' else (''.join(c.find('s:is',ns).itertext()) if c.get('t')=='inlineStr' else v)
   rows.append(d)
  return [{rows[0][k]:r.get(k,'') for k in rows[0]} for r in rows[1:] if r.get('E')]

def base(s,key,name,province,city,kind,address='',postal='',operator='',phone='',url='',programs=None,details=None,lat=None,lon=None,aliases=''):
 if not text(key) or not text(name):raise ValueError('Missing source ID or name')
 return dict(id=s['id']+'-'+text(key),name=text(name),province=province,community=text(city) or 'Not reported',kind=text(kind) or 'Not reported',address=text(address),postal=text(postal),operator=text(operator),phone=text(phone),record_url=safe_url(url),programs=programs or [],details={k:text(v) or 'Not reported' for k,v in (details or {}).items()},latitude=number(lat),longitude=number(lon),aliases=text(aliases),source_id=s['id'])

def directory_key(*parts):
 return hashlib.sha256('|'.join(text(x).casefold() for x in parts).encode()).hexdigest()[:16]

def advocate_index(url):
 # Read the public directory as displayed. No profile text or ratings are collected.
 import os
 from playwright.sync_api import sync_playwright
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
  try:
   page=browser.new_page()
   page.goto(url,wait_until='domcontentloaded',timeout=90000)
   entries=page.locator('.quickfacts-search-results a.facility')
   entries.first.wait_for(timeout=90000)
   heading=page.locator('.quickfacts-list-heading').inner_text()
   count=int(re.fullmatch(r'Facilities \(([0-9]+)\)',heading.strip())[1])
   rows=entries.evaluate_all("""links=>links.map(a=>({
    name:a.innerText.trim(),city:a.dataset.city,type:a.nextElementSibling.innerText.trim(),
    url:a.dataset.url,region:a.dataset.hlthAuth,address:a.dataset.streetAddress,phone:a.dataset.phone
   }))""")
   if len(rows)!=count:raise ValueError('BC directory count mismatch')
   return json.dumps(rows,ensure_ascii=False).encode()
  finally:browser.close()

def parse(s,b):
 kind=s['kind'];out=[]
 if kind=='sk_care':return provincial.saskatchewan(s,b,base,directory_key)
 if kind=='nl_care':return provincial.newfoundland(s,b,base,directory_key)
 if kind=='ab_care':return provincial.alberta(s,b,base)
 if kind=='bc_school':
  for r in csv_rows(b):
   programs=[label for key,label in [('HAS_CORE_FRENCH','Core French'),('HAS_EARLY_FRENCH_IMMERSION','Early French immersion'),('HAS_LATE_FRENCH_IMMERSION','Late French immersion'),('HAS_PROG_FRANCOPHONE','Francophone program')] if r[key]=='YES']
   out.append(base(s,r['MINCODE'],r['SCHOOL_NAME'],'BC',r['PHYSICAL_ADDRESS_CITY'],r['SCHOOL_EDUCATION_LEVEL'],r['STREET_ADDRESS'],r['ADDRESS_POSTAL_CODE'],r['DISTRICT_NAME'],url='https://studentsuccess.gov.bc.ca/school/'+r['MINCODE'],programs=programs,details={'School number':r['MINCODE'],'School year':r['SCHOOL_YEAR'],'Sector':r['PUBLIC_OR_INDEPENDENT'],'Facility type':r['FACILITY_TYPE'],'Exact grades':'Not supplied in this source','French programs':', '.join(programs) or 'No YES indicators in this source'},lat=r['LATITUDE'],lon=r['LONGITUDE']))
 elif kind=='on_school':
  for r in xlsx_rows(b):
   if not r.get('School Number'):continue
   extract=number(r.get('Extract Date'));extract=(datetime(1899,12,30)+timedelta(days=extract)).date().isoformat() if extract else r.get('Extract Date','')
   out.append(base(s,r['School Number'].zfill(6),r['School Name'],'ON',r.get('City') or r.get('Municipality'),r['School Level'],r['Street'],r['Postal Code'],r['Board Name'],r['Phone Number'],r.get('School Website') or r.get('Board Website'),programs=[r['School Language']+' instruction'] if r['School Language'] else [],details={'School number':r['School Number'].zfill(6),'School year':'2024/2025','Grades':r['Grade Range'],'Language':r['School Language'],'Sector':r['School Type'],'Enrolment (published; not capacity)':r['Enrolment'],'Source extract date':extract,'Board website':safe_url(r['Board Website'])},lat=r.get('Latitude'),lon=r.get('Longitude')))
 elif kind=='bc_care':
  for r in csv_rows(b):
   services=[label for key,label in [('SENIOR_ASSISTED_LIVING','Seniors assisted living'),('MENTAL_HEALTH','Mental health'),('SUPPORTIVE_RECOVERY','Supportive recovery')] if r[key]=='Y']
   key=hashlib.sha256((r['BUSINESS_NAME']+'|'+r['STREET_ADDRESS']+'|'+r['CITY']).encode()).hexdigest()[:16]
   details={'Source edition':'August 2022 — verify current registration','Health authority':r['HEALTH_AUTHORITY'],'Services':', '.join(services),'Senior public units':r['SENIOR_PUBLIC_UNITS'],'Senior private-pay units':r['SENIOR_PRIVATE_PAY_UNITS'],'Mental-health public units':r['MENTAL_HEALTH_PUBLIC_UNITS'],'Mental-health private-pay units':r['MENTAL_HEALTH_PRIVATE_PAY_UNITS'],'Recovery public units':r['SUPPORTIVE_RECOVERY_PUBLIC_UNITS'],'Recovery private-pay units':r['SUPPORTIVE_RECOVERY_PRIVATE_PAY_UNITS']}
   out.append(base(s,key,r['BUSINESS_NAME'],'BC',r['CITY'],r['TYPE'],r['STREET_ADDRESS'],r['POSTAL_CODE'],r['OPERATOR_NAME'],r['BUSINESS_PHONE'],'https://connect.health.gov.bc.ca/assisted-living-residence',services,details,r['LATITUDE'],r['LONGITUDE']))
 elif kind=='bc_advocate':
  for r in json.loads(b):
   match=re.fullmatch(r'https://www[.]seniorsadvocatebc[.]ca/quickfacts/location/(\d+)/',r['url'])
   if not match or not r['city']:raise ValueError('Unexpected BC profile URL or missing municipality')
   care={'AL':'Assisted living','LTC':'Long-term care'}[r['type']]
   out.append(base(s,match[1],r['name'],'BC',r['city'],care,r.get('address'),phone=r.get('phone'),url=r['url'],details={'Health authority':r['region']}))
 elif kind=='qc_care':
  for r in csv_rows(b):
   if r['CHSLD'] not in ('Oui','Non'):raise ValueError('Unexpected Québec mission flag')
   if r['CHSLD']!='Oui':continue
   details={'Health region':r['RSS_NOM'],'Institution in M02':r['ETAB_NOM'],'Facility code':r['INSTAL_COD'],'File date':r['DATE_MAJ']}
   out.append(base(s,r['INSTAL_COD'],r['INSTAL_NOM'],'QC',r['MUN_NOM'],'Long-term care (CHSLD)',r['ADRESSE'],r['CODE_POSTA'],url=s['page'],details=details,lat=r['LATITUDE'],lon=r['LONGITUDE'],aliases=r['INSTAL_N_1'] if r['INSTAL_N_1']!=r['INSTAL_NOM'] else ''))
 elif kind=='nb_care':
  rows=json.loads(b)
  if len(rows)>=5000:raise ValueError('New Brunswick reached the download limit')
  for r in rows:
   city=r['municipality_municipalit'];address=r['addresse_adresse'];name=r['name_nom']
   coords=(r.get('geo') or {}).get('coordinates') or [None,None]
   details={'Region':r['region_r_gion'],'Published language':r.get('language_langue'),'Published beds':r.get('number_of_beds_nombre_de_lits')}
   out.append(base(s,directory_key(name,address,city),name,'NB',city,'Licensed nursing home',address,r.get('postal_code_code_postal'),phone=r.get('telephone_number_no_de_t_l_phone'),url=s['page'],details=details,lat=coords[1],lon=coords[0]))
 elif kind=='pe_care':
  for feature in json.loads(b)['features']:
   r=feature['attributes']
   if r['Facility_Type']!='Public Nursing Home':continue
   point=re.fullmatch(r'\((-?[0-9.]+), *(-?[0-9.]+)\)',text(r.get('Location_1')))
   out.append(base(s,directory_key(r['Facility_Name'],r['Community']),r['Facility_Name'],'PE',r['Community'],r['Facility_Type'],r['Street_Address'],r['Postal_Code'],url=s['page'],lat=point[1] if point else None,lon=point[2] if point else None))
 elif kind=='ns_care':
  for r in json.loads(b):
   out.append(base(s,r.get('facility_id') or hashlib.sha256((r['facility_name']+r['address']).encode()).hexdigest()[:16],r['facility_name'],'NS',r['town'],r['facility_type'],r['address'],r['postal_code'],url=s['page'],details={'Nursing-home beds':r.get('nursing_homes_nh_no_of_beds'),'Nursing-home respite beds':r.get('nursing_homes_nh_no_of_respite_beds'),'Residential-care beds':r.get('residential_care_facilities_rcf_no_of_beds'),'Residential-care respite beds':r.get('rcf_respite_beds'),'Single Entry Access participation':r.get('single_entry_access_sea_participating'),'Zone':r.get('zone')},lat=r.get('y_coordinate'),lon=r.get('x_coordinate')))
 elif kind=='mb_care':
  for feature in json.loads(b)['features']:
   row=feature['attributes']
   geometry=feature.get('geometry') or {}
   details={
    'Regional health authority':row['Regional_Health_Authority'],
    'Published beds':row['Beds'],
    'Published language':row['Language'],
    'Licence status in source':row['Status_of_Licence'],
   }
   facility_key=text(row['Facility_Key']).replace("'", "''")
   lookup=s['url']+'/query?'+urlencode({
    'where':f"Facility_Key='{facility_key}'",'returnGeometry':'false','f':'html',
    'outFields':'Facility,Community,Regional_Health_Authority,Address,Postal_Code,Phone_Number,Language,Beds,Status_of_Licence,Owner_Operator',
   })
   record=base(s,row['Facility_Key'],row['Facility'],'MB',row['Community'],'Personal care home',
               address=row['Address'],postal=row['Postal_Code'],operator=row['Owner_Operator'],
               phone=row['Phone_Number'],url=lookup,details=details,
               lat=geometry.get('y'),lon=geometry.get('x'))
   out.append(record)
 elif kind=='on_care':
  for f in json.loads(b)['features']:
   r=f['attributes'];g=f.get('geometry') or {};date=r.get('EFFECTIVE_DATETIME');date=datetime.fromtimestamp(date/1000,timezone.utc).date().isoformat() if date else 'Not reported'
   out.append(base(s,r['OGF_ID'],r['ENGLISH_NAME'],'ON',r['COMMUNITY'],r['SERVICE_TYPE'],' '.join(filter(None,[r['ADDRESS_LINE_1'],r['ADDRESS_LINE_2']])),r['POSTAL_CODE'],url=('https://www.rhra.ca/en/retirement-home-database/' if r['SERVICE_TYPE']=='Licensed Retirement Home' else 'https://www.ontario.ca/page/long-term-care-ontario'),details={'Source provider identifier':r['MOH_SERVICE_PROVIDER_IDENT'],'Source effective date':date,'Care type detail':r['SERVICE_TYPE_DETAIL'],'Beds / current vacancies':'Not supplied','Inspection findings':'Not imported; consult the official home directory'},lat=g.get('y'),lon=g.get('x'),aliases=r.get('FRENCH_NAME')))
 elif kind=='qc_trade':
  for obj in json.loads(b)['Liste Licence']:
   r=obj['Licence'];codes=sorted(set(text(x.get('Sous-catégories')) for x in (r['Catégories et sous-catégories'] or []) if x.get('Sous-catégories') and x.get('Categorie')))
   other_codes=sorted(set(text(x.get('Sous-catégories')) for x in (r['Catégories et sous-catégories'] or []) if x.get('Sous-catégories') and not x.get('Categorie')))
   aliases='; '.join(text(x.get('Autre nom')) for x in r.get('Autre nom') or [])
   out.append(base(s,r['Numéro de licence'],(r["Nom de l'intervenant"] or "Name not supplied by publisher"),'QC',r['Municipalité'],r['Type de licence'],r['Adresse'],phone=r['Numéro de téléphone'],url='https://www.rbq.gouv.qc.ca/vous-etes/citoyen/verifier-la-licence-dun-entrepreneur/',programs=codes,details={'Licence number':r['Numéro de licence'],'Published status':r['Statut de la licence'],'Restriction':r['Restriction'],'Restriction begins':r['Date de début de la restriction'],'Restriction ends':r['Date de fin de la restriction'],'Issued':r['Date de délivrance'],'Annual payment date (not expiry)':r['Date du paiement annuel'],'Work subcategory codes':', '.join(codes),'Other published qualification codes':', '.join(other_codes),'NEQ':r['NEQ'],'Administrative region':r['Région administrative'],'Other business names':aliases},aliases=aliases))
 else:raise ValueError('Unreviewed parser: '+kind)
 return out

def directory_edition(s):
 # Use the publisher's full directory count, independent of the limited JSON response.
 source_id,licence,name_field={
  'ns_care':('x76a-axw2','OGL_NOVA_SCOTIA','facility_name'),
  'nb_care':('efvh-czff','NBOGL','name_nom'),
 }[s['kind']]
 data=json.loads(fetch(s['metadata_url'])[0])
 if (data.get('id')!=source_id or data.get('licenseId')!=licence or
     not data.get('rowsUpdatedAt') or urlsplit(s['url']).path!='/resource/'+source_id+'.json'):
  raise ValueError('Unexpected provincial directory identity, licence or edition')
 columns=[c for c in data['columns'] if c['fieldName']==name_field]
 count=columns[0].get('cachedContents',{}).get('count') if len(columns)==1 else None
 if not str(count).isdigit() or int(count)<1:
  raise ValueError('Missing provincial directory row count')
 return data['rowsUpdatedAt'],int(count)

def retrieve(s):
 meta=dict(s);meta.pop('minimum',None)
 if s.get('api'):
  d=json.loads(fetch(s['api'])[0])['result'];r=next(x for x in d['resources'] if x['id']==s['resource_id']);url=r['url'];meta['resource_modified']=r.get('last_modified');meta['licence']=d.get('license_title') or s['licence']
 elif s['kind']=='bc_advocate':
  page=fetch(s['page'])[0].decode()
  date=re.search(r'latest update, published on ([A-Za-z]+ [0-9]+, [0-9]{4})',page)
  if date:
   meta['resource_modified']=datetime.strptime(date[1],'%B %d, %Y').date().isoformat()
   meta['edition']+=' · published '+meta['resource_modified']
  b=advocate_index(s['url'])
  return parse(s,b),dict(meta,download_url=s['url'],retrieved_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),sha256=hashlib.sha256(b).hexdigest())
 elif s['kind'] in ('on_care','mb_care','pe_care'):
  where="SERVICE_TYPE IN ('Long-Term Care Home','Licensed Retirement Home')" if s['kind']=='on_care' else '1=1'
  params={'f':'json','where':where,'outFields':'*','returnGeometry':'true','outSR':4326,'orderByFields':'OBJECTID','resultRecordCount':1000}
  if s['kind']=='pe_care':params={'f':'json','where':where,'outFields':'*','orderByFields':'ObjectId','resultRecordCount':1000}
  features=[];offset=0
  count=json.loads(fetch(s['url']+'/query?'+urlencode({'f':'json','where':params['where'],'returnCountOnly':'true'}))[0])['count']
  while True:
   params['resultOffset']=offset;d=json.loads(fetch(s['url']+'/query?'+urlencode(params))[0])
   if 'error' in d:raise ValueError(d['error'])
   batch=d['features'];features.extend(batch)
   if not d.get('exceededTransferLimit'):break
   if not batch:raise ValueError('ArcGIS pagination stopped early')
   offset+=len(batch)
  if len(features)!=count:raise ValueError('ArcGIS completeness count changed or truncated')
  b=json.dumps({'features':features}).encode();meta['download_url']=s['url']+'/query?'+urlencode(dict(params,resultOffset=0));meta['source_modified']=None
  if s['kind'] in ('mb_care','pe_care'):
   layer=json.loads(fetch(s['url']+'?f=json')[0])
   edited=layer.get('editingInfo',{}).get('dataLastEditDate')
   if edited:meta['resource_modified']=datetime.fromtimestamp(edited/1000,timezone.utc).isoformat(timespec='seconds')
  if s['kind']=='pe_care' and meta.get('resource_modified'):meta['edition']+=' · file edited '+meta['resource_modified'][:10]
  return parse(s,b),dict(meta,retrieved_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),sha256=hashlib.sha256(b).hexdigest())
 else:url=s['url']
 edition=directory_edition(s) if s['kind'] in ('ns_care','nb_care') else None
 if s['kind']=='ab_care':
  b,h=fetch(url,json.dumps(provincial.alberta_request()).encode())
  url=s['page']
 else:b,h=fetch(url)
 meta['download_url']=url;meta['http_last_modified']=h.get('Last-Modified');meta['retrieved_at']=datetime.now(timezone.utc).isoformat(timespec='seconds');meta['sha256']=hashlib.sha256(b).hexdigest()
 if edition:
  if directory_edition(s)!=edition:raise ValueError('Provincial directory changed during download')
  meta['resource_modified']=datetime.fromtimestamp(edition[0],timezone.utc).isoformat(timespec='seconds')
 rows=parse(s,b)
 if edition and len(rows)!=edition[1]:
  raise ValueError(f"Expected {edition[1]} homes from {s['id']}, received {len(rows)}")
 if s['kind']=='nl_care':meta['edition']+=' · '+rows[0]['details']['Directory edition']
 if s['kind']=='qc_care':
  if 'CC-BY 4.0' not in meta['licence']:raise ValueError('Review Québec reuse terms')
  meta['licence']=s['licence']+' · https://creativecommons.org/licenses/by/4.0/'
  dates={r['details']['File date'] for r in rows}
  if len(dates)!=1:raise ValueError('Expected one Québec file date')
  meta['edition']+=' · '+datetime.strptime(dates.pop(),'%Y-%m-%d').date().isoformat()
 if s['kind']=='nb_care':meta['edition']+=' · data updated '+meta['resource_modified'][:10]
 return rows,meta

def validate(records,sources,config,previous=None):
 ids=[r['id'] for r in records]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate record identifiers')
 known={s['id'] for s in sources}
 for r in records:
  if not r['name'] or r['source_id'] not in known:raise ValueError('Invalid record provenance')
  if r['latitude'] is not None and not -90<=r['latitude']<=90:raise ValueError('Invalid latitude')
  if r['longitude'] is not None and not -180<=r['longitude']<=180:raise ValueError('Invalid longitude')
 for s in config['sources']:
  count=sum(r['source_id']==s['id'] for r in records)
  if count<s['minimum']:raise ValueError('Incomplete source: '+s['id'])
  old=sum(r['source_id']==s['id'] for r in (previous or {}).get('records',[]))
  if old and count<old*config['minimum_retained_fraction']:raise ValueError('Unexpected source shrink: '+s['id'])
def main():
 config=json.loads((ROOT/'config.json').read_text());path=ROOT/'web/data/latest.json';previous=json.loads(path.read_text()) if path.exists() else None
 records=[];sources=[]
 for s in config['sources']:
  rows,meta=retrieve(s);records.extend(rows);sources.append(dict(meta,records=len(rows)));print(s['id'],len(rows))
 validate(records,sources,config,previous)
 capture={'schema':1,'checked_at':min(s['retrieved_at'] for s in sources),'sources':sources,'records':records}
 path.parent.mkdir(exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(capture,ensure_ascii=False,separators=(',',':'))+'\n');tmp.replace(path)
 (path.parent/'status.json').write_text(json.dumps({'checked_at':capture['checked_at'],'records':len(records),'sources':[{k:s.get(k) for k in ['id','records','retrieved_at','resource_modified','edition']} for s in sources]},ensure_ascii=False,indent=2)+'\n')
 print('Validated complete capture:',len(records))
if __name__=='__main__':main()
