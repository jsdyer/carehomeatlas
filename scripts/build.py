"""Offline directory build: small search index, lazy details and evidence-backed place pages."""
import json,re,shutil,hashlib,csv,io,unicodedata
from pathlib import Path
from html import escape as h
from urllib.parse import urlencode
from collections import Counter
import base_build
import inspection_pages
import care_types
from ontario_directories import valid_matches
from search_metadata import add_search_metadata
ROOT=Path(__file__).resolve().parents[1]
def slug(s):return re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def js(value):return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def date(s):return s.get('resource_modified') or s.get('http_last_modified') or 'Not published as one dataset date'
def sources_html(sources,credits):
 def attribution(source):
  credit=credits.get(source['id'])
  return f'<p><a href="{h(credit["url"],quote=True)}">{h(credit["label"])}</a></p>' if credit else ''

 return ''.join('<article class="source"><h3>'+h(s['title'])+'</h3><p>'+h(s['edition'])+'</p><p>'+h(s['note'])+'</p><p>Retrieved '+h(s['retrieved_at'])+' · Publisher resource date: '+h(date(s))+'</p><p>'+h(s['licence'])+' · '+str(s['records'])+' records</p><a href="'+h(s['page'],quote=True)+'">Publisher</a> · <a href="'+h(s['download_url'],quote=True)+'">Original source</a>'+attribution(s)+'</article>' for s in sources)
def record_html(r,s,prefix=''):
 reports=(f'<p><a href="{prefix}{h(r["inspection_path"])}">Inspection reports for this home</a></p>' if r.get('inspection_path') else '')
 if not reports and r.get('inspection_directory'):reports=f'<p><a href="{h(r["inspection_directory"],quote=True)}">Official inspection directory for this home</a></p>'
 facts=''.join('<dt>'+h(k)+'</dt><dd>'+h(v)+'</dd>' for k,v in r['details'].items())
 place=r['province']+' · '+r['community']+(' · Historical 2022' if r['source_id']=='bc-care' else ' · Seniors Advocate' if r['source_id']=='bc-advocate' else '')
 address=' · '.join(filter(None,[r['address'],r['postal']]))
 home=prefix+'?'+urlencode({'query':r['id'],'exact':'1'})+'#result-count'
 contact=''.join('<p>'+h(v)+'</p>' for v in [address,r['phone']] if v)
 region=health_region(r)
 if region and region!=r['community']:contact+=f'<p class="address">Health region · {h(region)}</p>'
 operator=f'<p>{h(r["operator"])}</p>' if r['operator'] else ''
 return (f'<article class="record"><p class="eyebrow">{h(place)}</p>'
         f'<h3><a href="{h(home)}">{h(r["name"])}</a></h3><p class="type">{h(r["kind"])}</p>{contact}'
         f'{reports}<a href="{h(r["record_url"] or s["page"],quote=True)}">Official lookup</a>'
         f'<p class="source-date">{h(s["edition"])} · Retrieved {h(s["retrieved_at"][:10])}</p>'
         f'<details class="facts"><summary>Directory details</summary>{operator}<dl>{facts}'
         f'<dt>Record number</dt><dd>{h(r["id"])}</dd></dl></details></article>')
def write_csv(path,rows,sources):
 out=io.StringIO();w=csv.writer(out);w.writerow(['name','province','community','type','address','operator','id','source_url','source_edition','retrieved_at','details','postal','telephone','official_lookup','source_title','licence'])
 for r in rows:
  s=sources[r['source_id']];vals=[r['name'],r['province'],r['community'],r['kind'],r['address'],r['operator'],r['id'],s['page'],s['edition'],s['retrieved_at'],json.dumps(r['details'],ensure_ascii=False),r['postal'],r['phone'],r['record_url'],s['title'],s['licence']]
  w.writerow(["'"+v if re.match(r'^\s*[=+@-]',v) else v for v in vals])
 path.write_text('\ufeff'+out.getvalue())
def health_region(record):
 key={'NL':'Zone','MB':'Regional health authority','BC':'Health authority','NS':'Zone','QC':'Health region','NB':'Region'}.get(record['province'])
 value=record['details'].get(key)
 return value if value and value!='Not reported' else ''

def build(root=ROOT):
 tool=base_build.metadata(root);config=json.loads((root/'config.json').read_text());capture=json.loads((root/'web/data/latest.json').read_text());records=sorted(capture['records'],key=lambda r:(r['source_id']=='bc-care',r['name'].casefold(),r['id']));sources=capture['sources'];source_map={s['id']:s for s in sources}
 if not records or len({r['id'] for r in records})!=len(records):raise ValueError('Missing or duplicate snapshot records')
 inspection_snapshot=json.loads((root/'web/data/inspections.json').read_text());matched=inspection_pages.attach(records,inspection_snapshot)
 bridge=json.loads((root/'web/data/ontario-report-directories.json').read_text())
 directories=valid_matches(bridge,{r['id']:r for r in records})
 inspection_pages.attach_directories(records,directories)
 base_build.build(root);out=root/'dist';chunks=out/'data/chunks';chunks.mkdir();index=[]
 for i in range(0,len(records),config['chunk_size']):
  group=records[i:i+config['chunk_size']];payload=js(group);name=hashlib.sha256(payload.encode()).hexdigest()[:20];(chunks/(name+'.json')).write_text(payload)
  for r in group:index.append({k:r[k] for k in ['id','name','province','community','kind','programs','postal','address','aliases','operator','source_id']}|{'region':health_region(r),'chunk':name})
 (out/'data/search.json').write_text(js({'sources':sources,'records':index}));(out/'data/config.json').write_text(js(config))
 # Exports and static results use the same capture as the browser search.
 write_csv(out/'data/records.csv',records,source_map)
 provinces=Counter(r['province'] for r in records);summary='<div class="summary"><div class="stat"><strong>'+f'{len(records):,}'+'</strong>'+h(config['noun'])+'</div>'+''.join('<div class="stat"><strong>'+f'{v:,}'+'</strong>'+h(k)+'</div>' for k,v in sorted(provinces.items()))+'</div><p>Earliest source check in this snapshot: '+h(capture['checked_at'][:10])+'. Source editions are shown separately below.</p>'
 related='<nav aria-label="Related tools">'+''.join('<a href="'+h(x['url'])+'">'+h(x['title'])+'</a>' for x in config['related'])+'<a href="https://coolcode.ca/field-notes/schools-care-homes-and-trade-licences/">How to read these directories</a></nav>'
 links=''.join('<li><a href="'+h(x['url'])+'">'+h(x['title'])+'</a></li>' for x in config['official_links'])
 main=(out/'index.html').read_text();main=main.replace('<!-- summary -->',summary).replace('<!-- caution -->',h(config['caution'])).replace('<!-- sources -->',sources_html(sources,config.get('source_credits',{}))).replace('<!-- official-links -->',links).replace('<!-- related -->',related).replace('<!-- questions -->',''.join('<li>'+h(q)+'</li>' for q in config['questions'])).replace('<!-- app-config -->','<script id="app-config" type="application/json">'+js(config|{'id':tool['id']})+'</script>')
 # Publish source-backed regions, configured communities and one guide per province.
 places=config.get('guide_places',[[preset[2],preset[1]] for preset in config['presets'] if preset[1]]);guides=[]
 names=config['province_names']
 for p in sorted(provinces):guides.append((p.lower(),names.get(p,p),[r for r in records if r['province']==p],{'province':p,'query':''}))
 manitoba_regions={}
 for record in records:
  region=health_region(record)
  if record['province']=='MB' and region:
   manitoba_regions.setdefault(region,[]).append(record)
 for region,homes in sorted(manitoba_regions.items()):
  label=region+(' region, Manitoba' if region.endswith('Health') else ' health region, Manitoba')
  guides.append(('mb-region-'+slug(region),label,homes,{'province':'MB','region':region,'query':''}))
 seen=set()
 for p,q in places:
  name=slug(p+'-'+q)
  if name in seen:continue
  seen.add(name);rows=[r for r in records if r['province']==p and slug(r['community'])==slug(q)]
  if rows:guides.append((name,q+', '+('Manitoba' if p=='MB' else p),rows,{'province':p,'community':rows[0]['community'],'query':''}))
 urls=['https://coolcode.ca'+tool['url']]+inspection_pages.publish(out,tool,matched,inspection_snapshot,directories,records);directory=[]
 urls.append(care_types.publish(out,tool,records,capture['checked_at'],names))
 for name,label,rows,params in guides:
  route=tool['url']+'communities/'+name+'/';directory.append((name,label,len(rows)));folder=out/'communities'/name;folder.mkdir(parents=True)
  title=config['noun'].capitalize()+' in '+label;url='https://coolcode.ca'+route
  counts=Counter(r['kind'] for r in rows);used=[s for s in sources if any(r['source_id']==s['id'] for r in rows)]
  note=' '.join(s['note'] for s in used)
  if params['province']=='BC':note='The Seniors Advocate directory appears first. The separate August 2022 registry can include the same home. Verify current registration.'
  if params['province']=='QC':title='Long-term care facilities (CHSLDs) in '+label
  if params['province']=='NB':title='Licensed nursing homes in '+label
  if params['province']=='PE':title='Public nursing homes in '+label
  if params['province']=='AB':title='Continuing care homes and seniors lodges in '+label
  if params['province']=='SK':title='Special care homes in '+label
  if params['province']=='NL':title='Long-term care listings in '+label
  region_nav=''
  if params['province']=='MB':
   title='Personal care homes in '+label
   note='Published beds describe the capacity recorded by Manitoba Health. Contact the home or its regional health authority for current availability and confirm licensing details with the province.'
   region_nav='<h2>Manitoba health regions</h2><ul>'+''.join(
    f'<li><a href="../mb-region-{slug(region)}/">{h(region)}</a> · {len(homes)} homes</li>'
    for region,homes in sorted(manitoba_regions.items()) if region!=params.get('region'))+'</ul>'
  totals=''.join('<li>'+h(k)+': '+str(v)+'</li>' for k,v in sorted(counts.items()))
  cards=''.join(record_html(r,source_map[r['source_id']],'../../') for r in rows[:40])
  questions=''.join('<li>'+h(q)+'</li>' for q in config['questions'])
  scope='Care types, regions and coverage' if region_nav else 'Care types and coverage'
  body=(f'<h1>{h(title)}</h1>'
        f'<div class="actions"><a class="button primary" href="../../?{h(urlencode(params))}#search">Search these records</a>'
        f'<a class="button" href="records.csv">Download all {len(rows)} records as CSV</a></div>'
        f'<details class="coverage"><summary>{scope}</summary><p class="notice">{h(note)}</p>'
        f'{region_nav}<ul>{totals}</ul></details>'
        f'<p>Showing {min(40,len(rows))} of {len(rows)} records. Confirm services and availability with the home.</p>'
        f'<div class="results">{cards}</div>'
        f'<h2>Questions to take to the source</h2><ul>{questions}</ul><h2>Sources and dates</h2>'
        +sources_html(used,config.get('source_credits',{}))+related)
  page='<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(title)+' · CoolCode</title><meta name="description" content="'+h(str(len(rows))+' '+config['noun']+' in '+label+'. Search official snapshots, compare records and export sources.',quote=True)+'"><link rel="stylesheet" href="../../style.css?v=home"><link rel="icon" href="../../favicon.svg"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="'+tool['id']+'"><header><a href="../../">'+h(tool['title'])+'</a><a href="../">All community guides</a><a href="https://coolcode.ca/">CoolCode</a></header><main><p data-coolcode-commitments>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p>'+body+'</main><footer><a href="https://coolcode.ca/report/?tool='+tool['id']+'">Report an issue</a></footer></body></html>'
  page=page.replace('<p class="notice">','<p><a href="../../care-types/">Retirement home or nursing home? Compare provincial care types</a></p><p class="notice">',1)
  page=add_search_metadata(page,dict(tool,url=route,title=title,description=str(len(rows))+' source records in '+label));(folder/'index.html').write_text(page);write_csv(folder/'records.csv',rows,source_map);urls.append(url)
 nav='<ul class="guide-list">'+''.join('<li><a href="'+name+'/">'+h(label)+'</a> · '+str(count)+'</li>' for name,label,count in directory)+'</ul>'
 dirpage='<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(tool['title'])+' community guides · CoolCode</title><meta name="description" content="Browse source-backed community directories, dated results and CSV downloads."><link rel="icon" type="image/svg+xml" href="../favicon.svg"><link rel="stylesheet" href="../style.css"><script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script></head><body><header><a href="../">'+h(tool['title'])+'</a><a href="https://coolcode.ca/">CoolCode</a></header><main><h1>Browse community guides</h1><p>These pages contain results from the same snapshots as the searchable directory. All other covered communities remain searchable in the tool.</p>'+nav+'<p class="notice">'+h(config['caution'])+'</p>'+related+'</main></body></html>'
 (out/'communities/index.html').write_text(add_search_metadata(dirpage,dict(tool,url=tool['url']+'communities/')));urls.append('https://coolcode.ca'+tool['url']+'communities/')
 main=main.replace('<!-- guide-links -->',nav.replace('href="','href="communities/'))
 # Visible initial examples work without JavaScript and are replaced after search loads.
 examples=[r for r in records if r['province']==config['default_province'] and slug(config['default_query']) in slug(r['community'])][:4]
 main=main.replace('<!-- initial-results -->',''.join(record_html(r,source_map[r['source_id']]) for r in examples));(out/'index.html').write_text(main)
 (out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')
 (out/'data/inspection-status.json').write_text(json.dumps(inspection_pages.status(inspection_snapshot,matched,directories,bridge),indent=2)+'\n')
 (out/'data/build.json').write_text(json.dumps({'records':len(records),'community_guides':len(guides),'source_checked_at':capture['checked_at']}))
 print('Built',len(records),'records and',len(guides),'source-backed community guides')
if __name__=='__main__':build()
