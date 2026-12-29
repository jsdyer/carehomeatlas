export const fold = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[.’']/g,'').toLocaleLowerCase();
// Fold each loaded row once. A multi-word search then checks the same string
// for every term, without reconstructing all the directory fields per key.
function searchable(row) {
  return fold([row.name,row.community,row.address,row.region,row.postal,
    fold(row.postal).replace(/\s+/g,''),row.id,row.kind,row.aliases,row.operator,
    ...(row.programs||[])].join(' '));
}
export function indexRows(rows) {
  return rows.map(row=>({...row,searchText:searchable(row)}));
}
export function filterRows(rows, {query='',community='',province='',directory='',region='',kind='',tag='',saved=null,exact=false}={}) {
  const terms=fold(query).trim().split(/\s+/).filter(Boolean);
  // Match postal areas only at the start of the provider's published code.
  const code=query.replace(/[\s-]+/g,'').toUpperCase();
  const postal=/^[ABCEGHJKLMNPRSTVXY]\d[ABCEGHJKLMNPRSTVWXYZ](?:\d[ABCEGHJKLMNPRSTVWXYZ]\d)?$/.test(code);
  const numeric=/^[\d\s-]+$/.test(query) ? query.replace(/\D/g,'') : '';
  const place=fold(community);
  return rows.filter(r=>{
    if((directory&&r.source_id!==directory)||(community&&fold(r.community)!==place)||
      (province&&r.province!==province)||(region&&r.region!==region)||(kind&&r.kind!==kind)||
      (tag&&!(r.programs||[]).includes(tag))||(saved&&!saved.has(r.id)))return false;
    if(exact)return r.id===query;
    if(!terms.length)return true;
    if(postal)return String(r.postal||'').replace(/[\s-]+/g,'').toUpperCase().startsWith(code);
    if(numeric)return r.id.replace(/\D/g,'').includes(numeric);
    const text=r.searchText??searchable(r);
    return terms.every(t=>text.includes(t));
  });
}
export function csvCell(value) {
  let s=String(value??'');if (/^[\s]*[=+@-]/.test(s)||/^[\t\r\n]/.test(s))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
export function exportCsv(rows,sources) {
  const headers=['Name','Province','Community','Type','Address','Postal code','Operator / board','Telephone','Programs / categories','Record ID','Details','Official lookup','Source','Source edition','Retrieved at','Licence'];
  return '\uFEFF'+[headers,...rows.map(r=>{const s=sources.find(s=>s.id===r.source_id)||{};return [r.name,r.province,r.community,r.kind,r.address,r.postal,r.operator,r.phone,(r.programs||[]).join('; '),r.id,Object.entries(r.details||{}).map(([k,v])=>k+': '+v).join('; '),r.record_url,s.page,s.edition,s.retrieved_at,s.licence]})].map(row=>row.map(csvCell).join(',')).join('\r\n');
}
export function safeLink(url) { try {const u=new URL(url);return ['https:','http:'].includes(u.protocol)&&!u.username?u.href:'';} catch{return ''} }
