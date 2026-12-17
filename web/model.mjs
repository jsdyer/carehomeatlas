export const fold = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[.’']/g,'').toLocaleLowerCase();
export function filterRows(rows, {query='',community='',province='',directory='',region='',kind='',tag='',saved=null}={}) {
  const terms=fold(query).trim().split(/\s+/).filter(Boolean);
  // Match postal areas only at the start of the provider's published code.
  const code=query.replace(/[\s-]+/g,'').toUpperCase();
  const postal=/^[ABCEGHJKLMNPRSTVXY]\d[ABCEGHJKLMNPRSTVWXYZ](?:\d[ABCEGHJKLMNPRSTVWXYZ]\d)?$/.test(code);
  const numeric=/^[\d\s-]+$/.test(query) ? query.replace(/\D/g,'') : '';
  return rows.filter(r=>(!directory||r.source_id===directory)&&(!community||fold(r.community)===fold(community))&&(!province||r.province===province)&&(!region||r.region===region)&&(!kind||r.kind===kind)&&(!tag||(r.programs||[]).includes(tag))&&(!saved||saved.has(r.id))&&(!terms.length||(postal ? String(r.postal||'').replace(/[\s-]+/g,'').toUpperCase().startsWith(code) : numeric ? r.id.replace(/\D/g,'').includes(numeric) : terms.every(t=>fold([r.name,r.community,r.address,r.region,r.postal,fold(r.postal).replace(/\s+/g,''),r.id,r.kind,r.aliases,r.operator,...(r.programs||[])].join(' ')).includes(t)))));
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
