import {filterRows,exportCsv,safeLink} from './model.mjs';
const $=s=>document.querySelector(s),config=JSON.parse($('#app-config').textContent),base=new URL('./',import.meta.url);
const state={rows:[],sources:[],shown:config.page_size,request:0,saved:new Set(),onlySaved:false,suggested:false};
const key='coolcode:'+config.id+':shortlist';
try{const saved=JSON.parse(localStorage.getItem(key)||'[]');if(Array.isArray(saved))state.saved=new Set(saved.filter(x=>typeof x==='string').slice(0,config.max_shortlist))}catch{}
const chunks=new Map();
async function getJSON(path){const r=await fetch(new URL(path,base));if(!r.ok)throw Error('Data request failed ('+r.status+').');return r.json()}
async function detail(row){if(!chunks.has(row.chunk))chunks.set(row.chunk,getJSON('data/chunks/'+row.chunk+'.json').then(rs=>new Map(rs.map(r=>[r.id,r]))).catch(e=>{chunks.delete(row.chunk);throw e}));const r=(await chunks.get(row.chunk)).get(row.id);if(!r)throw Error('The data changed while this page was open. Reload to use the latest capture.');return r}
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el}
function link(text,url){const a=node('a',text);a.href=safeLink(url)||'#';a.rel='noopener noreferrer';return a}
function values(field){return [...new Set(state.rows.flatMap(r=>Array.isArray(r[field])?r[field]:[r[field]]).filter(Boolean))].sort((a,b)=>a.localeCompare(b))}
function options(selector,items,label){const select=$(selector);select.replaceChildren(new Option(label,''),...items.map(x=>new Option(selector==='#province' ? (config.province_names?.[x]||x) : selector==='#tag'&&config.tag_labels?.[x]?x+' · '+config.tag_labels[x]:x,x)))}
function communityOptions(selected=''){
 const province=$('#province').value,region=$('#region').value;
 const communities=state.rows.filter(r=>(!$('#directory').value||r.source_id===$('#directory').value)&&(!province||r.province===province)&&(!region||r.region===region)).map(r=>r.community).filter(Boolean);
 options('#community',[...new Set(communities)].sort((a,b)=>a.localeCompare(b)),'All communities');
 $('#community').value=communities.includes(selected)?selected:'';
}
function careOptions(){
 const province=$('#province').value,directory=$('#directory').value,kind=$('#kind').value;
 const rows=state.rows.filter(r=>(!province||r.province===province)&&(!directory||r.source_id===directory));
 const types=[...new Set(rows.map(r=>r.kind))].sort((a,b)=>a.localeCompare(b));
 options('#kind',types,'All types');
 $('#kind').value=types.includes(kind)?kind:'';
}
function coverageHint(count){
 const province=$('#province').value,query=$('#query').value;
 const box=$('#care-scope');
 box.replaceChildren();
 if(['AB','SK','NL','NB','PE','MB','QC'].includes(province)){
  const s=state.sources.find(item=>item.id===province.toLowerCase()+'-care');
  if(s)box.append(node('p',s.edition+'. '+s.note));
 }else if(province==='BC'){
  const directory=$('#directory').value;
  const selected=state.sources.find(item=>item.id===directory);
  box.append(node('p',selected?selected.note:'This search includes the historical 2022 registry. Choose a single BC directory to separate older listings from Seniors Advocate profiles.'));
 }else if(province==='NS'){
  const p=node('p','Nova Scotia lists nursing homes, residential care facilities and sites offering both. Independent retirement apartments may be missing. ');
  p.append(link('See the Halifax example',new URL('care-types/#halifax',base).href));
  box.append(p);
 }else if(province==='ON'){
  box.append(node('p','Ontario includes licensed retirement homes and long-term care homes. Use Care type to choose between them.'));
 }
 if(!count){
  const p=node('p','No matching records with these filters. ','hint');
  if(/\bberkeley\b/i.test(query)){
   p.append(link('Why The Berkeley in Halifax may be outside this directory',new URL('care-types/#halifax',base).href));
  }else{
   p.append(link('Check which homes each province lists',new URL('care-types/',base).href));
  }
  box.append(p);
 }
}
function regionOptions(selected=''){
 const province=$('#province').value;
 $('#directory-field').hidden=province!=='BC';
 if(province!=='BC')$('#directory').value='';
 careOptions();
 const regions=[...new Set(state.rows.filter(row=>(!province||row.province===province)&&(!$('#directory').value||row.source_id===$('#directory').value)).map(row=>row.region).filter(Boolean))].sort((a,b)=>a.localeCompare(b));
 options('#region',regions,'All published regions');
 $('#region').value=regions.includes(selected)?selected:'';
 $('#region').disabled=regions.length===0;communityOptions($('#community').value);
}
function source(r){return state.sources.find(s=>s.id===r.source_id)}
function card(r){
 const s=source(r),article=node('article',undefined,'record');article.append(node('p',r.province+' · '+r.community+(r.source_id==='bc-care'?' · Historical 2022':r.source_id==='bc-advocate'?' · Seniors Advocate':''),'eyebrow'),node('h3',r.name),node('p',r.kind,'type'));
 if(r.aliases)article.append(node('p','Also listed as '+r.aliases));
 if(r.address)article.append(node('p',r.address+(r.postal?' · '+r.postal:''),'address'));
 if(r.operator)article.append(node('p',r.operator));
 if(r.phone){
  const phone=node('p','Telephone: '),digits=r.phone.replace(/[^0-9]/g,'');
  if(/^[+()0-9 .-]+$/.test(r.phone)&&/^1?[2-9]\d{9}$/.test(digits)){
   const call=node('a',r.phone);call.href='tel:+1'+digits.slice(-10);phone.append(call);
  }else phone.append(r.phone);
  article.append(phone);
 }
 const facts=node('dl');for(const [k,v] of Object.entries(r.details)){facts.append(node('dt',k),node('dd',v))}article.append(facts);
 const links=node('div',undefined,'links');links.append(link(r.source_id==='bc-advocate'?'Open this home’s provincial profile':({'sk-care':'Search the provincial inspection index','nl-care':'Open the provincial directory PDF','ab-care':'Search Alberta’s navigator by name'})[r.source_id]||'Official lookup',r.record_url||s.page));if(r.inspection_path)links.append(link('Inspection reports for this home',new URL(r.inspection_path,base).href));else if(r.inspection_directory)links.append(link('Official inspection directory for this home',r.inspection_directory));if(r.latitude!==null&&r.longitude!==null)links.append(link('View published location on OpenStreetMap','https://www.openstreetmap.org/?mlat='+r.latitude+'&mlon='+r.longitude+'#map=16/'+r.latitude+'/'+r.longitude));article.append(links);
 article.append(node('p',s.edition+' · Retrieved '+s.retrieved_at.slice(0,10),'source-date'));
 if(r.source_id==='bc-care')article.append(node('p','Historical 2022 directory — verify current registration.','warning'));
 const foot=node('div',undefined,'links');foot.append(link('Source',s.page));const save=node('button',state.saved.has(r.id)?'Remove from shortlist':'Add to shortlist');save.type='button';save.setAttribute('aria-pressed',String(state.saved.has(r.id)));save.onclick=()=>{if(state.saved.has(r.id))state.saved.delete(r.id);else if(state.saved.size<config.max_shortlist)state.saved.add(r.id);else{$('#message').textContent='Compare up to '+config.max_shortlist+' records. Remove one to add another.';return}try{localStorage.setItem(key,JSON.stringify([...state.saved]))}catch{$('#message').textContent='Browser storage is unavailable. Your shortlist will last for this tab.'}render()};foot.append(save);article.append(foot);return article;
}
function controls(){return {query:$('#query').value,region:$('#region').value,community:$('#community').value,province:$('#province').value,directory:$('#directory').value,kind:$('#kind').value,tag:$('#tag').value,saved:state.onlySaved?state.saved:null}}
function filtered(){return filterRows(state.rows,controls())}
async function render(){
 const id=++state.request,rows=filtered();coverageHint(rows.length);$('#result-count').textContent=rows.length.toLocaleString()+' matching '+(rows.length===1?'care record':config.noun);$('#shortlist').textContent='Shortlist ('+state.saved.size+')';$('#shortlist').setAttribute('aria-pressed',String(state.onlySaved));$('#more').hidden=rows.length<=state.shown;$('#compare').disabled=state.saved.size===0;if(!$('#comparison').hidden)$('#comparison').hidden=true;
 const jump=$('#view-results');
 if(jump){
  jump.disabled=false;
  jump.textContent='View '+rows.length.toLocaleString()+(rows.length===1?' result':' results');
 }
 const params=new URLSearchParams();for(const [k,v] of Object.entries(controls()))if(v&&k!=='saved')params.set(k,v);if(!params.size)params.set('query','');if(state.onlySaved)params.set('shortlist','1');history.replaceState({suggested:state.suggested},'',location.pathname+(params.size?'?'+params:'')+location.hash);
 $('#results').setAttribute('aria-busy','true');
 if(rows.slice(0,state.shown).some(r=>!chunks.has(r.chunk)))$('#results').replaceChildren(node('p','Loading matching records…'));
 try {const records=await Promise.all(rows.slice(0,state.shown).map(detail));if(id!==state.request)return;$('#results').replaceChildren(...records.map(card));if(!rows.length)$('#results').append(node('p',config.id==='tradelicence'?'No match in this active-licence snapshot. Try the licence number without spaces, a different legal name, or the official registry. A missing result does not establish licence status.':'No matches in this capture. Try another community or clear the filters.'));if(!rows.length)$('#results').append(link('Compare care types and see why a retirement home may be missing',new URL('care-types/',base).href));}
 catch(e){if(id===state.request)$('#results').replaceChildren(node('p',e.message+' Reload to retry.','warning'))}finally{if(id===state.request)$('#results').setAttribute('aria-busy','false')}
}
function reset(){state.suggested=false;state.onlySaved=false;$('#query').value='';$('#community').value='';$('#province').value='';regionOptions();$('#kind').value='';$('#tag').value='';state.shown=config.page_size;render()}
async function download(rows){$('#message').textContent='Preparing '+rows.length+' records…';try{const full=[];for(let i=0;i<rows.length;i+=50)full.push(...await Promise.all(rows.slice(i,i+50).map(detail)));const url=URL.createObjectURL(new Blob([exportCsv(full,state.sources)],{type:'text/csv;charset=utf-8'}));const a=node('a');a.href=url;a.download=config.id+'-'+new Date().toISOString().slice(0,10)+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('#message').textContent='CSV includes source editions, retrieval dates and source links.'}catch(e){$('#message').textContent=e.message}}
function bindNavigation(queryInput){
  if(!$('#view-results'))return; // Older cached markup has no jump controls.
  const showMatches=()=>{
   const heading=$('#result-count');
   heading.focus({preventScroll:true});
   heading.scrollIntoView({block:'start'});
  };
  $('#view-results').onclick=showMatches;
  queryInput.addEventListener('keydown',event=>{
   if(event.key==='Enter'&&!event.isComposing){event.preventDefault();showMatches()}
  });
  $('#edit-search').onclick=()=>{
   queryInput.focus({preventScroll:true});
   $('#search').scrollIntoView({block:'start'});
  };
  const strip=$('#presets'),prev=$('#previous-place'),next=$('#next-place');
  const updateArrows=()=>{
   prev.disabled=strip.scrollLeft<=1;
   next.disabled=strip.scrollLeft+strip.clientWidth>=strip.scrollWidth-1;
  };
  // Keep the next partially visible example fully readable after a step.
  const move=direction=>{
   const bounds=strip.getBoundingClientRect(),examples=[...strip.children];
   if(direction<0)examples.reverse();
   const clipped=examples.find(b=>direction>0?b.getBoundingClientRect().right>bounds.right:b.getBoundingClientRect().left<bounds.left);
   if(!clipped){strip.scrollLeft=direction>0?strip.scrollWidth:0;return}
   const rect=clipped.getBoundingClientRect();
   strip.scrollBy({left:direction>0?rect.left-bounds.left-5:rect.right-bounds.right+5});
  };
  prev.onclick=()=>move(-1);
  next.onclick=()=>move(1);
  strip.addEventListener('scroll',updateArrows);
  window.addEventListener('resize',updateArrows);
  updateArrows();
}
async function start(){
 try{
  // The static form is usable before the module and index arrive. Preserve
  // text already in the field, including a deliberate clear during loading.
  const queryInput=$('#query');
  let edited=false;
  const onEarlyInput=()=>{edited=true};
  queryInput.addEventListener('input',onEarlyInput);
  const data=await getJSON('data/search.json').finally(()=>queryInput.removeEventListener('input',onEarlyInput));
  const earlySearch=edited || queryInput.value!=='';
  state.rows=data.records;state.sources=data.sources;state.saved=new Set([...state.saved].filter(id=>state.rows.some(r=>r.id===id)));
  options('#province',values('province'),config.id==='tradelicence'?'All covered jurisdictions':'All covered provinces');options('#tag',values('programs'),'All services');
  const params=new URLSearchParams(location.search);
  let example=!earlySearch&&!params.size;
  state.onlySaved=params.get('shortlist')==='1';
  if(!earlySearch)queryInput.value=params.get('query')??(example?config.default_query:'');
  $('#province').value=params.get('province')??(example?config.default_province:'');
  $('#directory').value=params.get('directory')||'';regionOptions(params.get('region'));communityOptions(params.get('community'));if(params.get('kind')){
   // Keep older shared searches exact even when that category is absent today.
   const kind=params.get('kind'),select=$('#kind');
   if(![...select.options].some(o=>o.value===kind))select.add(new Option(kind+' (outside this selection)',kind));
   select.value=kind;
  }
  $('#tag').value=params.get('tag')||'';
  // Only clear a suggested place when a different location is chosen.
  // A visitor's own search (such as an operator name) should survive.
  state.suggested=example||(!earlySearch&&history.state?.suggested===true);
  for(const selector of ['#query','#province','#directory','#region','#kind','#tag','#community'])$(selector).addEventListener(selector==='#query'?'input':'change',()=>{
   // Replacing the initial Halifax example should also remove its implicit
   // Nova Scotia filter. Preserve explicitly chosen locations and presets.
   if(example && state.suggested && selector==='#query'){$('#province').value='';regionOptions()}
   example=false;
   if(selector==='#query')state.suggested=false;
   if(selector==='#province')regionOptions();
   if(selector==='#directory'){const community=$('#community').value;regionOptions($('#region').value);communityOptions(community)}
   if(selector==='#region')communityOptions($('#community').value);
   if(state.suggested&&['#province','#region','#community'].includes(selector)){
    $('#query').value='';state.suggested=false;
   }
   state.shown=config.page_size;render()
  });
  for(const [label,query,province,region,community] of config.presets){const b=node('button',label);b.type='button';b.onclick=()=>{example=false;state.suggested=true;state.onlySaved=false;$('#query').value=query;$('#community').value='';$('#province').value=province;$('#directory').value=province==='BC'?'bc-advocate':'';regionOptions(region);if(community)communityOptions(community);$('#kind').value='';$('#tag').value='';state.shown=config.page_size;render()};$('#presets').append(b)}
  bindNavigation(queryInput);
  $('#reset').onclick=reset;$('#more').onclick=()=>{state.shown+=config.page_size;render()};$('#shortlist').onclick=()=>{state.onlySaved=!state.onlySaved;if(state.onlySaved){state.suggested=false;$('#query').value='';$('#community').value='';$('#province').value='';regionOptions();$('#kind').value='';$('#tag').value=''}render()};
  $('#export').onclick=()=>download(filtered());$('#compare').onclick=async()=>{const selected=state.rows.filter(r=>state.saved.has(r.id));try{const rows=await Promise.all(selected.map(detail));const container=$('#comparison');container.replaceChildren(node('h2','Compare your shortlist'));const table=node('table'),head=node('tr');head.append(node('th','Published field'));rows.forEach(r=>head.append(node('th',r.name)));table.append(head);for(const k of ['Province','Community','Type','Address','Operator / board',...new Set(rows.flatMap(r=>Object.keys(r.details))),'Source edition','Retrieved']){const tr=node('tr');tr.append(node('th',k));for(const r of rows){const s=source(r);const v={'Province':r.province,'Community':r.community,'Type':r.kind,'Address':r.address,'Operator / board':r.operator,'Source edition':s.edition,'Retrieved':s.retrieved_at.slice(0,10)}[k]??r.details[k]??'Not supplied';tr.append(node('td',v||'Not supplied'))}table.append(tr)}container.append(table);container.hidden=false;container.scrollIntoView({behavior:'smooth'})}catch(e){$('#message').textContent=e.message}};
  $('#share').onclick=async()=>{const u=new URL(location.href);u.searchParams.delete('shortlist');try{await navigator.clipboard.writeText(u.href);$('#message').textContent='Search link copied. Saved shortlist stays on this device.'}catch{$('#message').textContent=u.href}};
  $('#print').onclick=()=>window.print();$('#loading').hidden=true;await render();
 }catch(e){$('#loading').textContent='Search could not load. '+e.message+' The community guides and source downloads below remain available.'}
}
start();
