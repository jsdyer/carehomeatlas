import test from 'node:test';import assert from 'node:assert/strict';import {filterRows,indexRows,csvCell,exportCsv,safeLink} from '../web/model.mjs';
const rows=[{id:'qc-trade-1234-5678-90',name:'Électricité Exemple',province:'QC',community:'Montréal',kind:'Entrepreneur',programs:['16'],aliases:'Autre Société',postal:'H1A1A1'},{id:'bc-1',name:'Example School',province:'BC',community:'Langley',kind:'Elementary',programs:['Early French immersion']}];
test('accent-insensitive multi-term search and nondefault data expansion',()=>{assert.equal(filterRows(rows,{query:'electricite montreal'}).length,1);assert.equal(filterRows(rows,{query:'autre societe'}).length,1);assert.equal(filterRows([...rows,{...rows[1],id:'new',community:'Kelowna'}],{query:'kelowna'}).length,1)});
test('licence search accepts spacing and punctuation without treating missing hits as status',()=>{assert.equal(filterRows(rows,{query:'1234567890'}).length,1);assert.equal(filterRows(rows,{query:'1234 5678 90'}).length,1);assert.equal(filterRows(rows,{query:'9999999999'}).length,0)});
test('type, province, published program and saved IDs combine',()=>{assert.equal(filterRows(rows,{province:'BC',tag:'Early French immersion',saved:new Set(['bc-1'])}).length,1);assert.equal(filterRows(rows,{province:'QC',kind:'Elementary'}).length,0)});
test('CSV prevents spreadsheet formulas and preserves quotes and source dates',()=>{assert.equal(csvCell('=cmd()'),'"\'=cmd()"');assert.equal(csvCell('a"b'),'"a""b"');assert.equal(csvCell('\n=1'),'"\'\n=1"');const csv=exportCsv([{...rows[0],source_id:'s',details:{Status:'Active'}}],[{id:'s',page:'https://example.org/source',edition:'2024/25',retrieved_at:'2026-11-29',licence:'Open'}]);assert.ok(csv.includes('2024/25'));assert.ok(csv.includes('https://example.org/source'));assert.ok(csv.includes('Status: Active'))});
test('untrusted URLs never become script or credential links',()=>{assert.equal(safeLink('javascript:alert(1)'),'');assert.equal(safeLink('https://person:password@example.org'),'');assert.equal(safeLink('https://example.org'),'https://example.org/')});

test('exact community links exclude similarly named places',()=>{const extra={...rows[1],id:'bc-2',community:'Fort Langley'};assert.equal(filterRows([...rows,extra],{province:'BC',community:'Langley'}).length,1);assert.equal(filterRows([...rows,extra],{query:'Langley'}).length,2)});
test('postal searches work without the published space',()=>{assert.equal(filterRows([{...rows[0],postal:'H1A 1A1'}],{query:'h1a1a1'}).length,1)});
test('BC directory editions stay distinct even for the same name and town',()=>{
 const records=['bc-care','bc-advocate'].map(source_id=>({...rows[1],source_id}));
 assert.equal(filterRows(records,{province:'BC'}).length,2);
 assert.deepEqual(filterRows(records,{directory:'bc-advocate'}),[records[1]]);
});
test('St Johns finds the published punctuation in St. John’s',()=>{
  const home={...rows[0],province:'NL',community:'St. John’s'};
  assert.deepEqual(filterRows([home],{query:'St Johns'}),[home]);
});
test('street search and anchored postal code or area',()=>{
 const home={...rows[1],address:'145 Main Street',postal:'C1A 1B1'};
 const other={...rows[0],address:'45 Harbour Street',postal:'L0C 1A0'};
 for(const query of ['145 main','C1A','c1a1b1','C1A 1B1']){
   assert.deepEqual(filterRows([home,other],{query}),[home]);
 }
 assert.deepEqual(filterRows([home],{query:'C1A',province:'QC'}),[]);
});

test('named links are exact while ordinary ID and street searches stay flexible',()=>{
 const input=[...rows,{...rows[1],id:'bc-12',address:'45 Main Street'}];
 const indexed=indexRows(input);
 for(const query of ['bc-1','electricite','45 main','H1A','1234 5678 90','Autre Société','']){
  const ids=records=>filterRows(records,{query}).map(r=>r.id);
  assert.deepEqual(ids(indexed),ids(input));
 }
 assert.equal(filterRows(indexed,{query:'bc-1'}).length,2);
 assert.deepEqual(filterRows(indexed,{query:'bc-1',exact:true}),[indexed[1]]);
 assert.equal(filterRows(indexed,{query:'bc-1',exact:true,province:'ON'}).length,0);
 assert.equal(filterRows(indexed,{query:'bc-',exact:true}).length,0);
});
